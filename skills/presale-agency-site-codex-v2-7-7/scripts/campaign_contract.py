"""Optional customer-ad input contract. Checks completeness, not factual truth."""
from datetime import date, datetime
from zoneinfo import ZoneInfo
import html,re
from bs4 import BeautifulSoup

def require(ok,message):
 if not ok:raise ValueError('Campaign: '+message)
def today():return datetime.now(ZoneInfo('Asia/Seoul')).date()
def text(value):return isinstance(value,str) and bool(value.strip())
def norm(value):return re.sub(r'\s+','',value)
def day(value):
 require(isinstance(value,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',value),'date must be YYYY-MM-DD')
 return date.fromisoformat(value)
def keys(value,required):require(isinstance(value,dict) and set(value)==set(required.split()),'unexpected/missing keys: '+required)
def validate(data,slots,as_of=None):
 c=data.get('campaign')
 if c is None:return
 as_of=as_of or today()
 keys(c,'source received_on reviewed_on claims events')
 sources=data['sources'];require(c['source'] in sources,'unknown campaign source')
 require(sources[c['source']]['kind']=='customer_sms','campaign source must identify the supplied customer message')
 require(day(c['received_on'])<=day(c['reviewed_on'])<=as_of,'invalid receipt/review date')
 require(isinstance(c['claims'],list) and isinstance(c['events'],list),'claims/events must be lists')
 ids=set();used=set()
 def identity(obj):
  require(text(obj['id']) and re.fullmatch('[a-z0-9-]+',obj['id']) and obj['id'] not in ids,'unique lowercase ID required');ids.add(obj['id'])
  require(obj['source'] in sources and text(obj['excerpt']),'source and verbatim excerpt required')
 def conflicts(items,active):
  require(isinstance(items,list),'conflicts must be a list')
  for conflict in items:
   keys(conflict,'source detail resolution');require(conflict['source'] in sources and text(conflict['detail']) and isinstance(conflict['resolution'],str),'conflict evidence required')
   if active:require(text(conflict['resolution']),'unresolved conflict cannot be published')
 def slot(s):require(s in slots,'unknown slot '+str(s))
 for claim in c['claims']:
  keys(claim,'id source excerpt status review_note conflicts placements conditions');identity(claim)
  require(claim['status'] in ['ready','pending','excluded'],'unknown claim status')
  require(text(claim['review_note']),'record evidence/reason, not a bare approval flag')
  require(all(isinstance(claim[k],list) for k in ['conflicts','placements','conditions']),'claim lists required')
  conflicts(claim['conflicts'],claim['status']=='ready')
  if claim['status']!='ready':require(not claim['placements'] and not claim['conditions'],'pending/excluded claims must not be bound to public slots');continue
  require(claim['placements'],'ready claim requires public placement')
  contexts=set()
  for p in claim['placements']:
   keys(p,'slot text');slot(p['slot']);require(text(p['text']),'empty claim text')
   require(p['slot'] not in used,'duplicate claimed slot');used.add(p['slot'])
   require(norm(data['content'][p['slot']])==norm(p['text']),'claim differs from content '+p['slot'])
   require(data['evidence'][p['slot']]==claim['source'],'claim source differs from slot evidence')
   contexts.add(slots[p['slot']]['context'])
  for cond in claim['conditions']:
   keys(cond,'text slots');require(text(cond['text']) and isinstance(cond['slots'],list) and cond['slots'],'condition text/slots required')
   cond_contexts=set()
   for s in cond['slots']:
    slot(s);require(norm(cond['text']) in norm(data['content'][s]),'missing qualifying text in '+s);cond_contexts.add(slots[s]['context'])
   # Every detailed section displaying the claim must carry its qualification.
   body=contexts-{'s-top'}
   require(body and body<=cond_contexts,'put conditions in each claim body section; hero-only qualification is insufficient')
  if 's-top' in contexts:require(contexts-{'s-top'},'hero claims need a supporting body placement')
 for event in c['events']:
  required = set('id source excerpt enabled review_note conflicts title starts_on ends_on audience eligibility rewards limits'.split())
  require(isinstance(event,dict) and required <= event.keys() <= required | {'description'},'invalid event fields')
  if 'description' in event:
   require(text(event['description']),'event description must be nonempty text')
  identity(event)
  require(type(event['enabled']) is bool and text(event['review_note']),'event review and boolean enabled required')
  conflicts(event['conflicts'],event['enabled'])
  require(text(event['title']) and text(event['audience']),'event title/audience required')
  start,end=day(event['starts_on']),day(event['ends_on']);require(start<=end,'event start is after end')
  if event['enabled']:require(as_of<=end,'expired event: disable or confirm a new period and rebuild')
  for field in ['eligibility','limits']:require(isinstance(event[field],list) and event[field] and all(text(v) for v in event[field]),'event '+field+' required (use explicit no restriction only if sourced)')
  require(isinstance(event['rewards'],list) and 1<=len(event['rewards'])<=4,'one to four rewards supported')
  for reward in event['rewards']:
   require(isinstance(reward,dict) and {'trigger','item','quantity','allocation'} <= reward.keys()
           and reward.keys() <= {'trigger','item','quantity','allocation','image','image_alt'},'invalid reward fields')
   if 'image' in reward:
    require(text(reward['image']) and reward['image'] in data['assets'],'reward image must be a known asset')
   if 'image_alt' in reward:
    require('image' in reward and isinstance(reward['image_alt'],str),'reward image_alt requires an image and must be text')
   require(text(reward['trigger']) and text(reward['item']) and text(reward['allocation']) and type(reward['quantity']) is int and reward['quantity']>0,'reward trigger/item/positive headcount required')
 require(sum(bool(e['enabled']) for e in c['events'])<=1,'one campaign event section supported; additional campaigns need a new pattern')

def events(data):return [e for e in data.get('campaign',{}).get('events',[]) if e['enabled']]
def render(data, paths):
 import skeletons
 def fmt(value):
  date=day(value)
  return date.strftime('%Y.%m.%d')+'('+ '월화수목금토일'[date.weekday()]+')'
 rows=[]
 for original in events(data):
  event=dict(original,description=original.get('description','이벤트 기간과 참여 조건, 제공 혜택을 확인해 주세요.'))
  event['start_label']=fmt(event['starts_on']);event['end_label']=fmt(event['ends_on'])
  event['rewards']=[
   dict(reward, image_src=paths[reward['image']] if 'image' in reward else None,
        image_alt=reward.get('image_alt',''))
   for reward in event['rewards']
  ]
  event['limits']=[v.removeprefix('※ ').strip() for v in event['limits']]
  visit_requirement='사전 예약 후 방문하신 고객'
  event['eligibility']=[
   '※ '+visit_requirement if v.strip()==visit_requirement else v
   for v in event['eligibility']
  ]
  rows.append(event)
 return skeletons.render_event(data,rows)

def inspect(files,data,slots):
 if 'campaign' not in data:return
 # Check the actual rendered sections as well as the input mapping.
 pages=[BeautifulSoup(v.decode(),'html.parser') for k,v in files.items() if k.endswith('.html')]
 for claim in data['campaign']['claims']:
  if claim['status']!='ready':continue
  for placement in claim['placements']:
   context=slots[placement['slot']]['context'];found=False
   for page in pages:
    section=page.find(id=context)
    if section is None:continue
    content=norm(section.get_text(' ',strip=True));value=norm(placement['text'].format(**data['identity']))
    if value not in content:continue
    found=True
    if context!='s-top':
     for cond in claim['conditions']:require(norm(cond['text'].format(**data['identity'])) in content,'rendered section lost condition: '+context)
   require(found,'claim placement is not rendered: '+placement['slot'])
 home=BeautifulSoup(files['index.html'].decode(),'html.parser');actual=home.select('.campaign-event')
 wanted=events(data);require(len(actual)==len(wanted),'event section missing or unexpected')
 if wanted:
  from upload_contract import asset_paths
  expected=BeautifulSoup(render(data,asset_paths(data)),'html.parser').select_one('.campaign-event')
  for label in actual[0].select('.event-eyebrow'):
   label.attrs.pop('data-brand-role',None)
  for img in actual[0].select('.campaign-event__reward-image'):
   # The shared image validator verifies these attributes against the bundled file.
   img.attrs.pop('width',None)
   img.attrs.pop('height',None)
  require(str(actual[0])==str(expected),'rendered event lost or changed its conditions')
