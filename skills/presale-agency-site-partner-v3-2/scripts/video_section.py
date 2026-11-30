"""Shared video input and player markup for the site generator and visual editor."""
from html import escape
from pathlib import Path
import re
from urllib.parse import parse_qs, urlencode, urlsplit

SLOT = 's-video'
DEFAULT = 'video-default'
BACKGROUND = 'video-background'
TYPES = (DEFAULT, BACKGROUND)
SCRIPT = 'js/video-section.js'
OUTPUT_FILE = 'media/home-video.mp4'
MAX_BYTES = 20_000_000
ASPECTS = ('16:9', '4:3', '1:1', '9:16', '21:9')
YOUTUBE = {'youtube.com', 'www.youtube.com', 'm.youtube.com'}
YOUTUBE_EMBED = {'youtube-nocookie.com', 'www.youtube-nocookie.com'}
VIMEO = {'vimeo.com', 'www.vimeo.com'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def embed_source(url, aspect=None):
    message = '임베드 가능한 YouTube 또는 Vimeo 동영상 주소를 입력하세요.'
    require(isinstance(url, str) and 0 < len(url) <= 2048 and
            not re.search(r'[\s\\\x00-\x1f]', url), message)
    parsed = urlsplit(url)
    host = parsed.hostname
    require(parsed.scheme == 'https' and parsed.netloc.lower() == host, message)
    query = parse_qs(parsed.query, max_num_fields=40)
    path = parsed.path.rstrip('/')
    shorts = False
    video_id = ''
    if host in YOUTUBE | YOUTUBE_EMBED | {'youtu.be'}:
        if host in YOUTUBE and path == '/watch':
            video_id = query.get('v', [''])[0]
        elif host == 'youtu.be':
            video_id = path.removeprefix('/')
        else:
            match = re.fullmatch(r'/(embed|shorts|live)/([\w-]+)', path)
            if match:
                shorts = match[1] == 'shorts'
                video_id = match[2]
        require(re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id), message)
        player = f'https://www.youtube-nocookie.com/embed/{video_id}'
        provider = 'youtube'
        options = dict(autoplay=1, mute=1, playsinline=1, loop=1, playlist=video_id,
                       controls=0, disablekb=1, fs=0, rel=0, iv_load_policy=3)
    else:
        require(host in VIMEO | {'player.vimeo.com'}, message)
        pattern = r'/video/([0-9]+)' if host == 'player.vimeo.com' else r'/([0-9]+)(?:/([A-Za-z0-9]+))?'
        match = re.fullmatch(pattern, path)
        require(match, message)
        require(len(match[1]) <= 20, message)
        privacy_hash = query.get('h', [''])[0] or (match.lastindex == 2 and match[2]) or ''
        require(not privacy_hash or re.fullmatch(r'[A-Za-z0-9]{1,64}', privacy_hash), message)
        player = 'https://player.vimeo.com/video/' + match[1]
        provider = 'vimeo'
        options = {'h': privacy_hash} if privacy_hash else {}
        options.update(background=1, autoplay=1, muted=1, playsinline=1, loop=1,
                       controls=0, keyboard=0, autopause=0, fullscreen=0, pip=0,
                       title=0, byline=0, portrait=0, badge=0, airplay=0, chromecast=0)
    ratio = aspect if aspect is not None else ('9:16' if shorts else '16:9')
    require(ratio in ASPECTS, '동영상 원본 비율을 확인하세요.')
    return provider, player + '?' + urlencode(options), ratio


def validate_config(data):
    if 'home_video' not in data:
        return
    video = data['home_video']
    require(isinstance(video, dict) and set(video) <= {'path', 'url', 'aspect', 'title', 'source', 'notice'},
            'home_video 형식을 확인하세요.')
    require(('path' in video) != ('url' in video), 'home_video에는 MP4 경로 또는 동영상 주소 하나를 지정하세요.')
    title = video.get('title', '현장 동영상')
    require(isinstance(title, str) and 0 < len(title.strip()) <= 120 and '@@' not in title,
            '동영상 제목은 120자 이하로 입력하세요.')
    if 'notice' in video:
        notice = video['notice']
        require(isinstance(notice, str) and 0 < len(notice.strip()) <= 180 and not notice.lstrip().startswith('※') and '@@' not in notice,
                '동영상 고지는 ※ 기호 없이 180자 이하로 입력하세요.')
    require(isinstance(video.get('source'), str) and video['source'] in data['sources'],
            '동영상 출처를 sources에 등록하세요.')
    if 'url' in video:
        provider, _, _ = embed_source(video['url'], video.get('aspect'))
        require(data.get('delivery', {}).get('target') != 'leadyo-upload' or provider != 'vimeo',
                '리드요 업로드용 동영상에는 YouTube 주소 또는 MP4 파일을 사용하세요. Vimeo는 로컬 시안에서 지원합니다.')
    else:
        require(isinstance(video['path'], str) and Path(video['path']).suffix.lower() == '.mp4',
                '프로젝트 폴더 안의 MP4 파일 경로를 지정하세요.')
        require('aspect' not in video, 'MP4는 재생 시 원본 비율을 사용합니다.')


def check_mp4(body):
    require(0 < len(body) <= MAX_BYTES, '20MB 이하의 MP4 파일을 선택하세요.')
    # ISO Base Media File Format normally starts with the file-type box.
    require(body[4:8] == b'ftyp' and 16 <= int.from_bytes(body[:4], 'big') < len(body),
            'MP4 형식의 동영상 파일을 선택하세요.')


def sample_file_name(name):
    require(isinstance(name, str) and 0 < len(name) <= 240 and
            not re.search(r'[/\\\x00-\x1f]', name) and name.lower().endswith('.mp4'),
            'MP4 파일 이름을 확인하세요.')


def validate_sample(sample):
    require(isinstance(sample, dict), '동영상 샘플 형식을 확인하세요.')
    if 'url' in sample:
        require(set(sample) <= {'url', 'aspect'}, '동영상 주소 설정을 확인하세요.')
        embed_source(sample['url'], sample.get('aspect'))
    else:
        require(set(sample) == {'file', 'name'} and isinstance(sample['file'], str)
                and re.fullmatch(r'[0-9a-f]{64}', sample['file']), '동영상 파일을 다시 선택하세요.')
        sample_file_name(sample['name'])


def sample_media_path(folder, file_id):
    require(isinstance(file_id, str) and re.fullmatch(r'[0-9a-f]{64}', file_id),
            '동영상 파일 식별자를 확인하세요.')
    return folder / 'sample-media' / (file_id + '.mp4')


def player_markup(config, mp4_src=OUTPUT_FILE):
    title = escape(config.get('title', '현장 동영상'), quote=True)
    if 'url' in config:
        provider, url, ratio = embed_source(config['url'], config.get('aspect'))
        iframe = (
            f'<iframe class="video-embed-frame video-embed-frame--{provider}" '
            f'data-video-aspect="{ratio}" src="{escape(url, quote=True)}" title="{title}" '
            'allow="autoplay; encrypted-media" '
            'referrerpolicy="strict-origin-when-cross-origin" tabindex="-1" aria-hidden="true">'
            '</iframe>'
        )
        # YouTube permits autoplay after more than half of the player is visible.
        return f'<template class="video-embed">{iframe}</template>' if provider == 'youtube' else iframe
    return (
        f'<video class="video-native" src="{escape(mp4_src, quote=True)}" aria-label="{title}" '
        'autoplay muted playsinline loop disablepictureinpicture disableremoteplayback></video>'
    )
