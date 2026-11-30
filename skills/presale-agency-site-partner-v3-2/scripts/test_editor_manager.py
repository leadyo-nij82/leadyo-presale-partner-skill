"""Behavioral checks for stable roles, immutable history, restoration and saved settings."""
import copy,json,tempfile,shutil,zipfile
from pathlib import Path
from unittest.mock import patch
from bs4 import BeautifulSoup
import editor_contract as ec,editor_manager as m,editor_server as server,skeletons as s,site_factory as f
import preview_cache

def check_release_version(root):
 snapshot=root/'branding-snapshot'
 doc=snapshot/'SKILL.md'
 entry=snapshot/'assets/skeletons/hero-day-night/definition.json'
 fixtures={
  'VERSION':'3.0\n',
  'SKILL.md':'---\nname: presale-agency-site-partner-v3-2\n---\n# [파트너용] 리드요 분양홈페이지 제작 v3.0\n[v3.0 기록](references/release-3.0.md)\n',
  'agents/openai.yaml':'display_name: "[파트너용] 리드요 분양홈페이지 제작 v3.0"\ndefault_prompt: "$presale-agency-site-partner-v3-2 새 분양 홈페이지"\n',
  'assets/editor/index.html':'<title>[파트너용] 리드요 스켈레톤 라이브러리 · v3.0</title>',
  'references/release-3.0.md':'# Version 3.0\n',
  entry.relative_to(snapshot).as_posix():'{"version":"3.0"}',
 }
 for name,text in fixtures.items():
  path=snapshot/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 history=snapshot/'releases.json'
 history.write_text('[{"version":"2.7.7"}]')
 assert m.next_version(snapshot)=='3.0'
 assert m.version_key('3.0')==m.version_key('3.0.0')
 assert m.version_key('2.7.8')<m.version_key('3.0')<m.version_key('3.0.1')
 release=root/'test-releases'
 # Archive metadata can be checked independently of the full browser suite.
 with patch.object(m.subprocess,'run',return_value=m.subprocess.CompletedProcess([],0,'','')):
  first=m.publish(snapshot,release,'3.0')
  assert first['file']=='presale-agency-site-partner-v3-0.zip'
  assert m.next_version(snapshot)=='3.0.1'
  history.write_text('[{"version":"3.0"}]')
  assert m.next_version(snapshot)=='3.0.1'
  following=m.publish(snapshot,release,'3.0.1')
 with zipfile.ZipFile(release/following['file']) as archive:
  assert archive.testzip() is None
  assert archive.read('presale-agency-site-partner-v3-2/VERSION')==b'3.0.1\n'
  assert b'$presale-agency-site-partner-v3-2 ' in archive.read('presale-agency-site-partner-v3-2/agents/openai.yaml')
 assert '분양홈페이지 제작 v3.0.1' in doc.read_text()
 assert 'references/release-3.0.md' in doc.read_text()
 assert json.loads(entry.read_text())['version']=='3.0.1'

def check_preview_fingerprint(root):
 source=root/'preview-source';source.mkdir()
 (source/'VERSION').write_text('3.2.11\n')
 samples=source/'examples/second-property';samples.mkdir(parents=True)
 sample=samples/'project.json';sample.write_text('{"revision": 1}')
 preview=root/'preview';preview.mkdir()
 for name in ('index.html', 'catalog.js', 'preview-version.txt'):
  (preview/name).write_text('3.2.11\n')
 assert not preview_cache.is_current(preview,source,'3.2.11')
 marker=preview/preview_cache.FINGERPRINT_FILE
 marker.write_text(preview_cache.source_fingerprint(source)+'\n')
 assert preview_cache.is_current(preview,source,'3.2.11')
 sample.write_text('{"revision": 2}')
 assert not preview_cache.is_current(preview,source,'3.2.11')

def run():
 checks=[]
 for folder in (f.ROOT/'assets/skeletons').iterdir():
  if (folder/'definition.json').exists():ec.validate(ec.read(folder));m.records(folder)
 checks.append('all existing saved settings and histories validate')
 a=BeautifulSoup('<section id="x"><header><h2>Title</h2></header><div class="cards"><article><h3>A</h3></article><article><h3>B</h3></article></div></section>','html.parser').section
 ec.annotate(a);title=a.h2['data-editor-id'];role=a.h3['data-editor-id'];assert len({n['data-editor-id'] for n in a.select('article h3')})==1
 b=BeautifulSoup('<section id="x"><aside>new</aside><header><h2>Different copy</h2></header><div class="cards"><article><h3>C</h3></article><article><h3>B</h3></article><article><h3>A</h3></article></div></section>','html.parser').section
 ec.annotate(b);assert b.h2['data-editor-id']==title and all(n['data-editor-id']==role for n in b.select('article h3'));checks.append('role IDs survive sibling insertions, reordering, copy and count changes')
 notice=BeautifulSoup('<section class="ly-pattern siteplan-framed-board" id="s-siteplan"><aside class="section-notices"><p class="pattern-note">Notice</p></aside></section>','html.parser').section
 notice.aside.name='div'
 ec.annotate(notice)
 assert notice.p['data-editor-id']=='role-4abb015f59fc721c'
 checks.append('siteplan notice keeps the previously saved editor role')
 d=ec.empty();d['styles']['desktop-expanded']['@'+title]={'font-size':41};css=ec.compile_css(d);assert 'data-editor-id="'+title+'"' in css and 'nth-of-type' not in css;checks.append('stable selectors compiled')
 with tempfile.TemporaryDirectory() as temp:
  check_release_version(Path(temp));checks.append('3.0 is publishable and the new skill name stays stable in later ZIPs')
  check_preview_fingerprint(Path(temp));checks.append('same-version sample changes invalidate the cached preview')
  root=Path(temp)/'skill';shutil.copytree(f.ROOT,root,ignore=shutil.ignore_patterns('__pycache__'));old=(ec.ROOT,server.ROOT,s.ROOT,f.ROOT)
  try:
   ec.ROOT=server.ROOT=s.ROOT=f.ROOT=root
   folder=root/'assets/skeletons/benefits-default';original=copy.deepcopy(ec.read(folder));rev=m.revision(folder)
   updated=copy.deepcopy(original);updated['styles']['desktop-expanded'][':scope']={'padding-top':47}
   result=server.save('benefits-default',updated,rev);history=m.records(folder);before=history[-2];historybytes={p:p.read_bytes() for p in (folder/'history').glob('*.json')}
   restored=server.save('benefits-default',before['data'],result['revision'],'restore',before['id']);assert ec.read(folder)==original
   assert all(p.read_bytes()==buf for p,buf in historybytes.items());assert m.records(folder)[-1]['action']=='restore';assert m.revision(folder)!=rev
   try:server.save('benefits-default',updated,rev)
   except FileExistsError:pass
   else:raise AssertionError('ABA stale revision accepted')
   f.locked();checks.append('save, immutable history, restore and ABA conflict protection')
   # Validate real builds in both product and layout modes.
   source=root/'examples/second-property/project.json';base=f.read(source)
   for product in ('basic','premium'):
    for layout in ec.DEVICES:
     project=copy.deepcopy(base);project.update(product=product,layout=layout,features={'splash':False,'side_motion':False},delivery={'target':'local-preview'},section_skeletons={'benefits':{'id':'benefits-default','reason':'manager validation'}})
     source.write_text(json.dumps(project));_,files=f.expected(source)
     doc=BeautifulSoup(files['index.html'],'html.parser');section=doc.select_one('#s-sales-benefits');assert section.h2.has_attr('data-editor-id')
     # Every selector saved against a stable role for this selected skeleton must have a target.
     for selector in original['styles'][layout]:
      if selector.startswith('@'):assert section.select('[data-editor-id="'+selector[1:]+'"]'),selector
   checks.append('four actual product/layout builds retain fixed targets')
  finally:ec.ROOT,server.ROOT,s.ROOT,f.ROOT=old
 print('PASS',len(checks),checks)
if __name__=='__main__':run()
