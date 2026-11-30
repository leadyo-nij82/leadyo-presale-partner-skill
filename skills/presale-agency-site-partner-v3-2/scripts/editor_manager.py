"""Persistent history and validated, immutable full-skill releases."""
import copy,datetime,hashlib,json,re,shutil,subprocess,sys,tempfile,uuid,zipfile
from pathlib import Path
import editor_contract as ec

SKILL_NAME = 'presale-agency-site-partner-v3-2'

def encoded(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def records(folder):
 rows=[]
 for p in sorted((folder/'history').glob('*.json')):
  r=json.loads(p.read_text());ec.validate(r['data']);rows.append(r)
 return rows

def revision(folder):
 rows=records(folder);data=ec.read(folder)
 return ec.revision(data) if not rows else hashlib.sha256((ec.revision(data)+rows[-1]['id']).encode()).hexdigest()

def snapshot(data,action,note=''):
 now=datetime.datetime.now(datetime.timezone.utc)
 return {'id':now.strftime('%Y%m%dT%H%M%S%fZ')+'-'+uuid.uuid4().hex[:8],'time':now.isoformat(),'action':action,'note':note,'data':copy.deepcopy(data)}

def history_paths(folder,old,new,action,note):
 rows=[] if records(folder) else [snapshot(old,'baseline','최초 저장 전 상태')]
 rows.append(snapshot(new,action,note))
 return {folder/'history'/(r['id']+'.json'):encoded(r) for r in rows}

def migrate_preview(root,preview):
 """Keep all legacy data; convert a path only if its role selects exactly one element."""
 from bs4 import BeautifulSoup
 report=[]
 for folder in (root/'assets/skeletons').iterdir():
  if not (folder/'definition.json').exists():continue
  data=ec.read(folder);old=copy.deepcopy(data);notes=[]
  for device,rules in data['styles'].items():
   candidates=list(preview.glob(device+'-*/'+folder.name+'.html'))
   if not candidates:continue
   doc=BeautifulSoup(candidates[0].read_text(),'html.parser');section=doc.select_one('[data-skeleton="'+folder.name+'"]')
   if section is None:continue
   ec.annotate(section)
   for sel in list(rules):
    if sel==':scope' or sel.startswith('@'):continue
    matches=section.select(':scope > '+sel)
    if len(matches)==1:
     ident=matches[0]['data-editor-id'];same=section.select('[data-editor-id="'+ident+'"]')
     if len(same)==1 and '@'+ident not in rules:rules['@'+ident]=rules.pop(sel);continue
    notes.append(device+': '+sel)
  if data!=old:
   folder.joinpath('history').mkdir(exist_ok=True)
   for p,b in history_paths(folder,old,data,'migration','v2.6.1 위치 경로를 고정 역할 ID로 변환').items():p.write_bytes(b)
   (folder/'editor.json').write_bytes(encoded(data));(folder/'editor.css').write_text(ec.compile_css(data))
  report.append({'id':folder.name,'preserved':True,'converted':data!=old,'legacy_paths':notes})
 (root/'references/migration-2.6.2.json').write_bytes(encoded(report))
 return report

def version_key(version):
 parts=re.fullmatch(r'([0-9]+)\.([0-9]+)(?:\.([0-9]+))?',version) if isinstance(version,str) else None
 if not parts:raise ValueError('버전은 3.0 또는 3.0.1 형식으로 입력하세요')
 major,minor,patch=parts.groups()
 return int(major),int(minor),int(patch or 0)

def next_version(root):
 current=(root/'VERSION').read_text().strip()
 ledger=root/'releases.json'
 history=json.loads(ledger.read_text()) if ledger.exists() else []
 issued=[version_key(row['version']) for row in history]
 if (root/'references'/f'validation-{current}.json').is_file():issued.append(version_key(current))
 latest=max(issued,default=None)
 if latest is None or version_key(current)>latest:return current
 major,minor,patch=latest
 return f'{major}.{minor}.{patch+1}'

def fingerprint(root):
 h=hashlib.sha256()
 for p in sorted(root.rglob('*')):
  if p.is_file() and '__pycache__' not in p.parts and p.name!='releases.json':h.update(p.relative_to(root).as_posix().encode()+p.read_bytes())
 return h.hexdigest()

def publish(snapshot_root,destination,version):
 """Validate isolated snapshot. Caller holds concurrency guard only while copying."""
 version_key(version)
 destination.mkdir(parents=True,exist_ok=True);archive=destination/('presale-agency-site-partner-v'+version.replace('.','-')+'.zip')
 if archive.exists():raise ValueError('이미 발행한 버전입니다. 새 버전을 입력하세요.')
 version_path=snapshot_root/'VERSION'
 old=version_path.read_text().strip()
 version_path.write_text(version+'\n')
 for name in ('SKILL.md','agents/openai.yaml','assets/editor/index.html'):
  path=snapshot_root/name
  path.write_text(path.read_text().replace('v'+old,'v'+version,1))
 for path in snapshot_root.glob('assets/skeletons/*/definition.json'):
  definition=json.loads(path.read_text());definition['version']=version;path.write_bytes(encoded(definition))
 # Only the copied release receives new version metadata and its corresponding lock.
 checks=[]
 for script,args in [('release_lock',['--version',version]),('test_editor',[]),('test_editor_manager',[]),('test_selection_all',[]),('test_video_section',[]),('test_hero_contract',[]),('test_hero_carousel',['--browser']),('test_shared_render',[]),('test_presentation_defaults',[]),('test_preview_conformance',[]),('validate_editor_targets',[])]:
  r=subprocess.run([sys.executable,str(snapshot_root/'scripts'/(script+'.py')),*args],capture_output=True,text=True,timeout=720 if script=='validate_editor_targets' else 480)
  checks.append({'name':script,'passed':r.returncode==0,'output':(r.stdout+r.stderr)[-6000:]})
  if r.returncode:raise ValueError('검증 실패: '+script+'\n'+checks[-1]['output'])
 report={'version':version,'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':checks,'scope':'전체 저장값과 복원, 실제 사이트 생성, 자동 선택, 히어로·동영상 생성 계약, PC·모바일 캐러셀과 공통 미리보기 검사. 게시 및 문의 접수 제외.'}
 (snapshot_root/'references'/('validation-'+version+'.json')).write_bytes(encoded(report))
 temp=destination/('.'+archive.name+'.tmp')
 try:
  with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
   for p in sorted(snapshot_root.rglob('*')):
    if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':z.write(p,SKILL_NAME+'/'+p.relative_to(snapshot_root).as_posix())
  with zipfile.ZipFile(temp) as z:
   if z.testzip():raise ValueError('ZIP 무결성 검사 실패')
  # Exclusive creation prevents replacing an already issued version.
  with archive.open('xb') as f:f.write(temp.read_bytes())
 finally:temp.unlink(missing_ok=True)
 return {'version':version,'file':archive.name,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'time':report['time'],'checks':checks}
