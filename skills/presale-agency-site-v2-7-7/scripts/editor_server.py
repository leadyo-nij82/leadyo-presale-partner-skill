"""Loopback-only visual editor. Saves reviewed overrides and corresponding lock entries."""
import shutil
import editor_manager as manager
import argparse,functools,hashlib,http.server,json,os,secrets,threading,tempfile
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import editor_contract as ec
import skeletons
import page_hero
ROOT=ec.ROOT
GUARD=threading.Lock()
def atomic(path,body):
 fd,name=tempfile.mkstemp(dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(body)
  os.replace(name,path)
 finally:
  if os.path.exists(name):os.unlink(name)
def edit_folder(ident):
 preset=page_hero.preset_folder(ROOT,ident)
 if preset is not None:return preset
 catalog=skeletons.registry()
 if ident not in catalog:raise ValueError('알 수 없는 스켈레톤')
 return catalog[ident]['_folder']

def save(ident,data,expected,action='save',note=''):
 folder=edit_folder(ident)
 ec.validate(data)
 if 'map_crop' in data and ident!=ec.MAP_CROP_ID:
  raise ValueError('지도 영역은 입지 지도 집중형에서만 저장할 수 있습니다')
 if page_hero.preset_folder(ROOT,ident) is not None:page_hero.validate_preset(data)
 with GUARD:
  import site_factory
  site_factory.locked()
  old=ec.read(folder)
  if manager.revision(folder)!=expected:raise FileExistsError('다른 창에서 저장했습니다. 새로 불러온 뒤 수정하세요.')
  paths={folder/'editor.json':(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode(),folder/'editor.css':ec.compile_css(data).encode()}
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
 return {'data':data,'revision':manager.revision(folder),'css':ec.compile_css(data),'saved_to':str(folder/'editor.json'),'version':skeletons.VERSION}

class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def end_headers(self):
  self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');super().end_headers()
 def allowed(self):return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
 def reply(self,code,data):
  buf=json.dumps(data,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(buf)));self.end_headers();self.wfile.write(buf)
 def do_GET(self):
  if not self.allowed():return self.reply(403,{'error':'로컬 주소만 지원합니다'})
  u=urlparse(self.path)
  if u.path=='/api/history':
   try:folder=edit_folder(parse_qs(u.query).get('id',[''])[0])
   except ValueError as e:return self.reply(400,{'error':str(e)})
   return self.reply(200,{'history':[{k:v for k,v in r.items() if k!='data'} for r in reversed(manager.records(folder))]})
  if u.path=='/api/editor':
   try:
    folder=edit_folder(parse_qs(u.query).get('id',[''])[0])
    d=ec.read(folder);return self.reply(200,{'data':d,'revision':manager.revision(folder),'token':self.server.token,'css':ec.compile_css(d),'version':skeletons.VERSION})
   except Exception as e:return self.reply(400,{'error':str(e)})
  return super().do_GET()
 def do_POST(self):
  origin=self.headers.get('Origin');expected=f'http://{self.headers.get("Host")}'
  if not self.allowed() or origin!=expected or self.headers.get('X-Editor-Token')!=self.server.token:return self.reply(403,{'error':'저장 요청을 확인할 수 없습니다. 새로고침하세요.'})
  if self.path not in ('/api/editor','/api/restore') or not self.headers.get('Content-Type','').startswith('application/json'):return self.reply(400,{'error':'잘못된 요청'})
  try:
   length=int(self.headers.get('Content-Length','0'))
   if not 0<length<=5000000:raise ValueError('저장 크기 초과')
   payload=json.loads(self.rfile.read(length))
   if self.path=='/api/restore':
    folder=edit_folder(payload['id']);row=next((r for r in manager.records(folder) if r['id']==payload['snapshot']),None)
    if row is None:raise ValueError('복원할 이력이 없습니다')
    result=save(payload['id'],row['data'],payload['revision'],'restore',payload['snapshot'])
   else:result=save(payload['id'],payload['data'],payload['revision'])
   self.reply(200,result)
  except FileExistsError as e:self.reply(409,{'error':str(e)})
  except Exception as e:self.reply(400,{'error':str(e)})
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--preview',type=Path,required=True);p.add_argument('--port',type=int,default=8941);a=p.parse_args()
 for name in ['index.html','editor.js','editor.css','detail-editor.js']:shutil.copyfile(ROOT/'assets/editor'/name,a.preview/name)
 shutil.copytree(ROOT/'assets/editor/thumbnails',a.preview/'thumbnails',dirs_exist_ok=True)
 shutil.copytree(ROOT/'assets/editor/astryx',a.preview/'astryx',dirs_exist_ok=True)
 http.server.ThreadingHTTPServer.request_queue_size=64
 server=http.server.ThreadingHTTPServer(('127.0.0.1',a.port),functools.partial(Handler,directory=str(a.preview.resolve())));server.token=secrets.token_urlsafe(32)
 print(f'Editor http://127.0.0.1:{a.port}/ | skill {ROOT}',flush=True);server.serve_forever()
if __name__=='__main__':main()
