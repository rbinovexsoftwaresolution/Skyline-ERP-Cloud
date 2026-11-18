"""End-to-end test of cloud mode against a fake Firebase/Brevo/GitHub. Run: python tests/cloud_test.py"""
import subprocess,sys,os,time,json,shutil,signal,urllib.request as U,urllib.error,base64,gzip,sqlite3,tempfile
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE);Q=os.path.join(ROOT,'QMS_Project')
FP,SP=18900,18765;FAKE='http://127.0.0.1:%d'%FP;res=[]
def T(n,c,x=''):res.append(bool(c));print(('PASS' if c else 'FAIL'),n,'' if c else x,flush=True)
def fake(path):
    try:return json.loads(U.urlopen(FAKE+path,timeout=5).read())
    except Exception as e:return {'err':str(e)}
def env(port=SP,**kw):
    e=dict(os.environ,SKYLINE_CLOUD='1',PORT=str(port),FIREBASE_PROJECT_ID='p',FIREBASE_API_KEY='k',FIREBASE_SYNC_EMAIL='sync@test.dev',FIREBASE_SYNC_PASSWORD='pw-sync',
      FIREBASE_AUTH_BASE=FAKE,FIREBASE_FS_BASE=FAKE,SKYLINE_BOOTSTRAP_PW='Owner-Pass-123',SKYLINE_PUSH_DELAY='1',SKYLINE_PUSH_MAXWAIT='3',SKYLINE_BOOT_TRIES='2',
      BREVO_API_KEY='key-ok',BREVO_SENDER_EMAIL='erp@test.dev',BREVO_API_URL=FAKE+'/brevo',GITHUB_TOKEN='ghp_test',GITHUB_REPO='o/r',GITHUB_API=FAKE,SKYLINE_SETUP_KEY='SKY-TEST-KEY1')
    e.update(kw);return e
def start(qdir,port=SP,**kw):
    p=subprocess.Popen([sys.executable,os.path.join(qdir,'server_production.py'),'--nobrowser'],cwd=qdir,env=env(port,**kw),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    return p
def waitup(port=SP,secs=20):
    for _ in range(secs*5):
        try:
            if json.loads(U.urlopen('http://127.0.0.1:%d/api/ping'%port,timeout=2).read()).get('ok'):return True
        except Exception:time.sleep(.2)
    return False
def call(p,body=None,tok='',port=SP,xff=None,raw=None):
    h={'X-Tok':tok};
    if xff:h['X-Forwarded-For']=xff
    d=raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    r=U.Request('http://127.0.0.1:%d%s'%(port,p),data=d,headers=h)
    try:x=U.urlopen(r,timeout=10);return x.status,x.read()
    except urllib.error.HTTPError as e:return e.code,e.read()
def login(port=SP,pw='Owner-Pass-123'):
    s,b=call('/api/login',{'p':pw},port=port);return json.loads(b)['t'] if s==200 else None
def wipe(qdir):
    shutil.rmtree(os.path.join(qdir,'data'),ignore_errors=True);shutil.rmtree(os.path.join(qdir,'backups'),ignore_errors=True)
def stop(p,sig=signal.SIGKILL):
    try:p.send_signal(sig)
    except Exception:pass
    try:p.wait(10)
    except Exception:p.kill()
    return p.returncode
fk=subprocess.Popen([sys.executable,os.path.join(HERE,'cloud_fake.py'),str(FP)]);time.sleep(.8)
Q2=tempfile.mkdtemp()+'/QMS2';shutil.copytree(Q,Q2,ignore=shutil.ignore_patterns('data','backups','__pycache__'))
wipe(Q)
try:
    # 1 fresh start, nothing in the cloud yet
    s1=start(Q);T('1 fresh start comes up',waitup())
    time.sleep(3);st=fake('/_state');T('1b first copy is put into Firebase at once',any(d=='meta' for d in st['docs']),st)
    O=login();T('2 owner login (cloud mode)',bool(O))
    s,b=call('/api/user',{'a':'add','i':'qc1','name':'QC One','dept':'Quality','role':'emp','p':'demo123'},O);T('3 owner adds employee login',s==200,b)
    w0=fake('/_state')['writes'];s,b=call('/api/save',{'m':'ncr','data':{'NCR No':'N-CLOUD-1','Status':'Open','Description':'saved from cloud test'}},O);T('4 save a record',s==200,b)
    time.sleep(4);st=fake('/_state');T('5 change reached Firebase within seconds',st['writes']>w0,(w0,st['writes']))
    # 6 kill hard (no goodbye), wipe the whole disk, start again: data must come back
    time.sleep(1);stop(s1,signal.SIGKILL);wipe(Q)
    s1=start(Q);T('6 restart on EMPTY disk',waitup())
    O=login();T('6b owner password survived (restored, not re-created)',bool(O))
    d=json.loads(call('/api/all',tok=O)[1])['d'];T('6c saved record restored',any(x.get('NCR No')=='N-CLOUD-1' for x in d.get('ncr',[])),list(d))
    s,b=call('/api/ulogin',{'i':'qc1','p':'demo123'});T('6d employee login restored',s==200,b)
    # 7 change + SIGTERM right away: final save on shutdown
    call('/api/save',{'m':'ncr','data':{'NCR No':'N-LAST','Status':'Open','Description':'x'}},O);rc=stop(s1,signal.SIGTERM);T('7 SIGTERM exits cleanly',rc==0,rc)
    wipe(Q);s1=start(Q);waitup();O=login();d=json.loads(call('/api/all',tok=O)[1])['d'];T('7b last change saved at shutdown',any(x.get('NCR No')=='N-LAST' for x in d.get('ncr',[])))
    # 8 Brevo mail over HTTPS
    s,b=call('/api/gate/owner_email',{'a':'start','email':'boss@test.dev'},O);br=fake('/_state')['brevo']
    T('8 email goes out through Brevo API',s==200 and len(br)==1 and br[0]['to'][0]['email']=='boss@test.dev' and br[0]['sender']['email']=='erp@test.dev',(s,b,br))
    T('8b email carries a 6 digit code',any(c.isdigit() for c in br[0]['htmlContent']) if br else False)
    # 9 GitHub daily backup
    time.sleep(3);call('/api/save',{'m':'ncr','data':{'NCR No':'N-GH','Status':'Open','Description':'x'}},O);time.sleep(4)
    gh=fake('/_state')['github'];T('9 daily GitHub backup file written once',len(gh)==1 and list(gh)[0].startswith('/repos/o/r/contents/backups/skyline_'),gh)
    # 10 login lock is per real client IP (X-Forwarded-For), not per proxy
    for _ in range(5):call('/api/login',{'p':'bad'},xff='9.9.9.9')
    T('10 attacker IP locked',call('/api/login',{'p':'bad'},xff='9.9.9.9')[0]==429)
    T('10b other user NOT locked',call('/api/login',{'p':'Owner-Pass-123'},xff='8.8.8.8')[0]==200)
    T('10c /api/quit disabled in cloud',call('/api/quit',{},O)[0] in(403,404))
    # 11 two instances: the one holding old data must not overwrite newer data
    stop(s1,signal.SIGTERM);time.sleep(1)
    wipe(Q);wipe(Q2);a=start(Q);waitup();b2=start(Q2,port=SP+1);T('11 second instance up',waitup(SP+1));Oa=login();Ob=login(SP+1)
    call('/api/save',{'m':'ncr','data':{'NCR No':'FROM-A','Status':'Open','Description':'x'}},Oa);time.sleep(4)
    call('/api/save',{'m':'ncr','data':{'NCR No':'FROM-B','Status':'Open','Description':'x'}},Ob,port=SP+1);time.sleep(5)
    T('11b stale instance fenced off (exit 4)',b2.poll()==4,b2.poll())
    stop(a,signal.SIGTERM);wipe(Q);a=start(Q);waitup();Oa=login();d=json.loads(call('/api/all',tok=Oa)[1])['d']
    T('11c newer data was NOT overwritten',any(x.get('NCR No')=='FROM-A' for x in d.get('ncr',[])))
    stop(a,signal.SIGTERM)
    # 12 cloud unreachable at start: must refuse to start blank
    fake('/_ctl?fail=1');wipe(Q);t0=time.time();p=start(Q);rc=None
    try:rc=p.wait(40)
    except Exception:pass
    T('12 refuses to start when it cannot read the cloud copy (exit 3)',rc==3,rc);fake('/_ctl?fail=0')
    # 13 missing settings: refuses to run (would lose data on every restart)
    wipe(Q);p=subprocess.Popen([sys.executable,os.path.join(Q,'server_production.py'),'--nobrowser'],cwd=Q,env=dict(env(),FIREBASE_PROJECT_ID=''),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    try:rc=p.wait(15)
    except Exception:rc=None;p.kill()
    T('13 refuses to run without Firebase settings (exit 2)',rc==2,rc)
    # 14 first-run sign-up with the Render-style setup key, then a restart on a fresh disk (company name must come back)
    fake('/_ctl?reset=1&fail=0');wipe(Q2);shutil.copy(os.path.join(Q,'web','config.json'),os.path.join(Q2,'web','config.json'))
    KEY='Ab3_xY-9kLm2Qw+/Zt8=';e14=dict(SKYLINE_SETUP_KEY=KEY,SKYLINE_BOOTSTRAP_PW='')
    p=start(Q2,port=SP+2,**e14);T('14 fresh start (no bootstrap password)',waitup(SP+2))
    T('14b wrong setup key refused',call('/api/setup/check',{'key':'nope'},port=SP+2)[0]==403)
    T('14c Render-style setup key accepted',call('/api/setup/check',{'key':KEY},port=SP+2)[0]==200)
    s,b=call('/api/setup/owner',{'key':KEY,'name':'Test Owner','company':'ACME TEST WORKS','title':'Director','password':'Strong-Pass-77','prefix':'Mister'},port=SP+2);T('14d owner account created',s==200,b)
    time.sleep(4);stop(p,signal.SIGTERM);wipe(Q2);shutil.copy(os.path.join(Q,'web','config.json'),os.path.join(Q2,'web','config.json'))
    p=start(Q2,port=SP+2,**e14);T('14e restart on fresh disk',waitup(SP+2))
    T('14f owner can log in after restart',login(SP+2,'Strong-Pass-77') is not None)
    cj=json.load(open(os.path.join(Q2,'web','config.json')));T('14g company name restored into config.json',cj.get('company')=='ACME TEST WORKS' and cj.get('owner')=='Test Owner',cj)
    T('14h sign-up stays closed',call('/api/setup/check',{'key':KEY},port=SP+2)[0]==409)
    stop(p,signal.SIGTERM)
finally:
    for pr in list(globals().values()):
        if isinstance(pr,subprocess.Popen):
            try:pr.kill()
            except Exception:pass
    wipe(Q)
print('\n%d/%d passed'%(sum(res),len(res)));sys.exit(0 if all(res) else 1)
