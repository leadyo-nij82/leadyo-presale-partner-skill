"""Detail-page hero inputs and editor presets."""
import re
from pathlib import Path

PAGES = {
    'overview.html': '사업개요', 'location.html': '입지환경', 'premium.html': '프리미엄',
    'complex.html': '단지안내', 'units.html': '평형안내', 'community.html': '커뮤니티',
    'faq.html': 'FAQ', 'reserve.html': '방문예약',
}
TYPES = ('page-hero-default', 'page-hero-image')
SLOT = 's-page-hero'


def available(product, page):
    return page in PAGES and (product == 'premium' or (product == 'basic' and page == 'reserve.html'))


def validate(data):
    from skeletons import choice
    configs = data.get('page_heroes', {})
    if not isinstance(configs, dict):
        raise ValueError('page_heroes must be a page mapping')
    for page, config in configs.items():
        if not available(data['product'], page) or not isinstance(config, dict) or set(config) - {'title', 'label', 'description', 'desktop_asset', 'mobile_asset'}:
            raise ValueError('Invalid detail hero configuration: ' + page)
        for field, value in config.items():
            if not isinstance(value, str) or not value.strip() or len(value) > 500 or '@@' in value:
                raise ValueError('Invalid detail hero field: ' + field)
            if field.endswith('_asset') and value not in data['assets']:
                raise ValueError('Unknown detail hero asset: ' + value)
    for page in PAGES:
        if choice(data, 'page-hero', page).get('id') == TYPES[1]:
            config = configs.get(page, {})
            if not (config.get('desktop_asset') or config.get('mobile_asset')):
                raise ValueError('Image detail hero needs a source asset: ' + page)


def fill(soup, data, page):
    hero = soup.find(id=SLOT)
    if not hero:
        return
    config = data.get('page_heroes', {}).get(page, {})
    for field, selector in [('title', 'h1'), ('label', 'span'), ('description', 'p')]:
        if field in config:
            hero.select_one(selector).string = config[field]
    picture = hero.find('picture')
    if picture:
        desktop = config.get('desktop_asset') or config['mobile_asset']
        mobile = config.get('mobile_asset') or desktop
        picture.source['srcset'] = '@@A:' + mobile + '@@'
        picture.img['src'] = '@@A:' + desktop + '@@'


def preset_folder(root: Path, ident):
    match = re.fullmatch(r'page-hero:([a-z]+)', ident)
    if match and match[1] + '.html' in PAGES:
        return root / 'assets/page-hero-presets' / match[1]
    return None


def validate_preset(data):
    fields = {'type': 'text', 'title': 'text', 'label': 'text', 'description': 'text',
              'desktop-expanded': 'image', 'mobile-fixed': 'image'}
    if any(data['styles'].values()):
        raise ValueError('페이지 히어로는 페이지 설정에서 저장합니다')
    for key, value in data['content'].items():
        field = key.removeprefix('sample:page-hero:')
        if key != 'sample:page-hero:' + field or fields.get(field) not in value:
            raise ValueError('지원하지 않는 상세 히어로 설정')
        if field == 'type' and value['text'] not in TYPES:
            raise ValueError('지원하지 않는 상세 히어로 유형')
