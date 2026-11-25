"""v2.4.3 shared summary, header and nonredundant navigation contracts."""
import html, re
from pathlib import Path
from bs4 import BeautifulSoup
from ui_contract import CALENDAR, PHONE

def require(ok, message):
 if not ok:raise ValueError('v2.4.3: '+message)

def redundant_links(doc, page):
 # Only body section-heading links to the identical page, never navigation,
 # image enlargement, another section or a query-specific destination.
 return [a for a in doc.select('main .section-head a[href], main .pattern-heading a[href]')
         if a['href'] in (page, './'+page) and not a.find('img')]

def enhance_drawer(doc, header, logo, reserve, tel):
 panel=header.select_one('.hd-menu')
 title=panel.select_one('.menu-title')
 reservation=panel.find('a',href=reserve['href'],recursive=False)
 require(title is not None and reservation is not None,'drawer title or reservation link missing')
 header['data-mobile-drawer']=''
 if logo.img:
  title.clear()
  title.append(doc.new_tag('img',src=logo.img['src'],alt=logo.img['alt'],attrs={'class':'drawer-logo'}))
 title.append(doc.new_tag('button',type='button',attrs={'class':'drawer-close','aria-label':'메뉴 닫기'}))
 actions=doc.new_tag('div',attrs={'class':'drawer-actions'})
 call=doc.new_tag('a',href='tel:'+tel,attrs={'class':'drawer-call'})
 reservation['class']=reservation.get('class',[])+['drawer-reserve']
 for link,icon,label in ((call,PHONE,'전화문의'),(reservation.extract(),CALENDAR,'방문예약')):
  link.clear()
  text=doc.new_tag('span')
  text.string=label
  link.extend([BeautifulSoup(icon,'html.parser').svg,text])
  actions.append(link)
 panel.append(actions)

def apply(files, data):
 desktop=data.get('layout','mobile-fixed')=='desktop-expanded'
 chrome=data.get('site_chrome',{})
 upload=data.get('delivery',{}).get('target')=='leadyo-upload'
 phone='{{PHONE}}' if upload else data['identity']['phone']
 tel='{{PHONE_TEL}}' if upload else re.sub(r'\D','',phone)
 for page, buf in list(files.items()):
  if not page.endswith('.html'):continue
  doc=BeautifulSoup(buf,'html.parser')
  for a in redundant_links(doc,page):a.decompose()
  # One notice per line, preserving inline links and markup.
  for note in doc.select('main .pattern-note, main .light-note'):
   for text in list(note.find_all(string=True)):
    parts=re.split(r'(?=※)',str(text))
    if len(parts)<2:continue
    for i,part in enumerate(parts):
     if not part:continue
     prev=text.previous_sibling
     if part.startswith('※') and prev is not None and getattr(prev,'name',None)!='br':
      text.insert_before(doc.new_tag('br'))
     text.insert_before(part.strip() if part.startswith('※') else part)
    text.extract()
  if desktop:
   hd=doc.select_one('.hd');nav=hd.select_one('.desktop-nav')
   logo=hd.select_one('.hd-logo');logo.clear()
   logo_id=data.get('site_chrome',{}).get('header_logo_asset')
   if logo_id:
    asset=data['assets'][logo_id];i=list(data['assets']).index(logo_id)
    logo.append(doc.new_tag('img',src='media/image-'+str(i).zfill(3)+Path(asset['path']).suffix.lower(),alt=data['identity']['name']))
   else:
    # Old projects often carry a white logo intended for a dark side panel.
    # A readable name is safer than silently recoloring that raster asset.
    label=doc.new_tag('span',attrs={'class':'header-brand-name'});label.string=data['identity']['name'];logo.append(label)
   if nav:
    # Home and reservation remain available through logo and action button.
    for a in list(nav.select('a[href]')):
     if a['href'] in ('index.html','reserve.html'):a.decompose()
   reserve=hd.select_one('a.hd-btn[href="reserve.html"]')
   require(reserve is not None,'reservation link missing')
   actions=doc.new_tag('div',attrs={'class':'header-actions'})
   actions.append(BeautifulSoup('<a class="header-contact" href="tel:'+html.escape(tel)+'"><span>대표번호</span><strong>'+html.escape(phone)+'</strong></a>','html.parser').a)
   reserve['class']=['header-reserve'];reserve.extract();actions.append(reserve);hd.append(actions)
  hd=doc.select_one('.hd');menu=hd.select_one('.hd-menu-btn');logo=hd.select_one('.hd-logo')
  reserve=hd.select_one('.header-reserve') if desktop else hd.select_one('a.hd-btn[href="reserve.html"]')
  require(menu is not None and logo is not None and reserve is not None,'menu/logo/reservation header required')
  hd['class']=hd.get('class',[])+['mobile-header-contract']
  reserve['class']=reserve.get('class',[])+['mobile-header-reserve']
  reserve['aria-label']='방문예약';menu['aria-label']='메뉴'
  logo['href']='index.html'
  if chrome.get('hero_overlay') and page=='index.html':
   hd['data-hero-overlay']=''
   overlay_logo = chrome.get('header_overlay_logo_asset')
   if overlay_logo:
    asset = data['assets'][overlay_logo]
    index = list(data['assets']).index(overlay_logo)
    src = f'media/image-{index:03d}' + Path(asset['path']).suffix.lower()
    logo['aria-label'] = data['identity']['name'] + ' 홈'
    logo.append(doc.new_tag('img', src=src, alt='', attrs={'class': 'hero-overlay-logo', 'aria-hidden': 'true'}))
  if chrome.get('mobile_drawer'):enhance_drawer(doc,hd,logo,reserve,tel)
  # Match DOM reading order to the compact header's visual order.
  menu.extract();logo.extract();hd.insert(0,logo);hd.insert(0,menu)
  doc.head.append(doc.new_tag('link',rel='stylesheet',href='css/refinements-v243.css'))
  doc.head.append(doc.new_tag('link',rel='stylesheet',href='css/mobile-header.css'))
  files[page]=str(doc).encode()

def inspect(files,data):
 desktop=data.get('layout','mobile-fixed')=='desktop-expanded'
 upload=data.get('delivery',{}).get('target')=='leadyo-upload'
 phone='{{PHONE}}' if upload else data['identity']['phone']
 tel='{{PHONE_TEL}}' if upload else re.sub(r'\D','',phone)
 for page,buf in files.items():
  if not page.endswith('.html'):continue
  doc=BeautifulSoup(buf,'html.parser')
  require(not redundant_links(doc,page),'redundant section link '+page)
  require(len(doc.select('link[href="css/refinements-v243.css"]'))==1,'refinement stylesheet missing')
  hd=doc.select_one('.hd.mobile-header-contract')
  require(hd is not None,'mobile header contract missing')
  menu=hd.select_one('.hd-menu-btn');logo=hd.select_one('.hd-logo');reserve=hd.select_one('.mobile-header-reserve')
  require(menu is not None and logo is not None and reserve is not None,'mobile header needs menu, logo and reservation')
  require(logo.get('href')=='index.html','header logo must link to home')
  require(reserve.get('href')=='reserve.html' and reserve.get('aria-label')=='방문예약','mobile reservation destination missing')
  require(list(hd.find_all(recursive=False)).index(menu)<list(hd.find_all(recursive=False)).index(logo),'menu must precede logo')
  require(len(doc.select('link[href="css/mobile-header.css"]'))==1,'mobile header stylesheet missing')
  if desktop:
   logo=doc.select_one('.hd .hd-logo')
   require(logo is not None,'header identity missing')
   logo_id=data.get('site_chrome',{}).get('header_logo_asset')
   if logo_id:
    asset=data['assets'][logo_id];i=list(data['assets']).index(logo_id)
    require(logo.img and logo.img['src']=='media/image-'+str(i).zfill(3)+Path(asset['path']).suffix.lower() and logo.img['alt']==data['identity']['name'],'header logo mismatch')
   else:require(logo.get_text(strip=True)==data['identity']['name'],'header name fallback missing')
   links=doc.select('.hd .header-contact')
   require(len(links)==1 and links[0].get('href')=='tel:'+tel and links[0].get_text(strip=True)=='대표번호'+phone,'header representative contact mismatch '+page)
   require(len(doc.select('.hd .header-actions .header-reserve[href="reserve.html"]'))==1,'header reservation missing')
  if page=='index.html':
   require(not doc.select('#s-intro') and len(doc.select('#s-summary'))==1,'duplicate project overview')
   summary=doc.select_one('#s-summary')
   require(summary.select_one('.pattern-heading p').get_text()==data['identity']['name']+' 사업개요 정보','summary identity mismatch')
   image=summary.select_one('.summary-aerial a[data-image-lightbox] img')
   require(image and image.parent['href']==image['src'],'summary original lightbox missing')
   facts=summary.select('.summary-facts > div')
   require(len(facts)==8,'summary facts lost')
