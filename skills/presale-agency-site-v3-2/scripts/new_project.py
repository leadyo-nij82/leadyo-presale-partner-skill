#!/usr/bin/env python3
"""Create an isolated editable data project; never overwrite a customer folder."""
import argparse,json,shutil
from pathlib import Path
from site_factory import ROOT,locked
from site_chrome import COMMON_NOTICES
from skeletons import VERSION
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--layout',choices=['mobile-fixed','desktop-expanded'],required=True);p.add_argument('--fixture',action='store_true',help='Testing only; not a production deliverable');p.add_argument('--example',choices=['compact-property','second-property'],default='second-property');p.add_argument('--product',choices=['basic','premium'],required=True);p.add_argument('--target',choices=['local-preview','leadyo-upload'],default='leadyo-upload');p.add_argument('--out',type=Path,required=True);a=p.parse_args();locked()
if a.out.exists():p.error('Output already exists')
shutil.copytree(ROOT/'examples'/a.example,a.out,ignore=shutil.ignore_patterns('__pycache__'))
f=a.out/'project.json';d=json.loads(f.read_text());d['skill_version']=VERSION;d['product']=a.product;d['layout']=a.layout;d['production']=not a.fixture;d['intake']={};d['selling_points']=[];d['home_sections']={};d['section_galleries']={};
if not a.fixture:
 d['identity']['english_name']=''
 d['image_review']={'reviewed_sources':[],'selection_note':'','repetition_note':''}
d['features']={k:a.product=='premium' and (k!='side_motion' or a.layout=='mobile-fixed') for k in ['splash','side_motion']};d['delivery']={'target':a.target};d['site_chrome']={'site_address':d['content'].get('s_summary_192',''),'showroom_address':'','logo_asset':'','consultant':{'name':'','mobile':'','email':''},'business':{'name':'','representative':'','registration_number':'','email':'','address':''},'notices':list(COMMON_NOTICES)};f.write_text(json.dumps(d,ensure_ascii=False,indent=2));print(f)
