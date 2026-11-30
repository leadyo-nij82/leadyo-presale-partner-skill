"""Home video contracts and optional real MP4 playback in the editor."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from PIL import Image

import site_factory as factory
import skeletons
import video_section as video


YOUTUBE = 'https://youtu.be/M7lc1UVf-VE'
VIMEO = 'https://vimeo.com/76979871'
SOURCE = 'synthetic'


def reject(run, message):
    try:
        run()
    except ValueError as error:
        assert message in str(error), error
    else:
        raise AssertionError('Expected rejection: ' + message)


def query(url):
    return {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}


def contract_checks():
    catalog = skeletons.registry()
    assert catalog['hero-day-night']['name'] == '주야간 전환형'
    assert (factory.ROOT / 'assets/editor/thumbnails/hero-day-night.jpg').is_file()
    assert catalog[video.BACKGROUND]['status'] == 'deprecated'
    for url in (YOUTUBE, 'https://www.youtube.com/watch?v=M7lc1UVf-VE', 'https://www.youtube.com/embed/M7lc1UVf-VE'):
        provider, preview, aspect = video.embed_source(url)
        assert provider == 'youtube'
        assert urlsplit(preview).hostname == 'www.youtube-nocookie.com'
        params = query(preview)
        assert aspect == '16:9' and params['playlist'] == 'M7lc1UVf-VE'
        assert all(params[key] == '1' for key in ('autoplay','mute','playsinline','loop','disablekb'))
        assert all(params[key] == '0' for key in ('controls','fs','rel'))
    assert video.embed_source('https://www.youtube.com/shorts/M7lc1UVf-VE')[2] == '9:16'
    provider, preview, aspect = video.embed_source(VIMEO + '/aB01c', '4:3')
    assert (provider, aspect, query(preview)['h']) == ('vimeo', '4:3', 'aB01c')
    assert urlsplit(preview).query.startswith('h=aB01c&')
    assert all(query(preview)[key] == '1' for key in ('background','loop','autoplay','muted','playsinline'))
    assert all(query(preview)[key] == '0' for key in ('controls','keyboard','autopause','fullscreen','pip'))
    for bad in ('https://youtube.com.example.org/watch?v=M7lc1UVf-VE',
                'https://youtube.com@other.example/watch?v=M7lc1UVf-VE',
                'http://youtu.be/M7lc1UVf-VE', 'https://vimeo.com/channel',
                'https://example.org/clip.mp4', 'https://youtu.be/M7lc1UVf-VE%22'):
        reject(lambda: video.embed_source(bad), '동영상 주소')
    reject(lambda: video.check_mp4(b'fake video'), 'MP4 형식')
    reject(lambda: video.sample_media_path(Path('.'), '../invalid'), '식별자')

    with TemporaryDirectory() as temp:
        root = Path(temp)
        source = factory.ROOT / 'examples/second-property'
        shutil.copytree(source / 'media', root / 'media')
        sample = factory.ROOT / 'assets/editor/editor-video-sample.mp4'
        shutil.copyfile(sample, root / 'media/intro.mp4')
        Image.new('RGB', (192,192), 'navy').save(root / 'media/favicon.png')
        data = factory.read(source / 'project.json')
        data['assets']['video_favicon'] = {'path':'media/favicon.png', 'source':SOURCE}
        data.update(layout='desktop-expanded', product='basic', features={'splash':False, 'side_motion':False})
        project = root / 'project.json'

        def build():
            project.write_text(json.dumps(data))
            return factory.expected(project)[1]

        prior = build()
        assert video.SCRIPT not in prior and b'id="s-video"' not in prior['index.html']
        for product, layout in (('basic', 'desktop-expanded'), ('premium', 'mobile-fixed')):
            data.update(product=product, layout=layout,
                        delivery={'target':'leadyo-upload','favicon':'video_favicon'},
                        home_video={'path':'media/intro.mp4','source':SOURCE})
            for variant in video.TYPES:
                data['section_skeletons'] = {'video': {'id':variant, 'reason':'video regression'}}
                files = build()
                doc = BeautifulSoup(files['index.html'], 'html.parser')
                section = doc.select_one('#s-video')
                player = section.select_one('video')
                assert section.find_previous_sibling('section').get('id') == 's-summary'
                assert section['data-skeleton'] == variant and player['src'] == video.OUTPUT_FILE
                assert files[player['src']] == sample.read_bytes()
                assert {'muted','autoplay','playsinline','loop','disablepictureinpicture','disableremoteplayback'} <= player.attrs.keys()
                assert not player.has_attr('controls')
                assert not section.select('dialog, button, [role=button]')
                assert section.select_one('.video-media[inert][aria-hidden=true]')
                assert all(b'id="s-video"' not in buf for name, buf in files.items() if name.endswith('.html') and name != 'index.html')

        data['section_skeletons'] = {}
        data['home_video'] = {'url':YOUTUBE, 'source':SOURCE, 'title':'A < B'}
        assert skeletons.plan(data, root)['section_skeletons']['video']['id'] == video.DEFAULT
        files = build()
        template = BeautifulSoup(files['index.html'], 'html.parser').select_one('#s-video template')
        assert template is not None
        iframe = template.find('iframe')
        assert iframe['title'] == 'A < B' and query(iframe['src'])['mute'] == '1'
        assert iframe['allow'] == 'autoplay; encrypted-media' and iframe['tabindex'] == '-1'
        assert not iframe.has_attr('allowfullscreen') and not iframe.has_attr('data-lightbox-src')
        for key in ('width', 'height'):
            assert not iframe.has_attr(key)
        rejected = subprocess.run([sys.executable, str(factory.ROOT/'scripts/skeletons.py'), 'plan',
                                   '--project', str(project), '--set', 'video=VIDEO-TYPE-2', '--reason', 'deprecated test'],
                                  capture_output=True, text=True)
        assert rejected.returncode != 0 and '저장된 선택' in rejected.stderr
        data['home_video']['url'] = VIMEO
        reject(build, 'Vimeo는 로컬')
        data['delivery'] = {'target':'local-preview'}
        vimeo = BeautifulSoup(build()['index.html'], 'html.parser').select_one('#s-video .video-media > iframe')
        assert vimeo['src'].startswith('https://player.vimeo.com/video/76979871?')
        assert query(vimeo['src'])['background'] == '1'
        data['home_video']['path'] = 'media/intro.mp4'
        reject(build, '하나를 지정')
        data['home_video'] = {'path':'../intro.mp4','source':SOURCE}
        reject(build, 'escapes project directory')
        data['home_video'] = {'path':'media/fake.mp4','source':SOURCE}
        (root / 'media/fake.mp4').write_bytes(b'not a video')
        reject(build, 'MP4 형식')
        data.pop('home_video')
        data['section_skeletons'] = {'video':{'id':video.BACKGROUND,'reason':'missing source test'}}
        reject(build, 'requires home_video')


def editor_browser_checks(base):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        modes = (
            (1440, False, '[data-device=desktop-expanded]'),
            (390, True, '[data-responsive-preview]'),
            (390, True, '[data-device=mobile-fixed]'),
        )
        for width, touch, mode in modes:
            page = browser.new_page(viewport={'width':width,'height':900}, has_touch=touch)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(base)
            if touch:
                page.locator('#library-section-select').select_option('video')
            else:
                page.locator('#categories [data-category=video]').click()
            expect(page.locator('#variants button')).to_have_count(1)
            expect(page.locator('#variants button')).to_have_attribute('data-type-code', 'VIDEO-TYPE-1')
            page.locator('#edit-type').click()
            page.locator(mode).click()
            preview = page.frame_locator('#preview')
            stage = preview.locator('.video-stage')
            player = stage.locator('video')
            expect(player).to_be_visible()
            expect(stage).to_have_css('aspect-ratio', '16 / 9')
            assert player.evaluate("(v) => v.autoplay && v.muted && v.loop && v.playsInline && !v.controls")
            size = stage.evaluate('(e) => e.getBoundingClientRect().toJSON()')
            assert abs(size['width'] * 9 / 16 - size['height']) < 1, (width, size)
            page.wait_for_function("""() => {
                const video = document.querySelector('#preview').contentDocument.querySelector('video');
                return video && !video.paused && video.currentTime > 0;
            }""")
            activate = stage.tap if touch else stage.click
            activate(position={'x':25,'y':25})
            expect(preview.locator('#s-video dialog, #s-video [role=button]')).to_have_count(0)
            assert player.evaluate("(v) => v.muted && !v.paused && !v.controls")
            assert not errors, errors
            page.close()

        page = browser.new_page(viewport={'width':1440,'height':900})
        for pattern in ('https://www.youtube-nocookie.com/**', 'https://player.vimeo.com/**'):
            page.route(pattern, lambda route: route.fulfill(content_type='text/html', body='<p>Player fixture</p>'))
        page.goto(base)
        page.locator('#categories [data-category=video]').click()
        page.locator('#edit-type').click()
        url = page.locator('#video-url')
        expect(url).to_be_enabled()
        preview = page.frame_locator('#preview')
        stage = preview.locator('.video-stage')
        stage.evaluate("el => el.style.transform = 'translateY(2000px)'")
        url.fill(YOUTUBE)
        page.locator('#video-apply').click()
        expect(stage.locator('template.video-embed')).to_have_count(1)
        expect(stage.locator('iframe')).to_have_count(0)
        stage.evaluate("el => el.style.transform = ''")
        player = stage.locator('iframe')
        expect(player).to_be_attached()
        expect(player).to_have_attribute('tabindex', '-1')
        assert query(player.get_attribute('src'))['loop'] == '1'
        frame_geometry = player.evaluate("""iframe => {
            const panel = iframe.closest('.video-stage').getBoundingClientRect();
            const box = iframe.getBoundingClientRect();
            return [box.width, box.height, panel.width, panel.height];
        }""")
        assert frame_geometry[:2] == frame_geometry[2:] and min(frame_geometry) >= 200
        stage.evaluate("el => el.style.transform = 'translateY(2000px)'")
        url.fill(VIMEO)
        page.locator('#video-apply').click()
        expect(stage.locator('template.video-embed')).to_have_count(0)
        expect(player).to_have_class('video-embed-frame video-embed-frame--vimeo')
        assert query(player.get_attribute('src'))['background'] == '1'
        page.locator('#video-reset').click()
        expect(stage.locator('video')).to_be_attached()
        expect(player).to_have_count(0)
        page.close()
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--editor-url')
    args = parser.parse_args()
    contract_checks()
    if args.editor_url:
        editor_browser_checks(args.editor_url)
    print('PASS home video input, build and player contracts' + (' and editor PC/mobile controls' if args.editor_url else ''))
