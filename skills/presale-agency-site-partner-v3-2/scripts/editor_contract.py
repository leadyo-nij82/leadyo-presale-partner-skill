"""Validated per-skeleton design overrides; sample copy never overwrites project data."""
import json,re,hashlib
from pathlib import Path
from video_section import validate_sample
ROOT=Path(__file__).resolve().parents[1]
DEVICES=('desktop-expanded','mobile-fixed')
NUMBERS={'font-size':(8,120),'line-height':(1,3),'padding-top':(0,200),'padding-bottom':(0,200),'padding-left':(0,200),'padding-right':(0,200),'margin-top':(0,200),'margin-bottom':(0,200),'gap':(0,120),'border-radius':(0,100),'max-width':(40,1920)}
ENUMS={'text-align':('left','center','right'),'font-weight':('400','500','600','700','800'),'object-fit':('cover','contain'),'aspect-ratio':('auto','1 / 1','16 / 9','16 / 10','4 / 3')}
COLORS=('color','background-color')
MAP_CROP_ID='location-map'
MAP_CROP_SCALE=10000

def validate_map_crop(crop):
 if not isinstance(crop,dict) or set(crop)!={'x','y','width','height'} or any(type(v) is not int for v in crop.values()):
  raise ValueError('지도 영역 값이 올바르지 않습니다')
 x,y,w,h=(crop[key] for key in ('x','y','width','height'))
 if min(x,y)<0 or min(w,h)<100 or x+w>MAP_CROP_SCALE or y+h>MAP_CROP_SCALE:
  raise ValueError('지도 영역은 이미지 안에서 가로·세로 각각 1% 이상이어야 합니다')

def empty():return {'schema':1,'styles':{d:{} for d in DEVICES},'content':{}}
def validate(d):
 if not isinstance(d,dict) or set(d)-{'map_crop','video_sample'}!={'schema','styles','content'} or d['schema']!=1:raise ValueError('잘못된 편집 데이터')
 if 'map_crop' in d:validate_map_crop(d['map_crop'])
 if 'video_sample' in d:validate_sample(d['video_sample'])
 if set(d['styles'])!=set(DEVICES) or not isinstance(d['content'],dict):raise ValueError('잘못된 화면 설정')
 def selector(s):
  if s!=':scope' and not re.fullmatch(r'@role-[a-f0-9]{16}',s) and not re.fullmatch(r'[a-z][a-z0-9-]*:nth-of-type\([1-9][0-9]*\)(?: > [a-z][a-z0-9-]*:nth-of-type\([1-9][0-9]*\))*',s):raise ValueError('요소 경로가 올바르지 않습니다')
  if len(s)>1500:raise ValueError('요소 경로가 너무 깁니다')
 for device,rules in d['styles'].items():
  if not isinstance(rules,dict) or len(rules)>300:raise ValueError('스타일 항목 초과')
  for sel,props in rules.items():
   selector(sel)
   if not isinstance(props,dict):raise ValueError('잘못된 속성')
   for key,v in props.items():
    if key in NUMBERS:
     lo,hi=NUMBERS[key]
     if type(v) not in (int,float) or not lo<=v<=hi:raise ValueError(key+' 범위 오류')
    elif key in ENUMS:
     if v not in ENUMS[key]:raise ValueError(key+' 값 오류')
    elif key in COLORS:
     if not isinstance(v,str) or not re.fullmatch('#[0-9a-fA-F]{6}',v):raise ValueError('색상 형식 오류')
    else:raise ValueError('허용하지 않는 스타일: '+key)
 for sel,entry in d['content'].items():
  if not (isinstance(sel,str) and sel.startswith('sample:') and len(sel)<=10000):selector(sel)
  if not isinstance(entry,dict) or len(entry)!=1:raise ValueError('잘못된 샘플 내용')
  if 'text' in entry:
   if not isinstance(entry['text'],str) or len(entry['text'])>5000:raise ValueError('문구 길이 초과')
  elif 'image' in entry:
   if not isinstance(entry['image'],str) or len(entry['image'])>2800000 or not re.fullmatch(r'data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+',entry['image']):raise ValueError('PNG/JPG/WebP 이미지만 지원합니다')
  else:raise ValueError('샘플 형식 오류')
 return d

def read(folder):
 p=folder/'editor.json'
 return validate(json.loads(p.read_text())) if p.exists() else empty()

def compile_css(d):
 validate(d);lines=['/* Visual editor overrides. Sample copy/images live in editor.json. */']
 for device,rules in d['styles'].items():
  for sel,props in sorted(rules.items()):
   if not props:continue
   css=';'.join(k+':'+str(v)+('px' if k in NUMBERS and k!='line-height' else '')+' !important' for k,v in sorted(props.items()))
   target='__SCOPE__:where(body[data-layout="'+device+'"] *)'+('' if sel==':scope' else (' [data-editor-id="'+sel[1:]+'"]' if sel.startswith('@') else ' > '+sel))
   lines.append(target+'{'+css+'}')
 # Important declarations in a layer outrank unlayered template defaults.
 return lines[0]+'\n@layer skeleton-editor {\n'+'\n'.join(lines[1:])+'\n}\n' if len(lines)>1 else lines[0]+'\n'

def revision(d):return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()


def annotate(section, namespace=None):
 """Roles depend on semantic structure, never sibling order, material count or copy.
 Repeated card roles intentionally share an ID; one design edit styles every card.
 Explicit template data-editor-id values are preserved.
 """
 def visit(node,parent):
  classes=sorted(c for c in node.get('class',[]) if c not in ('active','selected','is-active','open','is-open'))
  key=parent+'/'+node.name+('.'+'.'.join(classes) if classes else '')
  if node.has_attr('data-editor-id'):key=node['data-editor-id']
  
  if not node.has_attr('data-editor-id'):node['data-editor-id']='role-'+hashlib.sha256(key.encode()).hexdigest()[:16]
  for child in node.find_all(recursive=False):
   # These notices were previously attached after the root had a role ID.
   # Keep their saved selectors when the shared generator attaches them earlier.
   moved_notice = node is section and (
    (section.get('id') in ('s-siteplan','s-landscape') and 'section-notices' in child.get('class',[]))
    or child.has_attr('data-preview-legacy-path')
   )
   visit(child,node['data-editor-id'] if moved_notice else key)
 visit(section,namespace or section.get('id','section'))
 return section
