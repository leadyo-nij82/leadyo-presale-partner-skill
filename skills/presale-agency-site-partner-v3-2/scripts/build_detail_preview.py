"""Build actual generated detail pages for both hero types and screen modes."""
import copy
import json
import shutil

from bs4 import BeautifulSoup

from home_design_contract import BENEFIT_ICONS
import page_hero
import site_factory as factory


from skeletons import SHARED_DETAIL_SECTIONS as SHARED

PLACEHOLDER = '가상 현장 테스트 정보'


def set_sample_text(node, text):
    # Preserve the text key already stored by the visual editor.
    node['data-preview-original-text'] = ' '.join(node.get_text().split())
    node.string = text


def extend_benefit_sample(doc):
    grid = doc.select_one('#s-sales-benefits > .sales-benefits')
    # Reuse the existing card's roles so saved typography applies to the new examples.
    template = grid.find('article', recursive=False)
    for label, title, detail, icon_name in (
        ('교통', '대중교통 접근', '주변 대중교통과 주요 이동 경로를 확인할 수 있습니다.', 'train'),
        ('교육', '학교와 도서관', '주변 학교와 도서관 위치를 확인할 수 있습니다.', 'school'),
        ('커뮤니티', '운동과 휴식', '단지 내 운동시설과 휴식 공간을 살펴볼 수 있습니다.', 'generic'),
    ):
        card = copy.copy(template)
        for tag, text in zip(('span', 'h3', 'p'), (label, title, detail)):
            card.find(tag, recursive=False).string = text
        icon = card.find('svg', recursive=False)
        if icon:
            icon.clear()
            icon.append(BeautifulSoup(BENEFIT_ICONS[icon_name], 'html.parser'))
            icon['data-benefit-icon'] = icon_name
        grid.append(card)
    heading = doc.select_one('#s-sales-benefits > .pattern-heading h2')
    for text in heading.find_all(string=lambda value: '세 가지' in value):
        text.replace_with(text.replace('세 가지', '여섯 가지'))


def frame_location_sample(doc):
    figure = doc.select_one('#s-location[data-skeleton="location-default"] > .location-map')
    if figure:
        # The standard sample uses a centered map. The map-focused sample fills the content width.
        figure['style'] = 'max-width: min(82%, 880px); margin-inline: auto'


def polish_shared_samples(doc, data):
    frame_location_sample(doc)
    unit_count = sum(unit['count'] for unit in data['units'])
    building_count = sum(len(block['buildings']) for block in data['blocks'])
    values = {
        '위치': '샘플시 포레스트로 일원', '세대수': f'총 {unit_count:,}세대',
        '동수': f'{building_count}개 동', '대지면적': '32,000㎡', '건축면적': '6,400㎡',
        '연면적': '48,000㎡', '주차계획': '450대',
    }
    for value in doc.select('#s-summary .summary-facts dd'):
        label = value.find_previous_sibling('dt')
        if label and value.get_text(strip=True) == PLACEHOLDER and label.get_text(strip=True) in values:
            set_sample_text(value, values[label.get_text(strip=True)])

    location = doc.select_one('#s-location > .pattern-heading p')
    if location and any(str(text).strip() == PLACEHOLDER for text in location.strings):
        set_sample_text(location, '지도에서 단지 위치와 주변 생활권을 살펴보세요.')

    units = doc.select_one('#s-types[data-pattern="types-tabs-viewer"] > .pattern-heading p')
    if units:
        raw = units.get_text(strip=True)
        prefix = PLACEHOLDER + ' '
        if raw.startswith(prefix):
            help_copy = raw.removeprefix(prefix)
            set_sample_text(units, '전용 59㎡ · 84㎡ ' + help_copy)
            # Preserve the sample key used before the two slots shared one line.
            units['data-preview-original-text'] = PLACEHOLDER + help_copy


def polish_detail_samples(doc, page):
    description_selector = {
        'overview.html': ('#s-types', '타입별 공급 세대수를 확인하세요.'),
        'premium.html': ('#s-smart', '조명과 월패드 등 생활 편의 기능을 살펴보세요.'),
    }
    if page in description_selector:
        section, replacement = description_selector[page]
        description = doc.select_one(section + ' > .pattern-heading p')
        if description:
            for node in list(description.find_all(string=True)):
                if str(node).strip() == PLACEHOLDER:
                    node.replace_with(replacement)

def replace_sample_placeholders(files):
    """Use the library artwork at each fixture's original dimensions."""
    template = (factory.ROOT / 'assets/editor/sample-image.svg').read_text()
    for name, content in files.items():
        if not name.startswith('media/') or not name.endswith('.svg'):
            continue
        if b'TEST IMAGE' not in content or b'NOT A REAL PROPERTY' not in content:
            continue
        width, height = factory.dimensions(content, name)
        theme = 'dark' if b'NIGHT SAMPLE' in content else 'light'
        files[name] = template.replace(
            'width="1600" height="1000" data-theme="light"',
            f'width="{width}" height="{height}" data-theme="{theme}"',
            1,
        ).encode()


SAMPLE_BRAND_BLUE = "#3298D5"
SAMPLE_BRAND_DARK = "#19577D"
SAMPLE_BRAND_TINT = "#D6EDFA"


def apply_sample_brand(data):
    """Use the production brand roles with a Leadyo palette for library fixtures."""
    data['brand'] = {
        'background': SAMPLE_BRAND_DARK, 'on_brand': '#FFFFFF',
        'action': SAMPLE_BRAND_DARK, 'on_action': '#FFFFFF',
    }
    data['sources']['library_palette'] = {
        'kind': 'test-fixture', 'reference': 'Leadyo blue in the skeleton library',
    }
    data['brand_design'] = {
        'primary': SAMPLE_BRAND_BLUE, 'text': SAMPLE_BRAND_DARK,
        'surface': SAMPLE_BRAND_TINT, 'on_surface': '#222222',
        'evidence': [{'source': 'library_palette', 'method': 'css',
                      'locator': 'assets/editor/editor.css --leadyo-blue',
                      'color': SAMPLE_BRAND_BLUE}],
        'decisions': {
            'text': 'Dark Leadyo blue for legible brand labels and values',
            'surface': 'Light Leadyo blue for branded surfaces',
            'action': 'Dark Leadyo blue for white button labels',
        },
    }


def run(out, home_samples, base):
    project = base / 'project.json'
    mobile_path = 'media/hero-mobile-sample.svg'
    shutil.copyfile(factory.ROOT / 'assets/editor/hero-mobile-sample.svg', base / mobile_path)
    for product in ('premium', 'basic'):
        pages = [page for page in page_hero.PAGES if page_hero.available(product, page)]
        for layout in ('desktop-expanded', 'mobile-fixed'):
            for variant in page_hero.TYPES:
                data = copy.deepcopy(home_samples[layout])
                data.update(product=product, layout=layout, features={'splash': False, 'side_motion': False},
                            delivery={'target': 'local-preview'})
                # The video section appears only in the separately built common home.
                data.pop('home_video', None)
                data['section_skeletons'].pop('video', None)
                data['assets']['detail_mobile_sample'] = {
                    'path': mobile_path, 'source': data['assets']['aerial_evening']['source'],
                }
                data['section_skeletons'].update({
                    'page-hero@' + page: {'id': variant, 'reason': '상세 페이지 미리보기'} for page in pages
                })
                if variant == page_hero.TYPES[1]:
                    data['page_heroes'] = {
                        page: {'desktop_asset': 'aerial_evening', 'mobile_asset': 'detail_mobile_sample'}
                        for page in pages
                    }
                project.write_text(json.dumps(data, ensure_ascii=False))
                _, files = factory.expected(project)
                replace_sample_placeholders(files)
                home = BeautifulSoup(files['index.html'], 'html.parser')
                extend_benefit_sample(home)
                frame_location_sample(home)
                files['index.html'] = str(home).encode()
                for page in pages:
                    doc = BeautifulSoup(files[page], 'html.parser')
                    polish_shared_samples(doc, data)
                    polish_detail_samples(doc, page)
                    for section_id in SHARED.get(page, ()):
                        doc.find(id=section_id)['data-shared-preview'] = ''
                    if page == 'reserve.html':
                        for section in doc.select('#consultation, #s-directions'):
                            section['data-shared-preview'] = ''
                    files[page] = str(doc).encode()
                folder = out / f'detail-{product}-{layout}-{variant}'
                for name, content in files.items():
                    if name.startswith('css/skeletons/') and name.endswith('.css'):
                        content = content.split(b'/* Visual editor overrides.')[0]
                    path = folder / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(content)
                print(product, layout, variant, flush=True)
