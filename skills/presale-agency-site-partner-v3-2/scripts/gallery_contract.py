"""Source-led promotional galleries. Selection records stay outside delivered HTML."""
import html, re
import skeletons
from pathlib import Path
from bs4 import BeautifulSoup
SECTIONS={'s-premium','s-landscape','s-community','s-interior'}
ORIGINAL_LINK_SECTIONS={'s-landscape','s-community'}
KINDS={'photo','image-cut','render','aerial','diagram','siteplan-detail'}
FITTED_KINDS={'photo','image-cut','render','aerial'}
LABELS={'image-cut':'※ 이미지컷','render':'※ CG · 실제와 다를 수 있습니다.','aerial':'※ 조감도 · 실제와 다를 수 있습니다.'}
PREMIUM_OPTIONS={'lightbox','photo_fit','kind_notice_overrides'}
def need(ok,msg):
 if not ok:raise ValueError('Gallery: '+msg)
def text(v):return isinstance(v,str) and bool(v.strip()) and "@@" not in v
def validate(d):
 galleries=d.get('section_galleries',{})
 need(isinstance(galleries,dict) and set(galleries)<=SECTIONS,'unsupported gallery section')
 review=d.get('image_review')
 if review is not None:
  need(isinstance(review,dict) and set(review)=={'reviewed_sources','selection_note','repetition_note'},'invalid image review')
  need(isinstance(review['reviewed_sources'],list) and review['reviewed_sources'] and all(s in d['sources'] for s in review['reviewed_sources']),'review PDF/official sources before selection')
  need(text(review['selection_note']) and text(review['repetition_note']),'record candidate selection and cross-section repetition review')
 if d.get('production'):
  need(review is not None,'new production requires image review')
  for record in d.get('intake',{}).values():
   if record.get('source'):need(record['source'] in review['reviewed_sources'],'review provided PDF/official source before selecting images')
  for sid in SECTIONS-{'s-interior'}:need(sid in galleries or sid in d.get('home_sections',{}),'plan or explicitly omit '+sid)
  need(not d.get('interior_gallery'),'migrate production interior to section_galleries')
 for sid,cfg in galleries.items():
  need(sid not in d.get('home_sections',{}),'gallery conflicts with omission '+sid)
  need(not(sid=='s-interior' and d.get('interior_gallery')),'two competing interior sources')
  required={'title','description','source','items'}
  override_fields=PREMIUM_OPTIONS if sid=='s-premium' else set()
  need(isinstance(cfg,dict) and required<=set(cfg)<=required|{'section_notices'}|override_fields,'invalid gallery configuration')
  need(type(cfg.get('lightbox',True)) is bool,'premium lightbox must be boolean')
  need(cfg.get('photo_fit','contain') in ('contain','cover'),'invalid premium photo fit')
  overrides=cfg.get('kind_notice_overrides',{})
  need(isinstance(overrides,dict) and overrides.keys()<=LABELS.keys() and all(text(v) for v in overrides.values()),'invalid premium image notice override')
  description = cfg['description']
  need(text(cfg['title']) and (text(description) or (sid=='s-community' and description=='')) and cfg['source'] in d['sources'],'gallery copy needs source')
  need(isinstance(cfg['items'],list) and cfg['items'],'gallery must have material; omit empty sections')
  need(isinstance(cfg.get('section_notices',[]),list) and all(text(n) for n in cfg.get('section_notices',[])),'invalid section notices')
  common=section_notices(cfg)
  seen=set()
  for item in cfg['items']:
   required={'asset','kind','caption','alt','purpose','selection_reason','required_notices'}
   need(isinstance(item,dict) and required<=set(item)<=required|{'crop','kind_label_embedded','title','description','stat','importance','fit'},'invalid gallery item')
   need(item['asset'] in d['assets'],'unknown gallery asset');asset=d['assets'][item['asset']]
   need(asset['source'] in d['sources'],'asset source missing')
   if review:need(asset['source'] in review['reviewed_sources'],'selected image source not reviewed')
   need(item['kind'] in KINDS,'unknown image kind')
   if 'fit' in item:
    need(sid=='s-premium' and item['kind'] in FITTED_KINDS and item['fit'] in ('cover','contain'),
         'per-item fit requires a premium-grid photo, illustration, render or aerial image')
   for field in ['title','description','stat']:
    if field in item:need(text(item[field]),'invalid '+field)
   if 'importance' in item:need(type(item['importance']) is int and 1<=item['importance']<=3,'importance must be 1–3')
   need(all(text(item[k]) for k in ['caption','alt','selection_reason']),'caption, alt and selection reason required')
   need(item['purpose'] in {'theme','position-structure'},'invalid purpose')
   need(asset['path'] not in seen,'do not duplicate one image to fill slots');seen.add(asset['path'])
   need(type(item.get('kind_label_embedded',False)) is bool,'embedded kind label must be boolean')
   notes=item['required_notices'];need(isinstance(notes,list) and all(text(n) for n in notes),'invalid required notices')
   need(not set(normalize_notice(n) for n in notes)&set(common),'individual conditions must not be duplicated in section notices')
   if item['kind']=='siteplan-detail':need(item['purpose']=='position-structure','siteplan details are for location/structure, not decorative filler')
   crop=item.get('crop')
   if crop is not None:
    need(isinstance(crop,dict) and set(crop)=={'original_asset','reason','removed_notices'},'crop record needs original, reason and removed notices')
    need(crop['original_asset'] in d['assets'] and crop['original_asset']!=item['asset'] and text(crop['reason']),'preserve separate original crop source')
    need(isinstance(crop['removed_notices'],list) and all(text(n) and n in notes for n in crop['removed_notices']),'preserve every removed notice in the section footer')
   if item['kind'] in {'diagram','siteplan-detail'}:
    need(asset.get('media_role')!='photo','diagram cannot be marked as photo')
    need(not asset.get('processing',{}).get('method','').startswith('ai-'),'AI cannot reconstruct information diagrams')

def normalize_notice(n):
 return '※ '+n.strip().lstrip('※').strip()

def section_notices(cfg):
 return list(dict.fromkeys(normalize_notice(n) for row in cfg.get('section_notices',[]) for n in re.split(r'※',row) if n.strip()))

def notices(item, labels=LABELS):
 label=labels.get(item['kind'])
 embedded=item.get('kind_label_embedded',False)
 notes=item['required_notices']
 if embedded and item['kind']=='image-cut':
  # An exact duplicate of the embedded image-cut label adds no disclosure.
  # Keep notices removed by cropping and any additional conditions.
  restored=set(map(normalize_notice,item.get('crop',{}).get('removed_notices',[])))
  notes=[n for n in notes if normalize_notice(n)!=normalize_notice(label) or normalize_notice(n) in restored]
 values=([label] if label and not embedded else [])+notes
 return list(dict.fromkeys(normalize_notice(n) for n in values))
def all_notices(cfg):
 values=section_notices(cfg)
 labels=LABELS|cfg.get('kind_notice_overrides',{})
 image_cut_label=normalize_notice(labels['image-cut'])
 image_cuts=[item for item in cfg['items'] if item['kind']=='image-cut']
 if (image_cut_label in values and image_cuts
     and all(item.get('kind_label_embedded',False) for item in image_cuts)):
  values.remove(image_cut_label)
 kind_notices={normalize_notice(label) for label in labels.values()}
 for item in cfg['items']:
  for n in notices(item,labels):
   # A shared kind label is shown once; item-specific conditions retain their subject.
   value=n if n in kind_notices else '※ '+item['caption']+': '+n.removeprefix('※ ')
   if value not in values:values.append(value)
 return values

def static_frame(cfg,item):
 return not cfg.get('lightbox',True) and item['kind'] not in {'diagram','siteplan-detail'} and not item.get('crop')

def template(soup,d,page="index.html"):
 esc=lambda v:html.escape(str(v),quote=True)
 for sid,cfg in d.get('section_galleries',{}).items():
  section=soup.find(id=sid)
  if section is None:continue
  # A configured gallery is the complete current content model. Older slot
  # values stay in the project and are used when no gallery is configured.
  section.clear();section['class']=['ly-pattern','source-gallery-section'];section['data-pattern']='source-gallery';section['data-gallery-count']=str(len(cfg['items']))
  section.append(BeautifulSoup(skeletons.render_gallery(d,sid,page,cfg),'html.parser'))
  if sid=='s-premium' and ('lightbox' in cfg or 'photo_fit' in cfg or any('fit' in item for item in cfg['items'])):
   kind=skeletons.selected(d,'premium',page)['id']
   need(kind=='premium-grid','premium presentation options require the premium grid')
   if 'photo_fit' in cfg:section['data-gallery-photo-fit']=cfg['photo_fit']
   for frame,item in zip(section.select('.source-gallery-link'),cfg['items']):
    frame['data-image-kind']=item['kind']
    if 'fit' in item:frame['data-gallery-item-fit']=item['fit']
    if static_frame(cfg,item):
     frame.name='div'
     frame.attrs.pop('href',None)
     frame.attrs.pop('aria-label',None)
     frame['data-static-gallery-image']=''
  if all_notices(cfg):
   section.append(BeautifulSoup('<p class="pattern-note gallery-section-notices" data-note-owner="'+sid+'">'+'<br>'.join(esc(n) for n in all_notices(cfg))+'</p>','html.parser').p)
 return soup

def styles(files,d):
 if not d.get('section_galleries'):
  files.pop('css/source-gallery.css',None);return
 for name,buf in list(files.items()):
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf.decode(),'html.parser')
  if soup.select_one('.source-gallery'):
   soup.head.append(soup.new_tag('link',rel='stylesheet',href='css/source-gallery.css'));files[name]=str(soup).encode()

def inspect(files,d):
 amap={k:'media/image-'+str(i).zfill(3)+Path(v['path']).suffix.lower() for i,(k,v) in enumerate(d['assets'].items())}
 for sid,cfg in d.get('section_galleries',{}).items():
  found=False
  for name,buf in files.items():
   if not name.endswith('.html'):continue
   doc=BeautifulSoup(buf,'html.parser');section=doc.find(id=sid)
   if section is None:continue
   need(not section.select('.source-gallery-supplement'),'legacy supplement in current gallery '+sid)
   if sid not in ORIGINAL_LINK_SECTIONS:
    need(not section.select('.source-gallery-original'),'unexpected gallery original link '+sid)
   found=True;figures=section.select('.source-gallery-item')
   need(len(figures)==len(cfg['items']),'gallery count drift '+sid)
   need(section.get('data-gallery-count')==str(len(figures)),'gallery layout count drift')
   actual_notes=doc.select('.gallery-section-notices[data-note-owner="'+sid+'"]')
   wanted_notes=all_notices(cfg)
   need(len(actual_notes)==(1 if wanted_notes else 0),'section notice block drift')
   if wanted_notes:
    lines=actual_notes[0].get_text('\n').splitlines()
    # A section can add its own advisory after the source gallery notices.
    need([line for line in lines if line in wanted_notes]==wanted_notes and
         len(actual_notes[0].find_all('br'))==len(lines)-1,'section notices must appear once, on separate lines')
   if sid=='s-community' and section.select_one('.community-chapters, .community-tabs'):
    need(sorted(int(fig.get('data-gallery-index',-1)) for fig in figures)==list(range(len(figures))),'community item indices missing or duplicated')
    figures=sorted(figures,key=lambda fig:int(fig['data-gallery-index']))
   for fig,item in zip(figures,cfg['items']):
    need(fig.img and fig.img['alt']==item['alt'] and fig.img['src']==amap[item['asset']],'wrong gallery image/alt')
    caption=fig.select_one('.source-gallery-caption')
    need(caption and caption.get_text()==item['caption'],'gallery caption drift')
    if sid=='s-community' and item.get('title'):
     need(caption.has_attr('hidden'),'community secondary caption must be hidden')
    if sid in ('s-landscape','s-community') and not item.get('title'):
     description=fig.select_one('.source-gallery-description')
     if description:
      need(caption.find_next_sibling(class_='source-gallery-description') is description,
           'caption used as a title must precede the description')
    for field in ['title','description','stat']:
     node=fig.select_one('.source-gallery-'+field)
     if not node and sid=='s-community' and len(figures)==1:
      node=section.select_one('[data-community-intro] .source-gallery-'+field)
     need((node.get_text() if node else '')==item.get(field,''),'gallery '+field+' drift')
    link=fig.select_one('.source-gallery-link')
    if 'fit' in item:
     need(link and link.get('data-gallery-item-fit')==item['fit'],'gallery item fit drift')
    if static_frame(cfg,item):
     need(link and link.name=='div' and link.has_attr('data-static-gallery-image') and not link.find('a'),'gallery static frame changed')
    elif sid=='s-premium':
     need(link and not link.has_attr('href') and not link.has_attr('data-image-lightbox'),'premium image must be static')
    else:
     need(link and link.has_attr('data-image-lightbox') and link.get('href')==amap[item['asset']],'gallery lightbox missing or wrong image')
    actual=[n.get_text() for n in fig.select('.source-gallery-notice')]
    need(not actual,'item notices must be consolidated below the section')
    if sid in ORIGINAL_LINK_SECTIONS and item.get('crop'):
     original=fig.select_one('.source-gallery-original[data-image-lightbox]')
     need(original and original['href']==amap[item['crop']['original_asset']],'full original link missing or incorrect')
  need(found,'configured gallery is not rendered '+sid)
