"""Both products/targets: CTA semantics, many-type navigation and safe framing."""
import copy,json,tempfile,shutil
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
import site_factory as f
import ui_contract as ui

def run():
 passed=0;f.locked()
 def reject(fn):
  try:fn()
  except (ValueError,f.Invalid):return
  raise AssertionError('Invalid UI accepted')
 with tempfile.TemporaryDirectory() as t:
  for example in ['compact-property','second-property']:
   base=Path(t)/example;shutil.copytree(f.ROOT/'examples'/example,base)
   Image.new('RGB',(192,192),'#141e3d').save(base/'media/favicon.png')
   original=f.read(base/'project.json')
   for product in ['basic','premium']:
    for target in ['local-preview','leadyo-upload']:
     data=copy.deepcopy(original);data['product']=product;data['features']={'splash':False,'side_motion':False};data['delivery']={'target':target}
     if target=='leadyo-upload':data['assets']['favicon']={'path':'media/favicon.png','source':next(iter(data['sources']))};data['delivery']['favicon']='favicon'
     for n,desktop_cols,mobile_cols in [(1,0,0),(2,2,2),(5,5,5),(6,6,3),(7,7,4),(8,4,4),(12,6,4),(15,5,5)]:
      d=copy.deepcopy(data);d['units']=[dict(copy.deepcopy(data['units'][i%len(data['units'])]),id=f'T{i+1}') for i in range(n)]
      for b in d['blocks']:
       for building in b['buildings']:building['types']=['T1']
      p=base/'test.json';p.write_text(json.dumps(d));_,files=f.expected(p)
      for name in ['index.html']+(['units.html'] if product=='premium' else []):
       soup=BeautifulSoup(files[name],'html.parser');tabs=soup.select('.unit-tabs [role=tab]')
       assert len(tabs)==(n if n>1 else 0)
       if tabs:
        strip=tabs[0].parent
        assert strip['data-unit-cols-desktop']==str(desktop_cols)
        assert strip['data-unit-cols-mobile']==str(mobile_cols)
       assert not soup.select('.unit-tabs-hint')
       assert len(soup.select('.unit-panel:not([hidden])'))==1
      passed+=1
     p.write_text(json.dumps(data));_,files=f.expected(p)
     for selector in ['.bar-tel svg','.bar-reserve svg']:
      bad=copy.deepcopy(files);soup=BeautifulSoup(bad['index.html'],'html.parser');soup.select_one(selector).decompose();bad['index.html']=str(soup).encode();reject(lambda:f.inspect(bad,data));passed+=1
     bad=copy.deepcopy(files);soup=BeautifulSoup(bad['index.html'],'html.parser');soup.select_one('.bar-reserve span').string='Wrong';bad['index.html']=str(soup).encode();reject(lambda:f.inspect(bad,data));passed+=1
     d=copy.deepcopy(data);d['assets']['nature22']['framing']={'fit':'full','position':[50,50]};p.write_text(json.dumps(d));_,full=f.expected(p)
     soup=BeautifulSoup(full['index.html'],'html.parser');assert soup.select('img[data-photo-id="nature22"][data-media-fit="full"]');passed+=1
     d['assets']['nature22']['framing']['position']=[101,50];reject(lambda:ui.validate(d));passed+=1
     d['assets']['nature22']['framing']={'fit':'invalid','position':[50,50]};reject(lambda:ui.validate(d));passed+=1
 for bg in ['#141e3d','#005b44','#ffffff','#ffff00','#000000']:
  d={'brand':{'background':bg}};phone,on=ui.colors(d,f.contrast)
  assert phone!=bg and f.contrast(phone,on)>=4.5;passed+=1
 print(json.dumps({'passed':passed,'failed':0}))
if __name__=='__main__':run()
