#!/usr/bin/env python3
"""Collect official stylesheet color candidates; human review chooses brand roles."""
import argparse,json,re
from html.parser import HTMLParser
from urllib.request import urlopen,Request
from urllib.parse import urljoin,urlparse
from pathlib import Path
class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='link' and 'stylesheet' in a.get('rel','') and a.get('href'):self.links.append(a['href'])
def fetch(url):
    if urlparse(url).scheme not in ('https','http'):raise ValueError('HTTP(S) URL required')
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as response:
        return response.read(4000000).decode('utf-8','replace')
def collect(url,source):
    html=fetch(url);p=Links();p.feed(html);rows=[];failures=[]
    for href in p.links:
        css_url=urljoin(url,href)
        if urlparse(css_url).netloc!=urlparse(url).netloc:continue
        try:css=fetch(css_url)
        except Exception as e:failures.append({'url':css_url,'error':str(e)});continue
        css=re.sub(r'/\*.*?\*/','',css,flags=re.S)
        for selector,body in re.findall(r'([^{}]+)\{([^{}]*)\}',css):
            for color in sorted(set(re.findall(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b',body))):
                if len(color)==4:color='#'+''.join(c*2 for c in color[1:])
                rows.append({'source':source,'method':'css','locator':css_url+' :: '+selector.strip(),'color':color.upper()})
    return {'url':url,'status':'candidates_require_review','candidates':rows,'failures':failures}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--url',required=True);p.add_argument('--source',default='official');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=collect(a.url,a.source);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2));print('Collected',len(result['candidates']),'candidates; review selectors, logo and PDF before selection')
