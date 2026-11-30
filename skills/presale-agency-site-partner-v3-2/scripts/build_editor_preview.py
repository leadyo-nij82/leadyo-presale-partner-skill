import sys,json,copy,shutil,html
from pathlib import Path
from bs4 import BeautifulSoup
sys.path.insert(0,str(Path(__file__).resolve().parent))
import site_factory as f,skeletons as s
import hero_carousel
import preview_cache
from upload_contract import dimensions
from test_gallery_contract import configure
from test_campaign_contract import sample
from build_detail_preview import apply_sample_brand, extend_benefit_sample, polish_shared_samples, replace_sample_placeholders
import argparse,tempfile
parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--include-deprecated', action='store_true', help='Render retired variants for saved-target validation')
args = parser.parse_args()
out=args.out;out.mkdir(parents=True,exist_ok=True)
version_file = out / 'preview-version.txt'
version_file.unlink(missing_ok=True)
fingerprint_file = out / preview_cache.FINGERPRINT_FILE
fingerprint_file.unlink(missing_ok=True)
fingerprint = preview_cache.source_fingerprint(f.ROOT)
source=f.ROOT/'examples/second-property'
temp=tempfile.TemporaryDirectory();base=Path(temp.name)/'data';shutil.copytree(source,base)
d=sample(configure(f.read(base/'project.json'),3))
for reward, asset in zip(d['campaign']['events'][0]['rewards'], ('event-visit-voucher','event-contract-voucher')):
 path = f'media/{asset}.svg'
 shutil.copyfile(f.ROOT/'assets/editor'/f'{asset}.svg',base/path)
 d['assets'][asset] = {'path':path,'source':d['campaign']['source']}
 reward['image'] = asset
apply_sample_brand(d)
d.setdefault('site_chrome', {})['header_logo_asset'] = 'thesharp_logo'
d.update(product='basic',features={'splash':False,'side_motion':False},delivery={'target':'local-preview'})
unit_plan_sample = 'media/unit-plan-sample.png'
shutil.copyfile(f.ROOT/'assets/editor'/'unit-plan-sample.png', base/unit_plan_sample)
interior = d['section_galleries']['s-interior']
interior.update(
 title='인테리어',
 description='거실, 주방, 침실의 공간 구성을 살펴보세요.',
 section_notices=[
  '※ 인테리어 이미지는 이해를 돕기 위한 예시입니다.',
  '※ 실제 마감재와 제공 품목은 주택형 및 선택 사항에 따라 달라질 수 있습니다.',
 ],
)
interior['items'][0]['asset'] = 'community23_b1'
for item, title in zip(interior['items'], ['거실', '주방', '침실']):
 item.update(kind='photo', title=title, caption=title, alt=f'{title} 예시 이미지', required_notices=[])
catalog = s.registry()
groups = {
 category: sorted(
  (item for item in catalog.values()
   if item['category'] == category and (args.include_deprecated or item.get('status') != 'deprecated')),
  key=lambda item: ('-carousel' in item['id'], item['id'] != ('siteplan-wide' if category == 'siteplan' else s.new_default_id(category)), item['id'] == hero_carousel.DOTS, item['id']),
 )
 for category in s.CATEGORIES if category != 'page-hero'
}
labels=dict(zip(s.CATEGORIES,['헤더','푸터','히어로','핵심 혜택','이벤트','사업개요','동영상','입지환경','프리미엄','단지배치','조경','동·호수','커뮤니티','평형','인테리어','FAQ','방문예약','방문 위치 안내']))
shutil.copyfile(f.ROOT/'assets/editor/editor-video-sample.mp4', base/'media/editor-sample.mp4')
# Use distinct 16:10 sample assets to show complete sets of property strengths.
premium_copy = [
 ('대단지의 여유', '단지 안에서 누리는 넓은 생활 공간'),
 ('편리한 교통', '주요 생활권을 잇는 이동 동선'),
 ('가까운 교육환경', '학교와 학원가를 오가기 편한 위치'),
 ('풍부한 생활 인프라', '쇼핑과 생활 편의를 가까이에서'),
 ('단지 안의 정원', '산책과 휴식을 위한 녹지 공간'),
 ('다채로운 커뮤니티', '운동과 취미를 즐기는 공용 공간'),
 ('실용적인 평면', '수납과 동선을 고려한 공간 구성'),
 ('쾌적한 주거환경', '일상에 여유를 더하는 주변 환경'),
]
premium_assets = []
for asset_id, asset in d['assets'].items():
 path = base / asset['path']
 if path.suffix.lower() != '.svg':
  continue
 width, height = dimensions(path.read_bytes(), path.name)
 if width * 10 == height * 16:
  premium_assets.append(asset_id)
assert len(premium_assets) >= len(premium_copy)

def section_preview(original, category, section_id):
 doc = BeautifulSoup(original, 'html.parser')
 section = doc.find(id=section_id)
 if section is None:
  raise ValueError(section_id)
 content = str(section)
 if category in ('siteplan', 'landscape', 'buildings'):
  group = doc.new_tag('section', attrs=section.parent.attrs)
  group.append(section.extract())
  content = str(group)
 scripts = ''.join(str(x) for x in doc.body.select('script'))
 dialog = doc.find(id='image-lightbox')
 doc.body.clear()
 if category == 'header':
  body_content = content + '<main id="main" aria-label="헤더 미리보기"></main>'
 elif category == 'footer':
  body_content = '<main id="main" aria-label="푸터 미리보기"></main>' + content
 else:
  body_content = '<main id="main">' + content + '</main>'
 doc.body.append(BeautifulSoup('<div class="app">'+body_content+'</div>'+(str(dialog) if dialog else '')+scripts,'html.parser'))
 style=doc.new_tag('style');style.string='html,body{margin:0;padding:0;background:#fff}body{min-height:0}.app{margin:0 auto;box-shadow:none}#main{padding:0}#main>#s-complex{border:0;padding-block:0}#main>.ly-pattern{border-bottom:0}.detail-link{display:none}';doc.head.append(style)
 if section.get('data-skeleton') in ('hero-day-night', 'hero-vertical-cards'):
  # The standalone hero preview omits the header and the fixed contact bar.
  style.string += 'body[data-layout] #main section#s-top[data-skeleton]{--site-header-height:0px;--hero-bottom-bar:0px}'
 if category == 'header':
  chrome_style=doc.new_tag('style');chrome_style.string='header#site-header{position:relative;top:auto}body{min-height:560px}#main{min-height:80px}';doc.head.append(chrome_style)
 script=doc.new_tag('script');script.string="""window.addEventListener('load',()=>{const report=()=>parent.postMessage({kind:'skeleton-height',height:Math.ceil(document.documentElement.scrollHeight)},'*');new ResizeObserver(report).observe(document.body);document.fonts.ready.then(report);report();});""";doc.body.append(script)
 return str(doc)

def type_identity(definition):
 return {'id':definition['id'], 'name':definition['name'], 'code':definition['code'],
         'sectionCode':definition['section_code'],
         'preferred':definition['id'] == s.NEW_DEFAULTS.get(definition['category'])}

rows=[]
home_samples={}
for layout in ['desktop-expanded','mobile-fixed']:
 for batch in range(max(map(len, groups.values()))):
  data=copy.deepcopy(d);data['layout']=layout
  data['section_skeletons']={category:{'id':items[min(batch,len(items)-1)]['id'],'reason':'스켈레톤 카탈로그 미리보기'} for category,items in groups.items()}
  footer_type=catalog[data['section_skeletons']['footer']['id']]
  footer_sample=f.read(footer_type['_folder'] / footer_type['sample']).get('site_chrome',{})
  if footer_sample:
   data.setdefault('site_chrome',{}).update(footer_sample)
  video_type = catalog[data['section_skeletons']['video']['id']]
  data['home_video'] = f.read(video_type['_folder'] / video_type['sample'])['home_video']
  hero_type = data['section_skeletons']['hero']['id']
  if hero_type in ('hero-expanded', 'hero-vertical-cards', 'hero-day-night'):
   data['identity']['english_name'] = 'SAMPLE PRESALE HOMEPAGE ANIMATION'
  if data['section_skeletons']['benefits']['id'] == 'benefits-cards':
   data.setdefault('presentation', {})['benefit_card_icons'] = True
  if hero_type in ('hero-vertical-cards', 'hero-day-night'):
   asset_path = 'media/hero-mobile-sample.svg'
   shutil.copyfile(f.ROOT/'assets/editor/hero-mobile-sample.svg', base/asset_path)
   data['assets']['home_hero_mobile_sample'] = {'path':asset_path,'source':next(iter(data['sources']))}
   data['home_hero'] = {
    'mobile_asset':'home_hero_mobile_sample',
    'card_entry':True,
    'background_entry':True,
    'highlight':'shine',
   }
  if hero_type == 'hero-day-night':
   config = f.read(catalog[hero_type]['_folder'] / catalog[hero_type]['sample'])['home_hero']
   data['home_hero'].update(config)
   for asset, filename in (
    (config['day_night']['desktop_asset'], 'hero-night-desktop-sample.svg'),
    (config['day_night']['mobile_asset'], 'hero-night-mobile-sample.svg'),
   ):
    path = f'media/{filename}'
    shutil.copyfile(f.ROOT/'assets/editor'/filename, base/path)
    data['assets'][asset] = {'path':path, 'source':next(iter(data['sources']))}
  if hero_type in hero_carousel.TYPES:
   data['home_hero'] = f.read(catalog[hero_type]['_folder'] / catalog[hero_type]['sample'])['home_hero']
   for slide in data['home_hero']['slides']:
    for key in ('desktop_asset', 'mobile_asset'):
     asset = slide[key]
     filename = asset + '.webp'
     path = 'media/' + filename
     shutil.copyfile(f.ROOT/'assets/editor/hero-carousel'/filename, base/path)
     data['assets'][asset] = {'path': path, 'source': 'synthetic'}
  community_type = data['section_skeletons']['community']['id']
  community = data['section_galleries']['s-community']
  community.update(title='건강과 배움을 위한 커뮤니티', description='단지 안에서 운동하고, 책을 읽고, 이웃과 만날 수 있습니다.')
  spaces = [
   ('건강과 여가', '몸과 마음에 활력을', '운동과 휴식을 일상에서 즐기는 공간입니다.'),
   ('배움과 교류', '배움과 만남이 머무는 곳', '독서와 모임을 위한 생활 커뮤니티입니다.'),
  ]
  if community_type == 'community-grid':
   spaces = [('피트니스센터', *spaces[0][1:]), ('작은도서관', *spaces[1][1:])]
  if community_type == 'community-carousel-loop':
   spaces.append(('가족과 놀이', '가족이 함께하는 시간', '아이와 보호자가 함께 어울리는 공간입니다.'))
  community['items'] = [
   dict(community['items'][0], asset=asset, kind='photo', caption=f'{label} 공간 예시', alt=title,
        title=title, description=description, required_notices=[])
   for asset, (label, title, description) in zip(premium_assets[2:2+len(spaces)], spaces)
  ]
  if community_type == 'community-default':
   community['items'] = community['items'][:1]
   community['description'] = community['items'][0]['description']
  elif community_type in ('community-expanded', 'community-grid'):
   for item, (label, _, _) in zip(community['items'], spaces):
    item['title'] = label
   data.setdefault('presentation', {})['community_groups'] = [
    {'label': label, 'items': [i]} for i, (label, _, _) in enumerate(spaces)
   ]
  data['content']['s_siteplan_75'] = '※ 단지배치도는 이해를 돕기 위한 예시입니다.'
  data['content']['s_siteplan_76'] = '※ 동과 시설의 배치는 실제 시공 시 달라질 수 있습니다.'
  landscape = data['section_galleries']['s-landscape']
  landscape['items'][0]['asset'] = 'nature22'
  landscape.update(title='단지 조경', description='단지의 녹지와 정원, 산책로를 살펴보세요.')
  landscape['section_notices'] = [
   '※ 조경 이미지는 이해를 돕기 위한 예시입니다.',
   '※ 식재의 종류와 시설 배치는 실제 시공 시 달라질 수 있습니다.',
  ]
  landscape_type = data['section_skeletons']['landscape']['id']
  garden_copy = [
   ('단지 녹지', '단지 곳곳에 녹지가 이어집니다.'),
   ('정원과 휴게 공간', '정원 가까이 쉬어 갈 수 있는 자리를 마련했습니다.'),
   ('산책로', '녹지를 따라 단지 안을 걸을 수 있습니다.'),
   ('어린이 놀이터', '아이들이 뛰어놀 수 있는 공간입니다.'),
  ]
  if landscape_type == 'landscape-default':
   landscape['items'] = landscape['items'][:1]
  elif landscape_type == 'landscape-grid':
   landscape['items'] = [
    dict(landscape['items'][0], asset=asset)
    for asset in ('nature22', 'blue_garden', 'nature23', 'playground')
   ]
  for item, (label, description) in zip(landscape['items'], garden_copy):
   item.update(kind='photo', caption=label, alt=f'{label} 예시 이미지', description=description,
               required_notices=[])
  premium_count = 8 if batch == 2 else 6
  premium = data['section_galleries']['s-premium']
  premium.update(title=f'프리미엄 {premium_count}', description='가상 현장의 프리미엄 구성 예시입니다.')
  premium['items'] = [
   dict(premium['items'][0], asset=asset, kind='photo', title=title, caption=caption,
        alt=title+' 예시 이미지', required_notices=[])
   for asset, (title, caption) in zip(premium_assets[:premium_count], premium_copy)
  ]
  if data['section_skeletons']['units']['id'] in ('units-default', 'units-compare'):
   unit = data['units'][0]
   data['assets']['editor_unit_plan'] = {'path':unit_plan_sample, 'source':unit['source']}
   unit.update(image='editor_unit_plan', columns=['A 블록', 'B 블록'],
               areas=[['전용면적', '72㎡', '72㎡'], ['공급면적', '90㎡', '90㎡']])
  if batch == 0:
   home_samples[layout] = copy.deepcopy(data)
  p=base/'project.json';p.write_text(json.dumps(data,ensure_ascii=False))
  _,files=f.expected(p)
  sample_page = BeautifulSoup(files['index.html'], 'html.parser')
  # Retain the approved fictional amount and its existing editor text key.
  deposit_title = sample_page.select_one('#s-sales-benefits .sales-benefits article:nth-child(2) h3 > strong')
  if deposit_title:
   deposit_title.string = '1천만원'
  extend_benefit_sample(sample_page)
  if data['section_skeletons']['hero']['id'] in ('hero-default', 'hero-expanded'):
   hero_image = sample_page.select_one('#s-top .hero-bg img')
   picture = hero_image.wrap(sample_page.new_tag('picture'))
   picture.insert(0, sample_page.new_tag('source', media='all' if layout == 'mobile-fixed' else '(max-width: 1000px)',
                                         srcset='media/hero-mobile-sample.svg', width='780', height='1300'))
   files['media/hero-mobile-sample.svg'] = (f.ROOT/'assets/editor/hero-mobile-sample.svg').read_bytes()
  replace_sample_placeholders(files)
  polish_shared_samples(sample_page, data)
  files['index.html'] = str(sample_page).encode()
  folder=out/f'{layout}-{batch}';folder.mkdir(exist_ok=True)
  for name,buf in files.items():
   path=folder/name;path.parent.mkdir(parents=True,exist_ok=True)
   if name.startswith('css/skeletons/') and name.endswith('.css'):buf=buf.split(b'/* Visual editor overrides.')[0]
   path.write_bytes(buf)
  for category,items in groups.items():
   if batch>=len(items):continue
   definition=items[batch];sid=s.CATEGORIES[category][0]
   filename='reserve.html' if category == 'directions' else 'index.html'
   (folder/(definition['id']+'.html')).write_text(section_preview(files[filename], category, sid))
   if category == 'reservation':
    (folder/(definition['id']+'-page.html')).write_text(section_preview(files['reserve.html'], category, 'consultation'))
   template_name=next(iter(definition['templates'].values()),definition.get('event_template','template.html'))
   if 'gallery_template' in definition and (definition['id']=='community-default' or '-carousel' in definition['id']):
    template_name=definition['gallery_template']
   if layout=='desktop-expanded' and definition.get('status')!='deprecated':
    css_source=(definition['_folder']/definition['css']).read_text()
    if definition.get('base_style'):
     base_style=catalog[definition['base_style']]
     css_source=(base_style['_folder']/base_style['css']).read_text()+'\n'+css_source
    rows.append({**type_identity(definition),'category':category,'label':labels[category],'batch':batch,'status':definition.get('status','active'),'rules':definition.get('recommendations',[]),'minImages':definition['conditions'].get('min_images',0),'css':css_source,'html':(definition['_folder']/template_name).read_text()})
  print(layout,batch,flush=True)
def number(row):
 return int(row['code'].rsplit('-',1)[1])

rows.sort(key=lambda row: (row['category']=='footer', list(groups).index(row['category']), number(row)))
page_heroes=sorted((type_identity(item) for item in catalog.values()
                    if item['category']=='page-hero' and item.get('status')!='deprecated'),key=number)
(out/'catalog.js').write_text('window.SKELETONS='+json.dumps(rows,ensure_ascii=False)+';\n'
                            +'window.PAGE_HERO_TYPES='+json.dumps(page_heroes,ensure_ascii=False)+';\n')
print('created',len(rows),'types')

# A full homepage uses the same renderer to demonstrate both header surfaces.
overlay = copy.deepcopy(home_samples['desktop-expanded'])
overlay['site_chrome']['hero_overlay'] = True
p = base / 'project.json'
p.write_text(json.dumps(overlay, ensure_ascii=False))
_, files = f.expected(p)
replace_sample_placeholders(files)
overlay_doc = BeautifulSoup(files['index.html'], 'html.parser')
extend_benefit_sample(overlay_doc)
polish_shared_samples(overlay_doc, overlay)
overlay_doc.find(id='site-header')['data-preview-hero-surface'] = ''
files['index.html'] = str(overlay_doc).encode()
for name, content in files.items():
 path = out / 'home-overlay' / name
 path.parent.mkdir(parents=True, exist_ok=True)
 if name.startswith('css/skeletons/') and name.endswith('.css'):
  content = content.split(b'/* Visual editor overrides.')[0]
 path.write_bytes(content)

from pathlib import Path
from bs4 import BeautifulSoup
root=out
footer_previews={definition['id']+'.html' for definition in groups['footer']}
for folder in root.glob('*-*'):
 if not folder.is_dir() or not folder.name.startswith(('desktop-expanded-', 'mobile-fixed-')):continue
 script=(folder/'js/site.js').read_text()
 (folder/'js/preview-interactions.js').write_text(script[script.index('// Each multi-type viewer'):])
 for path in folder.glob('*.html'):
  if path.name in ['index.html','reserve.html']:continue
  doc=BeautifulSoup(path.read_text(),'html.parser')
  for tag in list(doc.select('script[src]')):
   src=tag['src']
   if 'js/site.js' in src and not path.name.startswith('header-'):tag['src']='js/preview-interactions.js'
   elif 'kakao-contact' in src or ('footer-top' in src and path.name not in footer_previews):tag.decompose()
  path.write_text(str(doc))

for name in ['index.html','editor.js','editor.css','detail-editor.js','library.js','leadyo-logo.svg']:shutil.copyfile(f.ROOT/'assets/editor'/name,out/name)
shutil.copytree(f.ROOT/'assets/editor/thumbnails',out/'thumbnails',dirs_exist_ok=True)
shutil.copytree(f.ROOT/'assets/editor/astryx',out/'astryx',dirs_exist_ok=True)
from build_detail_preview import run as build_detail_preview
build_detail_preview(out, home_samples, base)
temp.cleanup()
version_file.write_text(s.VERSION + '\n', encoding='utf-8')
if not args.include_deprecated and preview_cache.source_fingerprint(f.ROOT) == fingerprint:
 fingerprint_file.write_text(fingerprint + '\n', encoding='utf-8')
