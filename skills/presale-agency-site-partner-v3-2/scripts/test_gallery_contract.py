"""Official promotional image contract, variable counts and deliberate failures."""
import copy,json,shutil,tempfile
from pathlib import Path
from PIL import Image
from bs4 import BeautifulSoup
import site_factory as f
import gallery_contract as g
results=[]
def check(name,fn,reject=False):
 try:fn()
 except (ValueError,KeyError,TypeError,AssertionError):
  if not reject:raise
  results.append({'test':name,'result':'pass','expected':'rejected'});return
 assert not reject,'Unexpected acceptance: '+name
 results.append({'test':name,'result':'pass'})
def configure(d,count):
 ids=list(d['assets'])[:count]
 d['image_review']={'reviewed_sources':list(d['sources']),'selection_note':'가상 이미지로 레이아웃 회귀 검사','repetition_note':'검사용 섹션 반복, 실제 홍보 기획 아님'}
 def item(a,i):return {'asset':a,'kind':['image-cut','render','aerial','diagram','photo'][i%5],'caption':'가상 자료 '+str(i+1),'alt':'검사용 공식 홍보 자료 '+str(i+1),'purpose':'theme','selection_reason':'가상 형상 검증','required_notices':['예정 시설 · 실제와 다를 수 있습니다.']}
 d['section_galleries']={sid:{'title':'가상 홍보 이미지','description':'실서비스 자료가 아닌 검사 자료','source':next(iter(d['sources'])),'items':[item(a,i) for i,a in enumerate(ids)]} for sid in sorted(g.SECTIONS)}
 return d

def run():
 for example in ['compact-property','second-property']:
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);src=f.ROOT/'examples'/example;shutil.copytree(src/'media',root/'media')
   original=f.read(src/'project.json');Image.new('RGB',(192,192),'#143445').save(root/'media/favicon.png');original['assets']['favicon']={'path':'media/favicon.png','source':next(iter(original['sources']))}
   def build(d):
    p=root/'project.json';p.write_text(json.dumps(d,ensure_ascii=False));return f.expected(p)[1]
   for layout in ['mobile-fixed','desktop-expanded']:
    for product in ['basic','premium']:
     for target in ['local-preview','leadyo-upload']:
      for count in ([1,2,3,5] if example=='second-property' else [2]):
       d=configure(copy.deepcopy(original),count);d.update(layout=layout,product=product,features={'splash':False,'side_motion':False},delivery={'target':target,'favicon':'favicon'})
       fs=build(d);check(f'{example} {layout} {product} {target} {count} images',lambda:g.inspect(fs,d))
   d=configure(copy.deepcopy(original),1);d.update(layout='desktop-expanded',features={'splash':False,'side_motion':False},delivery={'target':'local-preview'})
   item=d['section_galleries']['s-landscape']['items'][0];item['crop']={'original_asset':list(d['assets'])[1],'reason':'가상 크롭 형상 검사','removed_notices':['예정 시설 · 실제와 다를 수 있습니다.']}
   check(example+' crop original preserved',lambda:build(d))
   mutations=[
    ('unknown source',lambda x:x['assets'][item['asset']].update(source='missing')),
    ('empty gallery',lambda x:x['section_galleries']['s-landscape'].update(items=[])),
    ('duplicate filler',lambda x:x['section_galleries']['s-landscape']['items'].append(copy.deepcopy(item))),
    ('missing selection reason',lambda x:x['section_galleries']['s-landscape']['items'][0].update(selection_reason='')),
    ('crop lost notice',lambda x:x['section_galleries']['s-landscape']['items'][0].update(required_notices=[])),
    ('crop lost original',lambda x:x['section_galleries']['s-landscape']['items'][0]['crop'].update(original_asset='missing')),
    ('siteplan decorative filler',lambda x:x['section_galleries']['s-landscape']['items'][0].update(kind='siteplan-detail')),
    ('unknown kind',lambda x:x['section_galleries']['s-landscape']['items'][0].update(kind='unknown')),
    ('conflicting omission',lambda x:x.update(home_sections={'s-landscape':'no material'})),
    ('unreviewed selected source',lambda x:x['image_review'].update(reviewed_sources=[])),
    ('reserved token in caption',lambda x:x['section_galleries']['s-landscape']['items'][0].update(caption='@@C:brand@@')),
   ]
   for name,edit in mutations:
    bad=copy.deepcopy(d);edit(bad);check(example+' '+name,lambda:g.validate(bad),True)
   d['section_galleries']['s-landscape']['items'][0].update(kind='siteplan-detail',purpose='position-structure')
   check(example+' useful siteplan detail allowed',lambda:build(d))
   fs=build(d);doc=BeautifulSoup(fs['index.html'],'html.parser');doc.select_one('.gallery-section-notices[data-note-owner="s-landscape"]').decompose();fs['index.html']=str(doc).encode();check(example+' rendered notice removed',lambda:g.inspect(fs,d),True)
   fs=build(d);doc=BeautifulSoup(fs['index.html'],'html.parser');doc.select_one('#s-landscape .source-gallery-original').decompose();fs['index.html']=str(doc).encode();check(example+' rendered original removed',lambda:g.inspect(fs,d),True)
   d['production']=True;d.pop('image_review');check(example+' new production review mandatory',lambda:g.validate(d),True)
 print(json.dumps({'passed':len(results),'failed':0,'tests':results},ensure_ascii=False,indent=2))
if __name__=='__main__':run()
