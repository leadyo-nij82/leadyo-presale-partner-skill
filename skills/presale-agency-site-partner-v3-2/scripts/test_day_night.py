"""Build and exercise the optional hero with deliberately different night sizes."""
import argparse
import copy
import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from bs4 import BeautifulSoup
from PIL import Image

import site_factory as factory
import skeletons
from test_extended_options import configured_project
from upload_contract import check_images


def reject(run, message):
    try:
        run()
    except ValueError as error:
        assert message in str(error), error
    else:
        raise AssertionError('Expected rejection: ' + message)


def build(root, output):
    data = configured_project(root)
    data['section_skeletons']['hero']['id'] = 'hero-day-night'
    data['product'] = 'basic'
    data['delivery'] = {'target': 'leadyo-upload', 'favicon': 'option_test_favicon'}
    sizes = {'night_pc': (1040, 650), 'night_mobile': (504, 840), 'day_mobile': (540, 900)}
    for asset, size in sizes.items():
        path = 'media/' + asset + '.webp'
        Image.new('RGB', size, '#192e57' if asset.startswith('night') else '#567a92').save(root / path)
        data['assets'][asset] = {'path': path, 'source': next(iter(data['sources']))}
    settings = {'desktop_asset': 'night_pc', 'mobile_asset': 'night_mobile', 'sunlight': True, 'meteors': True}
    data['home_hero'].update(mobile_asset='day_mobile', day_night=settings)
    project = root / 'project.json'

    def expected(config):
        project.write_text(json.dumps(config))
        return factory.expected(project)[1]

    for layout in ('desktop-expanded', 'mobile-fixed'):
        data['site_chrome'].update(hero_overlay=layout == 'desktop-expanded', mobile_drawer=layout == 'desktop-expanded')
        for product in ('basic', 'premium'):
            data.update(layout=layout, product=product)
            files = expected(data)
            doc = BeautifulSoup(files['index.html'], 'html.parser')
            hero = doc.select_one('#s-top[data-skeleton="hero-day-night"]')
            assert hero.find('button', class_='hero-time-toggle', hidden=True)
            for tag, asset in ((hero.img, 'night_pc'), (hero.source, 'night_mobile')):
                assert (int(tag['data-night-width']), int(tag['data-night-height'])) == sizes[asset]
            assert len(hero.select('.hero-sunlight span')) == 3
            assert len(hero.select('.hero-meteors span')) == 4
            wrong = {**files, 'index.html': files['index.html'].replace(b'data-night-width="1040"', b'data-night-width="1041"')}
            reject(lambda: check_images(wrong), 'Intrinsic night hero dimensions')
            missing = dict(files)
            missing.pop(hero.img['data-night-src'])
            reject(lambda: check_images(missing), 'Missing night hero image')
            if output:
                for name, buf in files.items():
                    path = output / (layout + '-' + product) / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(buf)

    invalid = copy.deepcopy(data)
    invalid['home_hero']['day_night'].pop('mobile_asset')
    reject(lambda: expected(invalid), 'paired daytime and nighttime')
    invalid['home_hero'].pop('mobile_asset')
    invalid['home_hero'].pop('mobile_breakpoint')
    invalid['home_hero']['day_night'].update(start_hour=20, end_hour=20)
    reject(lambda: expected(invalid), 'distinct hours')
    invalid['home_hero']['day_night'] = {'desktop_asset': 'night_pc'}
    files = expected(invalid)
    assert not BeautifulSoup(files['index.html'], 'html.parser').select_one('#s-top source, #s-top .hero-meteors, #s-top .hero-sunlight')
    invalid.pop('home_hero')
    invalid['section_skeletons'].pop('hero')
    assert skeletons.plan(invalid, root)['section_skeletons']['hero']['id'] != 'hero-day-night'
    assert 'js/hero-time.js' not in expected(invalid)


def browser_check(output):
    from playwright.sync_api import expect, sync_playwright

    def instant(value):
        return datetime.fromisoformat('2026-11-' + value + '+09:00')

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for layout, width in (('desktop-expanded', 1440), ('desktop-expanded', 390),
                              ('mobile-fixed', 390), ('mobile-fixed', 1440)):
            page = browser.new_page(viewport={'width': width, 'height': 900}, timezone_id='UTC')
            page.route('https://**', lambda route: route.abort())
            page.clock.install(time=instant('24T17:58:00'))
            page.clock.pause_at(instant('24T17:59:00'))
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto((output / (layout + '-basic') / 'index.html').as_uri())
            hero = page.locator('#s-top')
            toggle = hero.locator('.hero-time-toggle')
            expect(toggle).to_have_accessible_name('야간 조감도로 전환')
            expect(toggle.locator('.hero-time-icon-night')).to_be_visible()
            expect(toggle).to_have_css('min-width', '44px')
            expect(toggle.locator('.hero-time-toggle-state')).to_have_css('width', '36px')
            expect(toggle.locator('.hero-time-icon-night')).to_have_css('width', '21px')
            expect(hero.locator('.hero-sunlight')).to_have_class('hero-sunlight is-sky-animating')
            toggle.focus()
            page.keyboard.press('Enter')
            expect(toggle).to_have_accessible_name('주간 조감도로 전환')
            expect(toggle.locator('.hero-time-icon-day')).to_be_visible()
            image = hero.locator('.hero-bg img')
            source = hero.locator('.hero-bg source')
            expect(image).to_have_attribute('width', '1040')
            expect(image).to_have_attribute('height', '650')
            expect(source).to_have_attribute('width', '504')
            expect(source).to_have_attribute('height', '840')
            expect(image).to_have_js_property('naturalWidth', 504 if width <= 480 else 1040)
            first_delays = hero.locator('.hero-meteors span').evaluate_all(
                "nodes => nodes.map(n => parseInt(n.style.getPropertyValue('--sky-delay'), 10))"
            )
            gaps = sorted(first_delays)
            assert min(b - a for a, b in zip(gaps, gaps[1:])) >= 1950
            page.clock.fast_forward(15000)
            assert hero.locator('.hero-meteors span').evaluate_all(
                "nodes => nodes.map(n => parseInt(n.style.getPropertyValue('--sky-delay'), 10))"
            ) != first_delays
            page.emulate_media(reduced_motion='reduce')
            page.clock.run_for(100)
            expect(hero.locator('.hero-meteors')).to_be_hidden()
            expect(hero.locator('.hero-meteors')).to_have_class('hero-meteors')
            toggle.click()
            expect(toggle).to_have_accessible_name('야간 조감도로 전환')
            expect(source).to_have_attribute('width', '540')
            page.clock.fast_forward(45000)
            expect(toggle).to_have_accessible_name('주간 조감도로 전환')
            page.clock.fast_forward(12 * 60 * 60 * 1000)
            expect(toggle).to_have_accessible_name('야간 조감도로 전환')
            assert not errors, errors
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            expect(image).to_have_js_property('naturalWidth', 540 if width <= 480 else 1600)
            page.screenshot(path=output / f'{layout}-{width}-day.png')
            toggle.click()
            expect(image).to_have_js_property('naturalWidth', 504 if width <= 480 else 1040)
            page.screenshot(path=output / f'{layout}-{width}-night.png')
            page.close()
        page = browser.new_page(reduced_motion='reduce')
        page.route('https://**', lambda route: route.abort())
        for width in (390, 1000, 1001, 1440):
            page.set_viewport_size({'width': width, 'height': 900})
            page.goto((output / 'desktop-expanded-basic' / 'index.html').as_uri())
            space = '48px' if width <= 1000 else '72px'
            for section in ('s-siteplan', 's-building', 's-community', 's-premium'):
                expect(page.locator('#' + section)).to_have_css('padding-top', space)
            expect(page.locator('#s-building')).to_have_css('border-top-width', '0px')
            expect(page.locator('[data-gallery-item-fit="contain"] img')).to_have_css('object-fit', 'contain')
            expect(page.locator('[data-gallery-item-fit="cover"] img')).to_have_css('object-fit', 'cover')
        page.close()
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='Also run browser cases and save captures to this directory')
    args = parser.parse_args()
    output = args.out.resolve() if args.out else None
    with TemporaryDirectory() as temporary:
        build(Path(temporary), output)
    if output:
        browser_check(output)
    print('PASS: day/night dimensions and modes')
