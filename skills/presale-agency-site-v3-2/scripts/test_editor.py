"""Editor validation, generated-site propagation, and isolated atomic-save regression."""
import copy,json,tempfile,shutil
from pathlib import Path
import editor_contract as ec,editor_server as server,skeletons as s,site_factory as f

def run():
 checks=[];base=ec.empty();d=copy.deepcopy(base);d['styles']['desktop-expanded']['header:nth-of-type(1) > h2:nth-of-type(1)']={'font-size':42,'color':'#123456'};d['content']['header:nth-of-type(1) > h2:nth-of-type(1)']={'text':'편집용 예시'}
 css=ec.compile_css(d);assert ':where(body[data-layout="desktop-expanded"] *)' in css and 'font-size:42px !important' in css;checks.append('device-scoped CSS')
 for key,val in [('font-size',900),('position','fixed'),('color','red;display:none')]:
  bad=copy.deepcopy(base);bad['styles']['desktop-expanded'][':scope']={key:val}
  try:ec.validate(bad)
  except ValueError:pass
  else:raise AssertionError(key)
 bad=copy.deepcopy(base);bad['content']['body,script']={'text':'bad'}
 try:ec.validate(bad)
 except ValueError:pass
 else:raise AssertionError('selector')
 checks.append('invalid styles and selectors rejected')
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)/'skill';shutil.copytree(f.ROOT,root,ignore=shutil.ignore_patterns('__pycache__'));old=(ec.ROOT,server.ROOT,s.ROOT,f.ROOT)
  try:
   ec.ROOT=server.ROOT=s.ROOT=f.ROOT=root
   folder=root/'assets/skeletons/benefits-cards';rev=server.manager.revision(folder);result=server.save('benefits-cards',d,rev);f.locked();assert ec.read(folder)==d;checks.append('save persists and lock verifies')
   try:server.save('benefits-cards',base,rev)
   except FileExistsError:pass
   else:raise AssertionError('stale overwrite')
   checks.append('stale revision rejected')
   project=f.read(root/'examples/second-property/project.json');project.update(layout='desktop-expanded',product='basic',features={'splash':False,'side_motion':False},delivery={'target':'local-preview'},section_skeletons={'benefits':{'id':'benefits-cards','reason':'editor regression'}})
   p=root/'examples/second-property/project.json';p.write_text(json.dumps(project));_,files=f.expected(p)
   assert b'font-size:42px !important' in files['css/skeletons/benefits-cards.css'];assert '편집용 예시' not in files['index.html'].decode();checks.append('design applied; customer copy preserved')
   (root/'assets/skeletons/hero-default/style.css').write_text('tampered')
   try:server.save('benefits-cards',base,result['revision'])
   except ValueError:pass
   else:raise AssertionError('unrelated lock change bypass')
   checks.append('unrelated tamper blocks save')
  finally:ec.ROOT,server.ROOT,s.ROOT,f.ROOT=old
 print('PASS',len(checks),checks)
if __name__=='__main__':run()
