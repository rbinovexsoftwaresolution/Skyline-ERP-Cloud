"""Skyline ERP v1.5.0 - cloud mode (free hosting, no PC needed).
Enabled by environment variable SKYLINE_CLOUD=1.  What it adds (nothing else in the app changes):
  * strict start-up restore from Firebase (never starts blank over an existing copy, never overwrites a copy it could not read)
  * write-through: every change is copied to Firebase a few seconds after it is saved (debounced), and on shutdown
  * fencing: if another server instance saved newer data, this one stops instead of overwriting it
  * optional daily backup file to a private GitHub repository
  * e-mail through Brevo's HTTPS API (free Render web services block SMTP ports)
  * real client IP behind the host's proxy (login lock / rate limits per person, not per proxy)"""
import os,sys,time,json,threading,signal,base64,gzip,hashlib,secrets,urllib.request,urllib.error
import fb_sync
CLOUD=os.environ.get('SKYLINE_CLOUD')=='1'
DEBOUNCE=float(os.environ.get('SKYLINE_PUSH_DELAY','4'))      # seconds of quiet before a copy is sent
MAXWAIT=float(os.environ.get('SKYLINE_PUSH_MAXWAIT','20'))    # never wait longer than this while writes keep coming
FILES_DELAY=float(os.environ.get('SKYLINE_FILES_DELAY','45'))
ST={'ready':False,'dirty':0.0,'first_dirty':0.0,'slot':'b','seq':0,'sha':'','id':secrets.token_hex(6),'last':None,'fslot':'b','gh_try':0.0,'err':'','files_sig':'','files_due':0.0,'fenced':False,'gh_day':''}
LOCK=threading.Lock();WAKE=threading.Event();G={}
def log(*a):print('[cloud]',*a,flush=True)
def _cf():return fb_sync.cfg(G['B'])
# ------------------------------------------------------------------ start-up
def boot(B):
    """Called before the database is opened. Returns normally only when it is SAFE to run."""
    G['B']=B;D=os.path.join(B,'data');os.makedirs(D,exist_ok=True)
    cf=fb_sync.cfg(B)
    if not cf:
        if os.environ.get('SKYLINE_ALLOW_NO_FIREBASE')=='1':log('WARNING: Firebase not configured - data will be LOST on restart');ST['ready']=False;return
        log('STOP: Firebase settings are missing (FIREBASE_PROJECT_ID, FIREBASE_API_KEY, FIREBASE_SYNC_EMAIL, FIREBASE_SYNC_PASSWORD). Without them every restart would erase your data.');sys.exit(2)
    last=None
    tries=int(os.environ.get('SKYLINE_BOOT_TRIES','6'))
    for n in range(tries):
        try:
            tok=fb_sync.login(cf);m=fb_sync.read_meta(cf,tok)
            if m is None:
                log('No cloud copy yet - first start. A fresh database will be created and copied to Firebase.')
                for f in('qms.db','qms.db-wal','qms.db-shm'):
                    try:os.remove(os.path.join(D,f))
                    except OSError:pass
                ST['ready']=True;ST['fresh']=True;return
            for f in('qms.db-wal','qms.db-shm'):
                try:os.remove(os.path.join(D,f))
                except OSError:pass
            log(fb_sync.restore(B,auto=True))
            try:ST['fslot']=(fb_sync.get_doc(cf,tok,'fmeta').get('slot') or {}).get('stringValue','b') or 'b'
            except Exception:pass
            w,sq=fb_sync._writer(m);ST['seq']=sq;ST['slot']=(m.get('slot') or {}).get('stringValue','a') or 'a';ST['sha']=m['sha256']['stringValue'];ST['last']=(w,sq);ST['ready']=True;return
        except SystemExit:raise
        except Exception as ex:
            last=ex;log('start-up restore try %d failed: %s %s'%(n+1,type(ex).__name__,str(ex)[:120]));time.sleep(3+n*4)
    log('STOP: could not read the Firebase copy (%s). Not starting, so the saved data cannot be overwritten. Check the Firebase settings / rules, then restart.'%type(last).__name__);sys.exit(3)
def start(globs):
    """Called once when the server is running."""
    G.update(globs)
    if ST.get('fresh'):mark_dirty(True)     # first start: put the first copy into Firebase straight away
    threading.Thread(target=_loop,daemon=True).start()
    try:
        signal.signal(signal.SIGTERM,_term);signal.signal(signal.SIGINT,_term)
    except Exception:pass
# ------------------------------------------------------------------ write-through
def mark_dirty(files=False):
    if not (CLOUD and ST['ready']):return
    now=time.time()
    with LOCK:
        if not ST['dirty']:ST['first_dirty']=now
        ST['dirty']=now
        if files and not ST['files_due']:ST['files_due']=now+FILES_DELAY
    WAKE.set()
def _loop():
    while True:
        WAKE.wait(timeout=60);WAKE.clear()
        while True:
            with LOCK:d=ST['dirty'];fd=ST['first_dirty']
            if not d:break
            now=time.time()
            if now-d>=DEBOUNCE or now-fd>=MAXWAIT:break
            time.sleep(0.5)
        try:flush()
        except Exception as ex:
            ST['err']='%s %s'%(type(ex).__name__,str(ex)[:100]);log('push failed:',ST['err']);time.sleep(5)
            with LOCK:
                if not ST['dirty']:ST['dirty']=time.time();ST['first_dirty']=ST['dirty']
            WAKE.set()
        try:github_daily()
        except Exception as ex:log('github backup failed:',type(ex).__name__,str(ex)[:100])
def flush():
    """Send the database (and, if changed, files/photos) to Firebase now."""
    if not (CLOUD and ST['ready']) or ST['fenced']:return 'not active'
    with LOCK:
        dirty=ST['dirty'];ST['dirty']=0.0;ST['first_dirty']=0.0;fdue=ST['files_due']
    if not dirty and not (fdue and time.time()>=fdue):return 'nothing to send'
    cf=_cf();D=os.path.join(G['B'],'data')
    try:
        tok=fb_sync.login(cf)
        m=fb_sync.read_meta(cf,tok);cur=fb_sync._writer(m) if m else ('',0)
        if cur!=(ST['last'] or ('',0)):
            ST['fenced']=True;log('STOP: another server instance saved newer data (%s). This instance will exit so it can reload the newest copy.'%str(cur));os._exit(4)
        raw=fb_sync.db_bytes(D);sha=hashlib.sha256(raw).hexdigest()
        if sha!=ST['sha']:
            slot='a' if ST['slot']=='b' else 'b';seq=ST['seq']+1
            fb_sync.push_db(cf,tok,D,ST['id'],seq,slot,raw)
            ST['slot']=slot;ST['seq']=seq;ST['sha']=sha;ST['last']=(ST['id'],seq)
        st='db ok'
        if fdue and time.time()>=fdue-0.01:
            with LOCK:ST['files_due']=0.0
            fsl='a' if ST['fslot']=='b' else 'b'
            sig,s2=fb_sync.push_files(cf,tok,D,ST['files_sig'],fsl)
            if s2 in('ok','unchanged','no files'):ST['files_sig']=sig
            if s2=='ok':ST['fslot']=fsl
            st+=', files '+s2
        ST['err']='';ST['last_ok']=time.strftime('%Y-%m-%d %H:%M:%S');return st
    except Exception:
        with LOCK:
            if not ST['dirty']:ST['dirty']=dirty or time.time();ST['first_dirty']=ST['dirty']
        raise
def _term(sig,frm):
    log('shutting down - last save to Firebase...')
    try:
        if ST['files_due']:ST['files_due']=time.time()-1
        log(flush())
    except Exception as ex:log('final save failed:',type(ex).__name__)
    os._exit(0)
def status():
    return {'cloud':CLOUD,'ready':ST['ready'],'last_ok':ST.get('last_ok',''),'error':ST['err'],'pending':bool(ST['dirty'])}
# ------------------------------------------------------------------ GitHub daily backup (optional, private repo)
def github_daily():
    tk=os.environ.get('GITHUB_TOKEN','').strip();repo=os.environ.get('GITHUB_REPO','').strip()
    if not (CLOUD and ST['ready'] and tk and repo):return
    day=time.strftime('%Y%m%d',time.gmtime())
    if ST['gh_day']==day or time.time()-ST['gh_try']<1800:return
    ST['gh_try']=time.time()
    raw=fb_sync.db_bytes(os.path.join(G['B'],'data'))
    body={'message':'Skyline ERP daily backup '+day,'content':base64.b64encode(gzip.compress(raw,9)).decode(),'branch':os.environ.get('GITHUB_BRANCH','main')}
    api=os.environ.get('GITHUB_API','https://api.github.com')
    rq=urllib.request.Request('%s/repos/%s/contents/backups/skyline_%s.db.gz'%(api,repo,day),data=json.dumps(body).encode(),method='PUT',headers={'Authorization':'Bearer '+tk,'Accept':'application/vnd.github+json','User-Agent':'skyline-erp','Content-Type':'application/json'})
    try:urllib.request.urlopen(rq,timeout=60).read()
    except urllib.error.HTTPError as ex:
        if ex.code!=422:raise          # 422 = today's file already exists
    ST['gh_day']=day;log('GitHub daily backup saved for',day)
# ------------------------------------------------------------------ e-mail over HTTPS (Brevo)
def brevo_on():return bool(os.environ.get('BREVO_API_KEY','').strip() and os.environ.get('BREVO_SENDER_EMAIL','').strip())
def send_brevo(subject,html,to,sender_name='Skyline ERP'):
    body={'sender':{'name':sender_name[:60] or 'Skyline ERP','email':os.environ['BREVO_SENDER_EMAIL'].strip()},'to':[{'email':t.strip()} for t in str(to).replace(';',',').split(',') if t.strip()],'subject':subject,'htmlContent':html}
    rq=urllib.request.Request(os.environ.get('BREVO_API_URL','https://api.brevo.com/v3/smtp/email'),data=json.dumps(body).encode(),method='POST',headers={'api-key':os.environ['BREVO_API_KEY'].strip(),'accept':'application/json','content-type':'application/json'})
    try:urllib.request.urlopen(rq,timeout=20).read()
    except urllib.error.HTTPError as ex:raise Exception('Brevo refused the email (HTTP %d). Check the API key and that the sender address is verified in Brevo.'%ex.code)
# ------------------------------------------------------------------ real client address
def client_ip(handler):
    h=handler.headers
    v=(h.get('CF-Connecting-IP') or h.get('True-Client-IP') or h.get('X-Real-IP') or (h.get('X-Forwarded-For') or '').split(',')[0] or handler.client_address[0])
    return v.strip()[:45]
