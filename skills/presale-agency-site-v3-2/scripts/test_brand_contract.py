import copy,json,unittest
from pathlib import Path
import brand_contract as brand
class BrandTests(unittest.TestCase):
 def setUp(self):
  self.d={'production':True,'sources':{'official':{'kind':'official-website','reference':'https://example.com'}},'brand_design':{'primary':'#E72539','text':'#B7192E','surface':'#FFF3F4','on_surface':'#222222','evidence':[{'source':'official','method':'css','locator':'style.css :: .brand','color':'#E72539'}],'decisions':{'text':'contrast','surface':'tint','action':'contrast'}}}
 def test_valid(self):brand.validate(self.d)
 def test_missing_evidence(self):
  self.d['brand_design']['evidence']=[]
  with self.assertRaises(ValueError):brand.validate(self.d)
 def test_invented_color(self):
  self.d['brand_design']['primary']='#123456'
  with self.assertRaises(ValueError):brand.validate(self.d)
 def test_unreadable_text(self):
  self.d['brand_design']['text']='#FFFFFF'
  with self.assertRaises(ValueError):brand.validate(self.d)
 def test_missing_production_brand(self):
  del self.d['brand_design']
  with self.assertRaises(ValueError):brand.validate(self.d)
 def test_unknown_source(self):
  self.d['brand_design']['evidence'][0]['source']='absent'
  with self.assertRaises(ValueError):brand.validate(self.d)
 def test_preserve_structure_and_neutral_body(self):
  from bs4 import BeautifulSoup
  files={'index.html':b'<html><head></head><body data-layout="desktop-expanded"><main id="main"><div class="sales-benefits"><article><h3 style="font-size:31px">Benefit</h3><p>Keep body</p></article></div><h1 class="hero-title">Hero</h1></main></body></html>'}
  brand.apply(files,self.d);s=BeautifulSoup(files['index.html'],'html.parser')
  self.assertEqual(s.h3['style'],'font-size:31px');self.assertEqual(s.h3['data-brand-role'],'emphasis');self.assertNotIn('data-brand-role',s.p.attrs);self.assertNotIn('data-brand-role',s.h1.attrs)
  first=copy.deepcopy(files);brand.apply(files,self.d);self.assertEqual(files,first)
 def test_benefits_keep_white_card_backgrounds(self):
  from bs4 import BeautifulSoup
  files={'index.html':b'<html><head></head><body><main id="main"><div class="sales-benefits"><article><span>Label</span><h3>Value</h3></article></div><div class="condition-spotlight"><article>Other</article></div></main></body></html>'}
  brand.apply(files,self.d)
  doc=BeautifulSoup(files['index.html'],'html.parser')
  self.assertEqual(doc.select_one('.sales-benefits article')['data-brand-role'],'benefit-card')
  self.assertEqual(doc.select_one('.condition-spotlight article')['data-brand-role'],'surface')
  self.assertIn(b'background-color:var(--benefit-card-bg,#fff)!important;border-top-color:var(--benefit-card-line,var(--brand-primary))',files['css/project-brand.css'])
if __name__=='__main__':unittest.main()
