"""Home grouping, notes and hero regressions; synthetic fixtures only."""
import copy,json,shutil,tempfile
from pathlib import Path
from bs4 import BeautifulSoup
import site_factory as f
import home_design_contract as h
import layout_contract as l
results=[]
def check(label,fn,reject=False):
 try:fn()
 except (ValueError,AssertionError):
  if not reject:raise
  results.append({'test':label,'expected':'rejected','result':'pass'});return
 assert not reject,'Unexpected acceptance: '+label
 results.append({'test':label,'result':'pass'})
def run():
 for example in ['compact-property','second-property']:
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);src=f.ROOT/'examples'/example;shutil.copytree(src/'media',root/'media');base=f.read(src/'project.json')
   source=next(iter(base['sources']))
   base['selling_points']=[{'label':label,'headline':value,'detail':'Synthetic detail '+str(i),'source':source,'excerpt':'Synthetic evidence','buyer_reason':'Fixture buyer reason','conditions':['Condition '+str(i)]} for i,(label,value) in enumerate([('Point A','A'),('Point B','B'),('Point C','C')])]
   base['interior_gallery']=[{'asset':'aerial','source':source,'caption':'Synthetic interior fixture'}]
   for layout in ['mobile-fixed','desktop-expanded']:
    for product in ['basic','premium']:
     for count in [3,6]:
      d=copy.deepcopy(base);d.update(layout=layout,product=product,features={'splash':False,'side_motion':False})
      if count==6:
       d['benefit_points']=copy.deepcopy(d['selling_points'])*2
       for point in d['benefit_points']:point['conditions']=['Distinct body condition']
      p=root/'project.json';p.write_text(json.dumps(d));fs=f.expected(p)[1]
      doc=BeautifulSoup(fs['index.html'],'html.parser');label=f'{example}/{layout}/{product}/{count}'
      check(label,lambda:h.inspect(fs,d));check(label+' order',lambda:l.inspect(fs,d))
      assert len(doc.select('[data-leadyo-form]'))==(1 if layout=='desktop-expanded' else 2)
      assert [n['id'] for n in doc.select('#s-complex>section')]==list(h.COMPLEX)
      ids=[n.get('id') for n in doc.main.find_all('section',recursive=False)]
      assert ids[ids.index('s-types')+1]=='s-interior'
      assert not doc.select('#s-top .hero-sale-points')
      assert not doc.select('.sales-benefits article .benefit-condition')
      notices=doc.select('#s-sales-benefits > .section-notices > p.benefit-condition')
      assert len(notices)==1 and len(notices[0].find_all('br'))>=2
      for mutation in ['extra hero description','ungrouped complex','misplaced note','wrong internal order','missing condition','separate notice paragraphs']:
       bad=copy.copy(fs);altered=BeautifulSoup(fs['index.html'],'html.parser')
       if mutation=='extra hero description':
        altered.select_one('#s-top').append(BeautifulSoup('<div class="hero-sale-points"><div><span>Label</span><strong>Keyword</strong><small>Unexpected detail</small></div></div>','html.parser'))
       elif mutation=='ungrouped complex':altered.select_one('#s-complex').unwrap()
       elif mutation=='misplaced note':altered.select_one('.sales-benefits article').append(altered.select_one('#s-sales-benefits .benefit-condition').extract())
       elif mutation=='missing condition':altered.select_one('#s-sales-benefits>.section-notices').decompose()
       elif mutation=='separate notice paragraphs':
        note=altered.select_one('#s-sales-benefits > .section-notices > p')
        second=altered.new_tag('p')
        second.string='※ Separate note'
        note.insert_after(second)
       else:altered.select_one('#s-complex').insert(1,altered.select_one('#s-building').extract())
       bad['index.html']=str(altered).encode();check(label+' '+mutation,lambda:h.inspect(bad,d),True)
   for count in [0,2,4,5,7]:
    bad=copy.deepcopy(base);bad['benefit_points']=[copy.deepcopy(base['selling_points'][0]) for _ in range(count)]
    check(example+' invalid detail count '+str(count),lambda:l.validate(bad),True)
 print(json.dumps({'passed':len(results),'failed':0,'tests':results},indent=2))
if __name__=='__main__':run()
