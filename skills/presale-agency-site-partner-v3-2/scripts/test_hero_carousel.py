"""Exercise the hero variants through project generation and optional browser QA."""
import argparse
import copy
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from bs4 import BeautifulSoup
from PIL import Image

import hero_carousel as carousel
import site_factory as factory


CASES = (
    (carousel.THUMBNAILS, 'desktop-expanded', 'basic', 'local-preview'),
    (carousel.DOTS, 'desktop-expanded', 'premium', 'leadyo-upload'),
    (carousel.THUMBNAILS, 'mobile-fixed', 'premium', 'local-preview'),
    (carousel.DOTS, 'mobile-fixed', 'basic', 'leadyo-upload'),
)


def key(case):
    kind, layout, _, _ = case
    return kind.removeprefix('hero-carousel-') + '-' + layout


def reject(callback, detail):
    try:
        callback()
    except ValueError as error:
        assert detail in str(error), error
    else:
        raise AssertionError('Expected rejection: ' + detail)


def checks(root):
    origin = factory.ROOT / 'examples/second-property'
    base = root / 'fixture'
    shutil.copytree(origin, base)
    project = base / 'project.json'
    template = factory.read(project)
    for path in (factory.ROOT / 'assets/editor/hero-carousel').glob('*.webp'):
        rel = 'media/' + path.name
        shutil.copyfile(path, base / rel)
        template['assets'][path.stem] = {'path':rel, 'source':'synthetic'}
    Image.new('RGB', (192, 192), 'navy').save(base / 'media/favicon.png')
    template['assets']['carousel-favicon'] = {'path':'media/favicon.png', 'source':'synthetic'}
    for case in CASES:
        variant, layout, product, target = case
        data = copy.deepcopy(template)
        data.update(layout=layout, product=product, features={'splash':False, 'side_motion':False},
                    delivery={'target':target, 'favicon':'carousel-favicon'})
        data['section_skeletons'] = {'hero':{'id':variant, 'reason':'carousel fixture'}}
        sample = factory.ROOT / 'assets/skeletons' / variant / 'sample.json'
        data['home_hero'] = factory.read(sample)['home_hero']
        project.write_text(json.dumps(data))
        _, files = factory.expected(project)
        doc = BeautifulSoup(files['index.html'], 'html.parser')
        hero = doc.select_one('#s-top')
        assert hero['data-skeleton'] == variant and hero['data-hero-interval'] == '5000'
        assert len(hero.select('.hero-carousel-copy h1')) == 1
        assert not hero.select('.hero-sale-points')
        assert doc.select_one('#s-sales-benefits .sales-benefits')
        assert len(hero.select('.hero-note')) == 1
        assert len(hero.select('[data-hero-slide]')) == len(hero.select('.hero-carousel-controls button')) == 5
        assert len(hero.select('[data-hero-slide][data-active]')) == 1
        assert hero.select_one('[data-active] img')['fetchpriority'] == 'high'
        assert hero.select_one('.hero-bg source')['media'] == ('all' if layout == 'mobile-fixed' else '(max-width: 1000px)')
        assert all(node['width'] == '720' and node['height'] == '1200' for node in hero.select('.hero-bg source'))
        assert bool(hero.select('.hero-carousel-thumbnail')) == (variant == carousel.THUMBNAILS and layout == 'desktop-expanded')
        assert carousel.SCRIPT in files and doc.find('script', src=carousel.SCRIPT, defer=True)
        assert all(b'data-hero-carousel=' not in buf for name, buf in files.items() if name.endswith('.html') and name != 'index.html')
        if variant == carousel.DOTS:
            hero.append(doc.new_tag('div', attrs={'class':'hero-sale-points'}))
            bad_files = {**files, 'index.html':str(doc).encode()}
            reject(lambda: factory.inspect(bad_files,data), 'must omit benefit cards')
        for name, buf in files.items():
            dest = root / key(case) / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(buf)
    flat = copy.deepcopy(data['home_hero'])
    bad = {'slides':flat['slides'][:1]}
    reject(lambda: carousel.validate(data, bad, carousel.DOTS), '2–5 slides')
    bad['slides'] = [{'desktop_asset':'missing'}] * 2
    reject(lambda: carousel.validate(data, bad, carousel.DOTS), 'Unknown hero carousel asset')
    reject(lambda: carousel.validate(data, flat, 'hero-default'), 'require a carousel skeleton')
    reject(lambda: carousel.validate(data, dict(flat, carousel_interval_ms=1), carousel.DOTS), 'interval')
    assert factory.skeletons.plan(template, base)['section_skeletons']['hero']['id'] == 'hero-default'


def browser_checks(root):
    from playwright.sync_api import expect, sync_playwright
    from test_shared_render import serve

    def verify_height(page, hero, actual):
        page.set_viewport_size(actual)
        page.wait_for_function("""() => {
          const hero = document.getElementById('s-top');
          const offset = parseFloat(hero.style.getPropertyValue('--carousel-chrome') || 0);
          return Math.abs(hero.getBoundingClientRect().height - (innerHeight - offset)) <= 1;
        }""")
        assert hero.locator('.hero-carousel-footer').bounding_box()['height'] > 0

    def swipe(page, hero, touch):
        box = hero.bounding_box()
        start_x = box['x'] + box['width'] * .88
        end_x = box['x'] + box['width'] * .48
        y = max(box['y'] + box['height'] * .66, 100)
        if touch:
            device = page.context.new_cdp_session(page)
            device.send('Input.dispatchTouchEvent', {'type':'touchStart','touchPoints':[{'x':start_x,'y':y}]})
            device.send('Input.dispatchTouchEvent', {'type':'touchMove','touchPoints':[{'x':end_x,'y':y}]})
            device.send('Input.dispatchTouchEvent', {'type':'touchEnd','touchPoints':[]})
        else:
            page.mouse.move(start_x, y)
            page.mouse.down()
            page.mouse.move(end_x, y, steps=8)
            page.mouse.up()

    with serve(root) as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for case in CASES:
            variant, layout, _, _ = case
            touch = layout == 'mobile-fixed'
            width = 390 if touch else 1440
            page = browser.new_page(viewport={'width':width,'height':900}, has_touch=touch, reduced_motion='reduce')
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.route('https://**', lambda route: route.abort())
            page.goto(f'{url}/{key(case)}/index.html')
            hero = page.locator('#s-top[data-hero-carousel-ready]')
            slides = hero.locator('[data-hero-slide]')
            buttons = hero.locator('[data-hero-slide-to]')
            expect(buttons).to_have_count(5)
            expect(hero.locator('.hero-carousel-controls button')).to_have_count(5)
            expect(hero.locator('.hero-carousel-controls')).to_have_css('background-color', 'rgba(0, 0, 0, 0)')
            expect(hero.locator('.hero-sale-points')).to_have_count(0)
            expected_alignment = 'center' if touch else 'left'
            for item in hero.locator('.hero-title, .hero-sub').all():
                expect(item).to_have_css('text-align', expected_alignment)
            if touch:
                expect(hero.locator('.hero-note')).to_have_css('text-align', 'center')
            expect(buttons.nth(0)).to_have_attribute('aria-current','true')
            dot = hero.locator('.hero-carousel-dot').first
            if not touch and variant == carousel.THUMBNAILS:
                expect(dot).to_be_hidden()
            else:
                expect(dot).to_be_visible()
                expect(dot).to_have_css('width', '7px')
            for height in (950, 635, 800):
                verify_height(page, hero, {'width':width,'height':height})
            expect(hero.locator('h1')).to_be_visible()
            buttons.nth(1).click()
            expect(slides.nth(1)).to_have_attribute('aria-hidden','false')
            expect(buttons.nth(1)).to_have_attribute('aria-current','true')
            swipe(page, hero, touch)
            moved = touch or variant == carousel.DOTS
            current = 2 if moved else 1
            expect(buttons.nth(current)).to_have_attribute('aria-current','true')
            buttons.last.click()
            expect(buttons.last).to_have_attribute('aria-current','true')
            page.keyboard.press('ArrowRight')
            expect(buttons.first).to_have_attribute('aria-current','true')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            assert not errors, errors
            page.close()
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true')
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        root = Path(temp)
        checks(root)
        if args.browser:
            browser_checks(root)
    print('PASS hero carousel configurations and generated sites' + (' with browser height and gesture checks' if args.browser else ''))
