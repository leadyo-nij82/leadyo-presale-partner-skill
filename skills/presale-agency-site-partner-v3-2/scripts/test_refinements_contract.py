"""Release regressions: rendered contracts, independent mutations and both targets."""
import copy, json, shutil, tempfile
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
import site_factory as f
import refinements_contract as r
import gallery_contract as g
import ui_contract as ui
results=[]

def check(label,fn,reject=False):
 try:fn()
 except (ValueError,KeyError,TypeError,AssertionError):
  if not reject:raise
  results.append({'test':label,'result':'pass','expected':'rejected'});return
 assert not reject,'Unexpected acceptance: '+label
 results.append({'test':label,'result':'pass'})

def run():
 for example in ['compact-property','second-property']:
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);src=f.ROOT/'examples'/example
   shutil.copytree(src/'media',root/'media');original=f.read(src/'project.json')
   Image.new('RGB',(192,192),'#16503f').save(root/'media/favicon.png')
   original['assets']['favicon']={'path':'media/favicon.png','source':next(iter(original['sources']))}
   def build(d):
    p=root/'project.json';p.write_text(json.dumps(d,ensure_ascii=False));return f.expected(p)[1]
   for layout in ['mobile-fixed','desktop-expanded']:
    for product in ['basic','premium']:
     for target in ['local-preview','leadyo-upload']:
      d=copy.deepcopy(original);d.update(layout=layout,product=product,features={'splash':False,'side_motion':False},delivery={'target':target,'favicon':'favicon'})
      fs=build(d);label='/'.join([example,layout,product,target]);check(label,lambda:r.inspect(fs,d))
      doc=BeautifulSoup(fs['index.html'],'html.parser')
      ids=[n.get('id') for n in doc.select_one('main').find_all('section',recursive=False)]
      assert ids.index('s-sales-benefits')<ids.index('s-summary')<ids.index('s-location')
      assert len(doc.select('#s-summary .summary-facts>div'))==8
      original_dd=BeautifulSoup(f.skeletons.expand((f.ROOT/'assets/templates'/product/'index.html').read_text(),d,'index.html'),'html.parser').select('#s-summary dd')
      assert len(original_dd)==len(doc.select('#s-summary dd'))
      # Removing or duplicating the actual overview is a detectable regression.
      bad=copy.copy(fs);changed=copy.copy(doc);changed.select_one('#s-summary').decompose();bad['index.html']=str(changed).encode()
      check(label+' missing overview',lambda:r.inspect(bad,d),True)
      bad=copy.copy(fs);changed=copy.copy(doc);changed.main.append(BeautifulSoup('<section id="s-intro">duplicate</section>','html.parser'));bad['index.html']=str(changed).encode()
      check(label+' duplicate intro',lambda:r.inspect(bad,d),True)
      for mutation in ['reservation','order','stylesheet']:
       bad=copy.copy(fs);changed=copy.copy(doc)
       if mutation=='reservation':changed.select_one('.mobile-header-reserve').decompose()
       elif mutation=='order':changed.select_one('.hd').insert(0,changed.select_one('.hd-logo').extract())
       else:changed.select_one('link[href="css/mobile-header.css"]').decompose()
       bad['index.html']=str(changed).encode()
       check(label+' mobile header '+mutation,lambda:r.inspect(bad,d),True)
      if layout=='desktop-expanded':
       bad=copy.copy(fs);changed=copy.copy(doc);changed.select_one('.header-contact')['href']='tel:00000000';bad['index.html']=str(changed).encode()
       check(label+' wrong header phone',lambda:r.inspect(bad,d),True)
      if product=='premium':
       bad=copy.copy(fs);changed=BeautifulSoup(fs['units.html'],'html.parser')
       changed.main.append(BeautifulSoup('<div class="section-head"><a href="units.html">Again</a><a href="#s-types">Types</a></div>','html.parser'))
       bad['units.html']=str(changed).encode();check(label+' repeated page link',lambda:r.inspect(bad,d),True)
       # Narrow link removal must retain same-page anchors, not strip all CTAs.
       for a in r.redundant_links(changed,'units.html'):a.decompose()
       assert changed.select_one('.section-head a[href="#s-types"]')
   d=copy.deepcopy(original);d.update(layout='desktop-expanded',features={'splash':False,'side_motion':False})
   logo_fixture=copy.deepcopy(d)
   logo_fixture['assets']['custom-header-logo']=copy.deepcopy(d['assets']['thesharp_logo'])
   logo_fixture['site_chrome']={'header_logo_asset':'custom-header-logo'}
   for layout in ['desktop-expanded','mobile-fixed']:
    logo_fixture['layout']=layout
    label=example+'/'+layout
    fs=build(logo_fixture);check(label+' explicit header logo',lambda:r.inspect(fs,logo_fixture))
    doc=BeautifulSoup(fs['index.html'],'html.parser');doc.select_one('.hd-logo img')['src']='wrong.png'
    bad=copy.copy(fs);bad['index.html']=str(doc).encode()
    check(label+' wrong header logo',lambda:r.inspect(bad,logo_fixture),True)
   d['site_chrome']={}
   asset=next(iter(d['assets']));source=d['assets'][asset]['source']
   item={'asset':asset,'kind':'image-cut','caption':'fixture','alt':'fixture','purpose':'theme','selection_reason':'fixture','required_notices':['Only this item condition'],'kind_label_embedded':True}
   d['section_galleries']={'s-premium':{'title':'Fixture','description':'Fixture','source':source,'items':[item],'section_notices':['※ Shared one ※ Shared two','Shared one']}}
   fs=build(d);check(example+' shared notices split/deduplicated',lambda:g.inspect(fs,d))
   doc=BeautifulSoup(fs['index.html'],'html.parser');note=doc.select_one('.gallery-section-notices')
   assert note.get_text('\n').splitlines()==['※ Shared one','※ Shared two','※ fixture: Only this item condition']
   assert [n.get_text() for n in doc.select('.source-gallery-notice')]==[]
   bad=copy.copy(fs);note.decompose();bad['index.html']=str(doc).encode();check(example+' common notice lost',lambda:g.inspect(bad,d),True)
   bad=copy.deepcopy(d);bad['section_galleries']['s-premium']['section_notices'].append('Only this item condition')
   check(example+' ambiguous common/item condition',lambda:g.validate(bad),True)
   keys=list(d['assets']);edit=keys[1];original_id=keys[0]
   d['assets'][edit]['processing']={'method':'ai-restore','original_asset':original_id,'approved':True,'note':'Synthetic approval fixture'}
   check(example+' recorded photo processing',lambda:ui.validate(d))
   bad=copy.deepcopy(d);bad['assets'][edit]['processing']['approved']=False
   check(example+' unapproved processing',lambda:ui.validate(bad),True)
   bad=copy.deepcopy(d);bad['assets'][edit]['media_role']='diagram'
   check(example+' AI diagram reconstruction',lambda:ui.validate(bad),True)
   bad=copy.deepcopy(d);bad['assets'][edit]['processing']['original_asset']=edit
   check(example+' missing separate original',lambda:ui.validate(bad),True)
 print(json.dumps({'passed':len(results),'failed':0,'tests':results},ensure_ascii=False,indent=2))

if __name__=='__main__':run()
