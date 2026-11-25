"""Optional home-hero artwork, card emphasis and motion."""
import hero_carousel

HERO_AERIAL_NOTICE = '※ 본 조감도는 소비자의 이해를 돕기 위해 제작된 것으로 실제와 다를 수 있습니다.'

FIELDS = {
    'desktop_asset', 'mobile_asset', 'mobile_breakpoint', 'title_lines',
    'background_entry', 'card_entry', 'highlight', 'badge_size', 'badge_side', 'day_night',
    'slides', 'carousel_interval_ms', 'show_benefit_cards', 'copy_in_artwork',
}
DAY_NIGHT_TYPE = 'hero-day-night'
CARD_TYPES = {'hero-expanded', 'hero-vertical-cards', DAY_NIGHT_TYPE}
HIGHLIGHTS = ('static', 'shine', 'sparkle', 'shine-and-sparkle')
STYLESHEET = 'css/home-hero.css'
DAY_NIGHT_CSS = 'css/hero-day-night.css'
DAY_NIGHT_SCRIPT = 'js/hero-time.js'
DAY_NIGHT_BUTTON = """
<button type="button" class="hero-time-toggle" aria-label="야간 조감도로 전환" hidden>
  <span class="hero-time-toggle-state" aria-hidden="true">
    <svg class="hero-time-icon-day" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" focusable="false">
      <circle cx="12" cy="12" r="4"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M4.93 4.93l2.12 2.12m9.9 9.9 2.12 2.12M19.07 4.93l-2.12 2.12m-9.9 9.9-2.12 2.12"/>
    </svg>
    <svg class="hero-time-icon-night" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" focusable="false">
      <path d="M20.9 13.35A9 9 0 1 1 10.65 3.1a7 7 0 0 0 10.25 10.25Z"/>
    </svg>
  </span>
</button>
"""


def validate_day_night(data, config, selected):
    if 'day_night' not in config and selected != DAY_NIGHT_TYPE:
        return
    settings = config.get('day_night')
    if selected != DAY_NIGHT_TYPE:
        raise ValueError('home_hero.day_night requires the hero-day-night skeleton')
    if not isinstance(settings, dict) or settings.keys() - {
        'desktop_asset', 'mobile_asset', 'start_hour', 'end_hour', 'sunlight', 'meteors',
    }:
        raise ValueError('Invalid home_hero.day_night fields')
    if ('mobile_asset' in config) != ('mobile_asset' in settings):
        raise ValueError('Use paired daytime and nighttime mobile hero assets')
    for key in ('desktop_asset', 'mobile_asset'):
        if key == 'desktop_asset' or key in settings:
            asset = settings.get(key)
            if not isinstance(asset, str) or asset not in data['assets']:
                raise ValueError('Unknown night hero asset: ' + key)
    start, end = settings.get('start_hour', 18), settings.get('end_hour', 6)
    if not all(type(hour) is int and 0 <= hour <= 23 for hour in (start, end)) or start == end:
        raise ValueError('Nighttime start and end must be distinct hours from 0 to 23')
    for key in ('sunlight', 'meteors'):
        if key in settings and type(settings[key]) is not bool:
            raise ValueError('Night hero ' + key + ' must be boolean')


def validate(data):
    from skeletons import choice

    config = data.get('home_hero', {})
    if not isinstance(config, dict) or config.keys() - FIELDS:
        raise ValueError('Invalid home_hero fields')
    for key in ('desktop_asset', 'mobile_asset'):
        if key in config and (not isinstance(config[key], str) or config[key] not in data['assets']):
            raise ValueError('Unknown home hero asset: ' + key)
    if 'mobile_breakpoint' in config:
        width = config['mobile_breakpoint']
        if ('mobile_asset' not in config and not hero_carousel.uses_mobile_artwork(config)) or type(width) is not int or not 320 <= width <= 1000:
            raise ValueError('Home hero source breakpoint requires mobile artwork and a width of 320–1000')
    if 'title_lines' in config:
        lines = config['title_lines']
        if not isinstance(lines, list) or not 1 <= len(lines) <= 3 or not all(
            isinstance(line, str) and line.strip() and '@@' not in line for line in lines
        ):
            raise ValueError('Home hero title needs one to three nonempty lines')
    for key in ('background_entry', 'card_entry', 'show_benefit_cards', 'copy_in_artwork'):
        if key in config and type(config[key]) is not bool:
            raise ValueError('Home hero ' + key + ' must be boolean')
    for key, choices in (
        ('highlight', HIGHLIGHTS),
        ('badge_size', ('small', 'medium', 'large')),
        ('badge_side', ('start', 'end')),
    ):
        if key in config and config[key] not in choices:
            raise ValueError('Invalid home hero ' + key)
    selected = choice(data, 'hero', 'index.html').get('id')
    hero_carousel.validate(data, config, selected)
    if config.get('card_entry') or any(key in config for key in ('highlight', 'badge_size', 'badge_side')):
        if selected not in CARD_TYPES:
            raise ValueError('Home hero card and badge settings require a card hero')
    validate_day_night(data, config, selected)


def fill_day_night(soup, hero, image, settings):
    from bs4 import BeautifulSoup

    hero['data-hero-night-start'] = str(settings.get('start_hour', 18))
    hero['data-hero-night-end'] = str(settings.get('end_hour', 6))
    image['data-night-src'] = '@@A:' + settings['desktop_asset'] + '@@'
    if 'mobile_asset' in settings:
        image.parent.source['data-night-srcset'] = '@@A:' + settings['mobile_asset'] + '@@'
    for name, count in (('sunlight', 3), ('meteors', 4)):
        if settings.get(name):
            layer = soup.new_tag('div', attrs={'class': 'hero-' + name, 'aria-hidden': 'true'})
            for _ in range(count):
                layer.append(soup.new_tag('span'))
            hero.select_one('.hero-bg').append(layer)
    hero.append(BeautifulSoup(DAY_NIGHT_BUTTON, 'html.parser').button)
    soup.head.append(soup.new_tag('link', rel='stylesheet', href=DAY_NIGHT_CSS))
    soup.head.append(soup.new_tag('script', src=DAY_NIGHT_SCRIPT, defer=''))


def fill(soup, data):
    from skeletons import choice

    config = data.get('home_hero', {})
    overlay = data.get('site_chrome', {}).get('hero_overlay', False)
    hero = soup.select_one('#s-top')
    if not data['identity']['english_name'].strip():
        for opening in hero.select('.hero-opening'):
            opening.decompose()
    if not config and not overlay:
        return
    image = hero.select_one('.hero-bg img')
    selected = choice(data, 'hero', 'index.html').get('id')
    if overlay:
        hero['data-hero-overlay'] = ''
    if selected in hero_carousel.TYPES:
        hero_carousel.fill(soup, hero, data, config, selected)
    if config.get('desktop_asset'):
        image['src'] = '@@A:' + config['desktop_asset'] + '@@'
    if config.get('mobile_asset'):
        picture = image.wrap(soup.new_tag('picture'))
        picture.insert(0, soup.new_tag(
            'source', media=f'(max-width: {config.get("mobile_breakpoint", 480)}px)',
            srcset='@@A:' + config['mobile_asset'] + '@@',
        ))
    if config.get('title_lines'):
        title = hero.select_one('h1.hero-title')
        title.clear()
        for i, line in enumerate(config['title_lines']):
            if i:
                title.append(soup.new_tag('br'))
            title.append(line)
    if config.get('copy_in_artwork'):
        for description in hero.select('.hero-sub'):
            description.decompose()
        title = hero.select_one('h1.hero-title')
        if title:
            title['data-hero-artwork-title'] = ''
    for key in ('background_entry', 'card_entry'):
        if config.get(key):
            hero['data-hero-' + key.replace('_', '-')] = ''
    for key in ('badge_size', 'badge_side'):
        if key in config:
            hero['data-hero-' + key.replace('_', '-')] = config[key]
    if config.get('highlight'):
        hero.select_one('.hero-sale-points > div')['data-hero-highlight'] = config['highlight']
    if config.get('day_night'):
        fill_day_night(soup, hero, image, config['day_night'])
    soup.head.append(soup.new_tag('link', rel='stylesheet', href=STYLESHEET))
