#!/usr/bin/env python3
"""Deterministic approved-template renderer. Shared image and upload validation included."""
import argparse, hashlib, html, json, re, shutil, sys, tempfile, zipfile
from pathlib import Path
from html.parser import HTMLParser
import campaign_contract as campaign
import ui_contract as ui
import site_chrome
import gallery_contract as galleries
import home_hero
import hero_carousel
import layout_contract as layouts
import refinements_contract as refinements
import home_design_contract as home_design
import skeletons
import brand_contract
import video_section as video
from upload_contract import asset_paths, delivery, dimensions, set_image_dimensions, check_images, adapt_upload, check_upload
ROOT=Path(__file__).resolve().parents[1]
PAGES={'basic':['index.html','reserve.html'],'premium':['index.html','overview.html','location.html','premium.html','complex.html','units.html','community.html','faq.html','reserve.html']}
TOKEN=re.compile(r'@@([TAC]):([\w-]+)@@')
HELP_SLOTS={'s_building_86','s_types_183'}
class Invalid(ValueError):pass
def need(ok,msg):
 if not ok:raise Invalid(msg)
def read(p):return json.loads(Path(p).read_text())
def digest(b):return hashlib.sha256(b).hexdigest()
def hashes(root):return {p.relative_to(root).as_posix():digest(p.read_bytes()) for p in sorted(root.rglob('*')) if p.is_file()}
def fingerprint(root):return digest(json.dumps(hashes(root),sort_keys=True).encode())
def fingerprint_files(files):return digest(json.dumps({p:digest(b) for p,b in files.items()},sort_keys=True).encode())
def e(x):return html.escape(str(x),quote=True)
def local(root,path):
 need(isinstance(path,str) and path and not Path(path).is_absolute(),'Asset path must be relative')
 p=(root/path).resolve();need(p.is_relative_to(root.resolve()),'Asset escapes project directory: '+path);need(p.is_file(),'Missing asset: '+path);return p

def contrast(a,b):
 def lum(c):
  a=[int(c[i:i+2],16)/255 for i in (1,3,5)];a=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a];return sum(x*y for x,y in zip(a,[.2126,.7152,.0722]))
 x,y=sorted([lum(a),lum(b)]);return (y+.05)/(x+.05)

def validate(data,base):
 need(data.get('schema_version')==2,'schema_version must be 2')
 required={'schema_version','project_id','product','identity','brand','features','splash','content','evidence','assets','units','blocks','faq','sources','forbidden_terms'}
 need(required<=set(data) and set(data)<=required|{'delivery','campaign','site_chrome','layout','home_sections','interior_gallery','production','intake','selling_points','benefit_points','intro_facts','section_galleries','image_review','presentation','section_skeletons','skill_version','page_heroes','brand_design','home_hero','home_video'},'Unexpected or missing project fields: '+str(set(data)^required))
 need(data['product'] in PAGES,'Unknown product')
 delivery(data)
 galleries.validate(data)
 need(re.fullmatch('[a-z0-9-]{1,60}',data['project_id']) is not None,'Invalid project_id')
 identity=data['identity'];need(set(identity)=={'name','name_lines','english_name','phone'},'Invalid identity keys')
 for k in ['name','phone']:need(isinstance(identity[k],str) and identity[k].strip(), 'Missing identity '+k)
 need(isinstance(identity['english_name'],str),'English name must be text')
 need(re.fullmatch(r'[0-9-]{7,20}',identity['phone']) is not None,'Invalid phone')
 need(isinstance(identity['name_lines'],list) and 1<=len(identity['name_lines'])<=3 and all(isinstance(s,str) and s.strip() for s in identity['name_lines']),'Use 1–3 title lines')
 need(''.join(identity['name_lines']).replace(' ','')==identity['name'].replace(' ',''),'Title lines must match property name')
 need(set(data['brand'])=={'background','on_brand','action','on_action'},'Invalid brand tokens')
 brand_contract.validate(data)
 for c in data['brand'].values():need(isinstance(c,str) and re.fullmatch('#[0-9a-fA-F]{6}',c),'Use six-digit hex colors')
 for bg,fg in [('background','on_brand'),('action','on_action')]:need(contrast(data['brand'][bg],data['brand'][fg])>=4.5,'Insufficient text contrast: '+bg)
 need(set(data['features'])=={'splash','side_motion'} and all(type(v)==bool for v in data['features'].values()),'Invalid feature flags')
 if data['product']=='basic':need(not any(data['features'].values()),'Basic cannot enable splash or sidebar motion')
 need(isinstance(data['sources'],dict) and data['sources'],'Sources required')
 for s in data['sources'].values():need(isinstance(s,dict) and s.get('kind') and s.get('reference'),'Source reference required')
 def source(x):need(x in data['sources'],'Unknown source: '+str(x))
 home_hero.validate(data)
 video.validate_config(data)
 site_chrome.validate(data)
 layouts.validate(data)
 slots=read(ROOT/'assets/slots.json')
 templates=[layouts.template(skeletons.expand(p.read_text(),data,p.name),data,p.name) for p in (ROOT/'assets/templates'/data['product']).glob('*.html') if p.name not in layouts.excluded_pages(data)]
 required_slots=set(re.findall(r'@@T:([\w-]+)@@',''.join(templates)))
 need(required_slots<=set(data['content'])<=set(slots),'Populate all active content slots; no fallback')
 need(set(data['evidence'])==set(data['content']),'Every content slot needs evidence')
 for k,v in data['content'].items():
  need(isinstance(v,str) and v.strip(),'Empty content: '+k);need('@@' not in v,'Reserved token in content')
  need(not re.search(r'(첨부\s*(브리핑|자료|분양안내)|브리핑\s*기준|브리핑북\s*기준)',v),'Remove public source-workflow wording: '+k)
  if slots[k]['notice']:need(v.lstrip().startswith('※ ') and not v.lstrip().startswith('※ ※'),'Notice needs one ※ prefix: '+k)
  for marker in re.findall(r'\{([^{}]+)\}',v):need(marker in identity,'Unknown content interpolation: '+marker)
  source(data['evidence'][k])
 need(isinstance(data['assets'],dict) and data['assets'],'Assets required')
 old_images=read(ROOT/'assets/prior-property-images.json')
 for k,a in data['assets'].items():
  need(re.fullmatch(r'[\w-]+',k),'Invalid asset ID');source(a['source']);p=local(base,a['path']);need(p.suffix.lower() in ['.webp','.png','.jpg','.jpeg','.svg','.gif'],'Unsupported image')
  need(digest(p.read_bytes()) not in old_images,'Prior-property image reused: '+k)
  if p.suffix.lower()=='.svg':need(not re.search(r'<script|\bon\w+\s*=|(?:href|src)\s*=\s*[\"\'](?:https?:|javascript:)',p.read_text(),re.I),'SVG must be self-contained and inert')
 def asset(k):need(k in data['assets'],'Unknown image: '+str(k))
 def ids(items,what):
  need(isinstance(items,list) and items,what+' must not be empty');a=[x.get('id') for x in items];need(len(set(a))==len(a) and all(isinstance(x,str) and re.fullmatch('[A-Za-z0-9-]+',x) for x in a),'Duplicate/invalid '+what+' IDs')
 ids(data['units'],'units');unit_ids={u['id'] for u in data['units']}
 for u in data['units']:
  source(u['source']);asset(u['image']);
  if u.get('full_image'):asset(u['full_image'])
  need(type(u['count'])==int and u['count']>0,'Positive household count required');need(u['specs'] and all(len(x)==2 and all(isinstance(v,str) and v for v in x) for x in u['specs']),'Invalid unit specs')
  need(isinstance(u['columns'],list) and u['columns'],'Unit area columns required');need(all(len(r)==len(u['columns'])+1 for r in u['areas']),'Unit area column mismatch')
 ids(data['blocks'],'blocks');building_ids=[]
 for b in data['blocks']:
  need(b.get('label'),'Block label required');asset(b['sheet']);ids(b['buildings'],'buildings')
  for n in b['buildings']:
   building_ids.append(n['id']);asset(n['image']);source(n['source']);need(n['types'] and set(n['types'])<=unit_ids,'Building references unknown type')
   if 'type_note' in n:
    need(isinstance(n['type_note'],str) and n['type_note'].strip() and '@@' not in n['type_note'],'Building type note needs text')
 need(len(set(building_ids))==len(building_ids),'Building IDs must be globally unique')
 need(isinstance(data['faq'],list) and 1<=len(data['faq'])<=10,'FAQ count must be 1–10')
 for q in data['faq']:
  source(q['source']);need(isinstance(q['question'],str) and len(q['question'])<=36 and '\n' not in q['question'],'FAQ question must be short enough for one line (<=36 chars; also visually check)')
  need(q['answer'],'FAQ answer missing')
  for s in q['answer']:
   need(set(s)<={'text','strong','href'} and isinstance(s.get('text'),str),'Invalid FAQ segment')
   if 'href' in s:need(re.fullmatch(r'[a-z-]+\.html(?:#[a-z0-9-]+)?',s['href']),'Only local FAQ links allowed')
 c=data['splash'];need(type(c['duration_ms'])==int and 0<c['duration_ms']<=2800,'Splash exceeds 2800 ms')
 for k in ['image','logo']:asset(c[k])
 for k in ['position_desktop','position_mobile']:need(re.fullmatch(r'[a-z0-9.% -]+',c[k]),'Invalid image position')
 need(isinstance(data['forbidden_terms'],list) and all(isinstance(s,str) and s for s in data['forbidden_terms']),'Invalid forbidden_terms')
 campaign.validate(data,slots)
 ui.validate(data)


def render(data,base):
 amap=asset_paths(data)
 identity=data['identity']
 sizes={k:dimensions(local(base,v['path']).read_bytes(),v['path']) for k,v in data['assets'].items()}
 def text(v):
  for k,s in identity.items():
   if isinstance(s,str):v=v.replace('{'+k+'}',s)
  return e(v)
 def img(k):return e(amap[k])
 def units():
  us=data['units'];out=''
  if len(us)>1:
   desktop_cols=ui.unit_tab_columns(len(us),7)
   mobile_cols=ui.unit_tab_columns(len(us),5)
   out=f'<div class="unit-tabs" data-unit-cols-desktop="{desktop_cols}" data-unit-cols-mobile="{mobile_cols}" role="tablist" aria-label="주택형 선택">'+''.join(f'<button type="button" role="tab" id="tab-{u["id"]}" aria-controls="panel-{u["id"]}" aria-selected="{str(i==0).lower()}" tabindex="{0 if i==0 else -1}">{e(u["id"])}</button>' for i,u in enumerate(us))+'</div>'
  out+='<div class="unit-panels">'
  for i,u in enumerate(us):
   a=u['id'];panelattrs=f'role="tabpanel" aria-labelledby="tab-{a}"' if len(us)>1 else f'aria-label="{e(a)} 평형"'
   out+=f'<article class="unit-panel" id="panel-{a}" {panelattrs} tabindex="0"'+(' hidden' if i else '')+'><div class="unit-key"><div><span>주택형</span><h3>'+e(a)+'<small>타입</small></h3></div></div><dl class="unit-spec">'
   specs=[(key,value) for key,value in u['specs'] if key.strip() not in ('세대수','세대 수')]
   area_index=next((index for index,(key,_) in enumerate(specs) if key.strip()=='전용면적'),0)
   specs.insert(area_index,('세대수',str(u['count'])))
   out+=''.join('<div><dt>'+e(k)+'</dt><dd>'+e(v)+'</dd></div>' for k,v in specs)+'</dl>'
   out+=f'<figure class="unit-plan"><a href="{img(u["image"])}" target="_blank" rel="noopener" aria-label="{e(a)} 평면도 크게 보기"><img data-media-role="diagram" src="{img(u["image"])}" alt="{e(identity["name"])} {e(a)} 평면도" loading="lazy"></a><figcaption>※ 평면도를 누르면 크게 볼 수 있습니다.</figcaption></figure>'
   out+='<table class="unit-area"><caption>블록별 면적</caption><thead><tr><th scope="col">구분</th>'+''.join('<th scope="col">'+e(c)+'</th>' for c in u['columns'])+'</tr></thead><tbody>'
   out+=''.join('<tr><th scope="row">'+e(r[0])+'</th>'+''.join('<td>'+e(v)+'</td>' for v in r[1:])+'</tr>' for r in u['areas'])+'</tbody></table>'
   if u.get('full_image'):out+='<a class="unit-full-sheet" href="'+img(u['full_image'])+'">전체 도면·옵션 보기</a>'
   out+='</article>'
  return out+'</div>'
 def buildings():
  bs=data['blocks'];b=bs[0];n=b['buildings'][0];out='<div class="building-tabs" role="tablist" aria-label="블록 선택"'+(' hidden' if len(bs)==1 else '')+'>'
  out+=''.join(f'<button type="button" role="tab" id="block-tab-{x["id"]}" data-block="{x["id"]}" aria-controls="building-panel" aria-selected="{str(i==0).lower()}" tabindex="{0 if i==0 else -1}">{e(x["label"])}</button>' for i,x in enumerate(bs))+'</div>'
  out+=f'<div id="building-panel" role="tabpanel" aria-labelledby="block-tab-{b["id"]}"><label class="building-label" for="building-select">동 선택</label><select id="building-select" class="building-select">'+''.join(f'<option value="{x["id"]}">{x["id"]}동</option>' for x in b['buildings'])+'</select><div class="building-caption" aria-live="polite"><h3>'+e(n['id'])+'동</h3><p>'+e(n.get('type_note') or ' · '.join(n['types']))+'</p></div>'
  if not data.get('production'):out+='<p class="building-price-note">※ 표의 단위와 적용 조건을 확인해 주세요.</p>'
  out+=f'<figure class="building-chart"><a href="{img(n["image"])}" target="_blank" rel="noopener"><img data-media-role="diagram" src="{img(n["image"])}" alt="{e(b["label"])} {e(n["id"])}동 동·호수표" loading="lazy"></a><figcaption>※ 동·호수표를 누르면 크게 볼 수 있습니다.</figcaption></figure><a class="building-full" href="{img(b["sheet"])}" target="_blank" rel="noopener">{e(b["label"])} 전체 동·호수표 보기 ↗</a></div>'
  return out
 def faq():
  out=''
  for i,q in enumerate(data['faq']):
   answer=''
   for s in q['answer']:
    v=text(s['text'])
    if s.get('strong'):v='<strong>'+v+'</strong>'
    if s.get('href'):
     href=s['href']
     if data['product']=='basic':href={'units.html':'index.html#s-types','complex.html#s-building':'index.html#s-building'}.get(href,href)
     v='<a href="'+e(href)+'">'+v+'</a>'
    answer+=v
   out+=f'<details class="faq-item"><summary><span class="faq-number" aria-hidden="true">Q{i+1}</span><span class="faq-question">{text(q["question"])}</span><span class="faq-toggle" aria-hidden="true"></span></summary><div class="faq-answer"><p>{answer}</p></div></details>'
  return out
 components={'summary_description':e(identity['name']+' 사업개요 정보'),'unit_types':' · '.join(e(u['id']) for u in data['units']),'campaign_events':campaign.render(data,amap),'name_lines':'<br/>'.join(e(s) for s in identity['name_lines']),'tel':'tel:'+re.sub(r'\D','',identity['phone']),'brand':data['brand']['background'],'units':units(),'buildings':buildings(),'faq':faq(),'unit_summary':' · '.join(e(u['id'])+' '+str(u['count'])+'세대' for u in data['units']),'unit_counts':''.join('<article><h3>'+e(u['id'])+'<span>타입</span></h3><p><strong>'+str(u['count'])+'</strong>세대</p></article>' for u in data['units'])}
 components['hero_opening_name']=e(identity['english_name'].strip().upper())
 components['hero_notice']=e(home_hero.HERO_AERIAL_NOTICE)
 components['reservation_phone']=e(identity['phone'])
 home_video=data.get('home_video')
 if home_video:
  components['home_video']=video.player_markup(home_video)
  notice=home_video.get('notice')
  components['home_video_notice']=f'<p class="video-note">※ {e(notice)}</p>' if notice else ''
 def subst(s):
  def value(m):
   kind,key=m.groups()
   if kind=='T':
    copy=data['content'][key]
    if key in HELP_SLOTS:
     copy=copy.lstrip().removeprefix('※').strip()
     if key=='s_building_86':
      copy=copy.removeprefix('도움말:').lstrip()
     elif not copy.startswith('도움말:'):
      copy='도움말: '+copy
    return text(copy)
   if kind=='A':return img(key)
   return components[key]
  return TOKEN.sub(value,s)
 files={}
 for p in (ROOT/'assets/runtime').rglob('*'):
  if not p.is_file():continue
  key=p.relative_to(ROOT/'assets/runtime').as_posix()
  if key==video.SCRIPT and not home_video:continue
  if any(x in key for x in ['splash','side-motion']):
   feature='splash' if 'splash' in key else 'side_motion'
   if data['product']=='basic' or not data['features'][feature]:continue
  files[key]=subst(p.read_text()).encode() if p.suffix in ['.css','.js'] else p.read_bytes()
 if not campaign.events(data):files.pop('css/campaign-event.css',None)
 if not data.get('home_hero') and not data.get('site_chrome',{}).get('hero_overlay'):
  files.pop(home_hero.STYLESHEET,None)
 if not data.get('home_hero',{}).get('day_night'):
  files.pop(home_hero.DAY_NIGHT_CSS,None)
  files.pop(home_hero.DAY_NIGHT_SCRIPT,None)
 if not data.get('home_hero',{}).get('slides'):
  files.pop(hero_carousel.SCRIPT,None)
 for name in PAGES[data['product']]:
  if name in layouts.excluded_pages(data):continue
  s=subst(layouts.template(skeletons.expand((ROOT/'assets/templates'/data['product']/name).read_text(),data,name),data,name))
  if name=='index.html' and home_video:s=s.replace('</head>','<script defer src="'+video.SCRIPT+'"></script></head>')
  if campaign.events(data):s=s.replace('</head>','<link rel="stylesheet" href="css/campaign-event.css"></head>')
  for feature,stem in [('splash','splash'),('side_motion','side-motion')]:
   if not data['features'][feature]:s=re.sub(r'<(?:script|link)\b[^>]*(?:src|href)="(?:js|css)/'+stem+r'[^\"]*"[^>]*>(?:</script>)?','',s)
  files[name]=s.encode()
 if home_video and 'path' in home_video:
  path=local(base,home_video['path'])
  need(path.stat().st_size<=video.MAX_BYTES,'20MB 이하의 MP4 파일을 사용하세요.')
  buf=path.read_bytes()
  video.check_mp4(buf)
  files[video.OUTPUT_FILE]=buf
 c=data['splash'];config={'enabled':True,'siteId':data['project_id'],'designVersion':'locked-v2','durationMs':c['duration_ms'],'imageDesktop':amap[c['image']],'imageMobile':amap[c['image']],'positionDesktop':c['position_desktop'],'positionMobile':c['position_mobile'],'imageWidth':sizes[c['image']][0],'imageHeight':sizes[c['image']][1],'logoWidth':sizes[c['logo']][0],'logoHeight':sizes[c['logo']][1],'logo':amap[c['logo']],'logoAlt':identity['name'],'name':'\n'.join(identity['name_lines']),'slogan':c['slogan'],'englishName':c['english_lines'],'backgroundColor':data['brand']['background'],'textColor':data['brand']['on_brand'],'imageNote':'※ 조감도는 이해를 돕기 위한 이미지로 실제와 다를 수 있습니다.'}
 if data['features']['splash']:files['js/splash-config.js']=('window.PRESALE_SPLASH='+json.dumps(config,ensure_ascii=False)+';').encode()
 blocks=[dict(b, sheet=amap[b['sheet']],buildings=[dict(n,image=amap[n['image']],width=sizes[n['image']][0],height=sizes[n['image']][1]) for n in b['buildings']]) for b in data['blocks']]
 files['js/buildings.js']=('window.PRESALE_BLOCKS='+json.dumps(blocks,ensure_ascii=False)+';').encode()
 b=data['brand'];files['css/project-tokens.css']=('''/* Controlled identity tokens; geometry remains locked. */
:root{--property-brand-color:%s;--property-surface:%s;--pc-bg:%s;--pc-fg:%s;--pc-muted:%s;--pc-line:color-mix(in srgb,%s 35%%,transparent);--on-brand:%s;--action-color:%s;--leadyo-brand-color:%s}
body{background:%s}.pc-side{color:%s}.kakao-contact__headline{color:%s}.lt-btn,.bar-reserve{color:%s}.building-tabs{grid-template-columns:repeat(%d,minmax(0,1fr))}.building-tabs[hidden]{display:none}.page-home #main h2{font-size:36px}
'''%(b['background'],b['background'],b['background'],b['on_brand'],b['on_brand'],b['on_brand'],b['on_brand'],b['action'],b['action'],b['background'],b['on_brand'],b['on_brand'],b['on_action'],len(blocks))).encode()
 
 if b['background'].lower()!='#141e3d' or b['on_brand'].lower()!='#ffffff':
  files['css/project-tokens.css']+=('\n:root{--pc-fg2:'+b['on_brand']+'}.kakao-contact__eyebrow,.kakao-contact__description,.subpage-heading,.subpage-heading p,.subpage-heading span,.conditions-keyfacts>.pattern-heading h2,.conditions-keyfacts>.pattern-heading p,.conditions-keyfacts>.light-note{color:'+b['on_brand']+'}').encode()
 ui.apply(files,data,amap,contrast)
 return files,amap

class Page(HTMLParser):
 def __init__(self,s):
  super().__init__();self.ids=[];self.refs=[];self.feed(s)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.append(a['id'])
  for k in ['src','href']:
   if k in a:self.refs.append(a[k])

def inspect(files,data):
 from bs4 import BeautifulSoup
 home=BeautifulSoup(files['index.html'].decode(),'html.parser')
 hero=home.select_one('#s-top')
 need(hero is not None,'Home hero required')
 need(not hero.select('.hero-bottom'),'Hero bottom slogan is not part of the approved pattern')
 notes=hero.select('.hero-note')
 need(len(notes)==1 and notes[0].get_text().strip()==home_hero.HERO_AERIAL_NOTICE and not notes[0].find('br'),'Hero must contain only the aerial-image notice')
 hero_type=skeletons.selected(data,'hero','index.html')['id']
 if hero_type=='hero-default' or hero_type in hero_carousel.TYPES:
  need(not hero.select('.hero-sale-points'),'This hero type must omit benefit cards')
 else:
  need(len(hero.select('.hero-sale-points > div'))==3,'Hero needs three benefit cards')
 pages={k:Page(v.decode()) for k,v in files.items() if k.endswith('.html')}
 for name,p in pages.items():
  need(len(p.ids)==len(set(p.ids)),'Duplicate IDs: '+name)
  for ref in p.refs:
   if re.match(r'^(?:https?:|tel:|mailto:|data:)',ref):continue
   ref=ref.split('?',1)[0];path,_,anchor=ref.partition('#');target=path or name
   need(target in files,'Broken reference '+name+': '+ref)
   if anchor and target in pages:need(anchor in pages[target].ids,'Broken anchor '+name+': '+ref)
 for name,buf in files.items():
  if name.endswith('.css'):
   for ref in re.findall(r'url\([\"\']?([^\)\"\']+)',buf.decode()):
    if ref.startswith(('data:','http:','https:')):continue
    import posixpath
    target=posixpath.normpath(posixpath.join(posixpath.dirname(name),ref.split('?')[0]))
    need(target in files,'Broken CSS resource '+name+': '+ref)
  if name.endswith(('.html','.css','.js')):
   s=buf.decode();need('@@' not in s,'Unresolved slot '+name)
   for term in data['forbidden_terms']:need(not re.search(r'(?<![A-Za-z0-9])'+re.escape(term)+r'(?![A-Za-z0-9])',s,re.I),'Prior-property residue '+repr(term)+' in '+name)
 campaign.inspect(files,data,read(ROOT/'assets/slots.json'))
 ui.inspect(files,data)
 layouts.inspect(files,data)
 galleries.inspect(files,data)
 site_chrome.inspect(files,data)
 refinements.inspect(files,data)
 home_design.inspect(files,data)
 skeletons.inspect_chrome(files,data)
 if data['product']=='basic':need(not any('splash' in f or 'side-motion' in f for f in files),'Premium asset leaked into Basic')

def expected(project):
 data=read(project);base=project.parent;validate(data,base);files,amap=render(data,base)
 for k,path in amap.items():files[path]=local(base,data['assets'][k]['path']).read_bytes()
 set_image_dimensions(files)
 files['css/project-tokens.css']+=b'\nimg{max-width:100%;height:auto}\n'
 check_images(files)
 if delivery(data)['target']=='leadyo-upload':
  adapt_upload(files,data,amap);check_upload(files,data)
 layouts.apply(files,data)
 galleries.styles(files,data)
 site_chrome.apply(files,data,amap)
 refinements.apply(files,data)
 home_design.apply(files,data)
 skeletons.apply(files,data)
 brand_contract.apply(files,data)
 set_image_dimensions(files)
 check_images(files)
 if delivery(data)["target"]=="leadyo-upload":check_upload(files,data)
 inspect(files,data);return data,files

def locked():
 lock=read(ROOT/'template-lock.json');actual={}
 for folder in ['assets','scripts']:
  for p in (ROOT/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:actual[p.relative_to(ROOT).as_posix()]=digest(p.read_bytes())
 need(lock==actual,'Template/validator lock changed. Use a reviewed template release, not an ad hoc lock refresh.')

def verify(project,out):
 locked();data,files=expected(project);actual=hashes(out);wanted={k:digest(v) for k,v in files.items()}
 need(actual==wanted,'Generated site drift: '+str(sorted(k for k in actual.keys()|wanted.keys() if actual.get(k)!=wanted.get(k))[:12]))
 return data,files

def check_visual_review(review,site_hash,pages,interactions):
 r=read(review);need(r.get('site_hash')==site_hash,'Visual review is missing/stale for this build')
 need(r.get('result')=='pass' and r.get('reviewer') and r.get('observations'),'Visual review must record an actual reviewer and findings')
 required={(p,w) for p in pages for w in (360,390,1440)}
 rows=r.get('views',[]);need(required<=set((x['page'],x['width']) for x in rows),'Missing required page/viewport review')
 for row in rows:
  need(row.get('pass') is True,'Visual failure not resolved');shot=local(review.parent,row['screenshot']);need(digest(shot.read_bytes())==row['sha256'],'Screenshot changed since review')
 for key in interactions:
  need(r.get('interactions',{}).get(key) is True,'Unverified interaction: '+key)
 return r

def sky_review_keys(home):
 keys=[]
 if b'data-night-src=' in home:keys.append('hero_day_night')
 if b'class="hero-sunlight"' in home or b'class="hero-meteors"' in home:keys.append('hero_sky_motion')
 return keys

def write_zip(dest,files):
 need(not dest.exists(),'Refusing to replace existing ZIP');dest.parent.mkdir(parents=True,exist_ok=True)
 output=dest.open('x+b')
 try:
  with output:
   with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
    for name,buf in sorted(files.items()):z.writestr(name,buf)
   output.seek(0)
   with zipfile.ZipFile(output) as z:
    need(set(z.namelist())==set(files) and z.testzip() is None,'ZIP contents or CRC check failed')
 except BaseException:
  dest.unlink(missing_ok=True)
  raise

def package(project,out,dest,review):
 data,files=verify(project,out)
 site_hash=fingerprint_files(files)
 pages=[p for p in PAGES[data['product']] if p not in layouts.excluded_pages(data)]
 interactions=['menu','faq','units','buildings',('leadyo_marker_visible' if delivery(data)['target']=='leadyo-upload' else 'reservation_preview'),'mobile_sticky','sticky_icons_equal_brand','unit_tabs_wrapping','photo_framing','no_horizontal_overflow','home_section_order','form_allocation','lightbox_image_close','lightbox_escape_focus','footer_variables']
 interactions.extend(sky_review_keys(files['index.html']))
 if data.get('home_hero',{}).get('slides'):interactions.append('hero_carousel_navigation')
 if data.get('home_video'):
  interactions.append('video_muted_autoplay')
 if any(b'js/community-tabs.js' in files.get(page,b'') for page in ('index.html','community.html')):interactions.append('community_tabs')
 if data['features']['splash']:interactions.append('splash_max_2800ms')
 if data['features']['side_motion']:interactions.append('no_initial_sidebar_flash')
 r=check_visual_review(review,site_hash,pages,interactions)
 if data.get('production'):
  brand_review=read(local(review.parent,r.get('brand_review','')))
  need(brand_review.get('site_hash')==site_hash,'Brand browser review is stale')
  need(brand_review.get('project_sha256')==digest(project.read_bytes()),'Brand project review is stale')
  need(brand_review.get('result')=='pass' and brand_review.get('visual_review')=='pass' and brand_review.get('reviewer') and brand_review.get('observations'),'Brand visual review is incomplete')
  brand_required={(p,w) for p in PAGES[data['product']] if p not in layouts.excluded_pages(data) for w in [390,1440]}
  need(brand_required<=set((x['page'],x['width']) for x in brand_review.get('views',[]) if x.get('pass') is True),'Brand page/viewport review incomplete')
 if delivery(data)['target']=='leadyo-upload':check_upload(files,data)
 write_zip(dest,files)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['build','verify','package','fingerprint','audit']);p.add_argument('--project',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--zip',type=Path);p.add_argument('--review',type=Path);a=p.parse_args()
 try:
  if a.command=='fingerprint':print(fingerprint(a.out));return
  need(a.project is not None,'--project required');locked()
  if a.command=='build':
   data,files=expected(a.project);need(not a.out.exists(),'Output exists. Build to a fresh folder; do not overwrite customer edits.')
   a.out.parent.mkdir(parents=True,exist_ok=True)
   with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
    stage=Path(tmp)/'site';stage.mkdir()
    for key,buf in files.items():q=stage/key;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(buf)
    stage.rename(a.out)
  elif a.command=='verify':verify(a.project,a.out)
  elif a.command=='audit':
   data=read(a.project);validate(data,a.project.parent);files={p.relative_to(a.out).as_posix():p.read_bytes() for p in a.out.rglob('*') if p.is_file()};check_images(files)
   if delivery(data)['target']=='leadyo-upload':check_upload(files,data)
   inspect(files,data)
  else:
   need(a.zip and a.review,'--zip and --review required');package(a.project,a.out,a.zip,a.review)
  print(json.dumps({'status':'PASS','stage':a.command,'site_hash':fingerprint(a.out)},ensure_ascii=False))
 except (Invalid,KeyError,TypeError,ValueError,OSError) as ex:print('FAIL: '+str(ex),file=sys.stderr);sys.exit(1)
if __name__=='__main__':main()
