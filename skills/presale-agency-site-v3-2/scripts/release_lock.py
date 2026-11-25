"""Maintainer-only lock refresh for a reviewed release, never a build bypass."""
import argparse,hashlib,json
from skeletons import ROOT,VERSION,registry,require
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--version',required=True);a=p.parse_args()
require(a.version==VERSION,'version must match VERSION');registry()
lock={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['assets','scripts'] for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
(ROOT/'template-lock.json').write_text(json.dumps(lock,indent=2,sort_keys=True)+'\n')
print('Development release lock refreshed; rerun regression and browser checks before distribution.')
