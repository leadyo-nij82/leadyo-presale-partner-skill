"""Shared footer data and image lightbox for every product/layout adapter."""
import html, re, hashlib
from pathlib import Path
from bs4 import BeautifulSoup
from upload_contract import adapt_css
ROOT=Path(__file__).resolve().parents[1]
COMMON_NOTICES = ['※본 사이트에 사용된 이미지 및 내용, 문구 등은 소비자의 이해를 돕기 위해 제작 또는 표기된 것으로 실제와 차이가 있습니다.', '※본 사이트 상의 개발 및 교통계획에 대한 사항은 추후 관계기관의 사정에 따라 변경 및 취소될 수 있으며, 이는 당사와 무관함을 알려드립니다.', '※본 사이트의 내용은 사업주체 및 관계기관의 사정에 따라 변경될 수 있습니다.', '※본 사이트는 편집 및 인쇄과정에서 오류 및 오타가 있을 수 있습니다.', '※상기 내용 및 이미지는 소비자의 이해를 돕기 위한 것으로 실제와 다를 수 있습니다.']
MANAGER_FOOTER = 'footer-manager-notice'
PREMIUM_IMAGE_LINKS = ':is(#s-premium, #s-smart) a:has(img)'
FIELDS={'site_address','showroom_address','logo_asset','header_logo_asset','header_overlay_logo_asset','manager_name','consultant','business','partners','notices','copyright','hero_overlay','mobile_drawer','show_kakao_preview'}

def validate(data):
 cfg=data.get('site_chrome',{})
 if not isinstance(cfg,dict) or set(cfg)-FIELDS:raise ValueError('Invalid site_chrome fields')
 if type(cfg.get('show_kakao_preview',True)) is not bool:raise ValueError('site_chrome show_kakao_preview must be boolean')
 for key in ('hero_overlay','mobile_drawer'):
  if key in cfg and type(cfg[key]) is not bool:raise ValueError('site_chrome '+key+' must be boolean')
  if cfg.get(key) and data.get('layout')!='desktop-expanded':raise ValueError('site_chrome '+key+' requires desktop-expanded')
 for key in ['site_address','showroom_address','logo_asset','header_logo_asset','header_overlay_logo_asset','copyright']:
  if key in cfg and not isinstance(cfg[key],str):raise ValueError('site_chrome '+key+' must be text')
 if '@@' in cfg.get('showroom_address',''):raise ValueError('Reserved token in showroom address')
 if 'manager_name' in cfg:
  manager=cfg['manager_name']
  if not isinstance(manager,str) or not manager.strip() or any(token in manager for token in ('@@','{{','}}')):
   raise ValueError('Invalid footer manager name')
 for key,allowed in [('consultant',{'name','mobile','email'}),('business',{'name','representative','registration_number','email','address'})]:
  value=cfg.get(key,{})
  if not isinstance(value,dict) or set(value)-allowed or any(not isinstance(v,str) for v in value.values()):raise ValueError('Invalid '+key)
 c=cfg.get('consultant',{})
 if c.get('mobile') and not re.fullmatch(r'[0-9+ ()-]{7,24}',c['mobile']):raise ValueError('Invalid consultant mobile')
 if c.get('email') and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',c['email']):raise ValueError('Invalid consultant email')
 notices=cfg.get('notices',[])
 if not isinstance(notices,list) or any(not isinstance(n,str) or not n.startswith('※') for n in notices):raise ValueError('Notices require ※ prefix')
 partners=cfg.get('partners',[])
 if not isinstance(partners,list):raise ValueError('partners must be a list')
 for p in partners:
  if not isinstance(p,dict) or set(p)-{'label','name','logo_asset'} or not p.get('name') or any(not isinstance(v,str) for v in p.values()):raise ValueError('Invalid partner')
 # Legacy partners/copyright/notices are accepted for old data but never rendered.
 if cfg.get('header_overlay_logo_asset') and not cfg.get('hero_overlay'):
  raise ValueError('Header overlay logo requires hero_overlay')
 for key in [cfg.get('logo_asset'),cfg.get('header_logo_asset'),cfg.get('header_overlay_logo_asset')]:
  if key and key not in data['assets']:raise ValueError('Unknown footer asset: '+key)

def apply(files,data,amap):
 validate(data)
 cfg=data.get('site_chrome',{});identity=data['identity'];esc=lambda x:html.escape(str(x),quote=True)
 css=(ROOT/'assets/runtime/css/site-chrome.css').read_bytes();js=(ROOT/'assets/runtime/js/image-lightbox.js').read_bytes()
 upload=data.get('delivery',{}).get('target')=='leadyo-upload'
 if upload:css=adapt_css(css.decode()).encode()
 css_name='css/site-chrome-'+hashlib.sha256(css).hexdigest()[:10]+'.css'
 js_name='js/image-lightbox-'+hashlib.sha256(js).hexdigest()[:10]+'.js'
 files.pop("css/site-chrome.css",None);files.pop("js/image-lightbox.js",None)
 top_js=(ROOT/'assets/runtime/js/footer-top.js').read_bytes()
 top_name='js/footer-top-'+hashlib.sha256(top_js).hexdigest()[:10]+'.js'
 files[css_name]=css;files[js_name]=js;files[top_name]=top_js
 def logo(asset,alt,cls):return f'<img class="{cls}" src="{esc(amap[asset])}" alt="{esc(alt)}">' if asset else esc(alt)
 for name,buf in list(files.items()):
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf,'html.parser');old=soup.find('footer')
  if not cfg.get('show_kakao_preview',True):
   for node in soup.select('.kakao-contact__button, #kakao-preview, script[src^="js/kakao-contact.js"]'):node.decompose()
   if contact:=soup.select_one('.kakao-contact'):
    contact['class'].append('kakao-contact--booking-only')
  if old:
   notices=COMMON_NOTICES
   title=identity['name'];address=cfg.get('site_address',data.get('content',{}).get('s_summary_192',''))
   logo_id=cfg.get('logo_asset');head=logo(logo_id,title,'agency-footer-logo')
   lines=[f'<p><strong>현장주소</strong><span>{esc(address)}</span></p>']
   if cfg.get('showroom_address'):lines.append('<p><strong>견본주택</strong><span>'+esc(cfg['showroom_address'])+'</span></p>')
   phone='{{PHONE}}' if upload else identity['phone'];tel='{{PHONE_TEL}}' if upload else re.sub(r'\D','',phone)
   lines.append(f'<p class="agency-footer-contact"><strong>대표번호</strong><a href="tel:{tel}">{esc(phone)}</a></p>')
   if old.has_attr('data-footer-manager'):
    lines.append(f'<p class="agency-footer-manager"><strong>관리자</strong><span>{esc(cfg["manager_name"].strip())}</span></p>')
   biz=''
   for key,label,token in [('name','상호','BIZ_NAME'),('representative','대표자','BIZ_CEO'),('registration_number','사업자등록번호','BIZ_REG_NO'),('email','이메일','BIZ_EMAIL'),('address','소재지','BIZ_ADDRESS')]:
    value='{{'+token+'}}' if upload else cfg.get('business',{}).get(key,'')
    if value:biz+=f'<p'+(' data-leadyo-biz-line=""' if upload else '')+f'>{label}: {esc(value)}</p>'
   notice_lines='<br>'.join(esc(n) for n in notices)
   markup=f'<footer id="site-footer" class="agency-footer"><div class="agency-footer-inner"><a class="agency-footer-brand" href="index.html" aria-label="{esc(title)} 홈">{head}</a><div class="agency-footer-meta">'+''.join(lines)+'</div><div class="agency-footer-business">'+biz+f'</div><div class="agency-footer-notices"><p>{notice_lines}</p></div><div class="agency-footer-actions"><button type="button" class="agency-footer-top" data-footer-top="" aria-label="페이지 맨 위로 이동">TOP</button></div></div></footer>'
   old.replace_with(BeautifulSoup(markup,'html.parser').footer)
  for frame in soup.select(PREMIUM_IMAGE_LINKS):
   # Preserve the frame and editor role ID so carousel navigation and saved styles still work.
   for attr in ('href','target','rel','aria-label','aria-haspopup','data-image-lightbox'):
    frame.attrs.pop(attr,None)
  for anchor in soup.select('a[href]'):
   if re.search(r'\.(?:png|jpe?g|webp|gif|svg)(?:[?#].*)?$',anchor['href'],re.I) and not anchor.has_attr('download'):
    anchor['data-image-lightbox']='';anchor['aria-haspopup']='dialog'
    anchor.attrs.pop('target',None)
    if anchor.has_attr('aria-label'):anchor['aria-label']=anchor['aria-label'].replace(' (새 창)','')
  for el in soup.select('link[href*="site-chrome"],script[src*="image-lightbox"],script[src*="footer-top"],#image-lightbox'):el.decompose()
  soup.head.append(soup.new_tag('link',rel='stylesheet',href=css_name));soup.head.append(soup.new_tag('script',src=js_name,defer=''))
  soup.head.append(soup.new_tag('script',src=top_name,defer=''))
  soup.body.append(BeautifulSoup('<dialog id="image-lightbox" class="image-lightbox" aria-label="이미지 확대 보기"><button type="button" class="image-lightbox-close" aria-label="확대 이미지 닫기">닫기 ×</button><button type="button" class="image-lightbox-image" aria-label="확대 이미지 닫기"></button><p class="image-lightbox-status" aria-live="polite"></p><p class="image-lightbox-hint">이미지를 다시 누르면 닫힙니다.</p></dialog>','html.parser').dialog)
  files[name]=str(soup).encode()

def inspect(files,data):
 """Reject forbidden footer blocks and broken shared TOP/contact contracts."""
 upload=data.get('delivery',{}).get('target')=='leadyo-upload'
 phone='{{PHONE}}' if upload else data['identity']['phone']
 tel='{{PHONE_TEL}}' if upload else re.sub(r'\D','',phone)
 for name,buf in files.items():
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf,'html.parser');footer=soup.select_one('footer.agency-footer')
  def require(ok,message):
   if not ok:raise ValueError(name+': '+message)
  require(not any(frame.has_attr('href') or frame.has_attr('data-image-lightbox')
                  for frame in soup.select(PREMIUM_IMAGE_LINKS)), 'Premium images must be static')
  if not data.get('site_chrome',{}).get('show_kakao_preview',True):
   require(not soup.select('.kakao-contact__button,#kakao-preview'),'An unavailable Kakao action is visible')
  require(footer is not None,'Shared footer required')
  require(not footer.select('.agency-footer-partners,.agency-partner-logo,.agency-footer-bottom'),'Retired footer blocks')
  require(not re.search(r'COPYRIGHT|ALL RIGHTS RESERVED|©|시공사?|시행사?',footer.get_text(),re.I),'Forbidden footer content')
  contacts=footer.select('.agency-footer-contact')
  require(len(contacts)==1,'One representative contact required')
  links=contacts[0].select('a[href]')
  require(len(links)==1 and links[0].get_text()==phone and links[0]['href']=='tel:'+tel,'Representative phone only')
  require(contacts[0].get_text(strip=True)=='대표번호'+phone,'Unexpected consultant details')
  managers=footer.select('.agency-footer-manager')
  shows_manager=footer.get('data-skeleton')==MANAGER_FOOTER
  require(len(managers)==int(shows_manager),'Unexpected number of footer manager rows')
  if shows_manager:
   manager=managers[0]
   require(contacts[0].find_next_sibling() is manager,'Manager must follow the representative contact')
   require([node.name for node in manager.find_all(recursive=False)]==['strong','span'] and
           manager.strong.get_text()=='관리자' and
           manager.span.get_text()==data['site_chrome']['manager_name'].strip(),
           'Invalid footer manager row')
  notices=footer.select('.agency-footer-notices > p')
  require(len(notices)==1 and notices[0].get_text('\n').splitlines()==COMMON_NOTICES and
          len(notices[0].find_all('br'))==len(COMMON_NOTICES)-1,'Common notices changed')
  buttons=footer.select('button[data-footer-top]')
  require(len(buttons)==1 and buttons[0].get('type')=='button' and buttons[0].get('aria-label') and buttons[0].get_text()=='TOP','Accessible TOP required')
  require(len(soup.select('script[src*="footer-top-"]'))==1,'TOP runtime required once')
