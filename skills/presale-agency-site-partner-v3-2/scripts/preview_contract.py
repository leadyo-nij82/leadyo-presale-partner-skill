"""Verify that the library's shared sections use the current canonical previews."""
import functools
import http.server
import re
import secrets
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

from build_detail_preview import SHARED
from layout_contract import ORDER
from page_hero import TYPES
from skeletons import CATEGORIES


DEVICES = ((1440, 'desktop-expanded'), (390, 'mobile-fixed'))
BROWSER_VIEWS = (*DEVICES, (390, 'desktop-expanded'))


def document(path):
    return BeautifulSoup(path.read_bytes(), 'html.parser')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def signature(node):
    if isinstance(node, NavigableString):
        return ' '.join(str(node).split())
    attrs = {}
    for key, value in node.attrs.items():
        if key in ('data-shared-preview', 'data-preview-original-src'):
            continue
        if key == 'src' and node.has_attr('data-preview-original-src'):
            value = node['data-preview-original-src']
        if key in ('href', 'srcset') and isinstance(value, str):
            value = re.sub(r'(^|,\s*)media/common-', r'\1media/', value)
        if key == 'id' and value == 'consultation-2':
            value = 'consultation'
        attrs[key] = value
    return node.name, attrs, [entry for child in node.children if (entry := signature(child))]


def current_section(doc, id, where):
    nodes = doc.find_all(id=id)
    require(len(nodes) == 1 and nodes[0].has_attr('data-skeleton'), f'{where}: {id} 현재 섹션이 없거나 중복됩니다.')
    section = nodes[0]
    if id in ('s-premium', 's-community', 's-landscape'):
        require(not section.select('.source-gallery-supplement'),
                f'{where}: {id} 예전 보조 콘텐츠가 남아 있습니다.')
    if id in ('s-siteplan', 's-landscape', 's-building'):
        require(bool(section.select(f'[data-note-owner="{id}"]')), f'{where}: {id} 섹션 하단 안내문이 없습니다.')
    return section


def verify_structure(preview, definitions):
    from PIL import Image

    visible = [ident for ident, definition in definitions.items() if definition.get('status') != 'deprecated']
    thumbnails = preview / 'thumbnails'
    for ident in visible:
        with Image.open(thumbnails / f'{ident}.jpg') as image:
            require(image.format == 'JPEG' and min(image.size) > 0, f'{ident}: 썸네일 형식 오류')
            image.verify()
    for first, second in (('location-default', 'location-map'), ('landscape-default', 'landscape-grid'),
                          ('units-default', 'units-compare')):
        require((thumbnails / f'{first}.jpg').read_bytes() != (thumbnails / f'{second}.jpg').read_bytes(),
                f'{first}와 {second}: 비교용 썸네일이 같습니다.')
    print(f'PASS 표시 유형 {len(visible)}개 썸네일 및 비교 샘플')

    totals = [0, 0]
    for width, device in DEVICES:
        canonical = {}
        for id, definition in definitions.items():
            if definition['category'] == 'page-hero':
                continue
            matches = list(preview.glob(f'{device}-*/{id}.html'))
            require(len(matches) == 1, f'{width}px {id}: 개별 미리보기가 없거나 중복됩니다.')
            path = matches[0]
            doc = document(path)
            section = current_section(doc, definition['sections'][0], path.name)
            require(section['data-skeleton'] == id, f'{width}px {path.name}: 다른 유형을 표시합니다.')
            canonical[id] = signature(section)
        for folder in sorted(preview.glob(f'{device}-*')):
            home = document(folder / 'index.html')
            where = f'{width}px {folder.name}/index.html'
            group = home.select_one('#s-complex')
            require(group and not group.select(':scope > .pattern-heading, :scope > .section-notices'),
                    f'{where}: 예전 단지안내 제목이나 묶음 안내문이 남아 있습니다.')
            nodes = home.select('#site-header, main [data-skeleton], #site-footer')
            slots = {CATEGORIES[category][0] for category in canonical_categories(definitions)}
            if device == 'mobile-fixed':
                slots.add('consultation')
            expected = ['site-header', *(id for id in ORDER if id in slots), 'site-footer']
            require([node.get('id') for node in nodes] == expected,
                    f'{where}: 공통 홈 섹션이 누락되었거나 순서가 다릅니다.')
            for node in nodes:
                section = current_section(home, node['id'], where)
                require(canonical.get(section['data-skeleton']) == signature(section),
                        f'{where}: {section["id"]} 구성이 개별 미리보기와 다릅니다.')
                totals[0] += 1

        common = document(preview / f'{device}-0/index.html')
        for hero in TYPES:
            folder = preview / f'detail-premium-{device}-{hero}'
            for filename, ids in SHARED.items():
                doc = document(folder / filename)
                where = f'{width}px {hero}/{filename}'
                require([n.get('id') for n in doc.select('[data-shared-preview]')] == list(ids),
                        f'{where}: 공통 섹션이 누락되었거나 순서가 다릅니다.')
                for id in ids:
                    home = current_section(common, id, '공통 홈')
                    detail = current_section(doc, id, where)
                    require(signature(home) == signature(detail), f'{where}: {id} 구성이 공통 홈과 다릅니다.')
                    css = Path('css/skeletons') / f'{home["data-skeleton"]}.css'
                    require(len(doc.find_all('link', href=css.as_posix())) == 1 and
                            (folder/css).read_bytes() == (preview/f'{device}-0'/css).read_bytes(),
                            f'{where}: {id}의 스켈레톤 CSS가 공통 홈과 다릅니다.')
                    totals[1] += 1
            for product in ('basic', 'premium'):
                folder = preview / f'detail-{product}-{device}-{hero}'
                reserve = document(folder / 'reserve.html')
                for slot, kind in [('consultation', 'reservation-default'), ('s-directions', 'directions-default')]:
                    section = current_section(reserve, slot, '방문예약')
                    require(section['data-skeleton'] == kind and section.has_attr('data-shared-preview'),
                            f'{product} {device}: {slot} 편집 연결이 없습니다.')
                    isolated = 'reservation-default-page' if slot == 'consultation' else kind
                    isolated_path = next(preview.glob(f'{device}-*/{isolated}.html'))
                    require(signature(section) == signature(current_section(document(isolated_path), slot, isolated)),
                            f'{product} {device}: {slot} 개별 및 페이지 미리보기가 다릅니다.')
                    totals[1] += 1
    print(f'PASS 공통 홈 {totals[0]}개 섹션, 프리미엄 상세 {totals[1]}개 공통 섹션 구조 일치')


def canonical_categories(definitions):
    return {definition['category'] for definition in definitions.values()} - {'page-hero'}


@contextmanager
def preview_server(preview):
    from editor_server import Handler

    handler = functools.partial(Handler, directory=str(preview))
    class PreviewServer(http.server.ThreadingHTTPServer):
        request_queue_size = 64

        def handle_error(self, request, address):
            # Rapid iframe navigation cancels some in-flight asset requests.
            import sys
            if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):
                super().handle_error(request, address)

    with tempfile.TemporaryDirectory(prefix='editor-preview-test-') as staging, PreviewServer(('127.0.0.1', 0), handler) as server:
        server.token = secrets.token_urlsafe(32)
        server.video_staging = Path(staging)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()

def verify_browser(preview):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise ValueError('ZIP 브라우저 검증에 Playwright가 필요합니다. 편집기 실행 환경에서 python -m pip install playwright 및 python -m playwright install chromium을 실행하세요.') from error
    with preview_server(preview) as port, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for width, device in BROWSER_VIEWS:
            verify_viewport(browser, port, width, device)
            verify_sample_previews(browser, port, preview, width, device)
        browser.close()


def verify_sample_image(image, dimensions, theme, label):
    image.wait_for(state='visible')
    result = image.evaluate("""async img => {
        await img.decode();
        const response = await fetch(img.currentSrc);
        const svg = new DOMParser().parseFromString(await response.text(), 'image/svg+xml').documentElement;
        const box = img.getBoundingClientRect();
        const fit = getComputedStyle(img).objectFit;
        return {
            loaded: response.ok && svg.localName === 'svg',
            title: svg.querySelector('text')?.textContent.trim(),
            theme: svg.getAttribute('data-theme'),
            dimensions: [img.naturalWidth, img.naturalHeight],
            preservesRatio: fit !== 'fill' ||
                Math.abs(box.width - box.height * img.naturalWidth / img.naturalHeight) < 1,
        };
    }""")
    require(result['loaded'] and result.get('title') == 'Sample Image' and result['theme'] == theme,
            f'{label}: 최신 공통 예시 이미지를 불러오지 못했습니다.')
    require(result['dimensions'] == list(dimensions) and result['preservesRatio'],
            f'{label}: 공통 예시 이미지의 크기 또는 비율이 달라졌습니다.')


def verify_sample_previews(browser, port, preview, width, device):
    # Inspect canonical frames so a user's saved sample image can override the default.
    page = browser.new_page(viewport={'width': width, 'height': 950})
    page.route(re.compile(r'^https?://(?!127\.0\.0\.1:)'), lambda route: route.abort())
    hero_size = (780, 1300) if width == 390 else (1600, 1000)
    cases = (
        ('header-default', '.hd-logo img', (600, 140)),
        ('premium-grid', '.source-gallery-link img', (1600, 1000)),
        ('siteplan-wide', '.siteplan-board img', (900, 1200)),
    )
    for ident, selector, dimensions in cases:
        path = next(preview.glob(f'{device}-*/{ident}.html')).relative_to(preview)
        page.goto(f'http://127.0.0.1:{port}/{path.as_posix()}', wait_until='domcontentloaded')
        verify_sample_image(page.locator(selector).first, dimensions, 'light', f'{width}px {ident}')

    detail = f'detail-premium-{device}-page-hero-image/overview.html'
    page.goto(f'http://127.0.0.1:{port}/{detail}', wait_until='domcontentloaded')
    verify_sample_image(page.locator('#s-page-hero img'), hero_size, 'light', f'{width}px page-hero-image')

    path = next(preview.glob(f'{device}-*/hero-day-night.html')).relative_to(preview)
    page.goto(f'http://127.0.0.1:{port}/{path.as_posix()}', wait_until='load')
    hero = page.locator('#s-top')
    toggle = hero.locator('.hero-time-toggle')
    image = hero.locator('.hero-bg img')
    for night in (False, True):
        if hero.evaluate("node => node.classList.contains('is-night-hero')") != night:
            toggle.click()
        page.wait_for_function("""night => {
            const hero = document.getElementById('s-top');
            return hero.classList.contains('is-night-hero') === night;
        }""", arg=night)
        verify_sample_image(image, hero_size, 'dark' if night else 'light', f'{width}px hero-day-night')
    page.close()
    print(f'PASS {device} {width}px 공통 예시 이미지 로드·비율·주야간')


def open_library_type(page, code):
    page.locator('#library-search').fill(code)
    page.locator(f'#variants button[data-type-code="{code}"]').click()
    page.locator('#edit-type').click()


def verify_archived_history(page):
    import copy
    from playwright.sync_api import expect
    import editor_contract as editor
    import editor_manager as manager
    from editor_server import save

    ident = 'buildings-sidebar'
    folder = editor.ROOT / 'assets/skeletons' / ident
    original = editor.read(folder)
    restored = copy.deepcopy(original)
    root_style = restored['styles']['desktop-expanded'].setdefault(':scope', {})
    root_style['font-size'] = 20 if root_style.get('font-size') == 19 else 19
    save(ident, restored, manager.revision(folder))
    checkpoint = manager.records(folder)[-1]
    save(ident, original, manager.revision(folder))

    page.locator('#back-to-library').click()
    assert not page.evaluate('(id) => window.SKELETONS.some(row => row.id === id)', ident)
    page.locator('[data-workspace=manage]').click()
    expect(page.locator(f'#archived-history-targets option[value="{ident}"]')).to_have_count(1)
    page.locator('#managed-target').select_option(ident)
    page.locator('#history-list').select_option(checkpoint['id'])
    page.once('dialog', lambda dialog: dialog.accept())
    page.locator('#restore-editor').click()
    expect(page.locator('#manage-status')).to_have_text('복원 완료')
    assert editor.read(folder) == restored
    assert manager.records(folder)[-1]['note'] == checkpoint['id']
    print('PASS 보관 유형을 라이브러리에서 제외하고 저장 이력에서 복원')


def verify_editor_save(preview):
    from playwright.sync_api import expect, sync_playwright
    import editor_contract as editor
    import editor_manager as manager

    folder = editor.ROOT / 'assets/skeletons/reservation-default'
    original = editor.read(folder)
    with preview_server(preview) as port, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width':1440, 'height':950})
        page.route(re.compile(r'^https?://(?!127\.0\.0\.1:)'), lambda route: route.abort())

        def open_reservation():
            open_library_type(page, 'RESERVATION-TYPE-1')
            frame = page.frame_locator('#preview')
            frame.locator('#editor-overrides').wait_for(state='attached')
            return frame.locator('.consultation-copy h2')

        page.goto(f'http://127.0.0.1:{port}/')
        title = open_reservation()
        baseline_font = title.evaluate('node => getComputedStyle(node).fontSize')
        page.locator('[data-responsive-preview]').click()
        assert title.evaluate('node => node.ownerDocument.defaultView.innerWidth') == 390
        title.click()
        expect(page.locator('#edit-save-target')).to_have_text('PC 확장형 · 1440 / 모바일 390 공통')
        field = page.locator('[data-prop=font-size]')
        field.fill('37')
        field.press('Tab')
        expect(page.locator('#font-size-values')).to_contain_text('편집값 37px · 기본값 28px')
        expect(title).to_have_css('font-size', '37px')
        page.locator('#save-editor').click()
        expect(page.locator('#toolbar-status')).to_contain_text('저장 완료')
        assert editor.read(folder)['styles']['mobile-fixed'] == original['styles']['mobile-fixed']
        checkpoint = manager.records(folder)[-2]

        page.locator('#back-to-library').click()
        page.locator('[data-workspace=pages]').click()
        page.locator('[data-page=reserve]').click()
        expect(page.frame_locator('#detail-frame').locator('.consultation-copy h2')).to_have_css('font-size', '37px')
        page.locator('[data-workspace=library]').click()
        title = open_reservation()
        expect(title).to_have_css('font-size', '37px')
        page.reload()
        title = open_reservation()
        expect(title).to_have_css('font-size', '37px')
        page.locator('[data-reservation-placement=page]').click()
        expect(page.frame_locator('#preview').locator('#consultation .consultation-copy h2')).to_have_css('font-size', '37px')
        page.locator('[data-device=mobile-fixed]').click()
        fixed = page.frame_locator('#preview').locator('#consultation .consultation-copy h2')
        fixed.wait_for(state='visible')
        expect(fixed).not_to_have_css('font-size', '37px')
        page.locator('#back-to-library').click()
        page.locator('[data-workspace=manage]').click()
        page.locator('#history-list').select_option(checkpoint['id'])
        page.once('dialog', lambda dialog: dialog.accept())
        page.locator('#restore-editor').click()
        expect(page.locator('#manage-status')).to_have_text('복원 완료')
        assert editor.read(folder) == original and manager.records(folder)[-1]['action'] == 'restore'
        page.reload()
        title = open_reservation()
        expect(title).to_have_css('font-size', baseline_font)
        verify_archived_history(page)
        browser.close()
    print('PASS 방문예약 편집, 레이아웃별 저장, 페이지 이동, 새로고침과 이력 복원')



def verify_hero_card_save(preview):
    from playwright.sync_api import expect, sync_playwright

    def measure(section):
        return section.evaluate("""async hero => {
          await document.fonts.ready;
          // Allow the editor's deferred sizing and resize observers to run.
          await new Promise(resolve => setTimeout(resolve, 140));
          const cards = [...hero.querySelectorAll('.hero-sale-points > div')].map(card => {
            const box = card.getBoundingClientRect(), style = getComputedStyle(card);
            const copy = [...card.children].map(node => node.getBoundingClientRect());
            const top = Math.min(...copy.map(rect => rect.top)) - box.top - parseFloat(style.borderTopWidth);
            const bottom = box.bottom - Math.max(...copy.map(rect => rect.bottom)) - parseFloat(style.borderBottomWidth);
            return {width: box.width, height: box.height,
              padded: top >= parseFloat(style.paddingTop) - 1 && bottom >= parseFloat(style.paddingBottom) - 1};
          });
          return {height: hero.getBoundingClientRect().height, viewport: innerHeight, cards};
        }""")

    def check_sizes(before, after):
        assert abs(before['height'] - after['height']) <= 1, (before, after)
        assert before['viewport'] == after['viewport'], (before, after)
        assert len(after['cards']) == 3
        for old, new in zip(before['cards'], after['cards']):
            assert abs(old['width'] - new['width']) <= 1 and new['padded'], (old, new)
            assert abs(new['height'] - after['cards'][0]['height']) <= 1, after

    with preview_server(preview) as port, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for ident in ('hero-day-night', 'hero-vertical-cards'):
            for mode in ('[data-responsive-preview]', '[data-device="mobile-fixed"]'):
                page = browser.new_page(viewport={'width':1440, 'height':950}, reduced_motion='reduce')

                def open_hero():
                    page.goto(f'http://127.0.0.1:{port}/')
                    code = page.evaluate('(id) => window.SKELETONS.find(row => row.id === id).code', ident)
                    open_library_type(page, code)
                    page.locator(mode).click()
                    frame = page.frame_locator('#preview')
                    frame.locator('#editor-overrides').wait_for(state='attached')
                    return frame.locator(f'#s-top[data-skeleton="{ident}"]')

                hero = open_hero()
                before = measure(hero)
                title = hero.locator('.hero-sale-points > div').first.locator('strong')
                title.click()
                page.locator('#sample-text').fill('분양가 상한제 공급 조건 안내')
                font = page.locator('[data-prop=font-size]')
                font.fill('38')
                font.press('Tab')
                expect(title).to_have_css('font-size', '38px')
                after = measure(hero)
                check_sizes(before, after)
                assert after['cards'][0]['height'] > before['cards'][0]['height'], (before, after)
                page.locator('#save-editor').click()
                expect(page.locator('#toolbar-status')).to_contain_text('저장 완료')
                check_sizes(before, measure(hero))

                hero = open_hero()
                expect(hero.locator('.hero-sale-points > div').first.locator('strong')).to_have_css('font-size', '38px')
                check_sizes(before, measure(hero))
                page.close()
        browser.close()
    print('PASS 주야간 전환형·히어로 세로 카드형 글자 편집, 저장 후 높이와 여백')


def verify_viewport(browser, port, width, device):
    page = browser.new_page(viewport={'width': width, 'height': 950})
    page.route(re.compile(r'^https?://(?!127\.0\.0\.1:)'), lambda route: route.abort())
    page.goto(f'http://127.0.0.1:{port}/', wait_until='domcontentloaded')
    require(page.locator('#selected-type-code').inner_text() == 'HERO-TYPE-4',
            '라이브러리의 기본 히어로는 세로 카드형이어야 합니다.')
    page.locator('#categories button[data-category="header"]').evaluate('button => button.click()')
    require(page.locator('#selected-type-code').inner_text() == 'HEADER-TYPE-2',
            '라이브러리의 기본 헤더는 확장형이어야 합니다.')
    selector = '[data-responsive-preview]' if width == 390 and device == 'desktop-expanded' else f'[data-device="{device}"]'
    catalog = page.evaluate('window.SKELETONS.map(({id, code, category}) => ({id, code, category}))')
    for entry in catalog:
        id = entry['id']
        open_library_type(page, entry['code'])
        page.locator(selector).click()
        frame = page.frame_locator('#preview')
        section = frame.locator(f'[data-skeleton="{id}"]')
        page.wait_for_function("""([id, width, device]) => {
          const doc = document.getElementById('preview').contentDocument;
          return doc?.documentElement?.clientWidth === width && doc.body?.dataset.layout === device &&
            !!doc.querySelector('[data-skeleton="' + id + '"]') && !!doc.getElementById('editor-overrides')?.sheet;
        }""", arg=[id, width, device])
        section.wait_for(state='visible')
        if id in ('header-default', 'header-expanded'):
            logo = section.locator('.hd-logo > img')
            logo.wait_for(state='visible')
            measured = logo.evaluate("""async img => {
                await img.decode();
                const box = img.getBoundingClientRect();
                const style = getComputedStyle(img);
                return {xRatio: box.width / parseFloat(style.width),
                        yRatio: box.height / parseFloat(style.height),
                        centered: Math.abs(box.x + box.width / 2 - innerWidth / 2) < 1};
            }""")
            require(all(abs(measured[key] - 0.8) < 0.005 for key in ('xRatio', 'yRatio')),
                    f'{width}px {id}: 헤더 로고의 가로와 세로가 80%로 표시되어야 합니다.')
            if width == 390:
                require(measured['centered'], f'{width}px {id}: 헤더 로고가 화면 중앙에서 벗어났습니다.')
        if entry['category'] == 'hero' and width == 390:
            copy = section.locator(
                '.hero-sub, .hero-title, .hero-note, .hero-opening-title, '
                '.hero-sale-points > div > :is(span, strong, .hero-benefit-caption)'
            )
            alignments = copy.evaluate_all('nodes => nodes.map(node => getComputedStyle(node).textAlign)')
            require(bool(alignments) and all(value == 'center' for value in alignments),
                    f'{device} {id}: 모바일 히어로 텍스트가 가운데 정렬돼야 합니다.')
        if id in ('hero-vertical-cards', 'hero-day-night') and width == 390:
            packed_below_title = section.evaluate('''hero => {
                const title = hero.querySelector('.hero-title').getBoundingClientRect();
                const cards = hero.querySelector('.hero-sale-points');
                return getComputedStyle(cards).position === 'relative' &&
                    Math.abs(cards.getBoundingClientRect().top - title.bottom - 14) < 1;
            }''')
            require(packed_below_title, f'{device} {id}: 핵심 정보 카드가 제목 아래 14px에 있어야 합니다.')
        if id == 'directions-default' and width == 390:
            borders = section.locator('.summary-facts').evaluate('''table =>
                [table, ...table.children].map(node => {
                    const style = getComputedStyle(node);
                    return [style.borderTopWidth, style.borderBottomWidth];
                })
            ''')
            require(borders == [['0px', '0px'], ['1px', '0px'], ['1px', '1px']],
                    f'{device} 390px 방문 위치 안내 표의 상단·행 사이·하단 선은 각각 1px이어야 합니다.')
        if id == 'premium-grid':
            image = section.locator('.source-gallery-link > img[data-media-role="photo"]').first
            fits = image.evaluate("""img => {
                const link = img.parentElement;
                const original = link.getAttribute('data-gallery-item-fit');
                const values = ['cover', 'contain'].map(fit => {
                    link.setAttribute('data-gallery-item-fit', fit);
                    return getComputedStyle(img).objectFit;
                });
                if (original === null) link.removeAttribute('data-gallery-item-fit');
                else link.setAttribute('data-gallery-item-fit', original);
                return values;
            }""")
            require(fits == ['cover', 'contain'], f'{width}px 프리미엄 첫 사진의 채움 설정이 반영되지 않았습니다.')
        page.locator('#back-to-library').click()
    page.locator('[data-workspace="pages"]').click()
    pages = {'home': ('s-premium', 's-siteplan', 's-landscape', 's-building', 's-community', 'consultation-2'),
             'reserve': ('consultation', 's-directions'),
             **{filename.removesuffix('.html'): ids for filename, ids in SHARED.items()}}
    for key, ids in pages.items():
        if key != 'home':
            page.evaluate('(key) => openDetail(key, false)', key)
        page.wait_for_function(r"""([key, width]) => {
          const iframe = document.getElementById('detail-frame');
          const doc = iframe?.contentDocument;
          return !!doc && doc.URL === iframe.src && iframe.contentWindow?.innerWidth === width &&
            doc.documentElement?.dataset.previewReady === 'true' &&
            (key === 'home' ? /-0\/index\.html$/.test(doc.URL) : doc.URL.endsWith('/'+key+'.html'));
        }""", arg=[key, width])
        frame = page.frame_locator('#detail-frame')
        for id in ids:
            frame.locator('#'+id).wait_for(state='visible')
        require(not frame.locator('[data-preview-retired]:visible').count(),
                f'{width}px {key}: 과거 구성 요소가 보입니다.')
        require(not page.locator('#detail-load-status').inner_text(),
                f'{width}px {key}: 저장본을 불러오지 못했습니다.')
    if device == 'desktop-expanded':
        page.locator('[data-page="home"]').click()
        for mode, top in [('overlay', True), ('scrolled', False)]:
            page.locator('#preview-header').select_option(mode)
            page.wait_for_function("""top => {
                const doc = document.getElementById('detail-frame').contentDocument;
                return doc?.URL.endsWith('/home-overlay/index.html') &&
                    doc.documentElement?.dataset.previewReady === 'true' &&
                    doc.getElementById('site-header')?.classList.contains('is-hero-top') === top;
            }""", arg=top)
    page.close()
    print(f'PASS Chromium {device} {width}px 개별 미리보기 {len(catalog)}개, 홈 및 상세 페이지 {len(pages)}개')
