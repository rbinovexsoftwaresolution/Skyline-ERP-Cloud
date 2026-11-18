# Offline/online sync test. Needs the server running on a FRESH data folder: python server.py --nobrowser
import json,time,urllib.request as U
from playwright.sync_api import sync_playwright
from browser_helper import launch_chromium
B='http://127.0.0.1:8765';res=[]
def call(p,body=None,tok=''):
    r=U.Request(B+p,data=json.dumps(body).encode() if body is not None else None,headers={'X-Tok':tok})
    return json.loads(U.urlopen(r).read() or b'{}')
def T(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else x)
O=call('/api/login',{'p':'admin123'})['t']
call('/api/user',{'a':'add','i':'tv1','name':'TV1','dept':'Quality','role':'tv','p':'demo123'},O)
call('/api/user',{'a':'add','i':'qc1','name':'QC1','dept':'Quality','role':'emp','p':'demo123'},O)
call('/api/save',{'m':'ncr','data':{'NCR No':'BASE1','Status':'Open'}},O)
def server_ncrs():
    return [r.get('NCR No') for r in call('/api/all',tok=O)['d'].get('ncr',[])]
def wait(cond,t=25):
    e=time.time()+t
    while time.time()<e:
        if cond():return True
        time.sleep(.5)
    return False
with sync_playwright() as p:
    br=launch_chromium(p);errs=[]
    ctx=br.new_context(viewport={'width':1300,'height':850});ctx.route('https://speed.cloudflare.com/**',lambda r:r.abort())
    pg=ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    pg.goto(B+'/');pg.wait_for_selector('#pw')
    T('offline.js loaded',pg.evaluate("!!window.__skyOffline"))
    pg.fill('#pw','admin123');pg.click('#lb');pg.wait_for_selector('#login',state='detached',timeout=8000)
    T('online login',True)
    ok=pg.evaluate("navigator.serviceWorker.ready.then(()=>caches.open('skyline-shell-v7')).then(c=>c.keys()).then(k=>k.length)") if True else 0
    T('service worker cached app files',ok and ok>=3,ok)
    pg.evaluate("load()");time.sleep(1)
    # --- go offline, create record
    ctx.set_offline(True);pg.evaluate("window.dispatchEvent(new Event('offline'))")
    r=pg.evaluate("post('/api/save',{m:'ncr',data:{'NCR No':'OFF1','Status':'Open'}})")
    T('offline save returns temp id',r.get('queued')==1 and r['id']<0,r)
    has=pg.evaluate("load().then(()=>(A.d.ncr||[]).some(x=>x['NCR No']==='OFF1'))")
    T('offline record visible in UI data',has)
    T('server not yet changed','OFF1' not in server_ncrs())
    r2=pg.evaluate("post('/api/save',{m:'ncr',id:%d,data:{'NCR No':'OFF1-edited','Status':'Closed'}})"%r['id'])
    T('edit of offline record merges',pg.evaluate("window.__skyOffline.state().queue")==1,r2)
    r3=pg.evaluate("post('/api/save',{m:'ncr',data:{'NCR No':'OFF2','Status':'Open'}})")
    T('badge shows waiting',('waiting' in pg.inner_text('#skyOff')),pg.inner_text('#skyOff'))
    # tmp create+delete never reaches server
    r4=pg.evaluate("post('/api/save',{m:'ncr',data:{'NCR No':'GHOST'}})");pg.evaluate("post('/api/del',{id:%d})"%r4['id'])
    T('create+delete offline cancels out',pg.evaluate("window.__skyOffline.state().queue")==2)
    # --- reload page while offline
    pg.reload();pg.wait_for_selector('#pw',timeout=10000)
    T('app opens offline after reload (service worker)',pg.locator('#pw').count()==1)
    pg.fill('#pw','admin123');pg.click('#lb');pg.wait_for_selector('#login',state='detached',timeout=10000)
    T('offline sign-in works (same user, same device)',True)
    T('offline data after reload includes queued edit',pg.evaluate("load().then(()=>(A.d.ncr||[]).some(x=>x['NCR No']==='OFF1-edited')&&(A.d.ncr||[]).some(x=>x['NCR No']==='BASE1'))"))
    pg.fill if False else None
    # wrong offline password rejected: do it in a fresh page
    pg2=ctx.new_page();pg2.goto(B+'/');pg2.wait_for_selector('#pw');pg2.fill('#pw','wrong');pg2.click('#lb');time.sleep(1.5)
    T('wrong password rejected offline',pg2.locator('#login').count()==1);pg2.close()
    # --- back online
    ctx.set_offline(False);pg.evaluate("window.dispatchEvent(new Event('online'))")
    T('banner asks to sign in again',wait(lambda:'sign in' in (pg.inner_text('#skyOff') or '').lower(),15),pg.inner_text('#skyOff'))
    pg.reload();pg.wait_for_selector('#pw');pg.fill('#pw','admin123');pg.click('#lb');pg.wait_for_selector('#login',state='detached',timeout=8000)
    T('queue synced to server after sign-in',wait(lambda:'OFF1-edited' in server_ncrs() and 'OFF2' in server_ncrs()),server_ncrs())
    n=server_ncrs();T('no duplicates / no ghost',n.count('OFF1-edited')==1 and n.count('OFF2')==1 and 'GHOST' not in n and 'OFF1' not in n,n)
    T('queue empty',wait(lambda:pg.evaluate("window.__skyOffline.state().queue")==0))
    # --- online session, server drops mid-way (real token)
    pg.route('**/api/save*',lambda r:r.abort()) # simulate link failure on save only
    r=pg.evaluate("post('/api/save',{m:'ncr',data:{'NCR No':'FLAKY1'}})");T('token session: failed save is queued',r.get('queued')==1,r)
    pg.unroute('**/api/save*');pg.evaluate("window.dispatchEvent(new Event('online'))");pg.evaluate("window.__skyOffline.flush()")
    T('queued save flushed with same session',wait(lambda:server_ncrs().count('FLAKY1')==1))
    # --- idempotency at server
    a=call('/api/save',{'m':'ncr','data':{'NCR No':'IDEM'},'_cid':'abc-1'},O);b=call('/api/save',{'m':'ncr','data':{'NCR No':'IDEM'},'_cid':'abc-1'},O)
    T('server ignores duplicate _cid',a['id']==b['id'] and server_ncrs().count('IDEM')==1)
    # --- TV remembered + offline
    tv=ctx.new_page();tv.on('pageerror',lambda e:errs.append('TV '+str(e)[:200]))
    tv.evaluate if False else None
    kvclear=pg.evaluate("indexedDB.deleteDatabase('skyline_offline')") if False else None
    tvctx=br.new_context(viewport={'width':1280,'height':720});tvctx.route('https://speed.cloudflare.com/**',lambda r:r.abort())
    tvp=tvctx.new_page();tvp.on('pageerror',lambda e:errs.append('TV '+str(e)[:200]))
    tvp.goto(B+'/');tvp.wait_for_selector('#pw');tvp.fill('#uid','tv1');tvp.fill('#pw','demo123');tvp.click('#lb');tvp.wait_for_selector('#login',state='detached',timeout=8000)
    time.sleep(2)
    T('TV signed in online',tvp.evaluate("ME.role")=='tv')
    tvctx.set_offline(True);tvp.reload();
    T('TV auto-signs-in offline from remembered login',wait(lambda:tvp.evaluate("typeof ME!=='undefined'&&ME.role==='tv'&&!document.getElementById('login')") if True else 0,20))
    T('TV has cached data offline',tvp.evaluate("load().then(()=>Object.keys(A.d).length>0)"))
    tvctx.set_offline(False);tvp.evaluate("window.dispatchEvent(new Event('online'))")
    def tvok():
        try:return tvp.evaluate("window.__skyOffline&&window.__skyOffline.state().offTok===false&&!!window.__skyOffline.state().who&&!document.getElementById('login')&&typeof ME!=='undefined'&&ME.role==='tv'")
        except Exception:return False   # page is reloading
    time.sleep(4)
    T('TV re-connects by itself (reloads, signs in again)',wait(tvok,25))
    T('no page errors',not errs,errs[:3])
print(sum(res),'of',len(res),'PASSED');raise SystemExit(0 if all(res) else 1)
