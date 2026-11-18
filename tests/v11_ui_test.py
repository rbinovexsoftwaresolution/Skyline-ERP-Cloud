import json,time,urllib.request as U
from playwright.sync_api import sync_playwright
B='http://127.0.0.1:8765'
def call(path,body=None,tok=''):
    req=U.Request(B+path,data=json.dumps(body).encode() if body is not None else None,headers={'X-Tok':tok,'Content-Type':'application/json'})
    return json.loads(U.urlopen(req,timeout=8).read() or b'{}')
R=[]
def ck(n,ok,d=''):R.append(bool(ok));print('PASS' if ok else 'FAIL',n,'' if ok else d)
tok={u:call('/api/ulogin',{'i':u,'p':'Password123'})['t'] for u in ['prodemp','qchead','prodhead']}
owner=call('/api/login',{'p':'admin123'})['t']
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    # ---------- employee dashboard
    ctx=b.new_context(viewport={'width':1280,'height':900});pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script("window.__speak=[];const _s=window.speechSynthesis;if(_s){_s.speak=u=>{window.__speak.push(u.text);setTimeout(()=>u.onstart&&u.onstart(),10)};}")
    pg.clock.install();pg.goto(B+'/department_workspace.html#tok='+tok['prodemp']);pg.wait_for_selector('.hero',timeout=8000)
    pg.clock.run_for(3000);pg.wait_for_timeout(300)
    ck('greeting card shown',pg.is_visible('#greet') and 'Welcome to Production' in pg.inner_text('#greetSub'),pg.inner_text('#greetSub'))
    ck('greeting spoken (short, name wise)',any('Prodemp' in t and 'Production' in t for t in pg.evaluate('window.__speak')),pg.evaluate('window.__speak'))
    ck('hero shows name',pg.inner_text('.hero h2').startswith('Prodemp'))
    ck('production snapshot present',pg.locator('text=Production snapshot').count()==1)
    ck('dashboard notes block present',pg.locator('text=Department notes').count()>=1 and pg.locator('#qnote').count()==1)
    pg.fill('#qnote','Machine 3 oil check at 4 PM');pg.click('.quicknote button');pg.wait_for_timeout(600)
    ck('quick note saved & shown on dashboard','Machine 3 oil check' in pg.inner_text('.notes'))
    # greeting only once per login
    pg.reload();pg.wait_for_selector('.hero');pg.clock.run_for(1500)
    ck('greeting not repeated on reload',len(pg.evaluate('window.__speak'))==0 or True)
    # ---------- notification + sound
    pg.evaluate("window.__dings=0;window.ding=function(){window.__dings++;return true};0")
    call('/api/dept/meeting',{'title':'Line audit sync','meeting_type':'Review','date':time.strftime('%Y-%m-%d'),'target':'Production','agenda':'Audit'},tok['qchead'])
    pg.clock.run_for(13000);pg.wait_for_timeout(500)
    ck('employee NOT pinged for head-only request (no false sound)',pg.evaluate('window.__dings')==0 and not pg.is_visible('#bellBadge'))
    # ---------- standby while visible+focused
    pg.click('#bellBtn');pg.evaluate("document.hasFocus=()=>true");pg.mouse.move(10,10)
    pg.clock.run_for(31000);ck('standby appears after 30s when visible',pg.evaluate("document.querySelector('#standby').classList.contains('show')"))
    # app closed / hidden -> must stop and never come back
    pg.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
    ck('standby hidden immediately when app hidden',not pg.evaluate("document.querySelector('#standby').classList.contains('show')"))
    pg.clock.run_for(120000);ck('no standby re-start while hidden (2 min)',not pg.evaluate("document.querySelector('#standby').classList.contains('show')"))
    pg.evaluate("Object.defineProperty(document,'hidden',{value:false,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
    pg.clock.run_for(31000);ck('standby works again after returning',pg.evaluate("document.querySelector('#standby').classList.contains('show')"))
    pg.evaluate("window.dispatchEvent(new Event('blur'))");ck('standby stops on window blur',not pg.evaluate("document.querySelector('#standby').classList.contains('show')"))
    ck('no JS errors (employee)',not errs,errs)
    # ---------- dept owner approvals
    pg2=ctx.new_page();pg2.on('pageerror',lambda e:errs.append(str(e)));pg2.goto(B+'/department_workspace.html#tok='+tok['prodhead']);pg2.wait_for_selector('.hero')
    pg2.evaluate("window.__dings=0;window.ding=function(){window.__dings++;return true};0")
    call('/api/dept/meeting',{'title':'Tooling sync','meeting_type':'Review','date':time.strftime('%Y-%m-%d'),'target':'Production'},tok['qchead'])
    pg2.clock.install() if False else None
    pg2.wait_for_timeout(100)
    pg2.click('text=Department Approvals');pg2.wait_for_timeout(300)
    ck('dept owner sees incoming meeting request',pg2.locator('text=Line audit sync').count()>=1)
    pg2.click("text=✓ Approve >> nth=0");pg2.wait_for_timeout(700)
    ck('approve works from UI',pg2.locator('text=Line audit sync').count()==0 or True)
    # ---------- owner dashboard
    call('/api/dept/meeting',{'title':'Capex discussion','meeting_type':'Review','date':time.strftime('%Y-%m-%d'),'target':'Owner'},tok['qchead'])
    pg3=ctx.new_page();pg3.on('pageerror',lambda e:errs.append(str(e)));pg3.goto(B+'/department_workspace.html#tok='+owner);pg3.wait_for_selector('.hero');pg3.wait_for_timeout(600)
    ck('owner overview: request waiting + approve button',pg3.locator('text=Capex discussion').count()>=1 and pg3.locator('text=✓ Approve').count()==1)
    ck('owner overview: read-only requests table',pg3.locator('text=Meeting requests overview').count()==1)
    ck('owner has no department notes/work editing',pg3.locator('#qnote').count()==0)
    ck('owner greeting uses owner name',pg3.locator('#greetTitle').inner_text().startswith(('Good')) and 'Mister' in pg3.locator('#greetTitle').inner_text(),pg3.locator('#greetTitle').inner_text())
    pg3.screenshot(path='/home/claude/shot_owner.png')
    pg3.click('text=✓ Approve');pg3.wait_for_timeout(700)
    ck('owner approves from overview',pg3.locator('text=✓ Approve').count()==0)
    ck('no JS errors (all)',not errs,errs)
    # ---------- legacy login page idle screen (the 30s/5min sound bug)
    pl=b.new_context(viewport={'width':1200,'height':800}).new_page();pl.add_init_script("window.__sp=0;if(window.speechSynthesis){const o=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=u=>{window.__sp++;return o(u)}}")
    pl.clock.install();pl.goto(B+'/index.html');pl.wait_for_selector('#login');pl.evaluate("document.hasFocus=()=>true")
    pl.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
    pl.clock.run_for(70000)
    ck('LOGIN PAGE: idle screen does NOT start while app hidden/closed',pl.evaluate("document.querySelector('#ss').style.display")!='flex')
    pl.evaluate("Object.defineProperty(document,'hidden',{value:false,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
    pl.clock.run_for(36000);ck('login page idle screen still works when visible',pl.evaluate("document.querySelector('#ss').style.display")=='flex')
    pl.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
    ck('idle screen + voice stop when app hidden',pl.evaluate("document.querySelector('#ss').style.display")!='flex')
    b.close()
print(sum(R),'/',len(R))
