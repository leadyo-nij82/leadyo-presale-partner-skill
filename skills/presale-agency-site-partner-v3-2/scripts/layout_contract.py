"""v2.4 shared layout, ordered home, source-aware omissions and form locations."""
import copy, html, re
import gallery_contract as galleries
import home_hero
import page_hero
from bs4 import BeautifulSoup
from upload_contract import adapt_css
LAYOUTS=('mobile-fixed','desktop-expanded')
ORDER=['s-top','s-sales-benefits','s-campaign-event','consultation','s-summary','s-video','s-location','s-location-2','s-premium','s-siteplan','s-landscape','s-building','s-community','s-types','s-interior','s-faq','consultation-2']
OPTIONAL={'s-location','s-location-2','s-premium','s-siteplan','s-building','s-landscape','s-community','s-interior'}
RESERVATION_COPY={'title','description','page_title','page_description'}
def require(ok,msg):
 if not ok:raise ValueError('v2.4: '+msg)
def layout(d):return d.get('layout','mobile-fixed')
def omitted(d):
 # The premium section covers the same material as the separate location cards.
 result=set(d.get('home_sections',{})) | {'s-location-2'}
 if not d.get('interior_gallery') and 's-interior' not in d.get('section_galleries',{}):result.add('s-interior')
 if 'home_video' not in d:result.add('s-video')
 if d.get('delivery',{}).get('no_form_reason'):result.update(('consultation','consultation-2'))
 return result

def validate(d):
 require(layout(d) in LAYOUTS,'unknown layout')
 presentation=d.get('presentation',{})
 require(isinstance(presentation,dict),'presentation must be an object')
 reservation=presentation.get('reservation',{})
 require(isinstance(reservation,dict) and reservation.keys()<=RESERVATION_COPY,'invalid reservation copy fields')
 require(all(isinstance(value,str) and value.strip() and '@@' not in value for value in reservation.values()),
         'reservation copy must contain plain text')
 for key in ('benefit_card_icons','units_compact'):
  if key in presentation:require(type(presentation[key]) is bool,key+' must be boolean')
 require(type(d.get('production',False)) is bool,'production must be boolean')
 require(not (layout(d)=='desktop-expanded' and d['features']['side_motion']),'desktop has no side panels; disable side_motion')
 require(set(d.get('home_sections',{}))<=OPTIONAL,'only supported optional sections may be omitted')
 require(all(isinstance(v,str) and v.strip() for v in d.get('home_sections',{}).values()),'omissions need reasons')
 for item in d.get('interior_gallery',[]):
  require(set(item)=={'asset','caption','source'} and item['asset'] in d['assets'] and item['source'] in d['sources'] and item['caption'],'interior gallery needs source, asset and caption')
 for fact in d.get('intro_facts',[]):
  require(set(fact)=={'label','value','source'} and fact['label'] and fact['value'] and fact['source'] in d['sources'],'intro facts need label/value/source')
 if d.get('production',False):
  require('layout' in d,'select layout before product')
  intake=d.get('intake',{})
  require(set(intake)=={'pdf','official_url'},'record PDF and official URL or explicit unavailability')
  for key,item in intake.items():
   require(isinstance(item,dict) and set(item)<={'source','unavailable_reason'},'invalid intake '+key)
   require(bool(item.get('source')) != bool(item.get('unavailable_reason')),'record source OR absence reason '+key)
   if item.get('source'):require(item['source'] in d['sources'],'unknown intake source')
  require(d.get('site_chrome',{}).get('consultant',{}).get('mobile'),'request consultant mobile before production')
  require(len(d.get('selling_points',[]))==3,'plan exactly three buyer benefits before production')
 points=d.get('selling_points',[])
 detail_points=d.get('benefit_points',points)
 if 'benefit_points' in d:
  require(bool(points) and isinstance(detail_points,list) and len(detail_points) in (3,6,8),'benefit_points requires hero points and exactly 3, 6, or 8 items')
 if points:
  from home_design_contract import BENEFIT_ICONS
  require(len(points)==3,'exactly three buyer benefits')
  fields={'label','headline','detail','source','excerpt','buyer_reason','conditions'}
  for point in points+detail_points:
   require(fields<=set(point)<=fields|{'icon','detail_mobile','hero_caption','hero_caption_mobile'},'invalid selling point fields')
   require(all(isinstance(point[k],str) and point[k].strip() for k in ['label','headline','detail','source','excerpt','buyer_reason']),'selling point needs text and buyer reasoning')
   if 'icon' in point:
    require(isinstance(point['icon'],str) and point['icon'] in BENEFIT_ICONS,'unknown benefit icon')
   for field in ('detail_mobile','hero_caption','hero_caption_mobile'):
    if field in point:
     require(isinstance(point[field],str) and point[field].strip(),'empty benefit text: '+field)
   require('hero_caption_mobile' not in point or 'hero_caption' in point,'mobile hero caption requires a full caption')
   require(point['source'] in d['sources'],'selling point source missing')
   require(isinstance(point['conditions'],list) and all(isinstance(c,str) and c.strip() for c in point['conditions']),'conditions must be explicit text list')
   public_copy=' '.join(point.get(field,'') for field in ('headline','detail','detail_mobile','hero_caption','hero_caption_mobile'))
   require(not re.search(r'계약금|분양가|이자|무이자|대출|전매|청약|선착순',public_copy) or point['conditions'],'financial/eligibility claims require conditions')

def excluded_pages(d):
 missing=omitted(d)
 return {p for p,ids in {'community.html':{'s-community'},'premium.html':{'s-premium'},'complex.html':{'s-siteplan','s-building','s-landscape'},'location.html':{'s-location','s-location-2'}}.items() if ids<=missing}

def template(source,d,page="index.html"):
 soup=BeautifulSoup(source,'html.parser')
 for sid in omitted(d) | ({'s-transport'} if 's-location' in omitted(d) else set()) | ({'s-smart'} if 's-premium' in omitted(d) else set()):
  for section in soup.select('#'+sid):section.decompose()
 if d.get('interior_gallery'):
  sec=soup.select_one('#s-interior')
  if sec:
   sec.clear();sec.append(BeautifulSoup('<header class="pattern-heading"><h2>인테리어</h2></header><div class="interior-suite">'+''.join('<figure class="interior-room"><a href="@@A:'+x['asset']+'@@"><img data-media-role="photo" src="@@A:'+x['asset']+'@@" alt="'+html.escape(x['caption'],quote=True)+'" loading="lazy"></a><figcaption>'+html.escape(x['caption'])+'</figcaption></figure>' for x in d['interior_gallery'])+'</div>','html.parser'))
 page_hero.fill(soup,d,page)
 if page=='index.html':home_hero.fill(soup,d)
 fill_reservation(soup,d,page)
 return str(galleries.template(soup,d,page))

def fill_reservation(soup, data, page):
 copy_values = data.get('presentation', {}).get('reservation', {})
 for header in soup.select('.leadyo-consultation > .consultation-copy'):
  for key, tag in (('title', 'h2'), ('description', 'p')):
   value = copy_values.get('page_' + key, copy_values.get(key)) if page == 'reserve.html' else copy_values.get(key)
   if value:
    header.find(tag).string = value
 if page != 'reserve.html':
  return
 address_row = soup.select_one('#s-directions .summary-facts > div')
 supplied = data.get('site_chrome', {}).get('showroom_address', '').strip()
 stored = data['content'].get('s_directions_246', '').strip()
 source = data['sources'].get(data['evidence'].get('s_directions_246'), {})
 if supplied:
  address_row.dd.string = supplied
 elif not stored or (data.get('production') and
     (stored == '가상 현장 테스트 정보' or source.get('kind') in {'synthetic', 'test-fixture'})):
  address_row.decompose()
  if data['content'].get('s_directions_244') == '※ 방문하실 견본주택 주소를 확인해 주세요.':
   soup.select_one('#s-directions .pattern-heading > p').decompose()

def apply(files,d):
 desktop=layout(d)=='desktop-expanded';upload=d.get('delivery',{}).get('target')=='leadyo-upload'
 omissions=omitted(d)
 for page in excluded_pages(d):files.pop(page,None)
 for name,buf in list(files.items()):
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf.decode(),'html.parser');soup.body['data-layout']=layout(d)
  if desktop:soup.body['class']=soup.body.get('class',[])+['desktop-expanded','home-parity']
  if d.get('presentation',{}).get('units_compact'):
   units=soup.select_one('#s-types')
   if units:units['data-units-compact']=''
  for a in soup.select('a[href]'):
   if a['href'].split('#')[0] in excluded_pages(d):a.decompose();continue
   a['href']=re.sub(r'#reserve(-2)?$',lambda m:'#consultation'+('-2' if m[1] else ''),a['href'])
   if '#' in a['href'] and a['href'].split('#')[-1] in omissions:
    if a['href'].split('#')[-1] in ('consultation','consultation-2'):
     a['href']='reserve.html#s-directions'
    else:
     a.decompose()
     continue
   if desktop and name=='index.html' and a['href'] in ['#consultation','index.html#consultation']:a['href']='#consultation-2'
   for t in a.find_all(string=True):
    if re.search(r'[↗→➜]\s*$',str(t)):t.replace_with(re.sub(r'\s*[↗→➜]\s*$','',str(t)))
  for node in soup.select('.button-arrow,.btn-arrow'):node.decompose()
  if name=='index.html':
   main=soup.select_one('main');byid={x.get('id'):x for x in main.find_all('section',recursive=False)}
   if desktop and byid.get('consultation'):byid.pop('consultation').decompose()
   require(set(byid)<=set(ORDER),'unrecognized home section '+str(set(byid)-set(ORDER)))
   for sid in ORDER:
    if sid in byid:main.append(byid[sid].extract())
  if not upload:
   for marker in soup.select('[data-leadyo-form]'):
    marker.insert_after(BeautifulSoup('<div class="form-preview" role="note" aria-label="리드요 입력폼 예정 영역"><strong>리드요 입력폼 영역</strong><p>리드요에서 방문예약 입력폼이 표시될 위치입니다.</p></div>','html.parser').div)
  if d.get('selling_points'):
   cards=soup.select('.hero-sale-points > div');articles=soup.select('#s-sales-benefits .sales-benefits article')
   for i,p in enumerate(d['selling_points']):
    if i<len(cards):cards[i].clear();cards[i].append(BeautifulSoup('<span>'+html.escape(p['label'])+'</span><strong>'+html.escape(p['headline'])+'</strong>','html.parser'))
    if i<len(articles):articles[i].clear();articles[i].append(BeautifulSoup('<span>'+html.escape(p['label'])+'</span><h3>'+html.escape(p['headline'])+'</h3><p>'+html.escape(p['detail'])+'</p>'+''.join('<p class="benefit-condition">※ '+html.escape(c.removeprefix('※ '))+'</p>' for c in p['conditions']),'html.parser'))
   # Old generic notices can contradict the new reviewed points.
   for n in soup.select('#s-sales-benefits .sale-note'):n.decompose()
  if desktop:
   nav=soup.select_one('.pc-nav');header=soup.select_one('.hd')
   if nav and header:
    desktopnav=copy.copy(nav);desktopnav['class']=['desktop-nav'];header.append(desktopnav)
   for node in soup.select('.pc-side,.pc-bg,.kakao-contact'):node.decompose()
  # All photo enlargement uses the common runtime; diagrams already have links.
  for img in soup.select('main img[data-media-role]'):
   section=img.find_parent('section');heading=section.find(['h2','h1']) if section else None
   if heading and img.get('alt') in ['대단지가 만드는 새로운 생활','정원과 함께하는 일상','두 노선의 생활권','자연을 가까이','아이를 생각한 환경','운동부터 문화와 배움까지','어린이 놀이터 CG']:img['alt']=d['identity']['name']+' '+heading.get_text(' ',strip=True)
   if not img.find_parent('a') and not img.find_parent(attrs={'data-static-gallery-image':True}):
    a=soup.new_tag('a',href=img['src']);a['class']=[c for c in img.parent.get('class',[]) if c.startswith('media-photo-')];img.wrap(a)
  soup.head.append(soup.new_tag('link',rel='stylesheet',href='css/layout-v24.css'))
  if desktop:soup.head.append(soup.new_tag('link',rel='stylesheet',href='css/desktop-v24.css'))
  files[name]=str(soup).encode()
 if not desktop:files.pop('css/desktop-v24.css',None)
 if not upload:
  s=files['js/site.js'].decode();start=s.find(" document.querySelectorAll('.reservation-form')")
  if start!=-1:files['js/site.js']=(s[:start]+s[s.index('\n})();',start):]).encode()
 # Upload builds never ship preview allocation or its styling.
 if upload:files['css/layout-v24.css']=adapt_css(files['css/layout-v24.css'].decode()).encode()

def inspect(files,d):
 soup=BeautifulSoup(files['index.html'].decode(),'html.parser');actual=[]
 for section in soup.select_one('main').find_all('section',recursive=False):
  if section.get('id')=='s-complex':actual.extend(n.get('id') for n in section.find_all('section',recursive=False))
  else:actual.append(section.get('id'))
 wanted=[s for s in ORDER if s not in omitted(d) and not(s=='consultation' and layout(d)=='desktop-expanded') and (s!='s-campaign-event' or any(e['enabled'] for e in d.get('campaign',{}).get('events',[])))]
 require(actual==wanted,'home order changed: '+str(actual))
 for name,buf in files.items():
  if not name.endswith('.html'):continue
  doc=BeautifulSoup(buf.decode(),'html.parser')
  require(doc.body.get('data-layout')==layout(d),'layout mismatch')
  require(not doc.select('form.reservation-form'),'mock form remained')
  require(not doc.select('.interior-pending'),'unsupported interior placeholder')
  require(not doc.select('#s-types > .pattern-heading > p:not(.pattern-note, .section-notices) > br'),
          'unit heading description must be one line')
  require(doc.select_one('#image-lightbox') is not None,'lightbox missing')
  expected_forms = []
  if not d.get('delivery', {}).get('no_form_reason'):
   if name == 'index.html':
    expected_forms = ['consultation-2'] if layout(d) == 'desktop-expanded' else ['consultation', 'consultation-2']
   elif name == 'reserve.html':
    expected_forms = ['consultation']
  require([marker.parent.get('id') for marker in doc.select('[data-leadyo-form]')] == expected_forms,
          'reservation form locations changed on ' + name)
  if d.get('delivery',{}).get('target')!='leadyo-upload':require(len(doc.select('[data-leadyo-form]'))==len(doc.select('.form-preview')),'visible allocation missing')
  else:require(not doc.select('.form-preview'),'preview allocation leaked into upload')
 hero_points=soup.select_one('.hero-sale-points')
 if hero_points:
  for p in d.get('selling_points',[]):
   require(p['headline'] in hero_points.get_text(),'hero benefit missing')
 for p in d.get('benefit_points',d.get('selling_points',[])):
  body=soup.select_one('#s-sales-benefits').get_text()
  require(p['headline'] in body and p['detail'] in body and all(c.removeprefix('※ ') in body for c in p['conditions']),'benefit conditions lost')
