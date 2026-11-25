"""Home video contracts and optional real MP4 playback in the editor."""
import argparse
import json
import shutil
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
    for url in (YOUTUBE, 'https://www.youtube.com/watch?v=M7lc1UVf-VE', 'https://www.youtube.com/embed/M7lc1UVf-VE'):
        preview, audible, aspect = video.embed_urls(url, False)
        assert urlsplit(preview).hostname == 'www.youtube-nocookie.com'
        assert (aspect, query(preview)['mute'], query(audible)['mute']) == ('16:9', '1', '0')
        assert query(preview)['autoplay'] == query(audible)['autoplay'] == '1'
    assert video.embed_urls('https://www.youtube.com/shorts/M7lc1UVf-VE', True)[2] == '9:16'
    preview, audible, aspect = video.embed_urls(VIMEO + '/aB01c', True, '4:3')
    assert (aspect, query(preview)['muted'], query(audible)['muted']) == ('4:3', '1', '0')
    assert query(preview)['h'] == query(audible)['h'] == 'aB01c'
    assert query(preview)['loop'] == '1'
    for bad in ('https://youtube.com.example.org/watch?v=M7lc1UVf-VE',
                'https://youtube.com@other.example/watch?v=M7lc1UVf-VE',
                'http://youtu.be/M7lc1UVf-VE', 'https://vimeo.com/channel',
                'https://example.org/clip.mp4', 'https://youtu.be/M7lc1UVf-VE%22'):
        reject(lambda: video.embed_urls(bad, False), '동영상 주소')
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
                assert {'muted','autoplay','playsinline'} <= player.attrs.keys()
                assert player.has_attr('loop') == (variant == video.BACKGROUND)
                assert bool(section.select_one('.video-lightbox')) == (variant == video.DEFAULT)
                assert all(b'id="s-video"' not in buf for name, buf in files.items() if name.endswith('.html') and name != 'index.html')

        data['section_skeletons'] = {}
        data['home_video'] = {'url':YOUTUBE, 'source':SOURCE, 'title':'A < B'}
        assert skeletons.plan(data, root)['section_skeletons']['video']['id'] == video.DEFAULT
        files = build()
        template = BeautifulSoup(files['index.html'], 'html.parser').select_one('#s-video template')
        assert template is not None
        iframe = template.find('iframe')
        assert iframe['title'] == 'A < B' and query(iframe['data-lightbox-src'])['mute'] == '0'
        data['home_video']['url'] = VIMEO
        reject(build, 'Vimeo는 로컬')
        data['delivery'] = {'target':'local-preview'}
        assert b'https://player.vimeo.com/video/76979871?' in build()['index.html']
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
        for width, touch in ((1440, False), (390, True)):
            page = browser.new_page(viewport={'width':width,'height':900}, has_touch=touch)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(base)
            page.locator('#categories').get_by_role('button', name='동영상').click()
            if touch:
                page.get_by_role('button', name='모바일 390').click()
            preview = page.frame_locator('#preview')
            stage = preview.get_by_role('button', name='동영상 크게 재생하고 소리 켜기')
            modal = preview.get_by_role('dialog', name='동영상 크게 보기')
            player = stage.locator('video')
            expect(player).to_be_visible()
            expect(stage).to_have_css('aspect-ratio', '16 / 9')
            assert player.evaluate("(v) => v.autoplay && v.muted && v.playsInline")
            size = stage.evaluate('(e) => e.getBoundingClientRect().toJSON()')
            assert abs(size['width'] * 9 / 16 - size['height']) < 1, (width, size)
            activate = stage.tap if touch else stage.click
            activate()
            expect(modal).to_be_visible()
            assert modal.locator('video').evaluate('(v) => v.volume === 1 && !v.muted && !v.paused && v.controls')
            modal.get_by_role('button', name='동영상 닫기').click()
            expect(modal).not_to_be_visible()
            activate()
            expect(modal).to_be_visible()
            backdrop = modal.bounding_box()
            position = (backdrop['x'] + 12, backdrop['y'] + 18)
            if touch:
                page.touchscreen.tap(*position)
            else:
                page.mouse.click(*position)
            expect(modal).not_to_be_visible()
            expect(stage).to_be_focused()
            assert player.evaluate('(v) => v.muted')
            page.get_by_role('button', name='동영상 배경 채움').click()
            area = preview.locator('.video-stage')
            expect(area).to_have_css('aspect-ratio', '4 / 3' if touch else 'auto')
            expect(area).to_have_css('height', '292.5px' if touch else '600px')
            assert area.evaluate('(e) => e.clientHeight') == (293 if touch else 600)
            assert area.locator('video').evaluate("(v) => v.muted && v.loop && getComputedStyle(v).objectFit === 'cover'")
            assert not errors, errors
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
