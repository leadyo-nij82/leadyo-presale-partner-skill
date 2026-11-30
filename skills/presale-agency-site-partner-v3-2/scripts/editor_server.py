"""Loopback-only visual editor. Saves reviewed overrides and corresponding lock entries."""
import io,zipfile,copy,shutil,subprocess,sys
import editor_manager as manager
import argparse,functools,hashlib,http.server,json,os,re,secrets,threading,tempfile
from pathlib import Path
from urllib.parse import urlparse,parse_qs,urlencode
import editor_contract as ec
import skeletons
import page_hero
import preview_cache
import video_section as video
ROOT=ec.ROOT
GUARD=threading.Lock()
def atomic(path,body):
 fd,name=tempfile.mkstemp(dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(body)
  os.replace(name,path)
 finally:
  if os.path.exists(name):os.unlink(name)
def edit_folder(ident,catalog=None):
 preset=page_hero.preset_folder(ROOT,ident)
 if preset is not None:return preset
 if catalog is None:catalog=skeletons.registry()
 if ident not in catalog:raise ValueError('알 수 없는 스켈레톤')
 return catalog[ident]['_folder']

def video_markup(ident, sample):
 if sample is None:return None
 video.require(ident in video.TYPES,'동영상 유형을 선택하세요.')
 video.validate_sample(sample)
 src='/api/video-file?'+urlencode({'id':ident,'file':sample['file']}) if 'file' in sample else ''
 return video.player_markup(sample,src)

def find_video_file(ident, file_id, staging):
 video.require(ident in video.TYPES,'동영상 유형을 선택하세요.')
 saved=video.sample_media_path(ROOT/'assets/skeletons'/ident,file_id)
 return saved if staging is None or saved.is_file() else staging/saved.name

def save(ident,data,expected,action='save',note='',staging=None):
 folder=edit_folder(ident)
 ec.validate(data)
 if 'map_crop' in data and ident!=ec.MAP_CROP_ID:
  raise ValueError('지도 영역은 입지 지도 집중형에서만 저장할 수 있습니다')
 sample=data.get('video_sample')
 markup=video_markup(ident,sample)
 if page_hero.preset_folder(ROOT,ident) is not None:page_hero.validate_preset(data)
 with GUARD:
  import site_factory
  site_factory.locked()
  old=ec.read(folder)
  if manager.revision(folder)!=expected:raise FileExistsError('다른 창에서 저장했습니다. 새로 불러온 뒤 수정하세요.')
  paths={folder/'editor.json':(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode(),folder/'editor.css':ec.compile_css(data).encode()}
  if sample and 'file' in sample:
   asset=video.sample_media_path(folder,sample['file'])
   if not asset.is_file():
    staged=staging/asset.name if staging else None
    video.require(staged is not None and staged.is_file(),'동영상 파일을 다시 선택하세요.')
    body=staged.read_bytes()
    video.check_mp4(body)
    video.require(hashlib.sha256(body).hexdigest()==sample['file'],'동영상 파일을 다시 선택하세요.')
    paths={asset:body,**paths}
  paths.update(manager.history_paths(folder,old,data,action,note))
  for p in paths:p.parent.mkdir(parents=True,exist_ok=True)
  lockpath=ROOT/'template-lock.json';lock=json.loads(lockpath.read_text())
  for p,buf in paths.items():lock[p.relative_to(ROOT).as_posix()]=hashlib.sha256(buf).hexdigest()
  paths[lockpath]=(json.dumps(lock,indent=2,sort_keys=True)+'\n').encode()
  previous={p:p.read_bytes() if p.exists() else None for p in paths}
  try:
   for p,buf in paths.items():atomic(p,buf)
   site_factory.locked()
  except Exception:
   for p,buf in previous.items():
    if buf is None:p.unlink(missing_ok=True)
    else:atomic(p,buf)
   raise
 return {'data':data,'revision':manager.revision(folder),'css':ec.compile_css(data),'saved_to':str(folder/'editor.json'),'version':skeletons.VERSION,'video_markup':markup}

JOB={'status':'idle'}
def start_release(version):
 import site_factory
 requested_version=manager.version_key(version)
 with GUARD:
  if JOB['status']=='running':raise ValueError('이미 검증 중입니다')
  nextv=manager.next_version(ROOT)
  if requested_version<manager.version_key(nextv):raise ValueError('다음 발행 버전은 '+nextv+' 이상이어야 합니다')
  site_factory.locked()
  tmp=tempfile.TemporaryDirectory();snapshot=Path(tmp.name)/'skill';shutil.copytree(ROOT,snapshot,ignore=shutil.ignore_patterns('__pycache__'))
  fingerprint=manager.fingerprint(ROOT)
  JOB.clear();JOB.update(status='running',version=version,message='저장본 검증 중…')
 def run():
  try:
   result=manager.publish(snapshot,ROOT.parent/'releases',version);result['source_fingerprint']=fingerprint
   with GUARD:
    ledger=ROOT/'releases.json';rows=json.loads(ledger.read_text()) if ledger.exists() else [];rows.append(result);atomic(ledger,manager.encoded(rows))
    JOB.update(status='complete',message='검증 통과 · ZIP 발행 완료',release=result)
  except Exception as e:JOB.update(status='failed',message=str(e))
  finally:tmp.cleanup()
 threading.Thread(target=run,daemon=True).start()
 return dict(JOB)

class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def end_headers(self):
  self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');super().end_headers()
 def allowed(self):return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
 def reply(self,code,data):
  buf=json.dumps(data,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(buf)));self.end_headers();self.wfile.write(buf)
 def serve_mp4(self,path):
  if not path.is_file():return self.send_error(404)
  with path.open('rb') as stream:
   size=os.fstat(stream.fileno()).st_size
   start,end=0,size-1
   request=self.headers.get('Range')
   if request:
    match=re.fullmatch(r'bytes=([0-9]{0,18})-([0-9]{0,18})',request)
    if not match or not (match[1] or match[2]):return self.send_error(400)
    if match[1]:
     start=int(match[1])
     if match[2]:end=min(end,int(match[2]))
    else:start=max(0,size-int(match[2]))
    if start>end:
     self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers()
     return
   self.send_response(206 if request else 200)
   self.send_header('Content-Type','video/mp4')
   self.send_header('Accept-Ranges','bytes')
   self.send_header('Content-Length',str(end-start+1))
   if request:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
   self.end_headers()
   if self.command=='HEAD':return
   stream.seek(start)
   remaining=end-start+1
   try:
    while remaining:
     part=stream.read(min(remaining,256*1024))
     if not part:break
     self.wfile.write(part)
     remaining-=len(part)
   except (BrokenPipeError,ConnectionResetError):pass
 def video_path(self,url):
  if url.path=='/api/video-file':
   query=parse_qs(url.query)
   return find_video_file(query.get('id',[''])[0],query.get('file',[''])[0],getattr(self.server,'video_staging',None))
  if url.path.lower().endswith('.mp4'):return Path(self.translate_path(self.path))
  return None
 def do_HEAD(self):
  if not self.allowed():return self.send_error(403)
  try:path=self.video_path(urlparse(self.path))
  except ValueError:return self.send_error(404)
  if path is not None:return self.serve_mp4(path)
  return super().do_HEAD()
 def do_GET(self):
  if not self.allowed():return self.reply(403,{'error':'로컬 주소만 지원합니다'})
  u=urlparse(self.path)
  try:path=self.video_path(u)
  except ValueError:return self.send_error(404)
  if path is not None:return self.serve_mp4(path)
  if u.path=='/api/releases':return self.reply(200,{'job':JOB,'next_version':manager.next_version(ROOT),'releases':json.loads((ROOT/'releases.json').read_text()) if (ROOT/'releases.json').exists() else []})
  if u.path=='/api/history':
   catalog=skeletons.registry()
   try:folder=edit_folder(parse_qs(u.query).get('id',[''])[0],catalog)
   except ValueError as e:return self.reply(400,{'error':str(e)})
   archived=[{key:row[key] for key in ('id','code','name')} for row in catalog.values()
             if row.get('status')=='deprecated' and any((row['_folder']/'history').glob('*.json'))]
   return self.reply(200,{'history':[{k:v for k,v in r.items() if k!='data'} for r in reversed(manager.records(folder))],
                          'archived':archived})
  if u.path=='/api/export':return self.reply(400,{'error':'검증 후 버전 발행을 이용하세요.'})
  if u.path=='/api/download':
   name=parse_qs(u.query).get('file',[''])[0]
   ledger=json.loads((ROOT/'releases.json').read_text()) if (ROOT/'releases.json').exists() else []
   if not any(r['file']==name for r in ledger):return self.reply(404,{'error':'발행본이 없습니다'})
   path=ROOT.parent/'releases'/name
   if not path.is_file():return self.reply(404,{'error':'발행 파일을 찾을 수 없습니다'})
   data=path.read_bytes();self.send_response(200);self.send_header('Content-Type','application/zip');self.send_header('Content-Disposition','attachment; filename="'+name+'"');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
  if u.path=='/api/editor':
   try:
    ident=parse_qs(u.query).get('id',[''])[0];folder=edit_folder(ident)
    with GUARD:
     d=ec.read(folder);rev=manager.revision(folder)
    return self.reply(200,{'data':d,'revision':rev,'token':self.server.token,'css':ec.compile_css(d),'version':skeletons.VERSION,'video_markup':video_markup(ident,d.get('video_sample'))})
   except Exception as e:return self.reply(400,{'error':str(e)})
  return super().do_GET()
 def do_POST(self):
  origin=self.headers.get('Origin');expected=f'http://{self.headers.get("Host")}'
  if not self.allowed() or origin!=expected or self.headers.get('X-Editor-Token')!=self.server.token:return self.reply(403,{'error':'저장 요청을 확인할 수 없습니다. 새로고침하세요.'})
  url=urlparse(self.path)
  if url.path=='/api/video-file':return self.post_video_file(url)
  if self.path not in ('/api/editor','/api/restore','/api/publish','/api/video-source') or not self.headers.get('Content-Type','').startswith('application/json'):return self.reply(400,{'error':'잘못된 요청'})
  try:
   length=int(self.headers.get('Content-Length','0'))
   if not 0<length<=5000000:raise ValueError('저장 크기 초과')
   payload=json.loads(self.rfile.read(length))
   if self.path=='/api/publish':return self.reply(202,start_release(payload['version']))
   if self.path=='/api/video-source':
    sample=payload['sample']
    video.require(isinstance(sample,dict) and 'url' in sample,'YouTube 또는 Vimeo 주소를 입력하세요.')
    return self.reply(200,{'sample':sample,'video_markup':video_markup(payload['id'],sample)})
   if self.path=='/api/restore':
    folder=edit_folder(payload['id']);row=next((r for r in manager.records(folder) if r['id']==payload['snapshot']),None)
    if row is None:raise ValueError('복원할 이력이 없습니다')
    result=save(payload['id'],row['data'],payload['revision'],'restore',payload['snapshot'])
   else:result=save(payload['id'],payload['data'],payload['revision'],staging=self.server.video_staging)
   self.reply(200,result)
  except FileExistsError as e:self.reply(409,{'error':str(e)})
  except Exception as e:self.reply(400,{'error':str(e)})
 def post_video_file(self,url):
  try:
   params=parse_qs(url.query)
   ident=params.get('id',[''])[0];name=params.get('name',[''])[0]
   video.require(ident in video.TYPES,'동영상 유형을 선택하세요.')
   video.sample_file_name(name)
   length=int(self.headers.get('Content-Length','0'))
   video.require(self.headers.get_content_type()=='video/mp4' and 0<length<=video.MAX_BYTES,'20MB 이하의 MP4 파일을 선택하세요.')
   body=self.rfile.read(length)
   video.check_mp4(body)
   file_id=hashlib.sha256(body).hexdigest()
   path=find_video_file(ident,file_id,self.server.video_staging)
   if not path.is_file():atomic(path,body)
   sample={'file':file_id,'name':name}
   self.reply(200,{'sample':sample,'video_markup':video_markup(ident,sample)})
  except (ValueError,OSError) as e:self.reply(400,{'error':str(e)})
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--preview',type=Path,required=True);p.add_argument('--port',type=int,default=8941);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='editor-video-') as staging:
  preview = a.preview.resolve()
  if not preview_cache.is_current(preview, ROOT, skeletons.VERSION):
   preview = Path(staging) / 'preview'
   subprocess.run([sys.executable, str(ROOT/'scripts/build_editor_preview.py'), '--out', str(preview)], check=True)
  for name in ['index.html','editor.js','editor.css','detail-editor.js','library.js','leadyo-logo.svg']:shutil.copyfile(ROOT/'assets/editor'/name,preview/name)
  shutil.copytree(ROOT/'assets/editor/thumbnails',preview/'thumbnails',dirs_exist_ok=True)
  shutil.copytree(ROOT/'assets/editor/astryx',preview/'astryx',dirs_exist_ok=True)
  http.server.ThreadingHTTPServer.request_queue_size=64
  with http.server.ThreadingHTTPServer(('127.0.0.1',a.port),functools.partial(Handler,directory=str(preview))) as server:
   server.token=secrets.token_urlsafe(32)
   server.video_staging=Path(staging)
   print(f'Editor http://127.0.0.1:{a.port}/ | skill {ROOT} | preview {preview}',flush=True);server.serve_forever()
if __name__=='__main__':main()
