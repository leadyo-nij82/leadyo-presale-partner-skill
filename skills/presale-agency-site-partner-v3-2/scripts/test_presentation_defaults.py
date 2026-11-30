"""Verify shared text roles, layout-dependent choices and reservation delivery."""
import argparse
import copy
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from bs4 import BeautifulSoup
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
import tinycss2

import gallery_contract as galleries
import site_factory as factory
import skeletons
from test_campaign_contract import sample
from test_gallery_contract import configure
from test_shared_render import serve


def fixture(base):
    source = factory.ROOT / 'examples/second-property'
    shutil.copytree(source, base)
    data = sample(configure(factory.read(base / 'project.json'), 3))
    data['campaign']['claims'] = []
    source_id = 'synthetic'
    for name, color in [('header-mark', '#163d61'), ('overlay-mark', '#ffffff'), ('favicon', '#163d61')]:
        file = f'media/{name}.png'
        image = Image.new('RGBA', (192, 192))
        ImageDraw.Draw(image).ellipse((16, 16, 176, 176), fill=color)
        image.save(base / file)
        data['assets'][name] = {'path': file, 'source': source_id}
    data['content']['pc_side_pc_left_3'] = '공원과 도서관을 가까이에서 누리는 생활을 만나보세요'
    data['content']['s_directions_246'] = '가상도시 포레스트구 상상로 100 시민공원 맞은편, 상상광장 옆 방문센터 2층 안내 데스크'
    for unit in data['units']:
        unit['specs'].append(['공용면적 확인', '108.2034㎡'])
    data.update(skill_version=skeletons.VERSION, features={'splash': False, 'side_motion': False})
    return data


def build(base, data):
    project = base / 'project.json'
    project.write_text(json.dumps(data, ensure_ascii=False))
    return factory.expected(project)[1]


def write_site(folder, files):
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name.startswith('css/skeletons/') and name.endswith('.css'):
            # Site overrides have their own save/restore tests. Measure released defaults
            # against the generated structure without applying the editor's layer.
            rules = tinycss2.parse_stylesheet(content.decode())
            rules = [rule for rule in rules if not (
                rule.type == 'at-rule' and rule.lower_at_keyword == 'layer'
                and tinycss2.serialize(rule.prelude).strip() == 'skeleton-editor'
            )]
            content = tinycss2.serialize(rules).encode()
        path.write_bytes(content)


def check_edge_cases(base, original):
    data = dict(original, product='basic', delivery={'target': 'local-preview', 'no_form_reason': '요청에 따라 전화 안내만 사용'})
    files = build(base, data)
    for name in ('index.html', 'reserve.html'):
        doc = BeautifulSoup(files[name], 'html.parser')
        assert not doc.select('[data-leadyo-form], .form-preview, .leadyo-consultation')
        assert not any(re.search(r'#(?:reserve|consultation)(?:-2)?$', link['href']) for link in doc.select('a[href]'))
    assert BeautifulSoup(files['reserve.html'], 'html.parser').select_one('#s-directions a[href^="tel:"]')

    missing = copy.deepcopy(data)
    for key in ('s_directions_245', 's_directions_246'):
        missing['content'].pop(key)
        missing['evidence'].pop(key)
    assert len(BeautifulSoup(build(base, missing)['reserve.html'], 'html.parser').select('#s-directions dd')) == 1

    custom = dict(original, presentation={'reservation': {'title': '견본주택 방문', 'page_title': '방문 시간 예약'}})
    docs = build(base, custom)
    assert '견본주택 방문' in BeautifulSoup(docs['index.html'], 'html.parser').select_one('#consultation-2 h2').text
    assert '방문 시간 예약' in BeautifulSoup(docs['reserve.html'], 'html.parser').select_one('#consultation h2').text

    artwork = copy.deepcopy(original)
    artwork['identity']['english_name'] = ''
    artwork['section_skeletons'] = {'hero': {'id': 'hero-expanded', 'reason': '이미지와 확인된 카드'}}
    artwork['home_hero'] = {'copy_in_artwork': True}
    hero = BeautifulSoup(build(base, artwork)['index.html'], 'html.parser').select_one('#s-top')
    assert hero.select_one('h1[data-hero-artwork-title]') and len(hero.select('.hero-sale-points > div')) == 3
    assert not hero.select('.hero-opening, .hero-sub')
    assert hero.select_one('.hero-note')

    config = copy.deepcopy(original['section_galleries']['s-premium'])
    image_cut = next(item for item in config['items'] if item['kind'] == 'image-cut')
    image_cut.update(kind_label_embedded=True, required_notices=['※ 이미지컷', '추가 확인 조건'])
    config['section_notices'] = ['※ 통학구역은 별도 확인', '※ 통학구역은 별도 확인']
    notices = galleries.all_notices(config)
    assert not any('이미지컷' in notice for notice in notices)
    assert len(notices) == len(set(notices)) and len(notices) >= 3
    assert any('CG · 실제와 다를 수 있습니다.' in notice for notice in notices)
    assert any('추가 확인 조건' in notice for notice in notices)
    image_cut['kind_label_embedded'] = False
    assert galleries.all_notices(config).count('※ 이미지컷') == 1


def role_size(nodes, size, viewport):
    assert nodes.count(), (viewport, 'missing text role')
    actual = nodes.evaluate_all("nodes => [...new Set(nodes.map(node => getComputedStyle(node).fontSize))]")
    assert actual == [f'{size}px'], (viewport, nodes, actual, size)


def check_units(page, tag):
    units = page.locator('#s-types')
    description = units.locator('.pattern-heading > p').first
    role_size(description, 18, tag)
    width = page.viewport_size['width']
    mobile = width <= 1000
    layout = page.locator('body').get_attribute('data-layout')
    variant = units.get_attribute('data-skeleton')
    caption_size = 22 if mobile else (20 if layout == 'desktop-expanded' and variant == 'units-default' else 16)
    assert description.locator('br').count() == 0
    assert description.evaluate("p => getComputedStyle(p).whiteSpace") == 'nowrap'
    assert description.evaluate("""p => {
        const text = document.createRange();
        text.selectNodeContents(p);
        return new Set([...text.getClientRects()].filter(rect => rect.width > 0).map(rect => rect.y)).size;
    }""") == 1
    if mobile:
        gap = units.evaluate("""section => section.querySelector('.unit-tabs').getBoundingClientRect().top -
                               section.querySelector('.pattern-heading > p').getBoundingClientRect().bottom""")
        expected_gap = 30 if width <= 700 else 20
        assert abs(gap - expected_gap) < 0.1, (tag, gap, expected_gap)
    active = units.locator('.unit-panel:visible')
    for tab in (units.get_by_role('tab').first, units.get_by_role('tab').last):
        expected = tab.get_attribute('aria-controls')
        tab.click()
        assert active.get_attribute('id') == expected
        role_size(active.locator('.unit-key > div > span, .unit-spec :is(dt, dd), .unit-area :is(th, td)'), 16, tag)
        role_size(active.locator('.unit-area > caption'), caption_size, tag)
        role_size(active.locator('.unit-key small'), 18, tag)
        assert '108.2034㎡' in active.inner_text()
        assert active.locator('th[scope=row]').first.evaluate("cell => getComputedStyle(cell).textAlign") == 'left'
        assert active.locator('.unit-area td').first.evaluate("cell => getComputedStyle(cell).textAlign") == 'right'
        assert active.locator('figcaption br').count() == 0
        assert active.locator('.unit-area').evaluate("table => table.scrollWidth <= table.clientWidth + 1")


def check_fact_row_spacing(section, tag):
    cell_spacing = section.locator('.summary-facts > div').evaluate_all("""rows => rows.flatMap(row => {
        const bounds = row.getBoundingClientRect();
        const {borderTopWidth, borderBottomWidth} = getComputedStyle(row);
        return [...row.children].map(cell => {
            const {top, bottom} = cell.getBoundingClientRect();
            return [top - bounds.top - parseFloat(borderTopWidth),
                    bounds.bottom - bottom - parseFloat(borderBottomWidth)];
        });
    })""")
    assert cell_spacing and all(abs(top - bottom) < 0.1 for top, bottom in cell_spacing), (tag, cell_spacing)


def check_reservation(page, desktop, upload, tag):
    form = page.locator('#consultation')
    directions = page.locator('#s-directions')
    assert form.locator('h2').inner_text() == '방문예약'
    assert directions.locator('h2').inner_text() == '방문 위치 안내'
    assert form.get_attribute('data-skeleton') == 'reservation-default'
    assert directions.get_attribute('data-skeleton') == 'directions-default'
    role_size(page.locator('.consultation-copy h2, #s-directions h2'), 32 if desktop else 28, tag)
    role_size(page.locator('.consultation-copy > p, #s-directions .pattern-heading > p'), 18, tag)
    role_size(directions.locator('.summary-facts :is(dt, dd, a)'), 16, tag)
    check_fact_row_spacing(directions, tag)
    assert '상상광장' in directions.inner_text()
    href = directions.locator('a').get_attribute('href')
    assert href == 'tel:{{PHONE_TEL}}' if upload else bool(re.fullmatch(r'tel:\d+', href))
    assert page.locator('[data-leadyo-form]').count() == 1
    assert page.locator('.form-preview').count() == (0 if upload else 1)
    if not upload:
        copy, placeholder = [el.bounding_box() for el in (form.locator('header'), form.locator('.form-preview'))]
        assert placeholder['x'] >= copy['x'] + copy['width'] if desktop else placeholder['y'] >= copy['y'] + copy['height']


def check_home(page, desktop, desktop_layout, tag):
    hero = page.locator('#s-top')
    role_size(hero.locator('.hero-sub'), 24 if desktop else 20, tag)
    texts = hero.locator('.hero-sub, .hero-title, .hero-sale-points').evaluate_all(
        """items => items.filter(node => node.getBoundingClientRect().height).map(node => {
            const rect = node.getBoundingClientRect();
            return [rect.top,rect.bottom];
        }).sort((a,b) => a[0]-b[0])""")
    assert all(a[1] <= b[0] + 1 for a,b in zip(texts,texts[1:])), (tag, 'hero copy overlap', texts)
    role_size(page.locator('#s-sales-benefits > .pattern-heading > p, #s-summary > .pattern-heading > p'), 18, tag)
    check_fact_row_spacing(page.locator('#s-summary'), tag)
    narrow = page.viewport_size['width'] <= 700
    location_gap = page.locator('#s-location').evaluate("""(section, narrow) => {
        const heading = section.querySelector('.pattern-heading');
        const description = heading.querySelector('p').getBoundingClientRect();
        if (narrow) {
            return section.querySelector('.location-map img').getBoundingClientRect().top - description.bottom;
        }
        const map = section.querySelector('.location-map').getBoundingClientRect();
        return map.left >= heading.getBoundingClientRect().right
            ? map.left - description.right : map.top - description.bottom;
    }""", narrow)
    expected_location_gap = 30 if narrow else 24
    assert abs(location_gap - expected_location_gap) < 0.1, (tag, location_gap, expected_location_gap)
    role_size(page.locator('#s-sales-benefits .sales-benefits > article > p:not(.benefit-condition)'), 16, tag)
    faq = page.locator('#s-faq')
    first_faq = faq.locator('.faq-item').first
    first_faq.evaluate('item=>item.open=true')
    role_size(first_faq.locator('.faq-answer p'), 16, tag)
    if page.viewport_size['width'] <= 1000:
        role_size(first_faq.locator('.faq-number, .faq-question'), 18, tag)
        alignment = first_faq.evaluate("""item => {
            const question = item.querySelector('.faq-question');
            const answer = item.querySelector('.faq-answer p');
            return [answer.getBoundingClientRect().left - question.getBoundingClientRect().left,
                    getComputedStyle(answer).textAlign];
        }""")
        assert alignment == [0, 'start'], (tag, alignment)
        gap = faq.evaluate("""section => section.querySelector('.faq-note').getBoundingClientRect().top -
                             section.querySelector('.faq-list').getBoundingClientRect().bottom""")
        assert abs(gap - 16) < 0.1, (tag, gap)
    assert page.locator('[data-leadyo-form]').count() == (1 if desktop_layout else 2)
    role_size(page.locator('.consultation-copy h2'), 32 if desktop else 28, tag)
    header = page.locator('#site-header')
    if desktop_layout:
        assert header.get_attribute('data-skeleton') == 'header-expanded'
        if desktop:
            assert header.evaluate("node => getComputedStyle(node).paddingLeft") == '30px'
        header.get_by_role('link', name='방문예약').first.wait_for(state='visible')
        overlay_logo = header.locator('.hero-overlay-logo')
        assert overlay_logo.is_visible() and not header.locator('.hd-logo img').first.is_visible()
        assert header.evaluate("node => getComputedStyle(node).backgroundColor") == 'rgba(0, 0, 0, 0)'
        assert header.locator('.hero-overlay-logo').evaluate("node => getComputedStyle(node).filter") == 'none'
        page.evaluate("window.scrollTo(0,300)")
        page.wait_for_function("!document.querySelector('#site-header').classList.contains('is-hero-top')")
        assert not overlay_logo.is_visible()
    if not desktop:
        boxes = [header.locator(sel).bounding_box() for sel in ('.hd-menu-btn', '.hd-logo', '.mobile-header-reserve')]
        assert boxes[0]['x'] < boxes[1]['x'] < boxes[2]['x']


def run(screenshots):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        base = root / 'source'
        initial = fixture(base)
        check_edge_cases(base, initial)
        variants = ('units-default', 'units-compare', 'units-plan')
        fixtures = []
        for index, (product, layout, target) in enumerate(
            (p, l, t) for p in ('basic', 'premium') for l in ('desktop-expanded', 'mobile-fixed')
            for t in ('local-preview', 'leadyo-upload')
        ):
            data = copy.deepcopy(initial)
            data.update(product=product, layout=layout, delivery={'target': target})
            if target == 'leadyo-upload':
                data['delivery'].update(favicon='favicon')
            if layout == 'desktop-expanded':
                data['site_chrome'] = {'hero_overlay': True, 'header_logo_asset': 'header-mark',
                                       'header_overlay_logo_asset': 'overlay-mark'}
            data['section_skeletons'] = {'units': {'id': variants[index % 3], 'reason': '반응형 평형 검수'}}
            if index % 2 == 0:
                data['selling_points'] = [{'label': '주거 장점', 'headline': name, 'detail': '생활 공간을 확인하세요.',
                                           'source': 'synthetic', 'excerpt': '검수 예시', 'buyer_reason': '생활 정보',
                                           'conditions': []} for name in ('자연과 생활', '편리한 이동', '교육 환경')]
                data['home_hero'] = {'show_benefit_cards': True}
            data = skeletons.plan(data, base)
            files = build(base, data)
            key = f'{product}-{layout}-{target}'
            write_site(root / key, files)
            if target == 'leadyo-upload':
                archive = root / (key + '.zip')
                factory.write_zip(archive, files)
                with ZipFile(archive) as bundle:
                    assert bundle.testzip() is None and set(bundle.namelist()) == set(files)
            fixtures.append((key, product, layout, target))
            print('BUILD', key, flush=True)

        with serve(root) as url, sync_playwright() as pw:
            browser = pw.chromium.launch()
            for key, product, layout, target in fixtures:
                for width in (1440, 390):
                    page = browser.new_page(viewport={'width': width, 'height': 950}, reduced_motion='reduce')
                    page.route(re.compile(r'^https?://(?!127\.0\.0\.1:)'), lambda route: route.abort())
                    desktop_layout = layout == 'desktop-expanded'
                    desktop = desktop_layout and width == 1440
                    tag = f'{key}-{width}'
                    pages = ['index.html', 'reserve.html'] + (['units.html'] if product == 'premium' else [])
                    for name in pages:
                        page.goto(f'{url}/{key}/{name}', wait_until='load')
                        page.evaluate('document.fonts.ready')
                        assert page.locator('#site-header .hd-logo').get_attribute('href') == 'index.html'
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), (tag, name)
                        if name == 'index.html':
                            check_home(page, desktop, desktop_layout, tag)
                        if name != 'reserve.html':
                            check_units(page, tag)
                        else:
                            check_reservation(page, desktop, target == 'leadyo-upload', tag)
                            if screenshots and target == 'local-preview':
                                page.locator('#main').screenshot(path=screenshots / f'{tag}-reserve.png')
                    page.close()
                    print('PASS', tag, flush=True)
            browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots', type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    run(args.screenshots)
