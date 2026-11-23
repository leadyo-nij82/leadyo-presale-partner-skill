"""Local edit history for the skeleton library."""
import copy,datetime,hashlib,json,uuid
import editor_contract as ec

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
