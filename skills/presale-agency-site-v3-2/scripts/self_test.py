#!/usr/bin/env python3
"""Positive, cross-property, and adversarial checks. Does not touch customer sites."""
import copy, json, tempfile
from unittest.mock import patch
from pathlib import Path
import site_factory as f
RESULTS=[]
def ok(name,fn):
 fn();RESULTS.append({'test':name,'result':'pass'})
def rejected(name,fn):
 try:fn()
 except (f.Invalid,ValueError,KeyError,TypeError,OSError):RESULTS.append({'test':name,'result':'pass','expected':'rejected'});return
 raise AssertionError('Unexpected acceptance: '+name)
def run():
 f.locked();p=f.ROOT/'examples/compact-property/project.json';base=p.parent;original=f.read(p)
 def mutation(name,edit):
  d=copy.deepcopy(original);edit(d);rejected(name,lambda:f.expected(write(d)))
 with tempfile.TemporaryDirectory() as temp:
  tmp=Path(temp)
  # Assets stay in the fixture directory; only project data is temporary in memory.
  def write(d):
   for a in d['assets'].values():
    a['path']=str(a['path'])
   q=tmp/'project.json';q.write_text(json.dumps(d,ensure_ascii=False));return q
  import shutil
  shutil.copytree(base/'media',tmp/'media')
  ok('approved premium build and link integrity',lambda:f.expected(p))
  b=copy.deepcopy(original);b['product']='basic';b['features']={'splash':False,'side_motion':False}
  ok('basic exactly two pages and no premium assets',lambda:f.expected(write(b)))
  def shapes(n):
   d=copy.deepcopy(original);d['units']=d['units'][:n];d['blocks']=d['blocks'][:1]
   for block in d['blocks']:
    for building in block['buildings']:building['types']=[d['units'][0]['id']]
   _,files=f.expected(write(d));s=files['index.html'].decode()
   assert s.count('class="unit-panel"')==n
   if n==1:
    from bs4 import BeautifulSoup
    page=BeautifulSoup(s,'html.parser');assert not page.select('.unit-tabs') and page.select_one('.building-tabs').has_attr('hidden')
  ok('one type/one block without unnecessary tabs',lambda:shapes(1))
  ok('two types with accessible tabs',lambda:shapes(2))
  ok('second property: three types/three blocks/new images',lambda:f.expected(f.ROOT/'examples/second-property/project.json'))
  asset = tmp / next(iter(original['assets'].values()))['path']
  read_original = f.read
  prior_images = {f.digest(asset.read_bytes()): 'synthetic image'}
  with patch.object(f, 'read', side_effect=lambda path: prior_images if path.name == 'prior-property-images.json' else read_original(path)):
   mutation('old property images rejected for new project',lambda d:d.update(project_id='another-site'))
  mutation('basic splash forbidden',lambda d:d.update(product='basic'))
  mutation('splash cap enforced',lambda d:d['splash'].update(duration_ms=3000))
  mutation('missing content rejected',lambda d:d['content'].pop(next(iter(d['content']))))
  mutation('source provenance required',lambda d:d['evidence'].update({next(iter(d['evidence'])):'missing'}))
  mutation('missing media rejected',lambda d:d['assets'][next(iter(d['assets']))].update(path='media/missing.png'))
  mutation('asset directory traversal rejected',lambda d:d['assets'][next(iter(d['assets']))].update(path='../outside.png'))
  mutation('unknown building type rejected',lambda d:d['blocks'][0]['buildings'][0].update(types=['UNKNOWN']))
  mutation('duplicate type IDs rejected',lambda d:d['units'].append(copy.deepcopy(d['units'][0])))
  mutation('low contrast rejected',lambda d:d['brand'].update(on_brand=d['brand']['background']))
  note=next(k for k,v in original['content'].items() if v.startswith('※ '))
  mutation('missing notice symbol rejected',lambda d:d['content'].update({note:'주의 사항입니다.'}))
  mutation('public briefing boilerplate rejected',lambda d:d['content'].update({note:'※ 첨부 브리핑북 기준입니다.'}))
  mutation('prior-property phone residue rejected',lambda d:d.update(forbidden_terms=[d['identity']['phone']]))
  mutation('script URL in FAQ rejected',lambda d:d['faq'][0]['answer'].append({'text':'bad','href':'javascript:alert(1)'}))
  mutation('broken FAQ link rejected',lambda d:d['faq'][0]['answer'].append({'text':'bad','href':'unknown.html'}))
  d,files=f.expected(p);out=tmp/'site';out.mkdir()
  for key,buf in files.items():q=out/key;q.parent.mkdir(exist_ok=True,parents=True);q.write_bytes(buf)
  ok('pristine build verifies',lambda:f.verify(p,out))
  css=out/'css/property.css';backup=css.read_bytes();css.write_bytes(backup+b'\n.page-home #main h2{font-size:48px}')
  rejected('48px override blocks delivery',lambda:f.verify(p,out));css.write_bytes(backup)
  (out/'extra.html').write_text('unexpected');rejected('unapproved extra page blocks delivery',lambda:f.verify(p,out));(out/'extra.html').unlink()
  review=tmp/'review.json';review.write_text(json.dumps({'site_hash':'stale','result':'pass'}))
  rejected('stale visual review blocks ZIP',lambda:f.package(p,out,tmp/'bad.zip',review));assert not (tmp/'bad.zip').exists()
  review.write_text(json.dumps({'site_hash':f.fingerprint(out),'result':'pass','reviewer':'fixture','observations':'test','views':[]}))
  rejected('missing viewport evidence blocks ZIP',lambda:f.package(p,out,tmp/'bad.zip',review))
 print(json.dumps({'passed':len(RESULTS),'failed':0,'tests':RESULTS},ensure_ascii=False,indent=2))
if __name__=='__main__':run()
