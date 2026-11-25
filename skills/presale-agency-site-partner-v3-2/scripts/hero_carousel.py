"""Build responsive background slides and their shared navigation."""
DOTS = 'hero-carousel-dots'
THUMBNAILS = 'hero-carousel-thumbnails'
TYPES = {DOTS, THUMBNAILS}
SCRIPT = 'js/hero-carousel.js'
DEFAULT_INTERVAL = 5000


def validate(data, config, selected):
    if selected not in TYPES:
        if 'slides' in config or 'carousel_interval_ms' in config:
            raise ValueError('Home hero slides require a carousel skeleton')
        return
    slides = config.get('slides')
    if not isinstance(slides, list) or not 2 <= len(slides) <= 5:
        raise ValueError('Home hero carousel requires 2–5 slides')
    if {'desktop_asset', 'mobile_asset', 'day_night'} & config.keys():
        raise ValueError('Configure carousel artwork per slide')
    for slide in slides:
        if not isinstance(slide, dict) or set(slide) - {'desktop_asset', 'mobile_asset', 'alt'}:
            raise ValueError('Invalid home hero carousel slide fields')
        for device in ('desktop_asset', 'mobile_asset'):
            if device == 'desktop_asset' or device in slide:
                asset = slide.get(device)
                if not isinstance(asset, str) or asset not in data['assets']:
                    raise ValueError('Unknown hero carousel asset: ' + str(asset))
        if 'alt' in slide:
            label = slide['alt']
            if not isinstance(label, str) or not 0 < len(label.strip()) <= 120 or '@@' in label:
                raise ValueError('Hero carousel slide alt needs 1–120 characters')
    interval = config.get('carousel_interval_ms', DEFAULT_INTERVAL)
    if type(interval) is not int or not 3000 <= interval <= 20000:
        raise ValueError('Hero carousel interval must be 3000–20000 milliseconds')


def uses_mobile_artwork(config):
    slides = config.get('slides', ())
    return isinstance(slides, list) and any(isinstance(slide, dict) and 'mobile_asset' in slide for slide in slides)


def fill(soup, hero, data, config, selected):
    slides = config['slides']
    hero['data-hero-carousel'] = selected
    hero['data-hero-interval'] = str(config.get('carousel_interval_ms', DEFAULT_INTERVAL))
    background = hero.select_one('.hero-bg')
    choices = hero.select_one('.hero-carousel-choices')
    mobile = 'all' if data.get('layout', 'mobile-fixed') == 'mobile-fixed' else f'(max-width: {config.get("mobile_breakpoint", 1000)}px)'

    for index, slide in enumerate(slides):
        alt = slide.get('alt', f'{data["identity"]["name"]} 장면 {index + 1}')
        desktop_src = '@@A:' + slide['desktop_asset'] + '@@'
        layer = soup.new_tag('div', attrs={'class': 'hero-carousel-slide', 'data-hero-slide': index, 'aria-hidden': str(index != 0).lower()})
        picture = soup.new_tag('picture')
        if 'mobile_asset' in slide:
            srcset = '@@A:' + slide['mobile_asset'] + '@@'
            picture.append(soup.new_tag('source', media=mobile, srcset=srcset))
        image = soup.new_tag('img', src=desktop_src, alt=alt, loading='eager' if index == 0 else 'lazy', draggable='false')
        if index == 0:
            layer['data-active'] = ''
            image['fetchpriority'] = 'high'
        picture.append(image)
        layer.append(picture)
        background.append(layer)

        button = soup.new_tag('button', type='button', attrs={
            'class': 'hero-carousel-choice', 'data-hero-slide-to': index,
            'aria-label': f'{index + 1}번 장면 · {alt}',
        })
        if index == 0:
            button['aria-current'] = 'true'
        button.append(soup.new_tag('span', attrs={'class': 'hero-carousel-dot', 'aria-hidden': 'true'}))
        if selected == THUMBNAILS and data.get('layout') == 'desktop-expanded':
            button.append(soup.new_tag('img', attrs={
                'class': 'hero-carousel-thumbnail', 'src': desktop_src,
                'loading': 'lazy', 'decoding': 'async', 'alt': '', 'draggable': 'false',
            }))
        choices.append(button)
    soup.head.append(soup.new_tag('script', src=SCRIPT, defer=''))
