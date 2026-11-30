"""v2.4 matrix and rejected regressions; isolated fixtures only."""
import copy,json,shutil,tempfile
from pathlib import Path
from PIL import Image
from bs4 import BeautifulSoup
import site_factory as f
import layout_contract as c
results=[]
def check(label,fn,reject=False):
 try:fn()
 except (ValueError,KeyError,TypeError) as ex:
  if not reject:raise
  results.append({'test':label,'expected':'rejected','result':'pass'});return
 assert not reject,label+' was accepted'
 results.append({'test':label,'result':'pass'})
def run():
 for example in ['compact-property','second-property']:
  with tempfile.TemporaryDirectory() as temp:
   t=Path(temp);src=f.ROOT/'examples'/example;shutil.copytree(src/'media',t/'media');Image.new('RGB',(192,192),'#163f35').save(t/'media/favicon.png')
   original=f.read(src/'project.json');original['assets']['favicon']={'path':'media/favicon.png','source':next(iter(original['sources']))}
   def build(d):
    p=t/'project.json';p.write_text(json.dumps(d,ensure_ascii=False));return f.expected(p)[1]
   for layout in c.LAYOUTS:
    for product in ['basic','premium']:
     for target in ['local-preview','leadyo-upload']:
      d=copy.deepcopy(original);d.update(layout=layout,product=product);d['features']={'splash':False,'side_motion':False};d['delivery']={'target':target,'favicon':'favicon'}
      fs=build(d);label=f'{example}/{layout}/{product}/{target}'
      check(label,lambda:c.inspect(fs,d))
      soup=BeautifulSoup(fs['index.html'],'html.parser');assert len(soup.select('[data-leadyo-form]'))==(1 if layout=='desktop-expanded' else 2)
      altered=copy.deepcopy(fs);soup.select_one('#s-faq').extract();altered['index.html']=str(soup).encode();check(label+' missing FAQ rejected',lambda:c.inspect(altered,d),True)
   unit_page=BeautifulSoup(fs['index.html'],'html.parser')
   unit_page.select_one('#s-types > .pattern-heading > p').append(unit_page.new_tag('br'))
   check(example+' rejects a line break inside the unit description',
         lambda:c.inspect({**fs,'index.html':unit_page.encode()},d),True)
   d=copy.deepcopy(original);d['layout']='desktop-expanded';d['features']={'splash':False,'side_motion':False};d['delivery']={'target':'local-preview'}
   d['home_sections']={'s-landscape':'No verified landscape material','s-community':'No verified community material'};check(example+' optional section omitted',lambda:build(d))
   d['interior_gallery']=[{'asset':'aerial','source':next(iter(d['sources'])),'caption':'가상 회귀 검사 이미지 — 실제 인테리어 자료 아님'}];check(example+' source-backed gallery shape',lambda:build(d))
   d['production']=True;d['intake']={};check(example+' missing production intake',lambda:build(d),True)
   d['intake']={k:{'source':next(iter(d['sources']))} for k in ['pdf','official_url']};d['site_chrome']={'consultant':{'mobile':'010-1234-5678','email':'example@example.com'}}
   d['intro_facts']=[{'label':str(i),'value':'가상 테스트 개요','source':next(iter(d['sources']))} for i in range(3)]
   d['selling_points']=[{'label':'검토 포인트 '+str(i),'headline':'가상 구매 편의 '+str(i),'detail':'검증된 조건으로 계획하는 생활 '+str(i),'source':next(iter(d['sources'])),'excerpt':'가상 테스트 출처','buyer_reason':'구매자가 비교할 가상 장점','conditions':[]} for i in range(3)]
   source=next(iter(d['sources']))
   d['brand_design']={'primary':'#1E365C','text':'#1E365C','surface':'#F2F5FB','on_surface':'#1E365C',
                      'evidence':[{'source':source,'method':'logo','locator':'synthetic fixture','color':'#1E365C'}],
                      'decisions':{'text':'fixture contrast','surface':'fixture contrast','action':'fixture contrast'}}
   d['image_review']={'reviewed_sources':list(d['sources']),'selection_note':'Synthetic fixture selection','repetition_note':'Synthetic fixture reuse only'}
   d['interior_gallery']=[]
   d['section_galleries']={'s-premium':{'title':'가상 프리미엄','description':'검사용 이미지','source':source,'items':[{'asset':'aerial','kind':'image-cut','caption':'가상 이미지컷','alt':'가상 이미지컷','purpose':'theme','selection_reason':'Synthetic fixture','required_notices':[]}]}}
   check(example+' production planning shape',lambda:build(d))
   bad=copy.deepcopy(d);bad['selling_points'][0]['headline']='계약금 1000만원';check(example+' unqualified deposit rejected',lambda:build(bad),True)
   bad=copy.deepcopy(d);bad['selling_points'][0]['source']='missing';check(example+' unknown benefit source rejected',lambda:build(bad),True)
   bad=copy.deepcopy(d);bad['selling_points'].pop();check(example+' three benefits required',lambda:build(bad),True)
   bad=copy.deepcopy(d);bad['layout']='tablet';check(example+' unknown layout',lambda:build(bad),True)
   bad=copy.deepcopy(d);bad['home_sections']={'s-faq':'arbitrary'};check(example+' mandatory section cannot be omitted',lambda:build(bad),True)
   bad=copy.deepcopy(d);bad['site_chrome']['consultant']['mobile']='';check(example+' mobile intake required',lambda:build(bad),True)
 print(json.dumps({'passed':len(results),'failed':0,'tests':results},ensure_ascii=False,indent=2))
if __name__=='__main__':run()
