import json,urllib.request as U,sys
from playwright.sync_api import sync_playwright
from browser_helper import launch_chromium
B='http://127.0.0.1:8765'
def call(p,body,tok=''):
    return json.loads(U.urlopen(U.Request(B+p,data=json.dumps(body).encode(),headers={'X-Tok':tok})).read() or b'{}')
O=call('/api/login',{'p':'admin123'})['t']
for u,d,r in[('qc1','Quality','emp'),('tv1','Quality','tv')]:call('/api/user',{'a':'add','i':u,'name':u.upper(),'dept':d,'role':r,'p':'demo123'},O)
call('/api/save',{'m':'ncr','data':{'NCR No':'N9','Status':'Open','Severity':'Major'}},O)
call('/api/save',{'m':'qc','data':{'Report No':'R1','Result':'Pass'}},O)
res=[]
def T(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else x)
with sync_playwright() as p:
    br=launch_chromium(p);errs=[]
    def newpage(ctx=None):
        pg=(ctx or br.new_context(viewport={'width':1400,'height':900})).new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)[:200]))
        pg.on('console',lambda m:errs.append('CONSOLE '+m.text[:200]) if m.type=='error' and 'speed.cloudflare' not in m.text and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
        pg.route('https://speed.cloudflare.com/**',lambda r:r.abort())
        return pg
    pg=newpage();pg.goto(B+'/');pg.fill('#pw','admin123');pg.click('#lb');pg.wait_for_selector('#side',timeout=8000)
    T('owner UI login',pg.locator('#side').count()==1)
    keys=pg.evaluate("Object.keys(M)")+['dash','prof','files','bk','sed','sec','mail','usr','cal','me','aud']
    bad=[]
    for k in keys:
        pg.evaluate("k=>go(k)",k);pg.wait_for_timeout(120)
        if len(pg.inner_text('#main').strip())<5:bad.append(k)
    T('all %d pages render'%len(keys),not bad,bad)
    T('no JS errors across pages',not errs,errs[:3])
    # CAPA new fields via UI
    pg.evaluate("go('capa')");pg.click("text=+ Add New");pg.wait_for_selector('#modal input')
    labels=pg.inner_text('#modal')
    T('CAPA form has Root Cause + Effectiveness Check','Root Cause' in labels and 'Effectiveness Check' in labels)
    pg.fill('#f0','CAPA-1');pg.locator('#modal textarea').first.fill('Fix weld spatter')
    pg.click("#modal button:has-text('Save')");pg.wait_for_timeout(600)
    T('CAPA saved via UI',pg.evaluate("(A.d.capa||[]).some(r=>r['CAPA No']=='CAPA-1')"))
    T('Effectiveness field stored',pg.evaluate("(A.d.capa||[]).some(r=>r['Effectiveness Check']=='Pending')"))
    pg.evaluate("go('doc')");pg.click("text=+ Add New");pg.wait_for_selector('#modal input')
    t=pg.inner_text('#modal');T('Doc Control form has Approved By + Effective Date','Approved By' in t and 'Effective Date' in t)
    pg.evaluate("$('#modal').innerHTML=''")
    pg.evaluate("go('aud')");pg.wait_for_timeout(500)
    t=pg.inner_text('#main');T('Audit Trail page shows create CAPA + login','create' in t and 'login' in t and 'CAPA' in t,t[:200])
    pg.fill('#auq','capa');pg.wait_for_timeout(200)
    T('Audit search filters rows',pg.locator('#audb tr').count()>=1 and 'login' not in pg.inner_text('#audb'))
    # Screenshot omitted in automated CI run
    # Backup page error handling: restore invalid file
    pg.evaluate("go('bk')");pg.set_input_files('#rf',{'name':'x.zip','mimeType':'application/zip','buffer':b'junk'})
    msgs=[];pg.on('dialog',lambda d:(msgs.append(d.message),d.accept()))
    pg.click("button:has-text('Restore')");pg.wait_for_timeout(800)
    T('invalid restore shows error, not "Restored"',any('Invalid backup' in m for m in msgs) and not any('Restored' in m for m in msgs),msgs)
    # employee login
    pg2=newpage();pg2.goto(B+'/');pg2.fill('#uid','qc1');pg2.fill('#pw','demo123');pg2.click('#lb');pg2.wait_for_selector('#side',timeout=8000);pg2.wait_for_timeout(1500)
    T('employee UI login + dashboard',len(pg2.inner_text('#main'))>50)
    T('employee has no Audit/Backup/Security menu',pg2.locator('#n_aud').count()==0 and pg2.locator('#n_bk').count()==0 and pg2.locator('#n_sec').count()==0)
    T('employee blocked from /api/audit',pg2.evaluate("fetch('/api/audit?tok='+tok).then(r=>r.status)")==403)
    # TV
    pg3=newpage();pg3.goto(B+'/');pg3.fill('#uid','tv1');pg3.fill('#pw','demo123');pg3.click('#lb');pg3.wait_for_timeout(1500)
    n=pg3.evaluate("(A.d.ncr||[]).length");T('TV account now receives data (was empty before fix)',n>=1,n)
    pg3.evaluate("tvStart()");pg3.wait_for_timeout(1500)
    # Screenshot omitted in automated CI run
    T('TV slideshow starts without JS error',not [e for e in errs if 'PAGEERR' in e],errs[-2:])
    # lock message
    pg4=newpage()
    pg4.goto(B+'/')
    for i in range(9):
        pg4.fill('#uid','nobody');pg4.fill('#pw','bad'+str(i));pg4.click('#lb');pg4.wait_for_timeout(250)
    T('lock message shown after repeated failures','wait 1 minute' in pg4.inner_text('#err'),pg4.inner_text('#err'))
    br.close()
print('UI TOTAL',sum(res),'/',len(res));print('JS errors:',errs[:5]);sys.exit(0 if all(res) else 1)
