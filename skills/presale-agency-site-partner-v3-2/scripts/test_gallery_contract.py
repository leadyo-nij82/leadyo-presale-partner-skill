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
   cards=configure(copy.deepcopy(original),2)
   cards.update(layout='mobile-fixed',features={'splash':False,'side_motion':False},delivery={'target':'local-preview'},
                section_skeletons={'landscape':{'id':'landscape-grid','reason':'card copy regression'},
                                   'community':{'id':'community-alternating','reason':'card copy regression'}})
   garden=cards['section_galleries']['s-landscape']['items']
   garden[0]['description']='조경 설명이 있는 캡션 전용 입력'
   garden[1].update(title='정원 공간',description='제목을 별도로 입력한 조경 설명')
   community=cards['section_galleries']['s-community']['items']
   community[0].update(title='공용 운동 공간',description='설명을 보존하는 커뮤니티 카드',caption='공용 운동 공간 계획도')
   community[1]['description']='제목을 대신하는 캡션을 설명 앞에 표시'
   original_asset=list(cards['assets'])[2]
   for sid in ('s-premium','s-interior'):
    item=cards['section_galleries'][sid]['items'][0]
    item['crop']={'original_asset':original_asset,'reason':'가상 크롭 원본 보존 검사',
                  'removed_notices':item['required_notices'][:]}
   fs=build(cards)
   doc=BeautifulSoup(fs['index.html'],'html.parser')
   original_path=f.asset_paths(cards)[original_asset]
   assert original_path in fs
   for sid in ('s-premium','s-interior'):
    section=doc.select_one('#'+sid)
    assert not section.select('.source-gallery-original')
    assert '예정 시설' in section.select_one('.gallery-section-notices').get_text()
    mutated=BeautifulSoup(fs['index.html'],'html.parser')
    link=mutated.new_tag('a',attrs={'class':'source-gallery-original','href':original_path,'data-image-lightbox':''})
    mutated.select_one('#'+sid+' figure').append(link)
    check(example+' rejects a crop original link in '+sid,
          lambda:g.inspect({**fs,'index.html':mutated.encode()},cards),True)
   mutated=BeautifulSoup(fs['index.html'],'html.parser')
   mutated.select_one('#s-interior .source-gallery-link')['href']=original_path
   check(example+' rejects an interior image that opens the original instead of the displayed image',
         lambda:g.inspect({**fs,'index.html':mutated.encode()},cards),True)
   mutated=BeautifulSoup(fs['index.html'],'html.parser')
   mutated.select_one('#s-premium .source-gallery-link')['data-image-lightbox']=''
   check(example+' rejects click enlargement in premium',lambda:g.inspect({**fs,'index.html':mutated.encode()},cards),True)
   def check_copy():
    for gallery in ('s-landscape','s-community'):
     for figure in doc.select('#'+gallery+' .source-gallery-item'):
      assert figure.select_one('.source-gallery-link').find_next_sibling('figcaption')
      copy_fields=figure.select('figcaption > :not([hidden])')
      assert copy_fields[0]['class'][0] in ('source-gallery-caption','source-gallery-title')
      assert copy_fields[1]['class']==['source-gallery-description']
    assert doc.select_one('#s-community .source-gallery-caption[hidden]').get_text()==community[0]['caption']
   check(example+' gallery image, title, description and hidden secondary community caption',check_copy)
   caption=doc.select_one('#s-landscape .source-gallery-caption')
   caption.find_next_sibling(class_='source-gallery-description').insert_after(caption.extract())
   check(example+' rejects gallery caption after description',lambda:g.inspect({**fs,'index.html':doc.encode()},cards),True)
   doc=BeautifulSoup(fs['index.html'],'html.parser')
   del doc.select_one('#s-community .source-gallery-caption')['hidden']
   check(example+' rejects visible secondary community caption',lambda:g.inspect({**fs,'index.html':doc.encode()},cards),True)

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
