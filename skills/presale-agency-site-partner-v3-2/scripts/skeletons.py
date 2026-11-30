"""Discover declarative section templates and preserve recorded layout decisions."""
import editor_contract
import argparse
import copy
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from bs4 import BeautifulSoup
from jinja2 import FileSystemLoader, StrictUndefined
from jinja2.sandbox import SandboxedEnvironment
import tinycss2
import hero_carousel
import page_hero
import video_section
from upload_contract import adapt_css

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / 'VERSION').read_text().strip()
CATEGORIES = {
    'header': ['site-header'], 'footer': ['site-footer'],
    'hero': ['s-top'], 'benefits': ['s-sales-benefits'], 'event': ['s-campaign-event'],
    'overview': ['s-summary'], 'video': [video_section.SLOT], 'location': ['s-location', 's-location-2', 's-transport'],
    'premium': ['s-premium', 's-smart'], 'siteplan': ['s-siteplan'],
    'landscape': ['s-landscape'], 'buildings': ['s-building'],
    'community': ['s-community'], 'units': ['s-types', 's-type-list'],
    'interior': ['s-interior'], 'faq': ['s-faq'],
    'reservation': ['consultation-2', 'consultation'], 'directions': ['s-directions'],
    'page-hero': [page_hero.SLOT],
}
SECTION_CATEGORY = {sid: category for category, ids in CATEGORIES.items() for sid in ids}
# Detail pages reuse the same section template; page-specific selection is still
# resolved on the actual page. Detail-only sections keep their own slots.
SHARED_DETAIL_SECTIONS = {
    'overview.html': ('s-summary',),
    'location.html': ('s-location',),
    'premium.html': ('s-premium',),
    'complex.html': ('s-siteplan', 's-landscape', 's-building'),
    'units.html': ('s-types', 's-interior'),
    'community.html': ('s-community',),
    'faq.html': ('s-faq',),
}
ENV = SandboxedEnvironment(
    loader=FileSystemLoader(ROOT / 'assets/skeletons'),
    autoescape=True,
    undefined=StrictUndefined,
    keep_trailing_newline=True,
)


def default_id(category):
    return 'event-cards' if category == 'event' else category + '-default'


NEW_DEFAULTS = {'header': 'header-expanded', 'hero': 'hero-vertical-cards'}


def new_default_id(category):
    return NEW_DEFAULTS.get(category, default_id(category))


def require(condition, message):
    if not condition:
        raise ValueError('Skeleton: ' + message)


def resource(folder, name):
    require(isinstance(name, str) and bool(name) and not Path(name).is_absolute(), 'resource path must be relative')
    path = (folder / name).resolve()
    require(path.is_relative_to(folder.resolve()) and path.is_file(), 'missing or escaping resource: ' + name)
    return path


def validate_css(source):
    """Every rule belongs to this component; only responsive grouping is allowed."""
    def visit(rules):
        for rule in rules:
            if rule.type in ('whitespace', 'comment'):
                continue
            if rule.type == 'at-rule':
                require(rule.lower_at_keyword in ('media', 'supports') and rule.content is not None,
                        'component CSS allows only @media/@supports groups')
                visit(tinycss2.parse_rule_list(rule.content))
            else:
                require(rule.type == 'qualified-rule', 'invalid CSS rule')
                selectors = tinycss2.serialize(rule.prelude).strip().split(',')
                require(all(s.strip().startswith('__SCOPE__') for s in selectors), 'prefix every component selector with __SCOPE__')
                require('url(' not in tinycss2.serialize(rule.content).lower(), 'put images in project assets, not component CSS URLs')
    visit(tinycss2.parse_stylesheet(source))


def registry(root=None):
    root = Path(root) if root else ROOT / 'assets/skeletons'
    result = {}
    codes = set()
    required = {'id', 'name', 'category', 'version', 'code', 'layouts', 'pages', 'sections',
                'templates', 'css', 'sample', 'inputs', 'conditions', 'behavior', 'adjustable', 'on_mismatch'}
    for path in sorted(root.glob('*/definition.json')):
        definition = json.loads(path.read_text())
        require(isinstance(definition, dict), 'definition must be an object: ' + str(path))
        require(required <= definition.keys(), 'incomplete definition: ' + str(path))
        require(definition['version'] == VERSION, 'definition version differs from release')
        require(definition.get('status', 'active') in ('active', 'compatibility', 'deprecated'), 'invalid status')
        require(type(definition.get('manual_only', False)) is bool, 'manual_only must be boolean')
        sid = definition['id']
        require(isinstance(sid, str) and re.fullmatch('[a-z][a-z0-9-]{0,63}', sid), 'invalid ID')
        require(sid not in result, 'duplicate ID: ' + sid)
        category = definition['category']
        require(category in CATEGORIES and definition['sections'] == CATEGORIES[category], 'invalid category/sections: ' + sid)
        section_code = category.upper()
        code = definition['code']
        require(isinstance(code, str) and re.fullmatch(re.escape(section_code) + r'-TYPE-[1-9][0-9]*', code),
                'invalid type code: ' + sid)
        require(code not in codes, 'duplicate type code: ' + code)
        codes.add(code)
        definition['section_code'] = section_code
        require(definition['layouts'] and set(definition['layouts']) <= {'mobile-fixed', 'desktop-expanded'}, 'invalid layouts: ' + sid)
        require(definition['pages'] and all(re.fullmatch('[a-z-]+\\.html', p) for p in definition['pages']), 'invalid pages: ' + sid)
        require(isinstance(definition['templates'], dict), 'templates must be a mapping')
        for key, filename in definition['templates'].items():
            parts = key.split('/')
            require(len(parts) == 3 and parts[0] in ('basic', 'premium') and parts[1] in definition['pages'] and parts[2] in definition['sections'], 'invalid template mapping: ' + key)
            template = BeautifulSoup(resource(path.parent, filename).read_text(), 'html.parser')
            template_id = 'consultation' if category == 'reservation' else parts[2]
            element = {'header': 'header', 'footer': 'footer'}.get(category, 'section')
            require(len(template.find_all(element, id=template_id)) == 1, 'template must preserve section ID: ' + key)
        require(definition['templates'] or definition.get('event_template'), 'missing section templates: ' + sid)
        require(set(definition['inputs']) == {'required', 'optional'} and all(isinstance(v, list) and all(isinstance(s, str) for s in v) for v in definition['inputs'].values()), 'invalid inputs')
        conditions = definition['conditions']
        require(isinstance(conditions, dict) and set(conditions) <= {'min_images', 'max_images', 'requires_gallery'}, 'unsupported conditions')
        if 'requires_gallery' in conditions:
            require(type(conditions['requires_gallery']) is bool, 'requires_gallery must be boolean')
        for key in ('min_images', 'max_images'):
            if key in conditions:
                require(type(conditions[key]) is int and conditions[key] >= 0, 'invalid image count')
        require(conditions.get('max_images', 1000000) >= conditions.get('min_images', 0), 'invalid image count range')
        for key in ('gallery_template', 'event_template'):
            if key in definition:
                ENV.parse(resource(path.parent, definition[key]).read_text())
        require(isinstance(json.loads(resource(path.parent, definition['sample']).read_text()), dict), 'sample must be an object')
        for rule in definition.get('recommendations', []):
            require(set(rule) == {'metric', 'min', 'max', 'score'} and rule['metric'] in ('count', 'first_ratio', 'longest_description', 'first_importance', 'community_group_count'), 'invalid recommendation')
            require(all(type(rule[k]) in (int, float) for k in ('min', 'max', 'score')) and rule['min'] <= rule['max'], 'invalid recommendation bounds')
        validate_css(resource(path.parent, definition['css']).read_text())
        definition['_folder'] = path.parent
        result[sid] = definition
    for definition in result.values():
        if 'base_style' in definition:
            base_id = definition['base_style']
            base = result.get(base_id) if isinstance(base_id, str) else None
            require(base and base['category'] == definition['category'] and 'base_style' not in base,
                    'base_style must refer to a same-category stylesheet without a parent: ' + definition['id'])
    require(all(default_id(category) in result for category in CATEGORIES), 'missing default categories')
    return result


def choice(data, category, page=None):
    choices = data.get('section_skeletons', {})
    return choices.get(category + '@' + page, choices.get(category, {})) if page else choices.get(category, {})


def selected(data, category, page=None, catalog=None):
    catalog = catalog if catalog is not None else registry()
    record = choice(data, category, page)
    sid = record.get('id', default_id(category))
    require(sid in catalog, 'unknown type: ' + str(sid))
    definition = catalog[sid]
    require(definition['category'] == category, 'type belongs to another category: ' + sid)
    require(data.get('layout', 'mobile-fixed') in definition['layouts'], 'unsupported layout for ' + sid)
    if page:
        require(page in definition['pages'], 'unsupported page for ' + sid + ': ' + page)
    return definition


def gallery_data(data, category):
    cfg = data.get('section_galleries', {}).get(CATEGORIES[category][0])
    if cfg is not None:
        return cfg
    if category == 'interior' and data.get('interior_gallery'):
        return {'title': '인테리어', 'description': '', 'items': data['interior_gallery']}
    return None


def required_value(context, field):
    if '[]' in field:
        head, tail = field.split('[]', 1)
        values = required_value(context, head)
        return bool(values) and all(required_value(v, tail.lstrip('.')) for v in values)
    value = context
    for part in field.split('.'):
        if not part:
            continue
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def conditions_omitted(data, category):
    import layout_contract
    return all(sid in layout_contract.omitted(data) for sid in CATEGORIES[category]) or (category == 'event' and not any(e.get('enabled') for e in data.get('campaign', {}).get('events', [])))

def check_inputs(definition, data):
    category = definition['category']
    cfg = gallery_data(data, category)
    if conditions_omitted(data, category):
        return
    if definition['conditions'].get('requires_gallery'):
        require(CATEGORIES[category][0] in data.get('section_galleries', {}), definition['id'] + ' requires section_galleries; keep interior-default for legacy interior_gallery')
    context = cfg if cfg is not None else data
    count = len(cfg['items']) if cfg else 0
    conditions = definition['conditions']
    require(not conditions.get('requires_gallery') or cfg is not None,
            definition['id'] + ' requires gallery data; use ' + category + '-default or supply source-backed items')
    require(conditions.get('min_images', 0) <= count <= conditions.get('max_images', 1000000),
            definition['id'] + ' image count mismatch: got ' + str(count) + ', required ' + str(conditions.get('min_images', 0)) + '..' + str(conditions.get('max_images', 'unlimited')) + '; use ' + category + '-default or list compatible types')
    for field in definition['inputs']['required']:
        require(required_value(context, field), definition['id'] + ' missing input: ' + field)


def validate(data, catalog=None):
    catalog = catalog if catalog is not None else registry()
    choices = data.get('section_skeletons', {})
    require(isinstance(choices, dict), 'section_skeletons must be an object')
    compatible = (
        VERSION, '3.1', '3.1.1', '3.2', '3.2.1', '3.2.2', '3.2.3',
        '3.2.4', '3.2.5', '3.2.6', '3.2.7', '3.2.8', '3.2.9', '3.2.10', '3.2.11', '3.2.12', '3.2.13', '3.2.14', '3.2.15', '3.2.16', '3.2.17',
    )
    require(data.get('skill_version', VERSION) in compatible, 'project version differs; explicitly migrate to ' + VERSION)
    for key, record in choices.items():
        category, _, page = key.partition('@')
        require(category in CATEGORIES, 'unknown category: ' + key)
        if category == 'page-hero':
            require(page_hero.available(data['product'], page), 'invalid detail hero page: ' + key)
        require(isinstance(record, dict) and {'id', 'reason'} <= record.keys() and set(record) <= {'id', 'reason', 'mode'}, 'selection needs id and reason')
        require(isinstance(record['reason'], str) and record['reason'].strip(), 'selection reason required')
        require(record.get('mode', 'manual') in ('manual', 'auto', 'legacy'), 'invalid selection mode')
        definition = selected(data, category, page or None, catalog)
        check_inputs(definition, data)
        if category == 'video' and record['id'] != video_section.DEFAULT:
            require('home_video' in data, record['id'] + ' requires home_video')
    page_hero.validate(data)
    return catalog


def expand(source, data, page):
    catalog = validate(data)
    def replace(match):
        section_id = match[1]
        import layout_contract
        if section_id in layout_contract.omitted(data):
            return ''
        category = SECTION_CATEGORY[section_id]
        definition = selected(data, category, page, catalog)
        check_inputs(definition, data)
        key = data['product'] + '/' + page + '/' + section_id
        require(key in definition['templates'], definition['id'] + ' has no template for ' + key)
        # Older community projects without gallery data keep their original
        # facilities and descriptions from the detail-page slots.
        legacy_community = section_id == 's-community' and gallery_data(data, 'community') is None
        if section_id in SHARED_DETAIL_SECTIONS.get(page, ()) and not legacy_community:
            key = f"{data['product']}/index.html/{section_id}"
            require(key in definition['templates'], definition['id'] + ' has no shared template for ' + key)
        template = resource(definition['_folder'], definition['templates'][key]).read_text()
        if category == 'reservation' and section_id == 'consultation-2':
            template = template.replace('id="consultation"', 'id="consultation-2"', 1)
        return template
    return re.sub(r'@@S:([a-z0-9-]+)@@', replace, source)


def render_gallery(data, section_id, page, config):
    definition = selected(data, SECTION_CATEGORY[section_id], page)
    require('gallery_template' in definition, 'type does not support gallery data: ' + definition['id'])
    items = []
    for original in config['items']:
        item = dict(original)
        item['role'] = 'diagram' if item['kind'] in ('diagram', 'siteplan-detail') else 'photo'
        for key in ('title', 'description', 'stat'):
            item.setdefault(key, '')
        item['original_asset'] = item.get('crop', {}).get('original_asset', '')
        items.append(item)
    return ENV.from_string(resource(definition['_folder'], definition['gallery_template']).read_text()).render(
        title=config['title'], description=config['description'], items=items)


def render_event(data, events):
    definition = selected(data, 'event', 'index.html')
    markup = ENV.from_string(resource(definition['_folder'], definition['event_template']).read_text()).render(events=events, skeleton_id=definition['id'])
    doc = BeautifulSoup(markup, 'html.parser')
    for section in doc.select('section[id]'): editor_contract.annotate(section)
    return str(doc)


def map_crop_rule(section, crop):
    """Keep source dimensions and image bytes intact while framing the selected area."""
    anchor = section.select_one('.location-map a.pattern-image:has(img)')
    require(anchor is not None, '지도 집중형의 지도 이미지가 없습니다')
    image = anchor.find('img')
    source_width, source_height = int(image['width']), int(image['height'])
    x, y, width, height = (crop[key] for key in ('x','y','width','height'))
    key = f'{source_width}x{source_height}'
    anchor['data-location-crop'] = key
    anchor['aria-label'] = '지도 원본 이미지 보기'
    return key, (
        f'[data-location-crop="{key}"] {{'
        f'--map-crop-ratio:{source_width*width}/{source_height*height};'
        f'--map-crop-image-width:{editor_contract.MAP_CROP_SCALE/width*100:.8f}%;'
        f'--map-crop-left:{-x/width*100:.8f}%;'
        f'--map-crop-top:{-y/height*100:.8f}%;'
        '}\n'
    )


def apply(files, data):
    catalog = validate(data)
    used = set()
    crop_rules = {}
    crop_css = 'css/skeletons/location-map-crop.css'
    is_upload = data.get('delivery', {}).get('target') == 'leadyo-upload'
    for name, buf in list(files.items()):
        if not name.endswith('.html'):
            continue
        soup = BeautifulSoup(buf, 'html.parser')
        page_types = set()
        has_crop = False
        for section in soup.select('section[id],header#site-header,footer#site-footer'):
            category = SECTION_CATEGORY.get(section['id'])
            if not category:
                continue
            definition = selected(data, category, name, catalog)
            # Event verifier compares exact markup against the same renderer.
            if category != 'event':
                section['data-skeleton'] = definition['id']
            editor_contract.annotate(section, namespace='consultation' if category == 'reservation' else None)
            if definition['id'] == editor_contract.MAP_CROP_ID and section['id'] == 's-location':
                crop = editor_contract.read(definition['_folder']).get('map_crop')
                if crop:
                    key, rule = map_crop_rule(section, crop)
                    crop_rules[key] = rule
                    has_crop = True
            page_types.add(definition['id'])
        soup.head.append(soup.new_tag('link', rel='stylesheet', href='css/design-system.css'))
        soup.head.append(soup.new_tag('link', rel='stylesheet', href='css/gallery-layout.css'))
        for sid in sorted(page_types):
            definition = catalog[sid]
            css = resource(definition['_folder'], definition['css']).read_text()
            if 'base_style' in definition:
                base = catalog[definition['base_style']]
                css = resource(base['_folder'], base['css']).read_text() + '\n' + css
            edits = editor_contract.read(definition['_folder'])
            css += '\n' + editor_contract.compile_css(edits)
            section_ids = ','.join('#' + section_id for section_id in definition['sections'])
            scope = ('body[data-layout] ' + ('header' if definition['category']=='header' else 'footer') + ':is(' + section_ids + ')[data-skeleton="' + sid + '"]') if definition['category'] in ('header','footer') else 'body[data-layout] #main section:is(' + section_ids + ')[data-skeleton="' + sid + '"]'
            css = css.replace('__SCOPE__', scope)
            if is_upload:
                # These styles are added after the common upload CSS pass.
                css = adapt_css(css)
            files['css/skeletons/' + sid + '.css'] = css.encode()
            soup.head.append(soup.new_tag('link', rel='stylesheet', href='css/skeletons/' + sid + '.css'))
        if has_crop:
            soup.head.append(soup.new_tag('link', rel='stylesheet', href=crop_css))
        meta = soup.new_tag('meta', attrs={'name': 'presale-skill-version', 'content': VERSION})
        soup.head.append(meta)
        files[name] = str(soup).encode()
        used.update(page_types)
    if crop_rules:
        files[crop_css] = ''.join(crop_rules[key] for key in sorted(crop_rules)).encode()
    return used


def inspect_chrome(files, data):
    for page, buf in files.items():
        if not page.endswith('.html'): continue
        doc=BeautifulSoup(buf,'html.parser')
        for category in ('header','footer'):
            nodes=doc.select(category+'#site-'+category)
            require(len(nodes)==1, 'one semantic '+category+' required on '+page)
            definition=selected(data,category,page)
            require(nodes[0].get('data-skeleton')==definition['id'], category+' selection lost')
            require(nodes[0].get('data-editor-id'),category+' editor role missing')
            require(len(doc.select('link[href="css/skeletons/'+definition['id']+'.css"]'))==1,category+' styles missing')


def selection_metrics(data, base, category, catalog):
    """Measure only the materials used by this category, including legacy inputs."""
    from upload_contract import dimensions
    definition = catalog[default_id(category)]
    cfg = gallery_data(data, category)
    texts = []
    assets = []
    importance = 1
    if cfg:
        items = cfg['items']
        assets = [item['asset'] for item in items]
        texts = [item.get('description', '') for item in items]
        importance = items[0].get('importance', 1) if items else 1
        count = len(items)
    else:
        markup = ''.join(resource(definition['_folder'], name).read_text()
                         for name in dict.fromkeys(definition['templates'].values()))
        assets = list(dict.fromkeys(re.findall(r'@@A:([\w-]+)@@', markup)))
        keys = list(dict.fromkeys(re.findall(r'@@T:([\w-]+)@@', markup)))
        texts = [data.get('content', {}).get(key, '') for key in keys]
        count = len(assets)
        if category in ('hero', 'benefits'):
            points = data.get('benefit_points', data.get('selling_points', [])) if category == 'benefits' else data.get('selling_points', [])
            count = len(points) or 3
            if points:
                texts = [point['headline'] + point['detail'] for point in points]
        elif category == 'faq':
            count = len(data['faq'])
            texts = [''.join(segment['text'] for segment in item['answer']) for item in data['faq']]
        elif category == 'units':
            count = len(data['units'])
            assets = [unit['image'] for unit in data['units']]
        elif category == 'buildings':
            buildings = [building for block in data['blocks'] for building in block['buildings']]
            count = len(buildings)
            assets = [building['image'] for building in buildings]
        elif category == 'event':
            events = [event for event in data.get('campaign', {}).get('events', []) if event.get('enabled')]
            count = sum(len(event['rewards']) for event in events)
            texts = [value for event in events for value in event['eligibility'] + event['limits']]
        elif category == 'overview':
            count = len(BeautifulSoup(markup, 'html.parser').select('.summary-facts > div'))
    ratio = 0
    if assets:
        asset = data['assets'][assets[0]]
        path = resource(Path(base), asset['path'])
        width, height = dimensions(path.read_bytes(), path.name)
        ratio = round(width / height, 2)
    groups = data.get('presentation', {}).get('community_groups', []) if category == 'community' else []
    return {'count': count, 'first_ratio': ratio, 'community_group_count': len(groups),
            'longest_description': max(map(len, texts), default=0), 'first_importance': importance}


def supports_project(definition, data, category):
    """A common selection must cover every rendered page and section of the product."""
    import layout_contract
    for path in (ROOT / 'assets/templates' / data['product']).glob('*.html'):
        if path.name in layout_contract.excluded_pages(data) or choice(data, category, path.name) != choice(data, category):
            continue
        for section in re.findall(r'@@S:([a-z0-9-]+)@@', path.read_text()):
            if section not in CATEGORIES[category] or section in layout_contract.omitted(data):
                continue
            if path.name not in definition['pages'] or data['product'] + '/' + path.name + '/' + section not in definition['templates']:
                return False
    return True


def plan(data, base, mode='auto'):
    """Resolve unrecorded decisions across all categories without changing saved choices."""
    result = copy.deepcopy(data)
    catalog = registry()
    validate(result, catalog)
    choices = result.setdefault('section_skeletons', {})
    for category in CATEGORIES:
        if category in choices or category == 'page-hero':
            continue
        sid = default_id(category)
        reason = '기존 배치에 대응하는 기본 유형'
        if mode == 'auto' and category == 'header':
            if result.get('skill_version') == VERSION:
                sid = new_default_id(category)
                reason = '새 현장의 기본 헤더 확장형을 적용'
            else:
                reason = '현재 제작 레이아웃의 기본 헤더 사용'
        elif mode == 'auto' and category == 'hero':
            show_cards = result.get('home_hero', {}).get('show_benefit_cards')
            is_current = result.get('skill_version') == VERSION
            if show_cards:
                points = result.get('selling_points', ())
                if len(points) == 3 and all(point.get('source') in result['sources'] for point in points):
                    sid = new_default_id(category) if is_current else 'hero-expanded'
                    reason = '출처를 확인한 장점 세 개를 히어로 카드로 노출'
                else:
                    reason = '장점 카드에 필요한 세 항목을 확보하기 전까지 이미지와 문구 중심으로 구성'
            elif is_current and show_cards is None:
                sid = new_default_id(category)
                reason = '새 현장의 기본 히어로 세로 카드형을 적용'
            else:
                reason = '대표 이미지와 현장 문구 중심으로 구성'
        elif mode == 'auto' and category not in ('video', 'reservation', 'directions') and not conditions_omitted(result, category):
            metrics = selection_metrics(result, base, category, catalog)
            candidates = []
            for candidate in catalog.values():
                if candidate['category'] != category or candidate.get('status', 'active') != 'active' or candidate.get('manual_only'):
                    continue
                if result.get('layout', 'mobile-fixed') not in candidate['layouts'] or not supports_project(candidate, result, category):
                    continue
                try:
                    check_inputs(candidate, result)
                except ValueError:
                    continue
                score = sum(rule['score'] for rule in candidate.get('recommendations', [])
                            if rule['min'] <= metrics[rule['metric']] <= rule['max'])
                candidates.append((score, candidate['id']))
            # Legacy interior_gallery continues to use its compatibility renderer.
            if candidates:
                score, sid = max(candidates)
                reason = f"자료 수 {metrics['count']}, 첫 이미지 비율 {metrics['first_ratio']}, 최장 설명 {metrics['longest_description']}자, 중요도 {metrics['first_importance']}, 추천 점수 {score}"
                if category == 'community':
                    reason += f", 확인된 구성 수 {metrics['community_group_count']}"
            elif not (category == 'interior' and result.get('interior_gallery')):
                require(False, 'no compatible type for ' + category)
        choices[category] = {'id': sid, 'reason': reason, 'mode': mode if mode == 'auto' else 'legacy'}
    result['skill_version'] = VERSION
    validate(result, catalog)
    return result


def save_project(path, original, data):
    """Replace atomically, rejecting an observed concurrent edit."""
    encoded = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(encoded)
    try:
        require(path.read_bytes() == original, 'project changed during selection; retry from current data')
        os.chmod(temp, path.stat().st_mode)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['list', 'check', 'plan'])
    parser.add_argument('--project', type=Path)
    parser.add_argument('--mode', choices=['auto', 'legacy'], default='auto')
    parser.add_argument('--set', action='append', default=[], metavar='CATEGORY[@PAGE]=ID_OR_CODE')
    parser.add_argument('--reason')
    parser.add_argument('--reselect', action='append', default=[], metavar='CATEGORY', help='Explicitly replace a recorded category decision')
    parser.add_argument('--all', action='store_true', help='Include compatibility/deprecated types in list')
    args = parser.parse_args()
    catalog = registry()
    if args.command == 'list':
        print(json.dumps([{k: v for k, v in d.items() if not k.startswith('_')} for d in catalog.values() if args.all or d.get('status', 'active') == 'active'], ensure_ascii=False, indent=2))
        return
    if args.project is None:
        parser.error('--project required')
    original = args.project.read_bytes()
    data = json.loads(original)
    if args.command == 'check':
        validate(data, catalog)
    else:
        types_by_code = {definition['code']: sid for sid, definition in catalog.items()}
        for category in args.reselect:
            category = category.lower()
            require(category in CATEGORIES, 'unknown reselect category')
            data.get('section_skeletons', {}).pop(category, None)
        for assignment in args.set:
            require('=' in assignment and args.reason and args.reason.strip(), '--set requires category=id and --reason')
            key, value = assignment.split('=', 1)
            category, separator, page = key.partition('@')
            key = category.lower() + separator + page
            value = types_by_code.get(value.upper(), value)
            selections = data.setdefault('section_skeletons', {})
            if value in hero_carousel.TYPES and catalog[value].get('status') == 'deprecated':
                require(selections.get(key, {}).get('id') == value, '이전 히어로 캐러셀은 저장된 선택에만 사용할 수 있습니다.')
            if value == video_section.BACKGROUND and catalog[value].get('status') == 'deprecated':
                require(selections.get(key, {}).get('id') == value, '이전 동영상 배경 채움은 저장된 선택에만 사용할 수 있습니다.')
            if value == 'buildings-sidebar' and catalog[value].get('status') == 'deprecated':
                require(selections.get(key, {}).get('id') == value, '동 선택 병렬형은 저장된 선택에만 사용할 수 있습니다.')
            selections[key] = {'id': value, 'reason': args.reason, 'mode': 'manual'}
        data = plan(data, args.project.parent, args.mode)
        save_project(args.project, original, data)
    print(json.dumps({'status': 'PASS', 'version': VERSION, 'selections': data.get('section_skeletons', {})}, ensure_ascii=False))


if __name__ == '__main__':
    main()
