"""Property-independent desktop hierarchy and optional community navigation."""
import re

from bs4 import BeautifulSoup
import skeletons

CHAPTER_TYPES = {"community-expanded", "community-grid"}
LABELS={'s-sales-benefits':'KEY BENEFITS','s-summary':'SUMMARY','s-location':'LOCATION','s-premium':'PREMIUM','s-complex':'COMPLEX','s-community':'COMMUNITY','s-types':'UNIT PLAN','s-interior':'INTERIOR','s-faq':'FAQ','consultation-2':'RESERVATION'}
def render_chapters(soup, gallery, groups, figures, *, caption_first=False):
 chapters = soup.new_tag('div', attrs={'class': 'community-chapters'})
 gallery.insert_before(chapters)
 for group in groups:
  article = soup.new_tag('article', attrs={'class': 'community-chapter'})
  title = group.get('title', '')
  if not title and len(group['items']) == 1:
   item_title = figures[group['items'][0]].select_one('.source-gallery-title')
   if item_title:
    title = item_title.get_text(strip=True)
  if group['label'].strip() != title.strip():
   label = soup.new_tag('span', attrs={'class': 'community-chapter-label'})
   label.string = group['label']
   article.append(label)
  for field, tag in [('title', 'h3'), ('description', 'p')]:
   if group.get(field):
    heading = soup.new_tag(tag)
    heading.string = group[field]
    article.append(heading)
  images = soup.new_tag('div', attrs={'class': 'source-gallery'})
  for index in group['items']:
   figure = figures[index]
   if caption_first:
    caption = figure.find('figcaption', recursive=False)
    if caption:
     figure.insert(0, caption.extract())
   images.append(figure.extract())
  article.append(images)
  chapters.append(article)
 gallery.decompose()
 return chapters


def facility_name(figure):
 for selector in ('.source-gallery-title', '.source-gallery-caption'):
  node = figure.select_one(selector)
  if node and node.get_text(strip=True):
   name = node.get_text(' ', strip=True)
   if not re.fullmatch(r'(?:구성|가상 자료)\s*\d+', name):
    return name
 image = figure.find('img')
 caption = figure.select_one('.source-gallery-caption')
 return (image.get('alt', '').strip() if image else '') or (caption.get_text(' ', strip=True) if caption else '커뮤니티 시설')


def facility_groups(figures):
 by_name = {}
 for index, figure in enumerate(figures):
  label = facility_name(figure)
  by_name.setdefault(label, {'label': label, 'items': []})['items'].append(index)
 return list(by_name.values())


def add_tab_action(soup, panel, label):
 image_link = panel.select_one('.source-gallery-link[data-image-lightbox], .zone-map [data-image-lightbox]')
 if not image_link:
  return
 figure = image_link.find_parent('figure')
 zone = panel.select_one(':scope > .zone-heading')
 row = zone if zone is not None else figure.find('figcaption')
 if row is None:
  row = soup.new_tag('figcaption')
  figure.insert(0, row)
 description = panel.find('p', recursive=False) if zone is None else None
 if description:
  row.insert(0, description.extract())
 else:
  description = row.select_one('.source-gallery-description') if zone is None else row.find('p', recursive=False)
 if not description or not description.get_text(strip=True):
  description = soup.new_tag('p')
  description.string = f'{label} 공간을 이미지에서 확인할 수 있습니다.'
  row.append(description)
 description['data-community-tab-description'] = ''
 action = soup.new_tag('a', attrs={
  'class': 'community-image-action', 'href': image_link['href'],
  'data-image-lightbox': '', 'aria-haspopup': 'dialog',
  'aria-label': image_link.get('aria-label', label + ' 확대 보기'),
 })
 action.string = '확대 보기'
 description.insert_after(action)


def equal_tabs(soup, panels, labels):
 layout = soup.new_tag('div', attrs={'class': 'community-equal-tabs'})
 panels.wrap(layout)
 nav = soup.new_tag('div', attrs={
  'class': 'community-tabs', 'role': 'tablist',
  'aria-label': '커뮤니티 구성', 'aria-orientation': 'horizontal',
 })
 panels.insert_before(nav)
 panels['class'] = panels.get('class', []) + ['community-panels']
 for index, (panel, label) in enumerate(zip(panels.find_all(recursive=False), labels)):
  tab_id = f'community-tab-{index}'
  panel_id = f'community-panel-{index}'
  selected = index == 0
  tab = soup.new_tag('button', attrs={
   'id': tab_id, 'type': 'button', 'role': 'tab', 'aria-controls': panel_id,
   'aria-selected': str(selected).lower(), 'tabindex': '0' if selected else '-1',
  })
  tab.string = label
  nav.append(tab)
  panel.attrs.update(id=panel_id, role='tabpanel', **{'aria-labelledby': tab_id})
  duplicate_label = panel.find(class_='community-chapter-label', recursive=False)
  if duplicate_label:
   duplicate_label.decompose()
  for heading in panel.select(':scope > h3, .source-gallery-title, .zone-heading > h3'):
   if heading.get_text(strip=True) == label.strip():
    heading['hidden'] = ''
  for caption in panel.select('.source-gallery-caption'):
   if caption.get_text(' ', strip=True) == label.strip():
    caption['hidden'] = ''
  add_tab_action(soup, panel, label)
  if not selected:
   panel['hidden'] = ''
 soup.body.append(soup.new_tag('script', src='js/community-tabs.js', defer=''))


def apply(soup,d,page='index.html'):
 desktop = d.get('layout') == 'desktop-expanded'
 community_type = skeletons.choice(d, 'community', page).get('id')
 carousel_type = community_type in ('community-carousel', 'community-carousel-loop')
 chapter_type = community_type in CHAPTER_TYPES
 tab_type = community_type == 'community-grid'
 if not (desktop or chapter_type or carousel_type or page=='index.html'):return
 options=d.get('presentation',{})
 if not isinstance(options,dict):raise ValueError('presentation must be an object')
 for key in ['center_headings','english_eyebrows']:
  if key in options and type(options[key]) is not bool:raise ValueError(key+' must be boolean')
 labels=options.get('section_labels',{})
 if not isinstance(labels,dict) or any(not isinstance(v,str) or not v.strip() for v in labels.values()):raise ValueError('section_labels must contain nonempty strings')
 heading_ids = LABELS if page == 'index.html' else skeletons.SHARED_DETAIL_SECTIONS.get(page, ())
 if desktop and options.get('center_headings',True):
  for sid in heading_ids:
   if sid not in LABELS:continue
   label=LABELS[sid]
   section=soup.find(id=sid);header=section.find('header',recursive=False) if section else None
   heading=header.find('h2') if header else None
   if not heading or header.has_attr('data-community-intro'):continue
   header['class']=header.get('class',[])+['section-heading-centered']
   group=soup.new_tag('div',attrs={'class':'section-title-group'});heading.wrap(group)
   if options.get('english_eyebrows',True) and not header.select_one('.community-section-label'):
    span=soup.new_tag('span',attrs={'class':'section-eyebrow','lang':'en'});span.string=options.get('section_labels',{}).get(sid,label);group.insert(0,span)
 if page=='index.html' and options.get('english_eyebrows',True):
  benefits=soup.select_one('#s-sales-benefits > .pattern-heading')
  if benefits and not benefits.select_one('.section-eyebrow'):
   eyebrow=soup.new_tag('span',attrs={'class':'section-eyebrow benefits-mobile-eyebrow','lang':'en'})
   eyebrow.string=labels.get('s-sales-benefits',LABELS['s-sales-benefits'])
   benefits.insert(0,eyebrow)
 if not (desktop or chapter_type or carousel_type):return
 groups=options.get('community_groups',[])
 if not isinstance(groups,list) or any(not isinstance(g,dict) or not isinstance(g.get('items'),list) for g in groups):raise ValueError('community_groups must be a list of groups with item lists')
 section=soup.select_one('#s-community')
 if section is None:return
 if page != 'index.html' and not (chapter_type or carousel_type or skeletons.gallery_data(d,'community')):return
 gallery_selector = ':scope > .gallery-carousel > .source-gallery' if carousel_type else ':scope > .source-gallery'
 gallery=section.select_one(gallery_selector) if section else None
 figures=gallery.select('.source-gallery-item') if gallery else []
 if not groups:
  if tab_type and figures:
   inferred = facility_groups(figures)
   panels = render_chapters(soup, gallery, inferred, figures, caption_first=True)
   equal_tabs(soup, panels, [group['label'] for group in inferred])
  elif chapter_type and len(figures)>1:
   numbered = [{'label': f'구성 {i+1}', 'items': [i]} for i in range(len(figures))]
   render_chapters(soup, gallery, numbered, figures)
  elif tab_type and section:
   zones = section.select(':scope > .community-zone')
   if len(zones) > 1:
    panels = soup.new_tag('div')
    zones[0].insert_before(panels)
    names = []
    for zone in zones:
     title = zone.select_one('.zone-heading h3')
     names.append(title.get_text(' ', strip=True) if title else facility_name(zone))
     panels.append(zone.extract())
    equal_tabs(soup, panels, names)
  return
 if any(not g['items'] for g in groups):raise ValueError('community groups cannot be empty')
 indices=[i for g in groups for i in g.get('items',[])]
 if len(groups)<2 or len(groups)>6 or not figures or any(type(i)!=int for i in indices) or sorted(indices)!=list(range(len(figures))):raise ValueError('community_groups must partition all gallery item indices once into 2-6 groups')
 if any(not isinstance(g.get('label'),str) or not g['label'].strip() for g in groups):raise ValueError('community_groups need nonempty labels')
 if chapter_type or carousel_type:
  if any(field in g and not isinstance(g[field],str) for g in groups for field in ('title','description')):
   raise ValueError('community group title and description must be text')
  if carousel_type:
   for group in groups:
    caption = figures[min(group['items'])].figcaption
    context = soup.new_tag('div', attrs={'class': 'gallery-carousel-group'})
    for field in ('label', 'title', 'description'):
     value = group.get(field)
     if value and (field != 'title' or value != group['label']):
      paragraph = soup.new_tag('p')
      paragraph.string = value
      context.append(paragraph)
    caption.insert(0, context)
   return
  panels = render_chapters(soup,gallery,groups,figures,caption_first=tab_type)
  if tab_type:
   equal_tabs(soup, panels, [group['label'] for group in groups])
  return
 layout=soup.new_tag('div',attrs={'class':'community-layout'});section.header.insert_after(layout)
 nav=soup.new_tag('div',attrs={'class':'community-tabs','role':'tablist','aria-label':'커뮤니티 시설 분류'});layout.append(nav)
 panels=soup.new_tag('div',attrs={'class':'community-panels'});layout.append(panels)
 for n,g in enumerate(groups):
  tid=f'community-tab-{n}';pid=f'community-panel-{n}'
  btn=soup.new_tag('button',attrs={'id':tid,'type':'button','role':'tab','aria-controls':pid,'aria-selected':str(n==0).lower(),'tabindex':'0' if n==0 else '-1'});btn.string=g['label'];nav.append(btn)
  panel=soup.new_tag('div',attrs={'id':pid,'role':'tabpanel','aria-labelledby':tid,'class':'community-panel'+(' site-is-hidden' if n else '')})
  if n:panel['hidden']=''
  panels.append(panel)
  heading=soup.new_tag('h3');heading.string=g.get('title',g['label']);panel.append(heading)
  if g.get('description'):
   desc=soup.new_tag('p');desc.string=g['description'];panel.append(desc)
  for role in ['photos','plans']:
   gallery=soup.new_tag('div',attrs={'class':'source-gallery community-'+role})
   for i in g['items']:
    figure=figures[i];img=figure.find('img');isplan=img and img.get('data-media-role')=='diagram'
    if isplan==(role=='plans'):gallery.append(figure.extract())
   if gallery.contents:
    if role=='plans':
     label=soup.new_tag('h4');label.string='시설 배치도';panel.append(label)
    panel.append(gallery)
 for gallery in list(section.select(':scope > .source-gallery')):
  if not gallery.select('figure'):gallery.decompose()
 soup.body.append(soup.new_tag('script',src='js/community-tabs.js',defer=''))
