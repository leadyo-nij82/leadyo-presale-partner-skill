"""Shared hero behavior and deliberate regressions, without touching customer sites."""
import copy,json,tempfile,shutil
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
import site_factory as f

def run():
 passed=0
 f.locked()
 with tempfile.TemporaryDirectory() as t:
  root=Path(t)
  for example in ['compact-property','second-property']:
   src=f.ROOT/'examples'/example
   dest=root/example;shutil.copytree(src,dest)
   Image.new('RGB',(192,192),'#141e3d').save(dest/'media/favicon.png')
   original=f.read(dest/'project.json')
   original['content']['s_top_106']='※ 조감도는 실제와 다를 수 있습니다.'
   for product in ['basic','premium']:
    for target in ['local-preview','leadyo-upload']:
     d=copy.deepcopy(original);d['product']=product;d['features']={k:product=='premium' for k in ['splash','side_motion']}
     d['delivery']={'target':target}
     if target=='leadyo-upload':
      d['assets']['favicon']={'path':'media/favicon.png','source':next(iter(d['sources']))};d['delivery']['favicon']='favicon'
     p=dest/'project.json';p.write_text(json.dumps(d,ensure_ascii=False))
     _,files=f.expected(p);soup=BeautifulSoup(files['index.html'],'html.parser')
     assert soup.select_one('.hero-note').get_text()=='※ 본 조감도는 소비자의 이해를 돕기 위해 제작된 것으로 실제와 다를 수 있습니다.'
     assert not soup.select('.hero-bottom')
     passed+=1
     for mode in ['slogan','extra-notice']:
      bad=copy.deepcopy(files);doc=BeautifulSoup(bad['index.html'],'html.parser')
      if mode=='slogan':
       el=doc.new_tag('p',attrs={'class':'hero-bottom'});el.string='Unexpected slogan';doc.select_one('#s-top').append(el)
      else:doc.select_one('.hero-note').append(' Extra notice')
      bad['index.html']=str(doc).encode()
      try:f.inspect(bad,d)
      except f.Invalid:passed+=1
      else:raise AssertionError('Accepted '+mode)
     out=dest/(product+'-'+target);out.mkdir()
     for key,buf in files.items():
      q=out/key;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(buf)
     f.verify(p,out);passed+=1
     css=out/'css/property.css';css.write_bytes(css.read_bytes()+b'\n.hero-sale-points strong{font-size:31px!important}')
     try:f.verify(p,out)
     except f.Invalid:passed+=1
     else:raise AssertionError('Accepted hero typography drift')
 print(json.dumps({'passed':passed,'failed':0}))
if __name__=='__main__':run()
