"""Footer/lightbox contracts across layouts, products and delivery targets."""
import copy,json,tempfile,shutil
from pathlib import Path
from bs4 import BeautifulSoup
import site_factory as factory
import site_chrome
checks=0
with tempfile.TemporaryDirectory() as temp:
 root=Path(temp);source=factory.ROOT/'examples/compact-property';shutil.copytree(source/'media',root/'media')
 original=json.loads((source/'project.json').read_text())
 for layout in ['mobile-fixed','desktop-expanded']:
  for product in ['basic','premium']:
   for target in ['local-preview','leadyo-upload']:
    data=copy.deepcopy(original);data['layout']=layout;data['product']=product;data['features']={'splash':False,'side_motion':False};data['delivery']={'target':target}
    if target=='leadyo-upload':
     from PIL import Image
     Image.new('RGB',(192,192),'navy').save(root/'media/favicon.png')
     data['assets']['favicon']={'path':'media/favicon.png','source':next(iter(data['sources']))};data['delivery']['favicon']='favicon'
    # Legacy input must not reintroduce retired content or extra contact details.
    data['site_chrome']={'site_address':'New site address','manager_name':'현장 관리자 <검수>','consultant':{'name':'Old consultant','mobile':'010-1234-5678','email':'test@example.com'},'business':{'name':'Agency test'},'partners':[{'label':'Builder','name':'Old constructor','logo_asset':'retired-logo'}],'copyright':'COPYRIGHT old site','notices':['※ Legacy notice']}
    p=root/'project.json';p.write_text(json.dumps(data,ensure_ascii=False));_,files=factory.expected(p)
    site_chrome.inspect(files,data)
    for name,buf in files.items():
     if not name.endswith('.html'):continue
     s=BeautifulSoup(buf,'html.parser');footer=s.select_one('footer.agency-footer');assert footer
     assert not footer.select_one('.agency-footer-manager')
     assert 'New site address' in footer.get_text()
     assert all(word not in footer.get_text() for word in ['Old consultant','010-1234-5678','test@example.com','Old constructor','Legacy notice','COPYRIGHT'])
     assert s.select_one('#image-lightbox') and s.select_one('script[src*="image-lightbox-"]')
     for a in s.select('a[data-image-lightbox]'):assert a.get('target')!='_blank' and a['aria-haspopup']=='dialog'
     assert len(footer.select('[data-leadyo-biz-line]'))==(5 if target=='leadyo-upload' else 0)
     checks+=1
    data['site_chrome']['site_address']='Changed address';data['identity']['name']='Changed property';data['identity']['name_lines']=['Changed property'];data['identity']['phone']='031-999-8888'
    p.write_text(json.dumps(data,ensure_ascii=False));_,changed=factory.expected(p)
    footer=BeautifulSoup(changed['index.html'],'html.parser').footer.get_text()
    assert 'Changed address' in footer and 'Changed property' in footer and 'New site address' not in footer
    assert ('{{PHONE}}' if target=='leadyo-upload' else '031-999-8888') in footer;checks+=1
    # Observable output regressions must be rejected, not only input syntax errors.
    for mutation in ['partner','copyright','phone','notice','top']:
     altered=dict(changed);s=BeautifulSoup(altered['index.html'],'html.parser')
     if mutation=='partner':
      el=s.new_tag('div',attrs={'class':'agency-footer-partners'});el.string='Builder';s.footer.append(el)
     elif mutation=='copyright':s.footer.append('COPYRIGHT bad')
     elif mutation=='phone':s.select_one('.agency-footer-contact a')['href']='tel:01012345678'
     elif mutation=='notice':s.select_one('.agency-footer-notices p').decompose()
     elif mutation=='top':s.select_one('[data-footer-top]').decompose()
     altered['index.html']=str(s).encode()
     try:site_chrome.inspect(altered,data)
     except ValueError:checks+=1
     else:raise AssertionError('Regression accepted: '+mutation)
    data.setdefault('section_skeletons',{})['footer']={'id':site_chrome.MANAGER_FOOTER,'reason':'관리자 표시 검수'}
    p.write_text(json.dumps(data,ensure_ascii=False));_,managed=factory.expected(p)
    for name in factory.PAGES[product]:
     footer=BeautifulSoup(managed[name],'html.parser').footer
     assert footer['data-skeleton']==site_chrome.MANAGER_FOOTER
     row=footer.select_one('.agency-footer-contact').find_next_sibling()
     assert row.select_one('strong').get_text()=='관리자'
     assert row.select_one('span').get_text()=='현장 관리자 <검수>'
     assert not row.span.find() and '홍길동' not in footer.get_text()
    assert b'height: 33px;' in managed['css/skeletons/'+site_chrome.MANAGER_FOOTER+'.css']
    checks+=1
 del data['site_chrome']['manager_name']
 p.write_text(json.dumps(data,ensure_ascii=False))
 try:factory.expected(p)
 except ValueError as error:
  assert 'site_chrome.manager_name' in str(error);checks+=1
 else:raise AssertionError('Manager footer requires an explicit name')
 for bad in [{'logo_asset':'missing'},{'consultant':{'mobile':'javascript:bad'}},{'unexpected':'field'},{'notices':['missing prefix']},{'manager_name':' '},{'manager_name':'{{BIZ_CEO}}'}]:
  d=copy.deepcopy(original);d['site_chrome']=bad
  try:site_chrome.validate(d)
  except ValueError:checks+=1
  else:raise AssertionError('Invalid config accepted')
print(json.dumps({'passed':checks,'layouts':['mobile-fixed','desktop-expanded'],'products':['basic','premium'],'targets':['local-preview','leadyo-upload']}))
