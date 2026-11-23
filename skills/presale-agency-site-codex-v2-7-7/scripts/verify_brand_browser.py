#!/usr/bin/env python3
"""Measure rendered theme roles and archive screenshots; not a substitute for visual review."""
import argparse,json,hashlib
from pathlib import Path
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright
from brand_contract import validate

def rgb(hex):return 'rgb(%d, %d, %d)' % tuple(int(hex[i:i+2],16) for i in (1,3,5))
def run(project,url,out,pages,site_dir):
    data=json.loads(project.read_text());validate(data);theme=data['brand_design'];out.mkdir(parents=True,exist_ok=True);rows=[]
    with sync_playwright() as p:
        browser=p.chromium.launch()
        try:
            for name in pages:
                for width in (1440,390):
                    page=browser.new_page(viewport={'width':width,'height':1000})
                    page.goto(urljoin(url.rstrip('/')+'/',name),wait_until='networkidle')
                    page.evaluate('document.fonts.ready')
                    for img in page.locator('img[loading="lazy"]').all():
                        if img.is_visible():img.scroll_into_view_if_needed()
                    page.wait_for_timeout(300)
                    page.evaluate('window.scrollTo({top:0,behavior:"instant"})')
                    values=page.locator('[data-brand-role]').evaluate_all('els => els.map(e=>({role:e.dataset.brandRole,skeleton:e.closest("[data-skeleton]")?.dataset.skeleton,text:e.innerText.slice(0,80),color:getComputedStyle(e).color,background:getComputedStyle(e).backgroundColor,lineWidth:parseFloat(getComputedStyle(e).borderTopWidth),lineColor:getComputedStyle(e).borderTopColor,visible:!!e.getClientRects().length}))')
                    checks=[]
                    for v in values:
                        if not v['visible']:continue
                        mobile_rows=width<=1000 and v['skeleton']=='benefits-rows'
                        if v['role']=='benefit-card':
                            card_background='rgba(0, 0, 0, 0)' if mobile_rows else rgb('#FFFFFF')
                            checks.append({'role':'benefit-card','text':v['text'],'expected':card_background,'actual':v['background'],'pass':v['background']==card_background})
                            if v['lineWidth']>0:
                                if mobile_rows:
                                    expected_line='rgba(255, 255, 255, 0.35)'
                                elif width<=1000 or v['skeleton'] in ('benefits-cards','benefits-rows'):
                                    expected_line=rgb('#DCDCDC')
                                else:
                                    expected_line=rgb(theme['primary'])
                                checks.append({'role':'benefit-line','text':v['text'],'expected':expected_line,'actual':v['lineColor'],'pass':v['lineColor']==expected_line})
                            continue
                        expected_color='#FFFFFF' if mobile_rows and v['role']=='emphasis' else theme['text']
                        expected=rgb(theme['surface'] if v['role']=='surface' else expected_color)
                        actual=v['background'] if v['role']=='surface' else v['color']
                        checks.append({'role':v['role'],'text':v['text'],'expected':expected,'actual':actual,'pass':expected==actual})
                    roles={x['role'] for x in checks}
                    if name=='index.html':checks.append({'role':'home_coverage','pass':bool(roles & {'label','emphasis'}) and bool(roles & {'surface','benefit-card'})})
                    # Validate project action color on visible booking controls, not just CSS variables.
                    menu=page.locator('#site-header .hd-menu-btn')
                    compact=menu.is_visible()
                    if compact:
                        reserve=page.locator('#site-header .mobile-header-reserve')
                        controls=page.locator('#site-header :is(.hd-menu-btn,.mobile-header-reserve)').evaluate_all(
                            'els => els.map(el => ({color:getComputedStyle(el).color, icon:getComputedStyle(el.querySelector("svg") || el).color}))'
                        )
                        neutral=rgb('#222222')
                        checks.append({'role':'mobile_header_neutral','pass':reserve.is_visible() and len(controls)==2 and all(c['color']==c['icon']==neutral for c in controls),'actual':controls})
                    action_selector='.bar-reserve' if compact else '.header-reserve,.bar-reserve'
                    actions=page.locator(action_selector).evaluate_all('els=>els.filter(e=>e.getClientRects().length && getComputedStyle(e).display!=="none").map(e=>({color:getComputedStyle(e).color,bg:getComputedStyle(e).backgroundColor}))')
                    checks.append({'role':'action','pass':(bool(actions) or (compact and width>1000)) and all(rgb(data['brand']['action']) in (a['color'],a['bg']) for a in actions),'actual':actions})
                    checks.append({'role':'overflow','pass':page.evaluate('document.documentElement.scrollWidth<=innerWidth')})
                    shot=out/(name.replace('.html','')+'-'+str(width)+'.png');page.screenshot(path=str(shot),full_page=True,animations='disabled')
                    rows.append({'page':name,'width':width,'pass':all(c['pass'] for c in checks),'checks':checks,'screenshot':str(shot.resolve()),'sha256':hashlib.sha256(shot.read_bytes()).hexdigest()});page.close()
        finally:browser.close()
    from site_factory import fingerprint
    result={'site_hash':fingerprint(site_dir),'project_sha256':hashlib.sha256(project.read_bytes()).hexdigest(),'result':'pass' if all(r['pass'] for r in rows) else 'fail','visual_review':'pending','views':rows}
    (out/'brand-browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True);p.add_argument('--url',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--pages',nargs='+');p.add_argument('--site-dir',type=Path,required=True);a=p.parse_args()
    d=json.loads(a.project.read_text());pages=a.pages or (['index.html','reserve.html'] if d['product']=='basic' else ['index.html','overview.html','location.html','premium.html','complex.html','units.html','community.html','faq.html','reserve.html'])
    result=run(a.project,a.url,a.out,pages,a.site_dir);print(result['result']);raise SystemExit(0 if result['result']=='pass' else 1)
