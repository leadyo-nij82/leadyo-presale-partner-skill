"""Exercise real site builds against the common section contract in Chromium."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import tempfile
from threading import Thread

from bs4 import BeautifulSoup
from PIL import Image
from playwright.sync_api import sync_playwright

import site_factory as factory
from preview_contract import DEVICES, signature
from skeletons import SHARED_DETAIL_SECTIONS
from test_gallery_contract import configure


@contextmanager
def serve(folder):
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass

    class TestHTTPServer(ThreadingHTTPServer):
        request_queue_size = 64

    with TestHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(folder))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            thread.join()


def assert_shared(files, product):
    home = BeautifulSoup(files['index.html'], 'html.parser')
    for filename, sections in SHARED_DETAIL_SECTIONS.items():
        if product != 'premium':
            break
        detail = BeautifulSoup(files[filename], 'html.parser')
        for ident in sections:
            assert signature(home.find(id=ident)) == signature(detail.find(id=ident)), (filename, ident)
    assert not home.select('#s-complex > .pattern-heading, #s-complex > .section-notices')
    assert home.select_one('#s-siteplan[data-skeleton="siteplan-wide"]')
    for ident in ('s-siteplan', 's-landscape', 's-building'):
        assert home.select_one(f'#{ident} [data-note-owner="{ident}"]'), ident


def build_fixtures(root):
    source = factory.ROOT / 'examples/second-property'
    base = root / 'project'
    shutil.copytree(source, base)
    project = base / 'project.json'
    initial = factory.read(project)
    Image.new('RGB', (192, 192), '#193444').save(base / 'media/favicon.png')
    initial['assets']['favicon'] = {'path': 'media/favicon.png', 'source': next(iter(initial['sources']))}
    factory.locked()
    fixtures = []
    for width, layout in DEVICES:
        for product in ('basic', 'premium'):
            data = configure(factory.read(source / 'project.json'), 8)
            premium = data['section_galleries']['s-premium']
            premium['photo_fit'] = 'cover'
            premium['items'][0]['fit'] = 'cover'
            premium['items'][1]['fit'] = 'contain'
            data['assets']['favicon'] = initial['assets']['favicon']
            data.update(product=product, layout=layout, features={'splash': False, 'side_motion': False},
                        skill_version=(factory.ROOT / 'VERSION').read_text().strip(),
                        section_skeletons={'premium': {'id': 'premium-grid', 'reason': 'Photo fit regression'}, 'siteplan': {'id': 'siteplan-wide', 'reason': 'shared render fixture'}})
            all_cards = premium['items']
            for target in ('local-preview', 'leadyo-upload'):
                count = 4 if target == 'local-preview' else (6 if product == 'basic' else 8)
                premium['items'] = all_cards[:count]
                data['delivery'] = {'target': target, 'favicon': 'favicon'}
                project.write_text(json.dumps(data))
                _, files = factory.expected(project)
                assert_shared(files, product)
                key = f'{product}-{width}-{target}'
                folder = root / key
                for name, content in files.items():
                    path = folder / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(content)
                fixtures.append((key, width, files))
    # The normal site audit must reject the defect even if its output was rehashed.
    bad = dict(files)
    doc = BeautifulSoup(bad['index.html'], 'html.parser')
    doc.select_one('#s-premium').append(doc.new_tag('aside', attrs={'class': 'source-gallery-supplement'}))
    bad['index.html'] = str(doc).encode()
    try:
        factory.inspect(bad, data)
    except ValueError as error:
        assert 'legacy supplement' in str(error), error
    else:
        raise AssertionError('Audit accepted old gallery markup')
    return fixtures


def run(screenshots):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        fixtures = build_fixtures(root)
        count = 0
        with serve(root) as url, sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            for key, width, files in fixtures:
                page = browser.new_page(viewport={'width': width, 'height': 1000})
                page.route(re.compile(r'^https?://(?!127\.0\.0\.1:)'), lambda route: route.abort())
                for filename in (name for name in files if name.endswith('.html')):
                    page.goto(f'{url}/{key}/{filename}', wait_until='load')
                    page.locator('#site-header').wait_for(state='visible')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), (key, filename)
                    assert not page.locator('.source-gallery-supplement, #complex-title').count(), (key, filename)
                    for caption in page.locator('.building-chart figcaption, .unit-plan figcaption').all():
                        assert not caption.locator('br').count(), (key, filename, 'forced caption break')
                    for owner in page.locator('.gallery-section-notices').all():
                        notices = [line.strip() for line in owner.text_content().split('※') if line.strip()]
                        assert len(notices) == len(set(notices)), (key, filename, notices)
                    ids = SHARED_DETAIL_SECTIONS.get(filename, ())
                    if filename == 'index.html':
                        ids = ('s-summary', 's-siteplan', 's-landscape', 's-building', 's-premium', 's-community')
                    for ident in ids:
                        section = page.locator('#' + ident)
                        assert section.is_visible(), (key, filename, ident)
                        if ident == 's-premium':
                            frames = section.locator('.source-gallery-link')
                            for frame in frames.all():
                                kind = frame.get_attribute('data-image-kind')
                                fit = frame.get_attribute('data-gallery-item-fit')
                                expected = fit or ('contain' if kind in ('diagram', 'siteplan-detail') else 'cover')
                                actual = frame.locator('img').evaluate('(img) => getComputedStyle(img).objectFit')
                                assert actual == expected, (key, filename, kind, actual, expected)
                        if ident == 's-building':
                            style = section.evaluate('(e) => {const s=getComputedStyle(e); return [s.paddingTop,s.paddingBottom,s.borderTopWidth]}')
                            space = '48px' if width == 390 else '72px'
                            assert style == [space, space, '0px'], (key, filename, style)
                        if ident == 's-summary':
                            assert section.evaluate('(e) => getComputedStyle(e).borderBottomWidth') == '0px'
                        if ident in ('s-landscape', 's-community'):
                            assert section.locator(':scope > .pattern-heading > p').first.evaluate('(e) => getComputedStyle(e).fontSize') == '18px', (key, filename, ident)
                        if ident in ('s-siteplan', 's-landscape', 's-building'):
                            assert section.locator(f'[data-note-owner="{ident}"]').first.is_visible()
                    if screenshots and filename in ('index.html', 'complex.html'):
                        page.locator('#s-siteplan').screenshot(path=str(screenshots / f'{key}-{filename[:-5]}.png'))
                    count += 1
                page.close()
                print('PASS', key, flush=True)
            browser.close()
        print(f'PASS {count} Chromium page views; shared sections, local preview and Leadyo upload; audit rejects old markup')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots', type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    run(args.screenshots)
