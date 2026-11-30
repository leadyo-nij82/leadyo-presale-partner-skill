"""Build the opt-in options together through both product/output paths."""
import copy
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from bs4 import BeautifulSoup
from PIL import Image

import site_factory as factory
import skeletons
from build_detail_preview import apply_sample_brand
from test_gallery_contract import configure


def configured_project(root):
    example = factory.ROOT / 'examples' / 'second-property'
    shutil.copytree(example / 'media', root / 'media')
    Image.new('RGB', (192, 192), '#1E365C').save(root / 'media' / 'favicon.png')
    data = configure(factory.read(example / 'project.json'), 3)
    source = next(iter(data['sources']))
    data['assets']['option_test_favicon'] = {'path': 'media/favicon.png', 'source': source}
    apply_sample_brand(data)
    data.update(layout='desktop-expanded', features={'splash': False, 'side_motion': False})
    data['section_skeletons'] = {
        key: {'id': variant, 'reason': 'Synthetic option regression'}
        for key, variant in (
            ('hero', 'hero-vertical-cards'), ('benefits', 'benefits-cards'),
            ('premium', 'premium-grid'), ('units', 'units-compare'),
            ('header', 'header-expanded'),
        )
    }
    data['home_hero'] = {
        'mobile_asset': 'aerial', 'mobile_breakpoint': 480, 'background_entry': True,
        'card_entry': True, 'highlight': 'shine-and-sparkle', 'badge_size': 'medium',
    }
    data['site_chrome'] = dict(data.get('site_chrome', {}), hero_overlay=True, mobile_drawer=True)
    data.setdefault('presentation', {}).update(units_compact=True)
    points = [{
        'label': f'Sample {i}', 'headline': f'Benefit {i}', 'detail': f'Full text {i}',
        'detail_mobile': f'First line {i}\nSecond line {i}', 'source': source,
        'excerpt': 'Synthetic evidence', 'buyer_reason': 'Synthetic condition comparison',
        'conditions': [f'Sample requirement {i}'],
    } for i in range(8)]
    for point, icon in zip(points, ('deposit', 'price', 'air-conditioner', 'gift', 'key', 'train', 'route')):
        point['icon'] = icon
    data['benefit_points'] = points
    data['selling_points'] = copy.deepcopy(points[:3])
    data['selling_points'][0]['hero_caption'] = 'Optional hero caption'
    data['blocks'][0]['buildings'][0]['type_note'] = 'Verified range in the example'
    gallery = data['section_galleries']['s-premium']
    gallery.update(lightbox=False, photo_fit='cover', kind_notice_overrides={'image-cut': 'Promotional illustration'})
    gallery['items'][0]['kind'] = 'diagram'
    gallery['items'][1]['kind'] = 'image-cut'
    gallery['items'][1]['fit'] = 'contain'
    gallery['items'][2]['fit'] = 'cover'
    return data


def run():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        data = configured_project(root)
        project = root / 'project.json'
        for product in ('basic', 'premium'):
            for target in ('local-preview', 'leadyo-upload'):
                data['product'] = product
                upload = target == 'leadyo-upload'
                data['delivery'] = {'target': target, 'favicon': 'option_test_favicon', 'indexable': True}
                project.write_text(json.dumps(data))
                _, files = factory.expected(project)
                home = BeautifulSoup(files['index.html'], 'html.parser')
                assert home.select_one('#s-top[data-skeleton="hero-vertical-cards"]')
                assert home.select_one('#s-top picture source[width][height]')['media'] == '(max-width: 480px)'
                assert home.select_one('#s-top .hero-benefit-caption').get_text() == 'Optional hero caption'
                assert home.select_one('#site-header[data-hero-overlay] .drawer-call')['href'].startswith('tel:')
                assert home.select_one('#s-types[data-units-compact]')
                assert home.select_one('.building-caption p').get_text() == 'Verified range in the example'
                cards = home.select('#s-sales-benefits [data-benefit-columns="4"] > article')
                assert len(cards) == 8 and not cards[-1].select_one('svg')
                assert [card.select_one('svg')['data-benefit-icon'] for card in cards[:-1]] == [
                    point['icon'] for point in data['benefit_points'][:-1]
                ]
                assert cards[0].select_one('.benefit-copy-mobile').get_text() == 'First line 0\nSecond line 0'
                assert home.select_one('#s-premium a[data-image-kind=diagram]:not([href], [data-image-lightbox])')
                assert home.select_one('#s-premium div[data-static-gallery-image]')
                assert [node['data-gallery-item-fit'] for node in home.select('#s-premium [data-gallery-item-fit]')] == ['contain', 'cover']
                assert 'Promotional illustration' in home.select_one('#s-premium .gallery-section-notices').get_text()
                assert bool(home.select_one('meta[name=robots]')) != upload
                assert bool(home.select_one('link[href="css/brand-layer-order.css"]')) == upload
                assert bool(home.select_one('style[data-brand-layer]')) != upload
                assert home.select_one('[data-leadyo-form]')
                print(product, target, 'PASS')
        invalid = copy.deepcopy(data)
        invalid['benefit_points'][0]['icon'] = '<svg>'
        try:
            factory.layouts.validate(invalid)
        except ValueError as error:
            assert 'unknown benefit icon' in str(error)
        else:
            raise AssertionError('Invalid icon accepted')
        invalid = copy.deepcopy(data)
        invalid['section_galleries']['s-premium']['items'][0]['fit'] = 'cover'
        try:
            factory.galleries.validate(invalid)
        except ValueError as error:
            assert 'per-item fit' in str(error)
        else:
            raise AssertionError('Diagram crop override accepted')
        data['section_skeletons'].pop('hero')
        data.pop('home_hero')
        assert skeletons.plan(data, root)['section_skeletons']['hero']['id'] != 'hero-vertical-cards'


if __name__ == '__main__':
    run()
