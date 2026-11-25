import sys,json,copy,tempfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import skeletons as s,site_factory as f
from test_gallery_contract import configure
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
root=args.out;root.mkdir(parents=True,exist_ok=True)
source=f.ROOT/'examples/second-property'
shutil.copytree(source/'media',root/'media',dirs_exist_ok=True)
from test_campaign_contract import sample
d=sample(configure(f.read(source/'project.json'),3))
d.update(product='premium',layout='desktop-expanded',features={'splash':False,'side_motion':False},delivery={'target':'local-preview'})
for cat in ['premium','community','landscape']:
 d['section_galleries'][s.CATEGORIES[cat][0]]=copy.deepcopy(d['section_galleries']['s-interior'])
# Exercise the existing two-variant matrix through native and source gallery inputs.
from playwright.sync_api import sync_playwright
import threading,http.server,functools
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def end_headers(self):
  self.send_header('Cache-Control','no-store');super().end_headers()
http.server.ThreadingHTTPServer.request_queue_size=128
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root.resolve())))
threading.Thread(target=server.serve_forever,daemon=True).start()
results=[]
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch();page=browser.new_page()
  for mode in ['native','gallery']:
   data=copy.deepcopy(d)
   if mode=='native':data['section_galleries']={}
   for product in ['basic','premium']:
    for layout in ['mobile-fixed','desktop-expanded']:
     data.update(product=product,layout=layout)
     planned=s.plan(data,root)
     assert s.plan(planned,root)==planned
     for variant in [0,1]:
      catalog=s.registry()
      for category in s.CATEGORIES:
       if category == 'page-hero':continue
       ids=[key for key,value in catalog.items() if value['category']==category and value.get('status','active')=='active' and not value.get('manual_only') and not key.endswith(('-default', '-carousel', '-carousel-loop'))]
       if ids and category!='interior':
        ident=ids[min(variant,len(ids)-1)]  # Reuse the only alternate when a category has one.
        planned['section_skeletons'][category]={'id':ident, 'reason':'browser test'}
      project=root/'project.json';project.write_text(json.dumps(planned))
      _,files=f.expected(project)
      site=root/'site'
      shutil.rmtree(site,ignore_errors=True)
      for name,content in files.items():
       path=site/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
      for width in [390,1440]:
       page.set_viewport_size({'width':width,'height':1000})
       for filename in (['index.html','units.html','complex.html','faq.html'] if product=='premium' else ['index.html']):
        page.goto(f'http://127.0.0.1:{server.server_port}/site/{filename}',wait_until='networkidle')
        page.evaluate('document.fonts.ready')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'),(mode,product,layout,variant,width,filename,'overflow')
        faq=page.locator('.faq-item summary')
        if faq.count():faq.first.click();assert page.locator('.faq-item').first.get_attribute('open') is not None
        tabs=page.locator('.unit-tabs button')
        if tabs.count()>1:
         tabs.nth(1).click();assert tabs.nth(1).get_attribute('aria-selected')=='true'
        select=page.locator('#building-select')
        if select.count() and select.locator('option').count()>1:
         value=select.locator('option').nth(1).get_attribute('value');select.select_option(value);assert value in page.locator('.building-caption').inner_text(),(mode,product,layout,variant,width,filename,value,page.locator('.building-caption').inner_text())
        links=page.locator('[data-image-lightbox]:visible')
        if links.count():
         links.first.click();assert page.locator('#image-lightbox').evaluate('(e)=>e.open')
         page.keyboard.press('Escape');assert not page.locator('#image-lightbox').evaluate('(e)=>e.open')
        if width==1440 and layout=='desktop-expanded':
         for category,selector,expected in [('benefits','.sales-benefits',3 if variant==0 else 1),('faq','.faq-list',2 if variant==0 else 1)]:
          node=page.locator(selector)
          if node.count():
           columns=node.first.evaluate('(e)=>getComputedStyle(e).gridTemplateColumns')
           assert (len(columns.split()) if columns!='none' else 1)==expected,(category,columns,expected)
        name=f'{mode}-{product}-{layout}-{variant}-{width}-{filename}'
        if mode=='gallery' and product=='basic' and layout=='desktop-expanded' and width==1440:
         
         for sid in ['s-top','s-sales-benefits','s-premium','s-community','s-siteplan','s-faq']:
          page.locator('#'+sid).screenshot(path=str(root/(name+'-'+sid+'.png')))
        results.append(name)
  browser.close()
finally:server.shutdown();server.server_close()
(root/'results.json').write_text(json.dumps({'passed':len(results),'cases':results},indent=2))
print('PASS',len(results))
