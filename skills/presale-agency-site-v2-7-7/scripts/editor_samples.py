"""Fictional campaign and gallery data for the library preview."""
import copy
from datetime import timedelta

import campaign_contract as c
import gallery_contract as g


def configure(d,count):
 ids=list(d['assets'])[:count]
 d['image_review']={'reviewed_sources':list(d['sources']),'selection_note':'가상 이미지로 레이아웃 회귀 검사','repetition_note':'검사용 섹션 반복, 실제 홍보 기획 아님'}
 def item(a,i):return {'asset':a,'kind':['image-cut','render','aerial','diagram','photo'][i%5],'caption':'가상 자료 '+str(i+1),'alt':'검사용 공식 홍보 자료 '+str(i+1),'purpose':'theme','selection_reason':'가상 형상 검증','required_notices':['예정 시설 · 실제와 다를 수 있습니다.']}
 d['section_galleries']={sid:{'title':'가상 홍보 이미지','description':'실서비스 자료가 아닌 검사 자료','source':next(iter(d['sources'])),'items':[item(a,i) for i,a in enumerate(ids)]} for sid in sorted(g.SECTIONS)}
 return d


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
