"""Capture current library samples as thumbnails using the visual editor's saved settings."""
import argparse
import base64
import io
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

import preview_cache
from preview_contract import open_library_type, preview_server
from skeletons import ROOT, VERSION


PAIR_HEIGHTS = {
    'location-default': 1000, 'location-map': 1000,
    'landscape-default': 1090, 'landscape-grid': 1090,
    'units-default': 1070, 'units-compare': 1070,
}


def snapshot(section):
    return section.evaluate("""node => ({
        source: node.ownerDocument.URL, markup: node.outerHTML,
        css: node.ownerDocument.getElementById('editor-overrides')?.textContent || ''
    })""")


def render(page, section, selector, category, height):
    source = snapshot(section)
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.goto(source['source'], wait_until='domcontentloaded')
    box = page.evaluate("""async ({selector, markup, css, category, height}) => {
        const initial = document.querySelector(selector);
        const template = document.createElement('template');
        template.innerHTML = markup;
        initial.replaceWith(template.content);
        const section = document.querySelector(selector);
        const layer = document.createElement('style');
        layer.textContent = css;
        document.head.append(layer);
        for (const image of section.querySelectorAll('img')) image.loading = 'eager';
        await Promise.all([document.fonts.ready, ...Array.from(section.querySelectorAll('img'),
            image => image.decode().catch(() => {}))]);
        if (category === 'video') {
            const video = section.querySelector('video');
            if (video) {
                await Promise.race([new Promise(resolve => video.addEventListener('loadeddata', resolve, {once:true})),
                    new Promise(resolve => setTimeout(resolve, 1000))]);
                video.pause();
            }
        }
        const bounds = section.getBoundingClientRect();
        const footerNotice = section.querySelector('.agency-footer-notices')?.getBoundingClientRect();
        const controls = section.querySelector('.gallery-carousel-controls:not([hidden])')?.getBoundingClientRect();
        const sheet = section.matches('[data-skeleton=buildings-default]')
            ?section.querySelector('.building-full')?.getBoundingClientRect():null;
        const width = Math.floor(Math.min(bounds.width, category === 'footer' ? 650 : innerWidth));
        const trim = height ? 42 : 0;
        const visibleHeight = category === 'footer' && footerNotice
            ? footerNotice.top - bounds.top - 4
            : height || Math.max(width * (category === 'benefits' ? 1.03 : .73),
                (controls?.bottom || 0) - bounds.top + 20, (sheet?.bottom || 0) - bounds.top + 20);
        return {
            x: Math.max(0, Math.round(bounds.left)), y: Math.max(0, Math.round(bounds.top + trim)),
            width, height: Math.floor(Math.min(bounds.height - trim, visibleHeight))
        };
    }""", {'selector': selector, 'category': category, 'height': height, **source})
    png = page.screenshot(clip=box, full_page=True, animations='disabled')
    return Image.open(io.BytesIO(png)).convert('RGB')


def header_diagram(page, section, selector):
    margin = section.evaluate("""header => Math.round(header.querySelector('.hd-logo').getBoundingClientRect().left
        - header.getBoundingClientRect().left)""")
    image = render(page, section, selector, 'header', None)
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    picture = base64.b64encode(buffer.getvalue()).decode('ascii')
    page.set_viewport_size({'width': 704, 'height': 396})
    page.set_content(f"""<!doctype html><html lang="ko"><meta charset="utf-8"><style>
        * {{box-sizing:border-box}} body {{margin:0;padding:34px;color:#233645;background:#f4f7f9;
            font:700 27px system-ui,sans-serif}}
        strong {{display:block;color:#19577d;font-size:71px;line-height:1.08}} strong span {{font-size:30px}}
        figure {{margin:24px 0 0;border:1px solid #cbd7df;border-radius:9px;height:164px;position:relative;
            overflow:hidden;background:#fafcfd}} img {{display:block;width:100%}}
        i {{position:absolute;inset-block:0;width:{margin / 14.4}%;background:#3298d54d}}
        i:first-of-type {{left:0;border-right:2px solid #3298d5}}
        i:last-of-type {{right:0;border-left:2px solid #3298d5}}
        figcaption {{position:absolute;bottom:26px;inset-inline:0;text-align:center;font-size:19px}}
        </style>좌우 여백<strong>{margin}<span>px</span></strong>
        <figure><img src="data:image/png;base64,{picture}" alt=""><i></i><i></i><figcaption>헤더 콘텐츠</figcaption></figure>""")
    return Image.open(io.BytesIO(page.screenshot())).convert('RGB')


def capture(editor, page, item):
    ident, category = item['id'], item['category']
    editor.locator('#brand-home').click()
    open_library_type(editor, item['code'])
    iframe = '#detail-frame' if category == 'page-hero' else '#preview'
    selector = f'[data-skeleton="{ident}"]'
    editor.wait_for_function("""([iframe, selector, detail]) => {
        const frame = document.querySelector(iframe);
        const doc = frame.contentDocument;
        return doc?.documentElement?.clientWidth === 1440 && !!doc.querySelector(selector) &&
            (detail ? frame.style.visibility !== 'hidden' : !!doc.getElementById('editor-overrides')?.sheet);
    }""", arg=[iframe, selector, category == 'page-hero'])
    section = editor.frame_locator(iframe).locator(selector)
    if category == 'header':
        return header_diagram(page, section, selector)
    if ident == 'hero-day-night':
        if editor.locator('#editing').is_checked():
            editor.locator('#editing').uncheck()
        toggle = section.locator('.hero-time-toggle')
        if section.evaluate("hero => hero.classList.contains('is-night-hero')"):
            toggle.click()
        day = render(page, section, selector, category, None)
        toggle.click()
        night = render(page, section, selector, category, None)
        split = day.width // 2
        day.paste(night.crop((split, 0, day.width, day.height)), (split, 0))
        return day
    if category == 'faq':
        section.locator('details').first.evaluate('node => { node.open = true; }')
    height = PAIR_HEIGHTS.get(ident)
    image = render(page, section, selector, category, height)
    if height:
        background = '#f4f7f6' if category == 'landscape' else '#ffffff'
        canvas = Image.new('RGB', (image.width, height), background)
        canvas.paste(image, (0, 0))
        return canvas
    return image


def recapture(preview, selection):
    result = {}
    with preview_server(preview) as port, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            context = browser.new_context(viewport={'width': 1720, 'height': 1100}, reduced_motion='reduce')
            context.route(r'**/*', lambda route: route.continue_()
                          if route.request.url.startswith(f'http://127.0.0.1:{port}/') else route.abort())
            editor, page = context.new_page(), context.new_page()
            editor.goto(f'http://127.0.0.1:{port}/')
            catalog = editor.evaluate("""[...window.SKELETONS,
                ...window.PAGE_HERO_TYPES.map(item => ({...item, category:'page-hero'}))]""")
            chosen = [row for row in catalog if not selection or {row['id'], row['code']} & selection]
            unknown = selection - {key for row in chosen for key in (row['id'], row['code'])}
            if unknown:
                raise ValueError('표시 중인 유형 ID 또는 코드를 사용하세요: ' + ', '.join(sorted(unknown)))
            for item in chosen:
                image = capture(editor, page, item)
                image.thumbnail((720, 720), Image.Resampling.LANCZOS)
                buffer = io.BytesIO()
                image.save(buffer, 'JPEG', quality=90, optimize=True, subsampling=0)
                result[item['id'] + '.jpg'] = buffer.getvalue()
                print('캡처 완료', item['code'], flush=True)
        finally:
            browser.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview', type=Path, help='Reuse a current editor preview')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--type', action='append', default=[], help='Visible type ID or code, repeatable')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='leadyo-thumbnail-') as staging:
        preview = args.preview
        if preview is None or not preview_cache.is_current(preview, ROOT, VERSION):
            preview = Path(staging) / 'preview'
            subprocess.run([sys.executable, str(ROOT / 'scripts/build_editor_preview.py'),
                            '--out', str(preview)], check=True)
        files = recapture(preview, set(args.type))
    args.out.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (args.out / name).write_bytes(content)
    print(f'썸네일 {len(files)}개 저장 · {args.out.resolve()}')


if __name__ == '__main__':
    main()
