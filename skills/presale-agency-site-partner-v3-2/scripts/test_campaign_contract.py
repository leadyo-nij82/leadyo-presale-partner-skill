"""Synthetic customer-message scenarios. No real campaign is published."""
import copy,json,shutil,tempfile
from datetime import timedelta
from pathlib import Path
from PIL import Image
from bs4 import BeautifulSoup
import site_factory as f
import campaign_contract as c

def sample(data,hero_claim=False):
 d=copy.deepcopy(data);now=c.today().isoformat()
 d['sources']['test_sms']={'kind':'customer_sms','reference':'Synthetic fixture only, no commercial approval'}
 d['campaign']={'source':'test_sms','received_on':now,'reviewed_on':now,'claims':[{
  'id':'deposit','source':'test_sms','excerpt':'테스트: 1차 계약금 1천만원, 총 계약금 10% 중 나머지는 계약 후 30일 이내 납부','status':'ready','review_note':'Synthetic fixture; source comparison is not a real-world verification.','conflicts':[],
  'placements':[{'slot':'s_sales_benefits_124','text':'계약 시 1천만원 납부'}],
  'conditions':[{'text':'총 계약금 10% 중 나머지는 계약 후 30일 이내 납부','slots':['s_sales_benefits_125']}]
 }],'events':[{'id':'test-event','source':'test_sms','excerpt':'가상카드 문자 수신 후 예약 방문 고객, 상담 기프트권 1만원 20명, 계약 기프트권 10만원 10명. 1인 1회, 중복 수령 불가.','enabled':True,'review_note':'Fictional QA event; not an offer.','conflicts':[],'title':'가상카드 상담 고객 단독 이벤트','starts_on':now,'ends_on':(c.today()+timedelta(days=9)).isoformat(),'audience':'본 문자 수신 고객(선착순)','eligibility':['사전 예약 후 방문하신 고객'],'rewards':[{'trigger':'방문 상담 시','item':'테스트 기프트권 1만원','quantity':20,'allocation':'선착순'},{'trigger':'계약 시','item':'테스트 기프트권 10만원','quantity':10,'allocation':'선착순'}],'limits':['1인 1회 제공','중복 수령 불가']} ]}
 if hero_claim:
  d['campaign']['claims'][0]['placements'].insert(0,{'slot':'s_top_98','text':'1천만원'})
  d.setdefault('section_skeletons',{})['hero']={'id':'hero-expanded','reason':'히어로 캠페인 검수'}
 for claim in d['campaign']['claims']:
  for p in claim['placements']:d['content'][p['slot']]=p['text'];d['evidence'][p['slot']]='test_sms'
  for cond in claim['conditions']:
   for s in cond['slots']:d['content'][s]=cond['text'];d['evidence'][s]='test_sms'
 return d

def run():
 results=[];f.locked()
 def check(name,fn,reject=False):
  try:fn()
  except (ValueError,KeyError,TypeError) as ex:
   if not reject:raise
   results.append({'test':name,'result':'pass','rejected':str(ex)});return
  assert not reject,'Incorrectly accepted '+name
  results.append({'test':name,'result':'pass'})
 with tempfile.TemporaryDirectory() as t:
  root=Path(t);src=f.ROOT/'examples/compact-property';shutil.copytree(src/'media',root/'media');Image.new('RGB',(192,192),'#141e3d').save(root/'media/favicon.png')
  p=root/'project.json';base=f.read(src/'project.json');slots=f.read(f.ROOT/'assets/slots.json')
  def generate(d):p.write_text(json.dumps(d,ensure_ascii=False));return f.expected(p)[1]
  for product in ['basic','premium']:
   for target in ['local-preview','leadyo-upload']:
    label=product+'/'+target
    d=sample(base,hero_claim=True);d['product']=product;d['features']={k:product=='premium' for k in ['splash','side_motion']};d['delivery']={'target':target}
    if target=='leadyo-upload':d['assets']['favicon']={'path':'media/favicon.png','source':'test_sms'};d['delivery']['favicon']='favicon'
    files=generate(d);check(label+' complete event and conditions',lambda:c.inspect(files,d,slots))
    soup=BeautifulSoup(files['index.html'],'html.parser');assert soup.select_one('#s-sales-benefits').find_next_sibling('section')['id']=='s-campaign-event'
    assert len([k for k in files if k.endswith('.html')])==len(f.PAGES[product])
    # Internal campaign evidence must not leak into generated files.
    assert all(b'Synthetic fixture' not in v and b'Fictional QA' not in v for v in files.values())
    def bad(name,edit):
     x=copy.deepcopy(d);edit(x);check(label+' '+name,lambda:generate(x),True)
    bad('missing condition',lambda x:x['content'].__setitem__('s_sales_benefits_125','기한 없음'))
    bad('headline changed',lambda x:x['content'].__setitem__('s_top_98','무이자'))
    bad('source mismatch',lambda x:x['evidence'].__setitem__('s_top_98',next(k for k in x['sources'] if k!='test_sms')))
    bad('unknown slot',lambda x:x['campaign']['claims'][0]['placements'][0].__setitem__('slot','bad'))
    bad('pending published',lambda x:x['campaign']['claims'][0].__setitem__('status','pending'))
    bad('unresolved conflict',lambda x:x['campaign']['claims'][0]['conflicts'].append({'source':'test_sms','detail':'Different PDF terms','resolution':''}))
    bad('hero-only condition',lambda x:x['campaign']['claims'][0].__setitem__('placements',x['campaign']['claims'][0]['placements'][:1]))
    bad('event conflict unresolved',lambda x:x['campaign']['events'][0]['conflicts'].append({'source':'test_sms','detail':'Different event limits','resolution':''}))
    bad('missing audience',lambda x:x['campaign']['events'][0].__setitem__('audience',''))
    bad('missing eligibility',lambda x:x['campaign']['events'][0].__setitem__('eligibility',[]))
    bad('missing limits',lambda x:x['campaign']['events'][0].__setitem__('limits',[]))
    bad('zero quantity',lambda x:x['campaign']['events'][0]['rewards'][0].__setitem__('quantity',0))
    bad('unproven allocation',lambda x:x['campaign']['events'][0]['rewards'][0].__setitem__('allocation',''))
    bad('reversed dates',lambda x:x['campaign']['events'][0].__setitem__('starts_on',(c.today()+timedelta(days=10)).isoformat()))
    bad('expired event',lambda x:x['campaign']['events'][0].update(starts_on=(c.today()-timedelta(days=2)).isoformat(),ends_on=(c.today()-timedelta(days=1)).isoformat()))
    bad('future review',lambda x:x['campaign'].__setitem__('reviewed_on',(c.today()+timedelta(days=1)).isoformat()))
    x=copy.deepcopy(d);x['campaign']['events'][0]['enabled']=False
    fs=generate(x);assert b'campaign-event.css' not in fs['index.html'] and 'css/campaign-event.css' not in fs
    check(label+' disabled event omitted',lambda:c.inspect(fs,x,slots))
    x=copy.deepcopy(d);x.pop('campaign');fs=generate(x);assert b's-campaign-event' not in fs['index.html'];check(label+' no campaign supported',lambda:f.inspect(fs,x))
    x=copy.deepcopy(d);x['campaign']['claims'][0].update(status='excluded',placements=[],conditions=[])
    check(label+' excluded claim retained only as review record',lambda:generate(x))
    # Actual HTML changes must fail even with the input contract intact.
    for name,selector in [('lost event limits','.campaign-event__limits'),('lost event audience','.campaign-event__facts'),('lost body qualifier','#s-sales-benefits .condition-benefits')]:
     bad_files=copy.deepcopy(files);doc=BeautifulSoup(bad_files['index.html'],'html.parser')
     if name=='lost body qualifier':
      node=next(n for n in doc.select_one('#s-sales-benefits').strings if d['campaign']['claims'][0]['conditions'][0]['text'] in str(n));node.extract()
     else:doc.select_one(selector).decompose()
     bad_files['index.html']=str(doc).encode();check(label+' '+name,lambda:c.inspect(bad_files,d,slots),True)
    # Rendering escapes input instead of executing it.
    x=copy.deepcopy(d);x['campaign']['events'][0]['title']='<script>alert(1)</script>'
    fs=generate(x);assert b'&lt;script&gt;' in fs['index.html'];results.append({'test':label+' escaped event title','result':'pass'})
  x=sample(base);x['campaign']['claims'][0]['conflicts']=[{'source':'test_sms','detail':'Earlier terms differed','resolution':'Synthetic evidence confirms the attached current terms'}]
  check('resolved conflict accepted',lambda:c.validate(x,slots))
  check('end day is inclusive',lambda:c.validate(sample(base),slots,c.today()+timedelta(days=9)))
  check('day after end rejected',lambda:c.validate(sample(base),slots,c.today()+timedelta(days=10)),True)
 print(json.dumps({'passed':len(results),'failed':0,'tests':results},ensure_ascii=False,indent=2))
if __name__=='__main__':run()
