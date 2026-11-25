# -*- coding: utf-8 -*-
"""Chrome registration, all-page rendering, mutation rejection and editor persistence."""
import copy,json,tempfile,shutil
from pathlib import Path
from bs4 import BeautifulSoup
import site_factory as f,skeletons as s,editor_contract as ec

def run():
 count=0
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)
  for fixture in ('compact-property','second-property'):
   base=root/fixture;shutil.copytree(f.ROOT/'examples'/fixture,base);original=f.read(base/'project.json')
   for layout in ('desktop-expanded','mobile-fixed'):
    for product in ('basic','premium'):
     for target in ('local-preview','leadyo-upload'):
      d=copy.deepcopy(original);d.update(layout=layout,product=product,features={'splash':False,'side_motion':False},delivery={'target':target},skill_version=s.VERSION)
      if target=='leadyo-upload':
       from PIL import Image
       Image.new('RGB',(180,180),'navy').save(base/'favicon.png');d['assets']['test_favicon']={'path':'favicon.png','source':next(iter(d['sources']))};d['delivery']['favicon']='test_favicon'
      p=base/'project.json';p.write_text(json.dumps(d));_,files=f.expected(p)
      for page in f.PAGES[product]:
       doc=BeautifulSoup(files[page],'html.parser')
       for cat in ('header','footer'):
        node=doc.select_one(cat+'#site-'+cat);assert node['data-skeleton']==cat+'-default';assert node.get('data-editor-id');assert node.find_parent('main') is None
       assert doc.select_one('header .hd-menu-btn');assert doc.select_one('header .mobile-header-reserve')['href']=='reserve.html'
       assert doc.select_one('[data-footer-top]')
      bad=copy.deepcopy(files);doc=BeautifulSoup(bad['index.html'],'html.parser');doc.select_one('footer').attrs.pop('data-skeleton');bad['index.html']=str(doc).encode()
      try:s.inspect_chrome(bad,d)
      except ValueError:pass
      else:raise AssertionError('Missing footer skeleton must be rejected')
      count+=1
  # Common selection covers all pages; missing coverage cannot silently win auto-selection.
  assert set(s.registry()['header-default']['pages'])==set(f.PAGES['premium'])
  assert set(s.registry()['footer-default']['pages'])==set(f.PAGES['premium'])
  d=copy.deepcopy(original);d.update(product='basic',layout='desktop-expanded',features={'splash':False,'side_motion':False},delivery={'target':'local-preview'},skill_version=s.VERSION)
  d=s.plan(d,base);assert d['section_skeletons']['header']['id']=='header-expanded';assert d==s.plan(d,base)
  p=base/'project.json';p.write_text(json.dumps(d));_,before=f.expected(p)
  for cat in ('header','footer'):
   variant=d['section_skeletons'][cat]['id']
   folder=f.ROOT/'assets/skeletons'/variant;path=folder/'editor.json';saved=path.read_bytes()
   try:
    doc=BeautifulSoup(before['index.html'],'html.parser');node=doc.select_one('#site-'+cat);role=node['data-editor-id'];edits=ec.empty();edits['styles']['desktop-expanded'][':scope']={'padding-top':23};edits['content'][':scope']={'text':'SAMPLE CHROME ONLY'};path.write_text(json.dumps(edits))
    _,files=f.expected(p);css=files['css/skeletons/'+variant+'.css'].decode();assert 'padding-top:23px !important' in css;assert '#main section' not in css;assert 'SAMPLE CHROME ONLY' not in files['index.html'].decode();assert BeautifulSoup(files['index.html'],'html.parser').select_one('#site-'+cat)['data-editor-id']==role
   finally:path.write_bytes(saved)
 print('PASS',count,'fixture/layout/product/target combinations; persisted styles, stable roles and invalid output rejection')
if __name__=='__main__':run()
