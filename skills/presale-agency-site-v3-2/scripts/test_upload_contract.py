"""Behavior tests with temporary outputs only; no platform calls."""
import copy, io, json, shutil, tempfile
from pathlib import Path
from PIL import Image
from bs4 import BeautifulSoup
import site_factory as f
import upload_contract as c

def run():
 results=[]
 def case(name,fn,reject=False):
  try:fn()
  except (ValueError,KeyError,OSError) as ex:
   if not reject:raise
   results.append({'test':name,'result':'pass','rejected':str(ex)});return
  assert not reject,'Incorrectly accepted '+name
  results.append({'test':name,'result':'pass'})
 with tempfile.TemporaryDirectory() as t:
  root=Path(t);src=f.ROOT/'examples/compact-property';shutil.copytree(src/'media',root/'media')
  Image.new('RGB',(192,192),'#141e3d').save(root/'media/favicon.png')
  d=f.read(src/'project.json');d['assets']['favicon']={'path':'media/favicon.png','source':next(iter(d['sources']))};d['delivery']={'target':'leadyo-upload','favicon':'favicon'}
  project=root/'project.json'
  def build(data):project.write_text(json.dumps(data,ensure_ascii=False));return f.expected(project)[1]
  for product in ['basic','premium']:
   data=copy.deepcopy(d);data['product']=product;data['features']={k:product=='premium' for k in ['splash','side_motion']}
   files=build(data);case(product+' valid upload',lambda:c.check_upload(files,data))
   assert len([k for k in files if k.endswith('.html')])==len(f.PAGES[product])
   soup=BeautifulSoup(files['index.html'],'html.parser');img=soup.find('img');resource=img['src']
   def bad(name,edit,images=False):
    fs=copy.deepcopy(files);edit(fs);case(product+' '+name,lambda:(c.check_images(fs) if images else c.check_upload(fs,data)),True)
   def html_edit(fs,edit):
    page=BeautifulSoup(fs['index.html'],'html.parser');edit(page);fs['index.html']=str(page).encode()
   bad('missing image size',lambda fs:html_edit(fs,lambda s:s.img.attrs.pop('width')),True)
   bad('wrong image size',lambda fs:html_edit(fs,lambda s:s.img.__setitem__('width','999')),True)
   bad('replacement image changed dimensions',lambda fs:fs.__setitem__(resource,png(25,55)),True)
   bad('missing image file',lambda fs:fs.pop(resource),True)
   bad('corrupt image',lambda fs:fs.__setitem__(resource,b'bad'),True)
   bad('CSS banned even comment',lambda fs:fs.__setitem__('css/bad.css',b'/* .lt-btn */'))
   bad('CSS hidden attribute',lambda fs:fs.__setitem__('css/bad.css',b'[hidden]{display:none}'))
   bad('global form tags',lambda fs:fs.__setitem__('css/bad.css',b'input{color:red}'))
   bad('unscoped form class',lambda fs:fs.__setitem__('css/bad.css',b'.lt-form{color:red}'))
   bad('fixed form wrapper',lambda fs:fs.__setitem__('css/bad.css',b'.leadyo-consultation{height:100px;overflow:hidden}'))
   bad('global selection blocker',lambda fs:fs.__setitem__('css/bad.css',b'body{user-select:none}'))
   bad('unapproved font',lambda fs:fs.__setitem__('css/bad.css',b'@font-face{src:url(https://evil.example/font.woff2)}'))
   fonts=copy.deepcopy(files);fonts['css/approved-font.css']=b'@import url("https://fonts.googleapis.com/css2?family=Roboto"); @font-face{font-family:test;src:url(https://fonts.gstatic.com/font.woff2)}'
   case(product+' approved Google fonts',lambda:c.check_upload(fonts,data))
   bad('unapproved import',lambda fs:fs.__setitem__('css/bad.css',b'@import "https://evil.example/a.css";'))
   bad('forbidden file',lambda fs:fs.__setitem__('README.md',b'test'))
   bad('service owned path',lambda fs:fs.__setitem__('robots.txt',b'test'))
   bad('too many files',lambda fs:fs.update({f'extra/{i}.css':b'' for i in range(201)}))
   bad('large ordinary file',lambda fs:fs.__setitem__('large.js',b'x'*(10*c.MB+1)))
   bad('large video',lambda fs:fs.__setitem__('large.mp4',b'x'*(20*c.MB+1)))
   bad('large pdf',lambda fs:fs.__setitem__('large.pdf',b'x'*(30*c.MB+1)))
   bad('missing favicon',lambda fs:fs.pop('images/favicon.png'))
   bad('non-square favicon',lambda fs:fs.__setitem__('images/favicon.png',png(192,180)))
   bad('undersized favicon',lambda fs:fs.__setitem__('images/favicon.png',png(64,64)))
   bad('missing home marker',lambda fs:html_edit(fs,lambda s:[x.decompose() for x in s.select('[data-leadyo-form]')]))
   bad('text in marker',lambda fs:html_edit(fs,lambda s:s.select_one('[data-leadyo-form]').append('fake')))
   bad('nested question',lambda fs:html_edit(fs,lambda s:s.select_one('[data-leadyo-form]').append(BeautifulSoup('<div><div data-leadyo-question="X"></div></div>','html.parser'))))
   bad('hidden marker',lambda fs:html_edit(fs,lambda s:s.select_one('[data-leadyo-form]').__setitem__('hidden','')))
   bad('custom form',lambda fs:html_edit(fs,lambda s:s.body.append(s.new_tag('form'))))
   bad('hard-coded telephone',lambda fs:html_edit(fs,lambda s:s.select_one('a[href^="tel:"]').__setitem__('href','tel:01011112222')))
   bad('missing business token',lambda fs:html_edit(fs,lambda s:s.select_one('[data-leadyo-biz-line]').decompose()))
   bad('missing metadata',lambda fs:html_edit(fs,lambda s:s.title.decompose()))
   bad('iframe map',lambda fs:html_edit(fs,lambda s:s.body.append(s.new_tag('iframe',src='https://maps.example'))))
   bad('PDF embed',lambda fs:html_edit(fs,lambda s:s.body.append(s.new_tag('object'))))
   bad('live submit code',lambda fs:fs.__setitem__('js/bad.js',b'fetch("/submit")'))
   bad('mock form code',lambda fs:fs.__setitem__('js/bad.js',b'document.querySelector(".reservation-form")'))
   bad('JS tokens',lambda fs:fs.__setitem__('js/bad.js',b'let phone="{{PHONE}}";'))
   # Separate picture art direction is measured independently.
   pic=copy.deepcopy(files);pic['images/mobile.png']=png(100,200);pic['images/desktop.png']=png(300,100)
   html_edit(pic,lambda s:s.body.append(BeautifulSoup('<picture><source media="(max-width:600px)" srcset="images/mobile.png"><img src="images/desktop.png" alt="test"></picture>','html.parser')))
   c.set_image_dimensions(pic);case(product+' picture dimensions',lambda:c.check_images(pic))
   pic['index.html']=pic['index.html'].replace(b'height="200"',b'height="201"');case(product+' wrong source size',lambda:c.check_images(pic),True)
   # All question types, two plain-text consent templates, user-request provenance.
   cfg=copy.deepcopy(data);cfg['delivery']['form']={'requested_by':'test user request','title':'관심 고객 등록','button':'상담 신청','questions':[{'name':'평형','type':'choice','options':['59','84']},{'name':'지역','options':['서울','경기']},{'name':'문의','type':'text','placeholder':'문의 주제'},{'name':'위치','type':'hidden','value':'홈'}],'privacy':'동의문\n둘째 줄','third_party':'제3자 동의문'}
   case(product+' requested questions and consent',lambda:build(cfg))
   for key,val in [('questions',[{'name':'Q','type':'choice','options':['1','2','3','4','5','6']}]),('title','가'*31),('button','가'*13)]:
    badcfg=copy.deepcopy(cfg);badcfg['delivery']['form'][key]=val;case(product+' custom '+key+' limit',lambda:build(badcfg),True)
   no=copy.deepcopy(data);no['delivery']['no_form_reason']='User explicitly requested no form';case(product+' explicit no form',lambda:build(no))
   # final files for browser checks, isolated under caller-provided work path
  # Cross-property upload: independent image formats/aspect ratios and three blocks.
  second=f.ROOT/'examples/second-property';shutil.copytree(second/'media',root/'media',dirs_exist_ok=True)
  d2=f.read(second/'project.json');d2['assets']['favicon']={'path':'media/favicon.png','source':next(iter(d2['sources']))};d2['delivery']={'target':'leadyo-upload','favicon':'favicon'}
  for product in ['basic','premium']:
   d2['product']=product;d2['features']={k:product=='premium' for k in ['splash','side_motion']}
   case('second property '+product+' upload',lambda:build(d2))
   # Skeleton CSS is generated after the common upload adaptation.
   for variant in ('units-compare','units-plan'):
    selected=copy.deepcopy(d2)
    selected['section_skeletons']={'units':{'id':variant,'reason':'upload CSS regression'}}
    def check_skeleton_upload():
     generated=build(selected)
     css=generated['css/skeletons/'+variant+'.css'].decode()
     assert '[hidden]' not in css and '.site-is-hidden' in css
     assert ':not(.lt-form-host *)' in css
     fonts=[name for name in generated if name.startswith('fonts/pretendard/')]
     assert fonts==['fonts/pretendard/PretendardVariable.woff2'],fonts
    case('second property '+product+' '+variant+' upload adaptation',check_skeleton_upload)
  case('relative CSS resources',lambda:c.check_upload(files,data))
  pdf=copy.deepcopy(files);pdf['docs/test.pdf']=b'%PDF-1.7 fixture';html_edit(pdf,lambda s:s.body.append(s.new_tag('a',href='docs/test.pdf',target='_blank',rel='noopener')))
  case('relative PDF link',lambda:c.check_upload(pdf,data))
  html_edit(pdf,lambda s:s.select_one('a[href="docs/test.pdf"]').attrs.pop('rel'))
  case('PDF missing noopener',lambda:c.check_upload(pdf,data),True)
  # Attribute values must be refreshed even when a previously declared image has new dimensions.
  refresh=copy.deepcopy(files);old=BeautifulSoup(refresh['index.html'],'html.parser').img['src']
  suffix=Path(old).suffix;new=io.BytesIO();Image.new('RGB',(401,207),'white').save(new,'PNG' if suffix=='.png' else {'.webp':'WEBP','.jpg':'JPEG','.jpeg':'JPEG'}[suffix])
  refresh[old]=new.getvalue();c.set_image_dimensions(refresh)
  # The swapped logo may also be referenced by splash config; check HTML independently here.
  refresh.pop('js/splash-config.js',None);case('changed file is remeasured',lambda:c.check_images(refresh))
  case('ordinary extracted limit',lambda:c.check_sizes({str(i)+'.js':b'x'*(9*c.MB) for i in range(6)}),True)
  case('media total limit',lambda:c.check_sizes({str(i)+'.mp4':b'x'*(20*c.MB) for i in range(11)}),True)
  import os
  random=os.urandom(8*c.MB)
  case('compressed ordinary limit',lambda:c.check_sizes({str(i)+'.js':random for i in range(4)}),True)
 print(json.dumps({'passed':len(results),'failed':0,'tests':results},ensure_ascii=False,indent=2))

def png(w,h):
 b=io.BytesIO();Image.new('RGB',(w,h),'white').save(b,'PNG');return b.getvalue()
if __name__=='__main__':run()
