"""Synthetic behavior tests for the optional grouping, not property facts."""
import copy
from bs4 import BeautifulSoup
from presentation_patterns import apply

def doc():
 return BeautifulSoup('<html><head></head><body><main><section id="s-community"><header><h2>Community</h2><p>Description</p></header><div class="source-gallery">'+''.join(f'<figure class="source-gallery-item"><a href="{i}.webp"><img data-media-role="'+('photo' if i%2==0 else 'diagram')+f'"/></a><figcaption>Facility {i}</figcaption></figure>' for i in range(4))+'</div><div class="section-notices">Preserved condition</div></section></main></body></html>','html.parser')
base={'layout':'desktop-expanded','presentation':{'community_groups':[{'label':'A','items':[0,1]},{'label':'B','items':[2,3]}]}}
s=doc();apply(s,base)
assert len(s.select('[role=tab]'))==2 and len(s.select('[role=tabpanel]'))==2
assert len(s.select('[role=tabpanel]:not([hidden])'))==1
assert sorted(a['href'] for a in s.select('figure a'))==[f'{i}.webp' for i in range(4)]
assert len(s.select('.community-photos figure'))==2 and len(s.select('.community-plans figure'))==2
assert s.select_one('.section-notices').text=='Preserved condition'
assert s.select_one('script').has_attr('defer')
for groups in [[{'label':'A','items':[0,1]},{'label':'B','items':[1,2,3]}],[{'label':'A','items':[0,1]},{'label':'B','items':[2]}],[{'label':'A','items':[0,1]},{'label':'B','items':[2,8]}]]:
 d=copy.deepcopy(base);d['presentation']['community_groups']=groups
 try:apply(doc(),d)
 except ValueError:pass
 else:raise AssertionError('Invalid partition accepted')
s=doc();apply(s,{'layout':'desktop-expanded'});assert not s.select('[role=tab]')
s=doc();apply(s,{'layout':'mobile-fixed',**{'presentation':base['presentation']}});assert not s.select('.community-layout')
print('PASS optional partition, reject duplicates/omissions/out-of-range, preservation, defer, opt-out')

for options in [None, {"center_headings":"false"}, {"section_labels":[]}, {"community_groups":[None]}, {"community_groups":[{"label":"A","items":[]},{"label":"B","items":[0,1,2,3]}]}]:
 try:apply(doc(),{"layout":"desktop-expanded","presentation":options})
 except ValueError:pass
 else:raise AssertionError("Malformed option accepted")
print("PASS invalid option types and empty groups rejected")
