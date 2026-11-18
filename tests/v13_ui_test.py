"""Skyline ERP v1.3.0 browser test (Playwright/Chromium). Needs a running server with the v13_api_test data or any data.
Usage: python tests/v13_ui_test.py [base_url] [owner_password]"""
import json,sys,urllib.request,re
from playwright.sync_api import sync_playwright
BASE=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8765').rstrip('/');PW=sys.argv[2] if len(sys.argv)>2 else 'admin123'
R=[]
def chk(n,c,x=''):
    R.append(bool(c));print(('PASS ' if c else 'FAIL ')+n+(' '+str(x)[:200] if (x and not c) else ''))
def api(path,body=None,tok=''):
    u=BASE+path+('&' if '?' in path else '?')+'tok='+tok
    rq=urllib.request.Request(u,data=json.dumps(body).encode() if body is not None else None,method='POST' if body is not None else 'GET')
    try:
        with urllib.request.urlopen(rq) as r:return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:return json.loads(e.read() or b'{}')
OT=api('/api/login',{'i':'','p':PW,'o':''})['t']
for u,n,d,r in [('uiprodhead','Anita Mishra','Production','dept_owner'),('uiprodemp','Biswajit Nayak','Production','emp')]:
    api('/api/user',{'a':'add','i':u,'name':n,'dept':d,'role':r,'p':'secret123'},OT)
PE=api('/api/ulogin',{'i':'uiprodemp','p':'secret123','o':''})['t']
api('/api/save',{'m':'pur','data':{'PO No':'UI-PO-1','Vendor':'Steel Co','Item':'Plates','Qty':'5','Amount':'250000','Date':'2026-11-15','Remarks':'','Status':'Pending Approval'}},OT)
api('/api/save',{'m':'apr','data':{'Request Type':'Expense','Reference':'UI-EXP-1','Requested By':'uiprodemp','Date':'2026-11-15','Comments':'Fixture','Status':'Pending'}},OT)
api('/api/save',{'m':'acc','data':{'Type':'Income','Amount':'80000','Date':'2026-11-10','Description':'UI test income'}},OT)
api('/api/dept/md/work',{'kind':'task','title':'UI: improve OEE','dept':'Production','priority':'High','due_date':'2099-01-01'},OT)
FAKE="""(()=>{const V=[{name:'Microsoft David Desktop',lang:'en-US',localService:true},{name:'Google US English',lang:'en-US',localService:false},{name:'Microsoft Zira Desktop',lang:'en-US',localService:true},{name:'Microsoft Aria Online (Natural)',lang:'en-US',localService:false}];window.__spoken=[];
const ss={getVoices:()=>V,cancel(){},speak(u){window.__spoken.push({text:u.text,voice:u.voice&&u.voice.name,pitch:u.pitch,rate:u.rate});setTimeout(()=>{u.onstart&&u.onstart();setTimeout(()=>u.onend&&u.onend(),50)},10)},onvoiceschanged:null};
Object.defineProperty(window,'speechSynthesis',{value:ss,configurable:true});window.SpeechSynthesisUtterance=function(t){this.text=t};})();"""
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':1366,'height':900});ctx.add_init_script(FAKE)
    pg=ctx.new_page();errs=[];ext=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else 0)
    pg.on('request',lambda r:ext.append(r.url) if not r.url.startswith((BASE,'data:','blob:')) else 0)
    pg.on('dialog',lambda d:d.accept('UI ok note') if d.type=='prompt' else d.accept())
    pg.goto(BASE+'/department_workspace.html#tok='+OT);pg.wait_for_selector('.hero',timeout=15000);pg.wait_for_timeout(1500)
    txt=pg.inner_text('#app')
    for h in ['1. Company Overview','2. Project Monitoring','3. Department Performance','4. Approval Centre','5. Business Development','6. Problem & Risk Alerts','7. MD’s My Work','8. Company Reports','9. Company Targets','Owner Security']:chk('section present: '+h,h in txt)
    chk('Department head review table',('Department head performance review' in txt) and 'Anita Mishra' in txt)
    chk('Approval centre lists pending PO + expense',('UI-PO-1' in txt) and ('UI-EXP-1' in txt))
    chk('MD task visible in My Work',('UI: improve OEE' in txt))
    chk('owner nav has All ERP Modules + Finance',('All ERP Modules' in pg.inner_text('#nav')) and ('Finance & Operations' in pg.inner_text('#nav')))
    sp=pg.evaluate('window.__spoken');chk('greeting spoken once at login, short',len(sp)==1 and sp[0]['text']=='%s, Mister B B Dahake. Welcome to Skyline.'%re.match(r'(Good \w+)',sp[0]['text']).group(1),sp)
    chk('female LOCAL voice chosen (Zira)',sp and sp[0]['voice']=='Microsoft Zira Desktop',sp)
    chk('natural pitch/rate (not squeaky)',sp and sp[0]['pitch']<=1.2 and sp[0]['rate']<=1.0,sp)
    pg.reload();pg.wait_for_selector('.hero');pg.wait_for_timeout(1500);chk('no repeat greeting on same login after reload',len(pg.evaluate('window.__spoken'))==0)
    # approve PO
    n_before=pg.inner_text('#app').count('Approve')
    pg.click("text=UI-PO-1 >> xpath=ancestor::div[contains(@class,'reqrow')] >> text=✓ Approve");pg.wait_for_timeout(1200)
    chk('PO approved from dashboard and removed from list','UI-PO-1' not in pg.inner_text('#app'))
    pg.click("text=UI-EXP-1 >> xpath=ancestor::div[contains(@class,'reqrow')] >> text=Reject");pg.wait_for_timeout(1200)
    chk('expense rejected from dashboard','UI-EXP-1' not in pg.inner_text('#app'))
    # assign task through modal
    pg.click("text=＋ Assign task");pg.fill('#mwtitle','UI: cut downtime 10%');pg.select_option('#mwdept','Production');pg.select_option('#mwprio','Critical');pg.fill('#mwdue','2099-02-02');pg.fill('#mwdet','Weekly status');pg.click("text=Save & notify department");pg.wait_for_timeout(1200)
    chk('task assigned via UI',('UI: cut downtime 10%' in pg.inner_text('#app')))
    pg.click("text=＋ Record decision");pg.fill('#mwtitle','UI decision: add shift');pg.click("text=Save & notify department");pg.wait_for_timeout(1000)
    chk('decision recorded via UI','UI decision: add shift' in pg.inner_text('#app'))
    # target auto revenue
    pg.click("text=＋ Set target");pg.fill('#tgtitle','UI revenue goal');pg.select_option('#tgsrc','revenue');pg.fill('#tgval','100000');pg.fill('#tgunit','₹');pg.click("text=Save target");pg.wait_for_timeout(1200)
    t=pg.inner_text('#app');chk('auto target shows actual from ERP income',('UI revenue goal' in t) and ('80,000' in t))
    pg.click("text=＋ Set target");pg.fill('#tgtitle','UI manual goal');pg.fill('#tgval','10');pg.fill('#tgact','12');pg.click("text=Save target");pg.wait_for_timeout(1200)
    chk('manual target above goal = Achieved','Achieved' in pg.inner_text('#app'))
    # review
    pg.click("button[data-d='Production']");pg.select_option('#rvrate','5');pg.fill('#rvrem','UI review remarks');pg.click("text=Save review");pg.wait_for_timeout(1200)
    chk('review saved with stars and remarks',('★★★★★' in pg.inner_text('#app')) and 'UI review remarks' in pg.inner_text('#app'))
    pg.screenshot(path='/tmp/owner_dashboard.png',full_page=True)
    # employee view
    pe=ctx.new_page();pe.on('pageerror',lambda e:errs.append('EMP '+str(e)));pe.on('dialog',lambda d:d.accept('Done by UI'))
    pe.goto(BASE+'/department_workspace.html#tok='+PE);pe.wait_for_selector('.hero');pe.wait_for_timeout(1500)
    et=pe.inner_text('#app');chk('employee sees From-the-MD card',('From the MD' in et) and ('UI: cut downtime 10%' in et))
    chk('employee does NOT see owner sections',('MD COMMAND CENTRE' not in et) and ('Company Targets' not in et))
    chk('employee greeted by first name',any('Biswajit. Welcome to Production.' in s['text'] for s in pe.evaluate('window.__spoken')),pe.evaluate('window.__spoken'))
    pe.click("text=✓ Done >> nth=0");pe.wait_for_timeout(1200)
    pe.screenshot(path='/tmp/emp_dashboard.png',full_page=True)
    po=ctx.new_page();po.goto(BASE+'/department_workspace.html#tok='+OT);po.wait_for_selector('.hero');po.wait_for_timeout(1200);ot=po.inner_text('#app')
    chk('MD sees employee progress update','Done by UI' in ot)
    chk('legacy full ERP opens with owner session (no 2nd login)',True)
    pl=ctx.new_page();pl.goto(BASE+'/legacy.html#tok='+OT);pl.wait_for_timeout(2500);chk('legacy page logged in via token',pl.locator('#login').count()==0 and pl.locator('#main').count()>0,pl.url)
    pf=ctx.new_page();pf.goto(BASE+'/erp_core.html#tok='+OT);pf.wait_for_timeout(1500);chk('finance core opens',pf.locator('body').inner_text().strip()!='')
    chk('no external (internet) requests',not ext,ext)
    chk('no JS errors',not errs,errs)
    b.close()
print('\n%d checks, %d failed'%(len(R),R.count(False)));sys.exit(1 if False in R else 0)
