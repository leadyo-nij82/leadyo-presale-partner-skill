"""Shared image checks and Leadyo delivery contract. No network or publication."""
import io, json, re, posixpath, zipfile, xml.etree.ElementTree as ET
from pathlib import PurePosixPath
from urllib.parse import urlsplit, unquote
from PIL import Image
from bs4 import BeautifulSoup, Comment
import tinycss2 as css

class ContractError(ValueError): pass
def require(ok, message):
 if not ok: raise ContractError(message)
MB=1_000_000
ORDINARY={'.html','.css','.js','.png','.jpg','.jpeg','.webp','.svg','.gif','.woff2'}
MEDIA={'.mp4','.webm','.pdf'}
BIZ=['BIZ_NAME','BIZ_CEO','BIZ_REG_NO','BIZ_EMAIL','BIZ_ADDRESS']
BANNED=['.lt-btn','.lt-privacy','.lt-success','.lt-popup','.lt-form__consent','[hidden]']
FORM_CLASSES={'lt-form','lt-form__title','lt-field__label','lt-input','lt-question','lt-choice__opts','lt-choice__opt'}

def asset_paths(data):
 return {
  key: f'media/image-{index:03d}{PurePosixPath(asset["path"]).suffix.lower()}'
  for index, (key, asset) in enumerate(data['assets'].items())
 }

def dimensions(buf, name):
 if name.lower().endswith('.svg'):
  root=ET.fromstring(buf);require(root.tag.split('}')[-1]=='svg','Not SVG: '+name)
  def length(v):
   m=re.fullmatch(r'(\d+(?:\.\d+)?)(?:px)?',v or '')
   return float(m[1]) if m else None
  w,h=length(root.get('width')),length(root.get('height'))
  if w is None or h is None:
   vb=re.split(r'[ ,]+',root.get('viewBox','').strip());require(len(vb)==4,'SVG needs intrinsic dimensions/viewBox: '+name);w,h=map(float,vb[2:])
  require(w>0 and h>0 and w.is_integer() and h.is_integer(),'SVG dimensions must be explicit positive integer units: '+name)
  return int(w),int(h)
 with Image.open(io.BytesIO(buf)) as im:
  require(im.format=={'.png':'PNG','.jpg':'JPEG','.jpeg':'JPEG','.webp':'WEBP','.gif':'GIF'}.get(PurePosixPath(name).suffix.lower()),'Image extension/format mismatch: '+name)
  require(im.getexif().get(274,1)==1,'Normalize EXIF orientation before delivery: '+name)
  size=im.size
 with Image.open(io.BytesIO(buf)) as check:check.verify()
 return size

def local_ref(name, ref):
 u=urlsplit(ref)
 require(not u.scheme and not u.netloc and not u.path.startswith('/'),'Resource must be bundled and relative: '+ref)
 p=posixpath.normpath(posixpath.join(posixpath.dirname(name),unquote(u.path)))
 require(not p.startswith('../'),'Resource escapes package: '+ref);return p

def image_refs(tag):
 if tag.name=='img':
  require(tag.get('src'),'img src required');yield tag['src']
 if tag.get('srcset'):
  for candidate in tag['srcset'].split(','):
   yield candidate.strip().split()[0]

def night_dimensions(files,name,tag):
 ref=tag.get('data-night-src' if tag.name=='img' else 'data-night-srcset')
 if ref is None:return None
 require(ref and not re.search(r'[\s,]',ref),'Night hero needs one relative image URL: '+name)
 path=local_ref(name,ref)
 require(path in files,'Missing night hero image: '+path)
 return tuple(map(str,dimensions(files[path],path)))

def set_image_dimensions(files):
 for name,buf in list(files.items()):
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf.decode(),'html.parser')
  for tag in soup.find_all(['img','source']):
   if tag.name=='source' and (not tag.parent or tag.parent.name!='picture'):continue
   refs=list(image_refs(tag));require(refs,'Picture source needs srcset')
   paths=[local_ref(name,ref) for ref in refs]
   sizes=[dimensions(files[path],path) for path in paths]
   # One width/height pair cannot represent different art-direction ratios.
   require(all(w*sizes[0][1]==h*sizes[0][0] for w,h in sizes),'Split different aspect ratios into separate picture sources')
   w,h=sizes[0] if tag.name=='img' else max(sizes,key=lambda x:x[0])
   tag['width']=str(w);tag['height']=str(h)
   night=night_dimensions(files,name,tag)
   if night:tag['data-night-width'],tag['data-night-height']=night
  files[name]=str(soup).encode()

def check_images(files):
 for name,buf in files.items():
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf.decode(),'html.parser')
  for tag in soup.find_all(['img','source']):
   if tag.name=='source' and (not tag.parent or tag.parent.name!='picture'):continue
   refs=list(image_refs(tag));require(refs,'Missing image resource: '+name)
   sizes=[]
   for ref in refs:
    p=local_ref(name,ref);require(p in files,'Missing image: '+p);sizes.append(dimensions(files[p],p))
   expected=sizes[0] if tag.name=='img' else max(sizes,key=lambda x:x[0])
   require((tag.get('width'),tag.get('height'))==tuple(map(str,expected)),'Intrinsic image dimensions missing/mismatched: '+name+' '+refs[0])
   require(all(w*expected[1]==h*expected[0] for w,h in sizes),'Picture/srcset aspect-ratio mismatch: '+name)
   night=night_dimensions(files,name,tag)
   if night:
    require((tag.get('data-night-width'),tag.get('data-night-height'))==night,
            'Intrinsic night hero dimensions missing/mismatched: '+name)
 # Dynamic building images must carry measured dimensions too.
 if 'js/buildings.js' in files:
  blocks=json.loads(files['js/buildings.js'].decode().partition('=')[2].rstrip(';\n'))
  for block in blocks:
   for item in block['buildings']:
    require((item.get('width'),item.get('height'))==dimensions(files[item['image']],item['image']),'Dynamic building image dimensions missing/mismatched')
 if 'js/splash-config.js' in files:
  c=json.loads(files['js/splash-config.js'].decode().partition('=')[2].rstrip(';\n'))
  require((c.get('imageWidth'),c.get('imageHeight'))==dimensions(files[c['imageDesktop']],c['imageDesktop']),'Splash image dimensions mismatch')
  require((c.get('logoWidth'),c.get('logoHeight'))==dimensions(files[c['logo']],c['logo']),'Splash logo dimensions mismatch')


def delivery(data):
 d=data.get('delivery',{'target':'local-preview'})
 require(isinstance(d,dict) and set(d)<={'target','favicon','form','no_form_reason','external_allowlist','allowlist_source','indexable'},'Unknown delivery fields')
 require(d.get('target') in {'local-preview','leadyo-upload'},'Unknown delivery target')
 if 'indexable' in d:require(type(d['indexable']) is bool,'delivery.indexable must be boolean')
 if d.get('no_form_reason'):require(isinstance(d['no_form_reason'],str) and d['no_form_reason'].strip(),'Record explicit user request for no form')
 if d.get('external_allowlist'):require(d.get('allowlist_source'),'External allowlist needs supplied authorization/source')
 for kind,hosts in d.get('external_allowlist',{}).items():
  require(kind in {'script','style','font'},'Unknown external resource category')
  require(isinstance(hosts,list) and all(re.fullmatch(r'[a-z0-9.-]+',h) for h in hosts),'Use exact approved hostnames')
 f=d.get('form',{});require(isinstance(f,dict) and set(f)<={'title','button','questions','privacy','third_party','requested_by'},'Unknown form configuration')
 if f:require(f.get('requested_by'),'Custom form content requires user request reference')
 for k,n in [('title',30),('button',12)]:
  if k in f:require(isinstance(f[k],str) and 0<len(f[k])<=n,'Invalid form '+k)
 require(isinstance(f.get('questions',[]),list) and len(f.get('questions',[]))<=5,'Maximum 5 questions')
 for q in f.get('questions',[]):
  require(set(q)<={'name','type','options','required','placeholder','value'},'Unknown question fields')
  require(isinstance(q.get('name'),str) and 0<len(q['name'])<=20,'Question name length')
  t=q.get('type','dropdown');require(t in {'dropdown','choice','text','hidden'},'Unknown question type')
  if 'required' in q:require(type(q['required'])==bool,'required must be boolean')
  if t in {'dropdown','choice'}:
   opts=q.get('options',[]);require(isinstance(opts,list) and 2<=len(opts)<=(5 if t=='choice' else 20) and all(isinstance(v,str) and 0<len(v)<=30 and '|' not in v for v in opts),'Invalid question options')
  if t=='hidden':require(isinstance(q.get('value'),str) and 0<len(q['value'])<=30,'Hidden value max 30')
  if 'placeholder' in q:require(isinstance(q['placeholder'],str) and '\n' not in q['placeholder'],'Single-line placeholder')
 for k in ['privacy','third_party']:
  if k in f:require(isinstance(f[k],str) and not re.search(r'<[^>]+>',f[k]),'Consent must be plain text')
 return d

def selectors(tokens):
 groups=[[]]
 for t in tokens:
  if t.type=='literal' and t.value==',':groups.append([])
  else:groups[-1].append(t)
 return [css.serialize(g).strip() for g in groups]

def adapt_css(source):
 """Remove legacy mock-form styling; retain approved own-site geometry."""
 def walk(rules):
  out=''
  for r in rules:
   if r.type=='qualified-rule':
    sels=selectors(r.prelude);kept=[]
    for s in sels:
     if re.search(r'\.lt-|#lt-form|\.reservation-form|\.form-(?:preview|result)',s):continue
     s=s.replace('[hidden]','.site-is-hidden')
     # All own-page selectors exclude descendants of the injected host.
     pseudo=re.search(r'::[\w-]+|(?<!:):(?:before|after|first-line|first-letter)\b',s)
     at=pseudo.start() if pseudo else len(s)
     s=s[:at]+':not(.lt-form-host *)'+s[at:];kept.append(s)
    if kept:
     body=css.serialize(r.content)
     if any(re.match(r'^(?:body|html)(?:[ :.#]|$)',x) for x in kept):body=re.sub(r'(?:-webkit-)?(?:user-select|touch-callout)\s*:\s*none\s*;?','',body)
     out+=','.join(kept)+'{'+body+'}\n'
   elif r.type=='at-rule':
    pre='@'+r.lower_at_keyword+' '+css.serialize(r.prelude)
    if r.content is None:out+=pre+';'
    elif r.lower_at_keyword in {'media','supports','layer','container'}:out+=pre+'{'+walk(css.parse_rule_list(r.content))+'}'
    else:out+=css.serialize([r])
   elif r.type=='error':raise ContractError('Invalid CSS')
  return out
 return walk(css.parse_stylesheet(source,skip_whitespace=True,skip_comments=True))

def adapt_upload(files,data,amap):
 d=delivery(data);require(d.get('favicon') in amap,'Leadyo upload requires delivery.favicon asset ID')
 path=amap[d['favicon']];require(path.endswith('.png'),'Favicon must be actual PNG');require(files[path].startswith(b'\x89PNG\r\n\x1a\n'),'Invalid PNG favicon')
 w,h=dimensions(files[path],path);require(w==h and w>=180,'Favicon must be square PNG >=180px')
 files['images/favicon.png']=files[path]
 cfg=d.get('form',{})
 for name,buf in list(files.items()):
  if name.endswith('.css'):files[name]=adapt_css(buf.decode()).encode();continue
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf.decode(),'html.parser')
  if d.get('indexable'):
   for meta in soup.find_all('meta',attrs={'name':'robots'}):meta.decompose()
  for node in soup.select('.building-tabs[hidden], .unit-panel[hidden]'):
   node['class']=list(node.get('class',[]))+['site-is-hidden']
  if data['features']['side_motion']:soup.html['class']=list(soup.html.get('class',[]))+['premium-side-pending']
  for marker in soup.select('[data-leadyo-form]'):
   for key in ['title','button']:
    if key in cfg:marker['data-'+key]=cfg[key]
   for q in cfg.get('questions',[]):
    child=soup.new_tag('div');child['data-leadyo-question']=q['name']
    for k in ['type','placeholder','value']:
     if k in q:child['data-'+k]=q[k]
    if 'options' in q:child['data-options']='|'.join(q['options'])
    if q.get('required'):child['data-required']=''
    marker.append(child)
  for form in soup.select('form[method=dialog]'):
   button=form.find('button');button['type']='button';button['class']=['site-dialog-close'];form.replace_with(button)
  for a in soup.select('[href]'):
   ref=a['href']
   if ref.endswith('#reserve'):a['href']=ref[:-len('#reserve')]+'#consultation'
   if ref.startswith('tel:'):a['href']='tel:{{PHONE_TEL}}'
  for node in soup.find_all(string=True):
   if node.parent.name in {'script','style'}:continue
   if data['identity']['phone'] in str(node):node.replace_with(str(node).replace(data['identity']['phone'],'{{PHONE}}'))
  footer=soup.find('footer');require(footer is not None,'Footer required')
  for label,key in zip(['상호','대표자','사업자등록번호','이메일','소재지'],BIZ):
   p=soup.new_tag('p');p['data-leadyo-biz-line']='';p.string=label+': {{'+key+'}}';footer.append(p)
  for key,attr in [('privacy','data-leadyo-privacy-text'),('third_party','data-leadyo-third-party-text')]:
   if key in cfg:
    t=soup.new_tag('template');t[attr]='';t.string=cfg[key];soup.body.append(t)
  link=soup.new_tag('link',rel='icon',href='images/favicon.png');soup.head.append(link)
  for s in soup.find_all('script',src=True):
   if s.get('defer') is None:s['defer']=''
  link=soup.new_tag('link',rel='stylesheet',href='css/leadyo-upload.css');soup.head.append(link)
  files[name]=str(soup).encode()
 s=files['js/site.js'].decode();start=s.index(" document.querySelectorAll('.reservation-form')");end=s.index('\n})();',start)
 files['js/site.js']=(s[:start]+s[end:]+"\ndocument.querySelectorAll('.site-dialog-close').forEach(b=>b.addEventListener('click',()=>b.closest('dialog').close()));\n").encode()
 files['css/leadyo-upload.css']=('img{max-width:100%;height:auto}\n.leadyo-consultation{max-width:100%;padding:44px 24px}\n#consultation .lt-form,#consultation-2 .lt-form{--cta:'+data['brand']['action']+';--cta-fg:'+data['brand']['on_action']+'}\n').encode()


def check_sizes(files):
 ordinary={k:v for k,v in files.items() if PurePosixPath(k).suffix.lower() not in MEDIA}
 require(len(ordinary)<=200,'More than 200 ordinary files')
 require(sum(map(len,ordinary.values()))<=50*MB,'Ordinary extracted total >50MB')
 require(sum(len(v) for k,v in files.items() if k not in ordinary)<=200*MB,'Media/PDF total >200MB')
 for k,v in files.items():
  suffix=PurePosixPath(k).suffix.lower();require(suffix in ORDINARY|MEDIA,'Disallowed extension: '+k)
  require(not k.startswith('/') and '..' not in PurePosixPath(k).parts and '\\' not in k,'Unsafe package path')
  limit=(30 if suffix=='.pdf' else 20 if suffix in {'.mp4','.webm'} else 10)*MB
  require(len(v)<=limit,'Individual size exceeded: '+k)
  require(not any(x in {'node_modules','.git','__pycache__'} for x in PurePosixPath(k).parts),'Development directory in ZIP')
  require(not re.search(r'(^|/)(?:readme|robots|sitemap|package|tsconfig|vite\.config|review)(?:[.-]|$)',k,re.I),'Non-delivery file: '+k)
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
  for k,v in ordinary.items():z.writestr(k,v)
 require(len(out.getvalue())<=30*MB,'Ordinary compressed ZIP >30MB')


def check_upload(files,data):
 d=delivery(data);check_sizes(files);check_images(files)
 require('index.html' in files,'index.html required at ZIP root')
 require('images/favicon.png' in files,'Missing favicon');buf=files['images/favicon.png']
 require(buf.startswith(b'\x89PNG\r\n\x1a\n'),'Favicon must be actual PNG');w,h=dimensions(buf,'favicon.png');require(w==h and w>=180,'Invalid favicon dimensions')
 allowed={'script':{'googleads.g.doubleclick.net'},'style':{'fonts.googleapis.com'},'font':{'fonts.gstatic.com'}}
 for kind,hosts in d.get('external_allowlist',{}).items():allowed[kind].update(hosts)
 def resource(name,ref,kind):
  u=urlsplit(ref)
  if u.scheme or u.netloc:
   require(u.scheme=='https' and not u.username and u.port in {None,443} and u.hostname in allowed.get(kind,set()),'External resource not approved: '+ref)
  else:require(local_ref(name,ref) in files,'Missing bundled resource: '+ref)
 subforms=0
 for name,buf in files.items():
  if name.endswith('.css'):
   s=buf.decode();require(not re.search(r'\{\{(?:PHONE|BIZ_)',s),'Tokens must be literal HTML');require(not any(x in s for x in BANNED),'Forbidden CSS selector (including comments): '+name)
   def rules(seq):
    for r in seq:
     require(r.type!='error','CSS parse error: '+name)
     if r.type=='qualified-rule':
      selector=css.serialize(r.prelude)
      if any(re.search(r'(?:#consultation(?:-2)?|\.leadyo-consultation)(?::not\(\.lt-form-host \*\))?$',sel) for sel in selectors(r.prelude)):
       decl=css.parse_declaration_list(r.content,skip_whitespace=True,skip_comments=True)
       require(all(x.type=='declaration' and x.lower_name in {'max-width','padding','padding-inline','padding-block','margin','margin-inline','margin-block','margin-top','margin-bottom','margin-left','margin-right','padding-top','padding-bottom','padding-left','padding-right','width','display','grid-template-columns','gap','align-items','text-align'} for x in decl),'Form wrapper allows spacing and responsive grid only; no height or clipping: '+selector+' '+css.serialize(r.content))
      for sel in selectors(r.prelude):
       classes=re.findall(r'\.(lt-[\w-]+)',sel.replace(':not(.lt-form-host *)',''))
       require(all(c in FORM_CLASSES for c in classes),'Unapproved form selector: '+sel)
       if classes:require(re.match(r'^#consultation(?:-\d+)? ',sel.strip()),'Form CSS must be section scoped: '+sel)
       if re.search(r'(?<![\w.-])(?:input|label|button|select|textarea|form)(?![\w-])',sel):require(':not(.lt-form-host *)' in sel and re.search(r'[.#][\w-]+',sel),'Form tag style must exclude injected host: '+sel)
     elif r.type=='at-rule' and r.content and r.lower_at_keyword in {'media','supports','layer','container'}:rules(css.parse_rule_list(r.content,skip_whitespace=True,skip_comments=True))
   rules(css.parse_stylesheet(s,skip_whitespace=True,skip_comments=True))
   require(not re.search(r'body[^{}]*\{[^}]*user-select\s*:\s*none',s,re.I),'Global selection blocker')
   for ref in re.findall(r'url\([\"\']?([^\)\"\']+)',s):
    if ref.startswith('data:image/svg+xml'):continue
    resource(name,ref,'style' if urlsplit(ref).hostname=='fonts.googleapis.com' else 'font' if '.woff' in ref or 'fonts.gstatic.com' in ref else 'image')
   for ref in re.findall(r'@import\s+[\"\']([^\"\']+)',s):resource(name,ref,'style')
  if name.endswith('.js'):
   s=buf.decode();require(not re.search(r'\{\{(?:PHONE|BIZ_)|reservation-form|reportValidity|form-result|recaptcha|turnstile|fetch\s*\(|XMLHttpRequest|sendBeacon|WebSocket',s,re.I),'Mock form, token or network API in JS: '+name)
   require(not re.search(r'https?://',s),'External JS URL needs a reviewed explicit integration: '+name)
  if not name.endswith('.html'):continue
  require('/' not in name,'Subpages must be siblings of index.html')
  s=buf.decode();soup=BeautifulSoup(s,'html.parser')
  require(re.search(r'<!doctype html>',s,re.I) and soup.html and soup.html.get('lang')=='ko' and soup.head and soup.body,'HTML structure/lang required: '+name)
  require(soup.find('meta',charset=re.compile('utf-8',re.I)) and soup.find('meta',attrs={'name':'viewport'}) and soup.title and soup.title.get_text(strip=True) and soup.find('meta',attrs={'name':'description','content':True}),'Document metadata required: '+name)
  if d.get('indexable'):
   require(not soup.find('meta',attrs={'name':'robots','content':re.compile(r'\b(?:noindex|nofollow)\b',re.I)}),'Search-ready upload still blocks indexing: '+name)
  require(not soup.find(['form','input','textarea','embed','object']),'Custom form or embedded PDF forbidden: '+name)
  require(not soup.select('button[type=submit]'),'Custom submit forbidden')
  require(soup.find('link',rel='icon',href='images/favicon.png'),'Favicon link required')
  require(not soup.find('link',rel='canonical'),'Canonical requires verified domain; not supported by this release')
  for tag in soup.find_all(True):
   require(not any(k.startswith('on') for k in tag.attrs),'Inline event handlers forbidden')
   require(tag.name!='style' and not tag.has_attr('style'),'Use bundled inspected CSS; inline styles forbidden')
   for k,v in tag.attrs.items():
    if isinstance(v,str):require(not v.lstrip().lower().startswith('javascript:'),'javascript URL forbidden')
   if tag.name=='script':
    require(tag.get('src') and tag.has_attr('defer'),'Bundled/approved deferred scripts only');resource(name,tag['src'],'script')
   if tag.name=='link' and 'stylesheet' in tag.get('rel',[]):resource(name,tag.get('href',''),'style')
   if tag.name=='link' and 'preload' in tag.get('rel',[]):resource(name,tag.get('href',''),tag.get('as','image'))
   if tag.name in {'img','video','audio','source'}:
    for key in ['src','poster']:
     if tag.get(key):resource(name,tag[key],'image')
   if tag.name=='iframe':require(urlsplit(tag.get('src','')).scheme=='https' and urlsplit(tag['src']).hostname in {'youtube-nocookie.com','www.youtube-nocookie.com'},'Only privacy-enhanced YouTube iframe allowed')
   if tag.name=='a':
    href=tag.get('href','')
    if href.startswith('tel:'):require(href=='tel:{{PHONE_TEL}}','Hard-coded telephone')
    if urlsplit(href).path.lower().endswith('.pdf'):require(tag.get('target')=='_blank' and 'noopener' in tag.get('rel',[]),'PDF must open safe new tab')
    require('{{BIZ_EMAIL}}' not in href,'Business email must be plain text')
  require('{{PHONE}}' in s and 'tel:{{PHONE_TEL}}' in s,'HTML telephone tokens required')
  require(data['identity']['phone'] not in s,'Actual telephone leaked into upload HTML')
  for key in BIZ:
   nodes=[n for n in soup.select('footer p[data-leadyo-biz-line]') if '{{'+key+'}}' in n.get_text()]
   require(len(nodes)==1 and len(re.findall(r'\{\{BIZ_',nodes[0].get_text()))==1,'Individual business token line required: '+key)
  for marker in soup.select('[data-leadyo-biz-line]'):require(marker.name=='p' and marker.find_parent('footer') and not marker.find(True),'Business marker must be a plain footer line')
  forms=soup.select('[data-leadyo-form]')
  if name=='index.html' and not d.get('no_form_reason'):require(forms,'Home form marker required')
  if d.get('no_form_reason'):require(not forms,'Explicit no-form output must omit markers')
  if forms and name!='index.html':subforms+=1
  for marker in forms:
   require(marker.name=='div' and marker.find_parent('section',id=re.compile(r'^consultation(?:-\d+)?$')),'Form must be in consultation section')
   for ancestor in [marker]+list(marker.parents):
    require(not ancestor.has_attr('hidden') and ancestor.name not in {'details','template'} and ancestor.get('role')!='tabpanel','Form hidden/collapsed')
    require(not ancestor.get('style'),'Inline styles around form are not allowed')
   require(len(marker.get('data-title',''))<=30 and len(marker.get('data-button',''))<=12,'Form text length exceeded')
   children=marker.find_all(recursive=False);require(len(children)<=5,'Too many questions')
   require(not any(str(n).strip() for n in marker.contents if not getattr(n,'name',None) and not isinstance(n,Comment)),'Text in form marker')
   for child in children:
    require(child.name=='div' and child.has_attr('data-leadyo-question') and not child.contents,'Questions must be direct empty divs')
    q={'name':child['data-leadyo-question']}
    for key in ['type','placeholder','value']:
     if child.has_attr('data-'+key):q[key]=child['data-'+key]
    if child.has_attr('data-options'):q['options']=child['data-options'].split('|')
    delivery({'delivery':{'target':'leadyo-upload','form':{'requested_by':'markup-validation','questions':[q]}}})
  require(len(soup.select('[data-leadyo-question]'))==sum(len(x.select('[data-leadyo-question]')) for x in forms),'Orphan question marker')
  for attr in ['data-leadyo-privacy-text','data-leadyo-third-party-text']:
   nodes=soup.select('['+attr+']');require(len(nodes)<=1 and all(n.name=='template' and not n.find(True) and n.find_parent('body') for n in nodes),'Consent template must be unique plain text in body')
 require(subforms<=10,'More than 10 form subpages')
 return {'result':'pass','stage':'leadyo-static','platform_preview':'not_verified','files':len(files)}
