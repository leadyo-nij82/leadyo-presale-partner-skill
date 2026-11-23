"""Verify that the library's shared sections use the current canonical previews."""
import functools
import http.server
import re
import secrets
import threading
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

from build_detail_preview import SHARED
from layout_contract import ORDER
from page_hero import TYPES
from skeletons import CATEGORIES


DEVICES = ((1440, 'desktop-expanded'), (390, 'mobile-fixed'))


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
    print(f'PASS 공통 홈 {totals[0]}개 섹션, 프리미엄 상세 {totals[1]}개 공통 섹션 구조 일치')


def canonical_categories(definitions):
    return {definition['category'] for definition in definitions.values()} - {'page-hero'}


def verify_browser(preview):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise ValueError('ZIP 브라우저 검증에 Playwright가 필요합니다. 편집기 실행 환경에서 python -m pip install playwright 및 python -m playwright install chromium을 실행하세요.') from error
    from editor_server import Handler

    handler = functools.partial(Handler, directory=str(preview))
    class PreviewServer(http.server.ThreadingHTTPServer):
        request_queue_size = 64

        def handle_error(self, request, address):
            # Rapid iframe navigation cancels some in-flight asset requests.
            import sys
            if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):
                super().handle_error(request, address)

    with PreviewServer(('127.0.0.1', 0), handler) as server:
        server.token = secrets.token_urlsafe(32)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                for width, device in DEVICES:
                    verify_viewport(browser, server.server_port, width, device)
                browser.close()
        finally:
            server.shutdown()
            worker.join()


def verify_viewport(browser, port, width, device):
    page = browser.new_page(viewport={'width': width, 'height': 950})
    page.route(re.compile(r'^https?://(?!127\.0\.0\.1:)'), lambda route: route.abort())
    page.goto(f'http://127.0.0.1:{port}/', wait_until='domcontentloaded')
    page.locator(f'[data-device="{device}"]').click()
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
    page.locator('[data-workspace="pages"]').click()
    pages = {'home': ('s-premium', 's-siteplan', 's-landscape', 's-building', 's-community'),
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
    page.close()
    print(f'PASS Chromium {width}px 개별 미리보기 {len(catalog)}개, 공통 홈 및 프리미엄 상세 {len(pages)}개')
