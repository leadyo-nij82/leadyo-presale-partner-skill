"""Optional browser regression. Requires playwright + Chromium, not for customer content."""
import copy,json,shutil,tempfile,threading,http.server,functools
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright,expect
import site_factory as f

def run():
 results=[]
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)
  class Quiet(http.server.SimpleHTTPRequestHandler):
   def log_message(self,*args):pass
  class TestServer(http.server.ThreadingHTTPServer):
   request_queue_size=64
  server=TestServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
  threading.Thread(target=server.serve_forever,daemon=True).start()
  try:
   with sync_playwright() as pw:
    browser=pw.chromium.launch();page=browser.new_page()
    page.route('https://**',lambda route:route.abort())
    for example in ['compact-property','second-property']:
     src=f.ROOT/'examples'/example;work=root/example;work.mkdir();shutil.copytree(src/'media',work/'media')
     original=f.read(src/'project.json');Image.new('RGB',(192,192),'navy').save(work/'media/favicon.png')
     original['assets']['favicon']={'path':'media/favicon.png','source':next(iter(original['sources']))}
     for layout in ['mobile-fixed','desktop-expanded']:
      for product in ['basic','premium']:
       for target in ['local-preview','leadyo-upload']:
        d=copy.deepcopy(original);d.update(layout=layout,product=product,features={'splash':False,'side_motion':False},delivery={'target':target,'favicon':'favicon'})
        project=work/'project.json';project.write_text(json.dumps(d));_,files=f.expected(project)
        folder=work/f'{layout}-{product}-{target}';folder.mkdir()
        for name,buf in files.items():
         p=folder/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
        url=f'http://127.0.0.1:{server.server_port}/{folder.relative_to(root)}/index.html'
        for width in [360,393,480,1000,1001,1440]:
         page.set_viewport_size({'width':width,'height':900});page.goto(url,wait_until='load');page.evaluate('document.fonts.ready')
         compact=layout=='mobile-fixed' or width<=1000
         h=page.locator('.hd');menu=h.locator('.hd-menu-btn');logo=h.locator('.hd-logo');reserve=h.locator('.mobile-header-reserve')
         assert reserve.is_visible(),(example,layout,product,target,width,'reservation hidden')
         if compact:
          assert menu.is_visible()
          hb,mb,lb,rb=[el.bounding_box() for el in [h,menu,logo,reserve]]
          assert mb['x']+mb['width']<=lb['x']+1 and lb['x']+lb['width']<=rb['x']+1,(width,mb,lb,rb)
          assert abs(lb['x']+lb['width']/2-hb['x']-hb['width']/2)<=1,(width,hb,lb)
          for el in [menu,reserve]:assert el.bounding_box()['width']>=44 and el.bounding_box()['height']>=44
          assert logo.evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),(width,'logo overflow')
          assert not h.locator('.header-contact').count() or not h.locator('.header-contact').is_visible()
         else:
          assert not menu.is_visible() and h.locator('.header-contact').is_visible() and h.locator('.desktop-nav').is_visible()
         assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(layout,width,'page overflow')
         if width==393:
          menu.click();expect(menu).to_have_attribute('aria-expanded','true');page.keyboard.press('Escape');expect(menu).to_have_attribute('aria-expanded','false')
          reserve.click();page.wait_for_url('**/reserve.html');assert page.locator('.mobile-header-reserve').is_visible()
         results.append([example,layout,product,target,width])
    browser.close()
  finally:server.shutdown()
 print(json.dumps({'passed':len(results),'viewports':[360,393,480,1000,1001,1440],'checks':'visibility, order, logo center, touch targets, overflow, menu, reservation navigation'},ensure_ascii=False))
if __name__=='__main__':run()
