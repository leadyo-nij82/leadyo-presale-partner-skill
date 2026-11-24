"""Build/verify in isolation, then refresh one local-preview directory; never ZIP/publish."""
import argparse,json,shutil,tempfile
from pathlib import Path
import site_factory as f
from bs4 import BeautifulSoup

def refresh(project,out):
 data=json.loads(project.read_text())
 if data.get('delivery',{}).get('target')!='local-preview':raise ValueError('refresh only accepts local-preview projects')
 if out.is_symlink() or out==project.parent or project.is_relative_to(out):raise ValueError('Output must be a separate real preview directory')
 if out.exists():
  if not (out/'index.html').is_file():raise ValueError('Existing output must be a generated preview with index.html')
  html=BeautifulSoup((out/'index.html').read_text(), 'html.parser')
  if not html.select_one('body[data-layout] .form-preview'):raise ValueError('Refusing to replace an upload or unrelated directory')
  if any(p.is_symlink() for p in out.rglob('*')):raise ValueError('Preview output must not contain symlinks')
 f.locked();_,files=f.expected(project)
 with tempfile.TemporaryDirectory(prefix='presale-preview-') as tmp:
  staged=Path(tmp)/'site';staged.mkdir()
  for name,buf in files.items():
   path=staged/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(buf)
  f.verify(project,staged)
  backup=Path(tmp)/'previous'
  if out.exists():shutil.copytree(out,backup)
  try:
   out.mkdir(parents=True,exist_ok=True);shutil.copytree(staged,out,dirs_exist_ok=True)
   for path in out.rglob('*'):
    if path.is_file() and path.relative_to(out).as_posix() not in files:path.unlink()
   f.verify(project,out)
  except Exception:
   shutil.rmtree(out)
   if backup.exists():shutil.copytree(backup,out)
   raise
 return f.fingerprint(out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--project',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(refresh(a.project.resolve(),a.out.absolute()))
