"""Shared mobile CTA, wrapped unit navigation and image framing contract."""
from bs4 import BeautifulSoup

PHONE='<svg class="bar-icon" aria-hidden="true" focusable="false" viewBox="0 0 32 30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 4h5l2 6-3 3a20 20 0 0 0 8 8l3-3 6 2v5c0 2-2 3-4 2C13 25 5 17 4 8c0-2 1-4 3-4Z"></path></svg>'
CALENDAR='<svg class="bar-icon" aria-hidden="true" focusable="false" viewBox="0 0 32 30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="6" width="22" height="21" rx="2"></rect><path d="M10 3v6M22 3v6M5 13h22M11 18h3M19 18h2M11 23h3"></path></svg>'

def validate(data):
 for asset in data['assets'].values():
  if asset.get('media_role') not in [None,'photo','diagram']:raise ValueError('Invalid asset media_role')
  processing=asset.get('processing')
  if processing is not None:
   if not isinstance(processing,dict) or set(processing)!={'method','original_asset','approved','note'}:raise ValueError('Image processing needs method, original, approval and note')
   if processing['method'] not in {'ai-restore','ai-outpaint','crop'} or processing['approved'] is not True or not isinstance(processing['note'],str) or not processing['note'].strip():raise ValueError('Unapproved or incomplete image processing')
   original=processing['original_asset']
   if original not in data['assets'] or data['assets'][original] is asset or data['assets'][original]['path']==asset['path']:raise ValueError('Keep a separate original image asset')
   if processing['method'].startswith('ai-') and (asset.get('media_role')=='diagram' or data['assets'][original].get('media_role')=='diagram'):raise ValueError('Do not reconstruct factual diagrams with AI')
  if 'framing' not in asset:continue
  frame=asset['framing']
  if not isinstance(frame,dict) or set(frame)!={'fit','position'} or frame['fit'] not in {'cover','full'}:raise ValueError('Image framing requires fit cover/full and position')
  pos=frame['position']
  if not isinstance(pos,list) or len(pos)!=2 or not all(type(x) in (int,float) and 0<=x<=100 for x in pos):raise ValueError('Image focal position must contain two percentages in 0..100')

def colors(data,contrast):
 brand=data['brand']['background'];rgb=[int(brand[i:i+2],16) for i in (1,3,5)]
 # A related tint on dark brands, shade on light brands. Keep the reservation exactly branded.
 white=contrast(brand,'#ffffff');target=255 if white>=4.5 else 0
 phone='#'+''.join(f'{round(v*.76+target*.24):02x}' for v in rgb)
 on_phone=max(['#ffffff','#000000'],key=lambda c:contrast(phone,c))
 return phone,on_phone

def apply(files,data,amap,contrast):
 reverse={v:k for k,v in amap.items()};rules=[]
 for name,buf in list(files.items()):
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf,'html.parser')
  for cls,icon in [('bar-tel',PHONE),('bar-reserve',CALENDAR)]:
   link=soup.select_one('.bar > .'+cls);label=link.get_text(strip=True);link.clear()
   link.append(BeautifulSoup(icon,'html.parser').svg);span=soup.new_tag('span');span.string=label;link.append(span)
  for img in soup.select('main img[data-media-role]'):
   key=reverse[img['src']]
   if data['assets'][key].get('media_role'):img['data-media-role']=data['assets'][key]['media_role']
  for img in soup.select('main img[data-media-role="photo"]'):
   key=reverse[img['src']];frame=data['assets'][key].get('framing',{'fit':'cover','position':[50,50]})
   if img.find_parent(class_='source-gallery'):frame={'fit':'full','position':[50,50]}
   img['data-photo-id']=key;img['data-media-fit']=frame['fit']
   parent=img.parent;parent['class']=[*parent.get('class',[]),'media-photo-frame' if frame['fit']=='cover' else 'media-photo-full']
   x,y=frame['position'];rules.append(f'img[data-photo-id="{key}"]{{object-position:{x}% {y}%}}')
  link=soup.new_tag('link',rel='stylesheet',href='css/mobile-patterns.css');soup.head.append(link)
  files[name]=str(soup).encode()
 phone,on_phone=colors(data,contrast)
 files['css/project-tokens.css']+=(f'\n:root{{--sticky-phone:{phone};--sticky-on-phone:{on_phone};--sticky-reserve:{data["brand"]["background"]};--sticky-on-reserve:{data["brand"]["on_brand"]}}}\n'+'\n'.join(sorted(set(rules)))).encode()

def unit_tab_columns(count, limit):
 rows = (count + limit - 1) // limit
 return (count + rows - 1) // rows


def inspect(files,data):
 for name,buf in files.items():
  if not name.endswith('.html'):continue
  soup=BeautifulSoup(buf,'html.parser');bar=soup.select_one('.bar')
  if not bar or len(bar.select(':scope > a'))!=2:raise ValueError('Mobile sticky requires exactly two actions')
  for cls,label in [('bar-tel','전화상담'),('bar-reserve','방문예약')]:
   link=bar.select_one('.'+cls);icon=link.select_one('svg.bar-icon') if link else None
   if not icon or icon.get('aria-hidden')!='true' or not link.select_one('span') or link.get_text(strip=True)!=label:raise ValueError('Sticky icon/label missing or changed: '+cls)
  for tabs in soup.select('.unit-tabs'):
   n=len(tabs.select('[role=tab]'))
   for size, limit in [('desktop', 7), ('mobile', 5)]:
    expected = str(unit_tab_columns(n, limit)) if n > 1 else None
    if tabs.get(f'data-unit-cols-{size}') != expected:
     raise ValueError('Unit tab column count mismatch')
  for img in soup.select('main img[data-media-role="photo"]'):
   fit=img.get('data-media-fit');expected='media-photo-frame' if fit=='cover' else 'media-photo-full'
   if fit not in ['cover','full'] or expected not in img.parent.get('class',[]):raise ValueError('Photo framing missing')
  for img in soup.select('main img[data-media-role="diagram"]'):
   if img.find_parent(class_='media-photo-frame'):raise ValueError('Information image must not be cropped')
