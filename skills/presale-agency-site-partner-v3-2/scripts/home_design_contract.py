"""v2.4.4 home grouping, square benefits and section-level advisories."""
import html
from bs4 import BeautifulSoup
COMPLEX=('s-siteplan','s-landscape','s-building')
NOTE_SELECTOR='.pattern-note,.light-note,.benefit-condition,.building-price-note,.source-gallery-notice,figcaption'

def need(ok,message):
 if not ok:raise ValueError('Home design: '+message)

def notice_owner(node):
 return node.find_parent('section')

def collect_notes(soup):
 buckets={}
 for node in list(soup.select('main '+NOTE_SELECTOR.replace(',',',main '))):
  if node.find_parent(class_='section-notices'):continue
  section=notice_owner(node)
  if not section or section.get('id') in ('s-top','s-campaign-event'):continue
  value=node.get_text(' ',strip=True)
  if not value.startswith('※'):continue
  # Interaction help belongs by the control. It is not a legal/content advisory.
  if any(x in value for x in ('누르면','눌러서','좌우로 밀어')) and not any(x in value for x in ('변경','실제','조건')):
   node.string='도움말: '+value.lstrip('※ ').strip();continue
  sid=section.get('id')
  if not sid:continue
  if sid not in buckets:buckets[sid]=(section,[],{})
  _,nodes,lines=buckets[sid]
  if 'gallery-section-notices' in node.get('class',[]):
   lines.update(dict.fromkeys(node.get_text('\n').splitlines()))
  else:
   lines.update(dict.fromkeys('※ '+part.strip() for part in value.split('※') if part.strip()))
  nodes.append(node.extract())
 for section,nodes,lines in buckets.values():
  # Keep the gallery role and the building disclaimer's saved style selector.
  paragraph=next((node for node in nodes if
                  {'gallery-section-notices','building-disclaimer'}.intersection(node.get('class',[]))),nodes[0])
  paragraph.name='p'
  paragraph['data-note-owner']=section['id']
  paragraph.clear()
  for index,line in enumerate(lines):
   if index:paragraph.append(soup.new_tag('br'))
   paragraph.append(line)
  if section['id']=='s-building':
   index=next(i for i,node in enumerate(nodes,1) if node is paragraph)
   paragraph['data-preview-legacy-path']=f'p:nth-of-type({index})'
   section.append(paragraph)
   continue
  wrapper=soup.new_tag('div',attrs={'class':'section-notices','role':'note','aria-label':'유의사항'})
  wrapper.append(paragraph)
  section.append(wrapper)

BENEFIT_ICONS = {
 'price': '<path d="M3 10.5 12 3l9 7.5V21H3z"/><path d="M9 15h6m-3-3v6"/>',
 'deposit': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 10h18m-14 5h4"/>',
 'payment': '<rect x="4" y="5" width="16" height="16" rx="2"/><path d="M8 3v4m8-4v4M4 10h16m-11 6 2 2 4-4"/>',
 'generic': '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
 'air-conditioner': '<rect x="3" y="4" width="18" height="9" rx="2"/><path d="M7 10h10M7 16v2m5-2v4m5-4v2"/>',
 'train': '<rect x="5" y="3" width="14" height="15" rx="3"/><path d="M5 10h14m-7-7v7M8 18l-2 3m10-3 2 3M8.5 14h.1m6.8 0h.1"/>',
 'route': '<circle cx="5" cy="6" r="2"/><circle cx="19" cy="18" r="2"/><path d="M7 6h9a3 3 0 0 1 0 6H8a3 3 0 0 0 0 6h9"/>',
 'school': '<path d="M3 21h18M5 21V10l7-5 7 5v11m-7-16V2m0 0h5m-7 19v-5h4v5M9 12h.1m5.8 0h.1"/>',
 'gift': '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M5 12v8h14v-8M12 8v12M12 8H8a2.5 2.5 0 1 1 2.5-2.5L12 8Zm0 0h4a2.5 2.5 0 1 0-2.5-2.5L12 8Z"/>',
 'key': '<circle cx="8" cy="9" r="4"/><path d="m11 12 8 8h3v-3l-2-2h-2v-3l-3-3"/>',
}


def add_benefit_icons(soup, data, points):
 import skeletons
 variant=skeletons.choice(data,'benefits','index.html').get('id')
 if variant not in ('benefits-rows','benefits-cards'):
  return
 icon_class='benefit-row-icon' if variant=='benefits-rows' else 'benefit-card-icon'
 automatic=variant=='benefits-rows' or data.get('presentation',{}).get('benefit_card_icons',False)
 for index,card in enumerate(soup.select('#s-sales-benefits .sales-benefits > article')):
  point=points[index] if points else {}
  kind=point.get('icon')
  if kind is None and not automatic:
   continue
  if kind is None and not points:
   kind=('price','deposit','payment')[index] if index<3 else 'generic'
  elif kind is None:
   label=point['label']+' '+point['headline']
   kind=next((icon for term,icon in [('중도금','payment'),('잔금','payment'),('계약금','deposit'),('분양가','price')] if term in label),'generic')
  svg=BeautifulSoup(f'<svg class="{icon_class}" data-benefit-icon="{kind}" aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'+BENEFIT_ICONS[kind]+'</svg>','html.parser').svg
  svg['viewBox']=svg.attrs.pop('viewbox')
  card.insert(0,svg)

def add_copy(soup, node, detail, mobile):
 if not mobile:
  node.string=detail
  return
 for name,value in (('full',detail),('mobile',mobile)):
  part=soup.new_tag('span',attrs={'class':'benefit-copy-'+name})
  part.string=value
  node.append(part)

def apply(files,d):
 for name,buf in list(files.items()):
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf,'html.parser')
  if name in ('index.html','complex.html'):
   main=soup.select_one('main');children=[main.find('section',id=sid,recursive=False) for sid in COMPLEX];children=[n for n in children if n]
   if children:
    parent=soup.new_tag('section',id='s-complex',attrs={'class':'ly-pattern complex-section','aria-label':'단지안내'})
    children[0].insert_before(parent)
    for child in children:
     for heading in child.select('header.pattern-heading h2'):heading.name='h3'
     parent.append(child.extract())
    for a in soup.select('nav a[href],.mobile-menu a[href]'):
     if a['href'] in ('#s-siteplan','index.html#s-siteplan'):
      a['href']='#s-complex';a.string='단지안내'
  if name=='index.html':
   for i,card in enumerate(soup.select('#s-top .hero-sale-points>div')):
    label=card.find('span',recursive=False);keyword=card.find('strong',recursive=False)
    need(label and keyword,'hero requires label and keyword')
    label_text=label.get_text(' ',strip=True);key_text=keyword.get_text('',strip=True)
    card.clear();card.append(BeautifulSoup('<span>'+html.escape(label_text)+'</span><strong>'+html.escape(key_text)+'</strong>','html.parser'))
    if d.get('selling_points') and (caption:=d['selling_points'][i].get('hero_caption')):
     note=soup.new_tag('p',attrs={'class':'hero-benefit-caption'})
     add_copy(soup,note,caption,d['selling_points'][i].get('hero_caption_mobile'))
     card.append(note)
   points=d.get('benefit_points',d.get('selling_points'))
   if points:
    section=soup.select_one('#s-sales-benefits');grid=section.select_one('.sales-benefits');grid.clear()
    if len(points)==8:grid['data-benefit-columns']='4'
    for point in points:
     article=BeautifulSoup('<article><span>'+html.escape(point['label'])+'</span><h3>'+html.escape(point['headline'])+'</h3><p class="benefit-description"></p>'+''.join('<p class="benefit-condition">※ '+html.escape(point['label']+': '+c.lstrip('※ ').strip())+'</p>' for c in point['conditions'])+'</article>','html.parser').article
     add_copy(soup,article.select_one('.benefit-description'),point['detail'],point.get('detail_mobile'))
     grid.append(article)
    # Hero and body lists can differ. Preserve conditions of all hero claims below the body section.
    for point in d.get('selling_points',[]):
     for condition in point['conditions']:
      paragraph=soup.new_tag('p',attrs={'class':'benefit-condition'})
      paragraph.string='※ '+point['label']+': '+condition.lstrip('※ ').strip()
      section.append(paragraph)
    heading=section.select_one('.pattern-heading h2')
    heading.clear();heading.append('함께 살펴볼');heading.append(soup.new_tag('br'));heading.append(str(len(points))+'가지 핵심 정보')
   add_benefit_icons(soup,d,points)
  if d.get('layout')=='desktop-expanded':
   for anchor in soup.select('.hd nav a[href]'):
    if anchor['href']=='index.html#s-siteplan' and 's-siteplan' not in d.get('home_sections',{}):
     anchor['href']='index.html#s-complex'
    if name=='index.html' and anchor['href'].startswith('index.html#'):
     anchor['href']=anchor['href'].removeprefix('index.html')
  for section_id, label_text in (('s-siteplan', 'SITE PLAN'), ('s-landscape', 'LANDSCAPE'), ('s-building', 'BUILDINGS & UNITS')):
   heading=soup.select_one(f'main #{section_id} > .pattern-heading')
   if heading:
    label=soup.new_tag('span',attrs={'class':'complex-section-label','lang':'en'})
    label.string=label_text
    heading.insert(0,label)
  for photo in soup.select('#s-landscape img[data-media-role="photo"][width][height]'):
   if int(photo['width']) * 10 > int(photo['height']) * 16:
    photo['data-landscape-frame'] = 'wide'
  community=soup.select_one('main #s-community')
  if community:
   notice=soup.new_tag('p',attrs={'class':'pattern-note community-common-notice'})
   notice.string='※ 커뮤니티 시설의 세부 구성과 이용 방법은 입주자모집공고와 현장 안내에서 확인해 주세요.'
   community.append(notice)
  collect_notes(soup)
  import skeletons
  if name=='index.html' or name in skeletons.SHARED_DETAIL_SECTIONS:
   from presentation_patterns import apply as present
   present(soup,d,name)
  interior_heading=soup.select_one('main #s-interior > .pattern-heading')
  if interior_heading and not interior_heading.select_one('.section-eyebrow'):
   label=soup.new_tag('span',attrs={'class':'section-eyebrow','lang':'en'})
   label.string='INTERIOR'
   interior_heading.insert(0,label)
  soup.head.append(soup.new_tag('link',rel='stylesheet',href='css/home-design-v244.css'))
  files[name]=str(soup).encode()

def inspect(files,d):
 doc=BeautifulSoup(files['index.html'],'html.parser');main=doc.select_one('main')
 children=[sid for sid in COMPLEX if doc.find(id=sid)]
 group=main.find('section',id='s-complex',recursive=False)
 need(bool(group)==bool(children),'complex grouping missing or empty')
 if children:
  need([n.get('id') for n in group.find_all('section',recursive=False)]==children,'complex internal order changed')
  need(group.get('aria-label')=='단지안내','complex accessible name changed')
 for card in doc.select('#s-top .hero-sale-points>div'):
  expected=['span','strong']+(['p'] if card.select_one(':scope > .hero-benefit-caption') else [])
  need([n.name for n in card.find_all(recursive=False)]==expected,'invalid hero card structure')
  need(not card.select('small,svg,img,.hero-point-condition'),'hero extra description or icon remained')
 points=d.get('benefit_points',d.get('selling_points'))
 if points:
  cards=doc.select('#s-sales-benefits .sales-benefits>article')
  need(len(cards)==len(points),'detail benefit count changed')
  if doc.select_one('#s-sales-benefits').get('data-skeleton')=='benefits-cards':
   icons=[card.select_one('svg.benefit-card-icon') for card in cards]
   automatic=d.get('presentation',{}).get('benefit_card_icons',False)
   for icon,point in zip(icons,points):
    if point.get('icon'):need(icon and icon['data-benefit-icon']==point['icon'],'card icon changed')
    else:need(bool(icon)==automatic,'automatic card icon setting changed')
 for point in d.get('selling_points',[])+(d.get('benefit_points') or []):
  notes=doc.select_one('#s-sales-benefits>.section-notices')
  for condition in point['conditions']:
   need(notes and point['label']+': '+condition.lstrip('※ ').strip() in notes.get_text(' ',strip=True),'hero/body condition lost')
 for name,buf in files.items():
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf,'html.parser')
  need(soup.select_one('link[href="css/home-design-v244.css"]'),'home design stylesheet missing')
  need(not soup.select('#s-complex > .pattern-heading, #s-complex > .section-notices'),
       'legacy complex title or grouped notices returned')
  for wrapper in soup.select('.section-notices'):
   parent=wrapper.parent
   need(parent.name=='section' and parent.find_all(recursive=False)[-1] is wrapper,'notices must finish their section')
   need([child.name for child in wrapper.find_all(recursive=False)]==['p'],'section notices must share one paragraph')
  need(len(soup.select('#s-building > p[data-note-owner="s-building"]'))<=1,'building notices must share one paragraph')
  for node in soup.select('main '+NOTE_SELECTOR.replace(',',',main ')):
   section=notice_owner(node)
   if not section or section.get('id') in ('s-top','s-campaign-event'):continue
   need(not node.get_text(' ',strip=True).startswith('※') or node.find_parent(class_='section-notices') or (section.get('id')=='s-building' and node.parent is section and node.get('data-note-owner')=='s-building'),'advisory remains inside content')
