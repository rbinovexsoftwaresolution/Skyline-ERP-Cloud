from playwright.sync_api import sync_playwright
from browser_helper import launch_chromium
import sys, os
f='file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '1_DEMO_double_click.html'))
with sync_playwright() as p:
    br=launch_chromium(p);pg=br.new_page(viewport={'width':1400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    pg.route('https://speed.cloudflare.com/**',lambda r:r.abort())
    pg.goto(f);pg.wait_for_timeout(500);print('title:',pg.title())
    pg.fill('#pw','admin123');pg.click('#lb');pg.wait_for_selector('#side',timeout=8000)
    keys=pg.evaluate("Object.keys(M)")+['dash','prof','files','bk','sed','sec','mail','usr','cal','me','aud'];bad=[]
    for k in keys:
        pg.evaluate("k=>go(k)",k);pg.wait_for_timeout(80)
        if len(pg.inner_text('#main').strip())<5:bad.append(k)
    print('DEMO pages ok' if not bad else 'DEMO bad pages %s'%bad,len(keys))
    pg.evaluate("go('aud')");pg.wait_for_timeout(300);print('audit msg:',pg.inner_text('#main')[:110].replace('\n',' '))
    pg.evaluate("go('capa')");pg.click("text=+ Add New");pg.wait_for_selector('#modal input');print('capa fields ok','Root Cause' in pg.inner_text('#modal'))
    print('JS errors',errs)
