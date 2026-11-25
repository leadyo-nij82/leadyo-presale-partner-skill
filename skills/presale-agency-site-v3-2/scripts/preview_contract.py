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
        browser.close()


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
            page.locator('#categories [data-category=reservation]').click()
            frame = page.frame_locator('#preview')
            frame.locator('#editor-overrides').wait_for(state='attached')
            return frame.locator('.consultation-copy h2')

        page.goto(f'http://127.0.0.1:{port}/')
        title = open_reservation()
        baseline_font = title.evaluate('node => getComputedStyle(node).fontSize')
        page.locator('[data-responsive-preview]').click()
        assert title.evaluate('node => node.ownerDocument.defaultView.innerWidth') == 390
        title.click()
        expect(page.locator('#edit-save-target')).to_have_text('PC 확장형에 디자인 저장')
        field = page.locator('[data-prop=font-size]')
        field.fill('37')
        field.press('Tab')
        expect(page.locator('#font-size-values')).to_contain_text('편집값 37px · 기본값 28px')
        expect(title).to_have_css('font-size', '37px')
        page.locator('#save-editor').click()
        expect(page.locator('#toolbar-status')).to_contain_text('저장 완료')
        assert editor.read(folder)['styles']['mobile-fixed'] == original['styles']['mobile-fixed']
        checkpoint = manager.records(folder)[-2]

        page.locator('[data-workspace=pages]').click()
        page.locator('[data-page=reserve]').click()
        expect(page.frame_locator('#detail-frame').locator('.consultation-copy h2')).to_have_css('font-size', '37px')
        page.locator('[data-workspace=edit]').click()
        expect(title).to_have_css('font-size', '37px')
        page.reload()
        title = open_reservation()
        expect(title).to_have_css('font-size', '37px')
        page.locator('[data-reservation-placement=page]').click()
        expect(page.frame_locator('#preview').locator('#consultation .consultation-copy h2')).to_have_css('font-size', '37px')
        page.locator('[data-device=mobile-fixed]').click()
        fixed = page.frame_locator('#preview').locator('#consultation .consultation-copy h2')
        expect(fixed).not_to_have_css('font-size', '37px')
        page.locator('[data-workspace=manage]').click()
        page.locator('#history-list').select_option(checkpoint['id'])
        page.once('dialog', lambda dialog: dialog.accept())
        page.locator('#restore-editor').click()
        expect(page.locator('#manage-status')).to_have_text('복원 완료')
        assert editor.read(folder) == original and manager.records(folder)[-1]['action'] == 'restore'
        page.reload()
        title = open_reservation()
        expect(title).to_have_css('font-size', baseline_font)
        browser.close()
    print('PASS 방문예약 편집, 레이아웃별 저장, 페이지 이동, 새로고침과 이력 복원')


def verify_viewport(browser, port, width, device):
    page = browser.new_page(viewport={'width': width, 'height': 950})
    page.route(re.compile(r'^https?://(?!127\.0\.0\.1:)'), lambda route: route.abort())
    page.goto(f'http://127.0.0.1:{port}/', wait_until='domcontentloaded')
    selector = '[data-responsive-preview]' if width == 390 and device == 'desktop-expanded' else f'[data-device="{device}"]'
    page.locator(selector).click()
    catalog = page.evaluate('window.SKELETONS.map(({id, batch}) => ({id, batch}))')
    for entry in catalog:
        id = entry['id']
        page.evaluate('(id) => openShared(id)', id)
        frame = page.frame_locator('#preview')
        section = frame.locator(f'[data-skeleton="{id}"]')
        section.wait_for(state='visible')
        frame.locator('#editor-overrides').wait_for(state='attached')
        require(section.evaluate('node => node.ownerDocument.defaultView.innerWidth') == width,
                f'{width}px {id}: 개별 미리보기 너비가 다릅니다.')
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
