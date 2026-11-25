"""Evidence-backed project theme, applied after skeletons without modifying editor assets."""
import re
from bs4 import BeautifulSoup

HEX = re.compile(r'#[0-9a-fA-F]{6}')

def require(ok, message):
    if not ok:
        raise ValueError('Brand: ' + message)

def contrast(a, b):
    def lum(c):
        channels = [int(c[i:i+2],16)/255 for i in (1,3,5)]
        return sum((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)*w for v,w in zip(channels,(.2126,.7152,.0722)))
    a,b=sorted((lum(a),lum(b)))
    return (b+.05)/(a+.05)

def validate(data):
    theme=data.get('brand_design')
    require(theme is not None or not data.get('production'), 'production requires brand_design; collect official evidence first')
    if theme is None:
        return
    require(isinstance(theme,dict), 'brand_design must be an object')
    for key in ('primary','text','surface','on_surface'):
        require(isinstance(theme.get(key),str) and HEX.fullmatch(theme[key]), 'invalid '+key)
    evidence=theme.get('evidence')
    require(isinstance(evidence,list) and evidence, 'missing evidence')
    for item in evidence:
        require(isinstance(item,dict) and item.get('source') in data['sources'], 'unknown evidence source')
        require(item.get('method') in ('css','pdf','logo','user'), 'invalid evidence method')
        require(isinstance(item.get('locator'),str) and item['locator'].strip(), 'missing CSS selector / PDF page / logo location')
        require(isinstance(item.get('color'),str) and HEX.fullmatch(item['color']), 'invalid evidence color')
    require(theme['primary'].lower() in {e['color'].lower() for e in evidence}, 'primary must match collected evidence')
    for key in ('text','surface','action'):
        require(isinstance(theme.get('decisions',{}).get(key),str) and theme['decisions'][key].strip(), 'record decision for '+key)
    require(contrast(theme['text'],'#FFFFFF')>=4.5, 'text on white contrast below 4.5')
    require(contrast(theme['text'],theme['surface'])>=4.5, 'text on surface contrast below 4.5')
    require(contrast(theme['on_surface'],theme['surface'])>=4.5, 'surface text contrast below 4.5')

# Theme roles are deliberately narrower than all headings/body text. Hero, photos,
# notices and fixed footer colors retain their own contrast rules.
ROLES={
 'label': '#main .section-eyebrow, #main .complex-section-label, #main .community-section-label, #main .community-chapter-label, #main .premium-label, #main .event-eyebrow, #main .faq-number, #main .zone-heading > span',
 'emphasis': '#main .sales-benefits h3, #main .condition-spotlight h3, #main .premium-stat, #main .source-gallery-stat, #main .unit-key strong, #main .count-list h3',
 'surface': '#main .condition-spotlight article',
 'benefit-card': '#main .sales-benefits article',
}

def apply(files,data):
    theme=data.get('brand_design')
    if theme is None:
        return
    css=':root{--brand-primary:%s;--brand-text:%s;--brand-surface:%s;--brand-on-surface:%s;}\n' % tuple(theme[k] for k in ('primary','text','surface','on_surface'))
    # Higher specificity affects only opt-in role nodes in generated sites.
    selector='html body[data-layout] #main [data-brand-role="%s"]'
    for role in ('label','emphasis'):
        color='var(--benefit-emphasis-color,var(--brand-text))' if role=='emphasis' else 'var(--brand-text)'
        css+=(selector%role)+f'{{color:{color}!important;}}\n'
    css+=(selector%'surface')+'{background-color:var(--brand-surface)!important;color:var(--brand-on-surface)!important;border-top-color:var(--brand-primary)!important;}\n'
    css+=(selector%'benefit-card')+'{background-color:var(--benefit-card-bg,#fff)!important;border-top-color:var(--benefit-card-line,var(--brand-primary))!important;}\n'
    css+='html body[data-layout] #main .pattern-heading{border-top-color:var(--brand-primary);}\n'
    files['css/project-brand.css']=('@layer property-brand {\n'+css+'}\n').encode()
    upload = data.get('delivery', {}).get('target') == 'leadyo-upload'
    if upload:
        from upload_contract import adapt_css
        files['css/project-brand.css'] = adapt_css(files['css/project-brand.css'].decode()).encode()
        files['css/brand-layer-order.css'] = b'@layer property-brand;\n'
    for name in list(files):
        if not name.endswith('.html'):
            continue
        soup=BeautifulSoup(files[name].decode(),'html.parser')
        if not soup.head or not soup.body:
            continue
        for role,selectors in ROLES.items():
            for node in soup.select(selectors):
                # Inverse legacy panels are left to their own theme.
                if node.find_parent(class_='community-zone'):
                    continue
                node['data-brand-role']=role
                if role in ('label','emphasis'):
                    for child in node.select('strong,b,span'):
                        child['data-brand-role']=role
        for old in soup.select('link[href="css/project-brand.css"],link[href="css/brand-layer-order.css"],style[data-brand-layer]'):
            old.decompose()
        if upload:
            order = soup.new_tag('link', rel='stylesheet', href='css/brand-layer-order.css')
        else:
            order = soup.new_tag('style', attrs={'data-brand-layer': ''})
            order.string = '@layer property-brand;'
        soup.head.insert(0, order)
        soup.head.append(soup.new_tag('link',rel='stylesheet',href='css/project-brand.css'))
        files[name]=str(soup).encode()
