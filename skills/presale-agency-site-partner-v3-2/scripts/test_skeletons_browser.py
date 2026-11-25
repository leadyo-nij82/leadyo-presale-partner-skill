"""Optional real-browser geometry regression; requires Playwright and Chromium.
Run on a host allowing local HTTP sockets. Screenshots are supporting evidence,
not a replacement for visual review of whole pages and interactions.
"""
import copy,functools,http.server,json,shutil,tempfile,threading,argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
import site_factory as f
from test_gallery_contract import configure

def run(output):
 output.mkdir(parents=True,exist_ok=True);checks=[]
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);src=f.ROOT/'examples/second-property';shutil.copytree(src/'media',root/'media')
  class Quiet(http.server.SimpleHTTPRequestHandler):
   def log_message(self,*args):pass
   def end_headers(self):
    self.send_header('Cache-Control','no-store');super().end_headers()
  http.server.ThreadingHTTPServer.request_queue_size=128
  server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
  threading.Thread(target=server.serve_forever,daemon=True).start()
  try:
   with sync_playwright() as pw:
    browser=pw.chromium.launch();page=browser.new_page()
    for product in ['basic','premium']:
     for layout in ['mobile-fixed','desktop-expanded']:
      for ident in ['interior-feature','interior-grid','interior-alternating']:
       for count in ([2,3] if ident=='interior-alternating' else [1,3]):
        d=configure(f.read(src/'project.json'),count)
        d.update(product=product,layout=layout,features={'splash':False,'side_motion':False},delivery={'target':'local-preview'},section_skeletons={'interior':{'id':ident,'reason':'browser regression'}})
        for item in d['section_galleries']['s-interior']['items']:item.update(title='긴 제목 '*8,description='공간별 설명과 조건 보존 검수입니다. '*12,stat='강조 정보')
        p=root/'project.json';p.write_text(json.dumps(d));_,files=f.expected(p);folder=root/'site'
        for name,content in files.items():
         target=folder/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
        for width in [393,1440]:
         page.set_viewport_size({'width':width,'height':900})
         for filename in (['index.html','units.html'] if product=='premium' else ['index.html']):
          page.goto(f'http://127.0.0.1:{server.server_port}/site/{filename}',wait_until='networkidle')
          page.evaluate('document.fonts.ready')
          sec=page.locator('#s-interior');sec.scroll_into_view_if_needed()
          assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'),(product,layout,ident,width,'overflow')
          columns=sec.locator('.source-gallery').evaluate('(e)=>getComputedStyle(e).gridTemplateColumns.split(" ").length')
          expected=1 if width<1001 or layout=='mobile-fixed' or ident=='interior-alternating' or count==1 else (3 if ident=='interior-grid' else 2)
          assert columns==expected,(ident,count,width,layout,columns,expected)
          assert sec.locator('.source-gallery-item').count()==count
          name=f'{product}-{layout}-{ident}-{count}-{width}-{filename}.png';sec.screenshot(path=str(output/name))
          checks.append(name)
    browser.close()
  finally:server.shutdown();server.server_close()
 (output/'results.json').write_text(json.dumps({'passed':len(checks),'screenshots':checks},indent=2))
 print('PASS',len(checks),'geometry cases; visually inspect screenshots separately')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);run(p.parse_args().out)
