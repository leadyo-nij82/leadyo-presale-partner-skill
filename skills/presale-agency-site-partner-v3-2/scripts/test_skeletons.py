"""Registry, selection persistence, rich content, extension and legacy tests."""
import copy, hashlib, json, shutil, tempfile
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
import site_factory as f
import skeletons as s
from test_gallery_contract import configure
checks=[]
def ok(name, fn, reject=False):
 try: fn()
 except (ValueError,KeyError,TypeError,AssertionError):
  if not reject: raise
  checks.append(name);return
 assert not reject, name+' unexpectedly accepted'
 checks.append(name)
def run():
 catalog=s.registry();assert len(catalog)==64
 with tempfile.TemporaryDirectory() as tmp:
  work=Path(tmp);src=f.ROOT/'examples/second-property';shutil.copytree(src/'media',work/'media')
  original=f.read(src/'project.json');original.update(layout='desktop-expanded',product='premium',features={'splash':False,'side_motion':False},delivery={'target':'local-preview'})
  d=configure(copy.deepcopy(original),3)
  for i,item in enumerate(d['section_galleries']['s-interior']['items']):item.update(title='제목 '+str(i),description='공간 설명 '*30,stat='강조 '+str(i))
  def build(data):
   p=work/'project.json';p.write_text(json.dumps(data,ensure_ascii=False));return f.expected(p)[1]
  ok('legacy unselected input builds',lambda:build(original))
  planned=s.plan(d,work);assert planned['skill_version']==s.VERSION
  for version in ('3.1', '3.1.1'):
   old = dict(planned, skill_version=version)
   ok(version + ' selections render on the current release', lambda:build(old))
  ok('unknown project version rejected',lambda:s.validate(dict(planned, skill_version='0.0')),True)
  again=s.plan(planned,work);assert again==planned;checks.append('selection is stable')
  ratio_data=copy.deepcopy(d)
  for i,item in enumerate(ratio_data['section_galleries']['s-interior']['items']):
   name='ratio-'+str(i)+'.png';Image.new('RGB',[(400,900),(1200,600),(800,800)][i],'navy').save(work/name)
   ratio_data['assets'][item['asset']]['path']=name
  chosen=s.plan(ratio_data,work);assert chosen['section_skeletons']['interior']['id']=='interior-alternating';checks.append('portrait/landscape/square with long copy selects alternating')
  for item in ratio_data['section_galleries']['s-interior']['items']:item['description']='짧은 설명'
  assert s.plan(ratio_data,work)['section_skeletons']['interior']['id']=='interior-grid';checks.append('short copy selects grid')
  ratio_data['section_galleries']['s-interior']['items'][0]['importance']=3
  assert s.plan(ratio_data,work)['section_skeletons']['interior']['id']=='interior-feature';checks.append('explicit importance selects feature')
  ratio_data['section_skeletons']={'interior':{'id':'interior-grid','reason':'사용자 선택','mode':'manual'}}
  assert s.plan(ratio_data,work)['section_skeletons']['interior']['id']=='interior-grid';checks.append('manual choice overrides automatic score')
  for ident in ['interior-feature','interior-grid','interior-alternating']:
   data=copy.deepcopy(d);data['section_skeletons']={'interior':{'id':ident,'reason':'수동 검수','mode':'manual'}}
   for layout in ['mobile-fixed','desktop-expanded']:
    data['layout']=layout;files=build(data)
    for page in ['index.html','units.html']:
     doc=BeautifulSoup(files[page],'html.parser');sec=doc.select_one('#s-interior');assert sec['data-skeleton']==ident
     for item in data['section_galleries']['s-interior']['items']:
      for key in ['title','description','stat','caption']:assert item[key] in sec.get_text()
    checks.append(ident+' '+layout+' rich data + both pages')
  data=copy.deepcopy(d);data['section_skeletons']={'interior':{'id':'interior-grid','reason':'기본'},'interior@units.html':{'id':'interior-feature','reason':'상세'}}
  files=build(data);assert BeautifulSoup(files['index.html'],'html.parser').select_one('#s-interior')['data-skeleton']=='interior-grid';assert BeautifulSoup(files['units.html'],'html.parser').select_one('#s-interior')['data-skeleton']=='interior-feature';checks.append('page override')
  bad=copy.deepcopy(data);bad['section_skeletons']['interior']['id']='interior-alternating';bad['section_galleries']['s-interior']['items']=bad['section_galleries']['s-interior']['items'][:1]
  ok('count mismatch rejected',lambda:s.validate(bad),True)
  bad=copy.deepcopy(data);del bad['section_galleries']['s-interior']['items'][0]['caption'];ok('required input rejected',lambda:s.validate(bad),True)
  for item in data['section_galleries']['s-interior']['items']:
   for key in ['title','description','stat']:item.pop(key,None)
  ok('optional copy missing',lambda:build(data))
  carousel_data=copy.deepcopy(d)
  carousel_categories=['premium','landscape','community','interior']
  carousel_data['presentation']={'community_groups':[
   {'label':'건강','title':'건강 시설','items':[0,2]}, {'label':'교류','items':[1]}
  ]}
  for suffix in ['-carousel','-carousel-loop']:
   carousel_data['section_skeletons']={c:{'id':c+suffix,'reason':'캐러셀 검수'} for c in carousel_categories}
   for layout in ['mobile-fixed','desktop-expanded']:
    carousel_data['layout']=layout
    files=build(carousel_data)
    for category in carousel_categories:
     definition=catalog[category+suffix]
     for page in definition['pages']:
      doc=BeautifulSoup(files[page],'html.parser')
      section=doc.select_one('#s-'+category)
      carousel=section.select_one('.gallery-carousel')
      assert carousel.has_attr('data-gallery-loop') == (suffix == '-carousel-loop')
      assert [f['data-gallery-index'] for f in carousel.select('figure')]==['0','1','2']
      if category=='community':
       assert [n.get_text(' ',strip=True) for n in carousel.select('.gallery-carousel-group')]==['건강 건강 시설','교류']
    checks.append(suffix+' galleries keep order and community groups in '+layout)
  carousel_data['section_galleries']['s-landscape']['items'].pop()
  ok('loop carousel rejects two-image gallery',lambda:s.validate(carousel_data),True)
  carousel_data['section_skeletons']['landscape']['id']='landscape-carousel'
  ok('standard carousel accepts two-image gallery',lambda:s.validate(carousel_data))
  carousel_data['section_galleries']['s-landscape']['items'].pop()
  ok('standard carousel rejects single-image gallery',lambda:s.validate(carousel_data),True)
  detail_data=copy.deepcopy(d)
  page='complex.html'
  detail_data['section_skeletons']={'page-hero@'+page:{'id':'page-hero-image','reason':'상세 이미지 검수'}}
  ok('image detail hero needs an asset',lambda:s.validate(detail_data),True)
  detail_data['page_heroes']={page:{'title':'단지 둘러보기','desktop_asset':'aerial_evening','mobile_asset':'aerial'}}
  for layout in ['mobile-fixed','desktop-expanded']:
   detail_data['layout']=layout
   files=build(detail_data)
   hero=BeautifulSoup(files[page],'html.parser').select_one('#s-page-hero')
   assert hero['data-skeleton']=='page-hero-image'
   assert hero.h1.get_text()=='단지 둘러보기'
   assert hero.picture.source['srcset']!=hero.picture.img['src']
   banner=BeautifulSoup(files['overview.html'],'html.parser').select_one('#s-page-hero')
   assert banner['data-skeleton']=='page-hero-default' and not banner.picture
   assert not BeautifulSoup(files['index.html'],'html.parser').select_one('#s-page-hero')
   checks.append('page-specific hero and responsive assets in '+layout)
  # Actual extension registered by directory only; no source modifications.
  original_root=s.ROOT;fixture_root=work/'extension';shutil.copytree(original_root/'assets/skeletons',fixture_root/'assets/skeletons');s.ROOT=fixture_root
  try:
   folder=fixture_root/'assets/skeletons/interior-test-extension';shutil.copytree(fixture_root/'assets/skeletons/interior-grid',folder)
   definition=json.loads((folder/'definition.json').read_text());definition.update(id='interior-test-extension',name='검증 전용',code='INTERIOR-TYPE-99');(folder/'definition.json').write_text(json.dumps(definition))
   before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (original_root/'scripts').glob('*.py')}
   data['section_skeletons']={'interior':{'id':definition['id'],'reason':'확장 검증'}};files=build(data);assert definition['id'].encode() in files['index.html']
   assert before=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (original_root/'scripts').glob('*.py')};checks.append('new folder builds without core changes')
   def changed(field,value):
    x=copy.deepcopy(definition);x[field]=value;(folder/'definition.json').write_text(json.dumps(x));s.registry()
   ok('duplicate ID',lambda:changed('id','interior-grid'),True)
   ok('duplicate type code',lambda:changed('code',catalog['interior-grid']['code']),True)
   ok('wrong section code',lambda:changed('code','HERO-TYPE-99'),True)
   ok('escaping resource',lambda:changed('css','../interior-grid/style.css'),True)
   ok('missing file',lambda:changed('css','missing.css'),True)
   ok('bad category',lambda:changed('category','unknown'),True)
   ok('unknown condition',lambda:changed('conditions',{'unsupported':True}),True)
  finally:s.ROOT=original_root
  ok('unscoped CSS',lambda:s.validate_css('body {color:red}'),True)
 print(json.dumps({'passed':len(checks),'failed':0,'tests':checks},ensure_ascii=False,indent=2))
if __name__=='__main__':run()
