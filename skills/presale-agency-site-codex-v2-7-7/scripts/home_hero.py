"""Optional home-hero artwork, card emphasis and motion."""

FIELDS = {
    'desktop_asset', 'mobile_asset', 'mobile_breakpoint', 'title_lines',
    'background_entry', 'card_entry', 'highlight', 'badge_size', 'badge_side',
}
CARD_TYPES = {'hero-expanded', 'hero-vertical-cards'}
HIGHLIGHTS = ('static', 'shine', 'sparkle', 'shine-and-sparkle')
STYLESHEET = 'css/home-hero.css'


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
        if 'mobile_asset' not in config or type(width) is not int or not 320 <= width <= 1000:
            raise ValueError('Home hero source breakpoint requires mobile artwork and a width of 320–1000')
    if 'title_lines' in config:
        lines = config['title_lines']
        if not isinstance(lines, list) or not 1 <= len(lines) <= 3 or not all(
            isinstance(line, str) and line.strip() and '@@' not in line for line in lines
        ):
            raise ValueError('Home hero title needs one to three nonempty lines')
    for key in ('background_entry', 'card_entry'):
        if key in config and type(config[key]) is not bool:
            raise ValueError('Home hero ' + key + ' must be boolean')
    for key, choices in (
        ('highlight', HIGHLIGHTS),
        ('badge_size', ('small', 'medium', 'large')),
        ('badge_side', ('start', 'end')),
    ):
        if key in config and config[key] not in choices:
            raise ValueError('Invalid home hero ' + key)
    if config.get('card_entry') or any(key in config for key in ('highlight', 'badge_size', 'badge_side')):
        if choice(data, 'hero', 'index.html').get('id') not in CARD_TYPES:
            raise ValueError('Home hero card and badge settings require an expanded or vertical-card hero')


def fill(soup, data):
    config = data.get('home_hero', {})
    overlay = data.get('site_chrome', {}).get('hero_overlay', False)
    if not config and not overlay:
        return
    hero = soup.select_one('#s-top')
    image = hero.select_one('.hero-bg img')
    if overlay:
        hero['data-hero-overlay'] = ''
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
    for key in ('background_entry', 'card_entry'):
        if config.get(key):
            hero['data-hero-' + key.replace('_', '-')] = ''
    for key in ('badge_size', 'badge_side'):
        if key in config:
            hero['data-hero-' + key.replace('_', '-')] = config[key]
    if config.get('highlight'):
        hero.select_one('.hero-sale-points > div')['data-hero-highlight'] = config['highlight']
    soup.head.append(soup.new_tag('link', rel='stylesheet', href=STYLESHEET))
