"""Create an unregistered candidate from an existing skeleton."""
import argparse,json,shutil,re
from pathlib import Path
from skeletons import ROOT,registry,require
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--from',dest='source',required=True);p.add_argument('--id',required=True);p.add_argument('--name',required=True)
a=p.parse_args();catalog=registry();require(a.source in catalog,'unknown source')
require(re.fullmatch('[a-z][a-z0-9-]{0,63}',a.id) and a.id not in catalog,'invalid/duplicate ID')
out=ROOT/'assets/skeleton-candidates'/a.id;require(not out.exists(),'candidate exists')
source=catalog[a.source]
prefix=source['section_code']+'-TYPE-'
candidate_defs=(json.loads(path.read_text()) for path in out.parent.glob('*/definition.json'))
numbers=[int(row['code'][len(prefix):]) for row in (*catalog.values(), *candidate_defs)
         if re.fullmatch(re.escape(prefix)+r'[1-9][0-9]*',row.get('code',''))]
code=prefix+str(max(numbers,default=0)+1)
shutil.copytree(source['_folder'],out)
d=json.loads((out/'definition.json').read_text());d.update(id=a.id,name=a.name,code=code,status='active',recommendations=[])
(out/'definition.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
s=json.loads((out/d['sample']).read_text());s['section_skeletons'][d['category']]['id']=a.id
(out/d['sample']).write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
print('Candidate (not registered):',out)
