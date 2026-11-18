"""Skyline Firebase sync (Firestore REST, stdlib only, free Spark plan).
v1.5.0: settings may come from environment variables (cloud hosting), the database copy is written to
alternating slots (a/b) so a crash in the middle of a save can never leave a half-written copy, and every
copy carries a writer id + counter so two server instances can never silently overwrite each other.
Layout in collection skyline_backup:  meta + {slot}_part_NNNN (database), fmeta + f{slot}_part_NNNN (files+photos), link."""
import json,os,base64,gzip,hashlib,time,sqlite3,tempfile,zipfile,io,urllib.request,urllib.error
CH=700000;MAXF=25*1024*1024
def cfg(B):
    try:return json.load(open(os.path.join(B,'firebase_config.json'),encoding='utf-8'))
    except Exception:pass
    e=os.environ.get
    if e('FIREBASE_PROJECT_ID') and e('FIREBASE_API_KEY') and e('FIREBASE_SYNC_EMAIL') and e('FIREBASE_SYNC_PASSWORD'):
        c={'projectId':e('FIREBASE_PROJECT_ID').strip(),'apiKey':e('FIREBASE_API_KEY').strip(),'syncEmail':e('FIREBASE_SYNC_EMAIL').strip(),'syncPassword':e('FIREBASE_SYNC_PASSWORD')}
        if e('FIREBASE_AUTH_BASE'):c['authBase']=e('FIREBASE_AUTH_BASE')
        if e('FIREBASE_FS_BASE'):c['fsBase']=e('FIREBASE_FS_BASE')
        return c
    return None
def _rq(url,data=None,method=None,tok=None):
    r=urllib.request.Request(url,data=json.dumps(data).encode() if data is not None else None,method=method or('POST' if data is not None else 'GET'),headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+tok} if tok else {})})
    return json.loads(urllib.request.urlopen(r,timeout=30).read().decode() or '{}')
def login(cf):
    return _rq(cf.get('authBase','https://identitytoolkit.googleapis.com')+'/v1/accounts:signInWithPassword?key='+cf['apiKey'],{'email':cf['syncEmail'],'password':cf['syncPassword'],'returnSecureToken':True})['idToken']
def base(cf):return cf.get('fsBase','https://firestore.googleapis.com')+'/v1/projects/%s/databases/(default)/documents/skyline_backup'%cf['projectId']
_s=lambda v:{'stringValue':v};_i=lambda v:{'integerValue':str(v)}
def _put(cf,tok,name,fields):return _rq(base(cf)+'/'+name,{'fields':fields},'PATCH',tok)
def get_doc(cf,tok,name):return _rq(base(cf)+'/'+name,tok=tok)['fields']
def is_missing(ex):
    """True only when Firestore says this one DOCUMENT does not exist (not a missing database / bad rules / network)."""
    if not isinstance(ex,urllib.error.HTTPError) or ex.code!=404:return False
    try:body=ex.read().decode('utf-8','ignore')
    except Exception:body=''
    return '/documents/skyline_backup/' in body and 'not found' in body.lower()
def read_meta(cf,tok):
    """-> meta fields dict, or None when no copy exists yet. Any other problem raises."""
    try:return get_doc(cf,tok,'meta')
    except urllib.error.HTTPError as ex:
        if is_missing(ex):return None
        raise
def _writer(m):return ((m or {}).get('writer') or {}).get('stringValue',''),int(((m or {}).get('seq') or {}).get('integerValue','0'))
def _push_blob(cf,tok,metaname,prefix,b64,meta):
    parts=[b64[i:i+CH] for i in range(0,len(b64),CH)]
    for i,p in enumerate(parts):_put(cf,tok,'%spart_%04d'%(prefix,i),{'d':_s(p)})
    m={'parts':_i(len(parts)),'ts':_s(time.strftime('%Y-%m-%d %H:%M:%S'))};m.update(meta);_put(cf,tok,metaname,m)
def db_bytes(D):
    tmp=os.path.join(tempfile.gettempdir(),'sky_fb_%d.db'%os.getpid());a=sqlite3.connect(os.path.join(D,'qms.db'));b=sqlite3.connect(tmp);a.backup(b);b.close();a.close()
    raw=open(tmp,'rb').read();os.remove(tmp);return raw
RAW=500*1024
CACHE={}          # slot -> {part index: hash of what that slot already holds}; lets unchanged parts be skipped
def push_db(cf,tok,D,writer='',seq=0,slot='a',raw=None):
    """Write the database copy into `slot` (each 500 KB piece compressed on its own, only pieces that changed are sent),
    then flip meta to that slot. meta is written last = atomic switch. Returns sha256 of the data."""
    raw=raw if raw is not None else db_bytes(D);sha=hashlib.sha256(raw).hexdigest()
    parts=[base64.b64encode(gzip.compress(raw[i:i+RAW],6)).decode() for i in range(0,len(raw),RAW)] or [base64.b64encode(gzip.compress(b'')).decode()]
    c=CACHE.setdefault(slot,{})
    for i,p in enumerate(parts):
        h=hashlib.md5(p.encode()).hexdigest()
        if c.get(i)!=h:_put(cf,tok,'%s_part_%04d'%(slot,i),{'d':_s(p)});c[i]=h
    for i in [k for k in c if k>=len(parts)]:c.pop(i,None)
    m={'parts':_i(len(parts)),'ts':_s(time.strftime('%Y-%m-%d %H:%M:%S')),'sha256':_s(sha),'bytes':_i(len(raw)),'slot':_s(slot),'writer':_s(writer),'seq':_i(seq),'fmt':_s('c1')};_put(cf,tok,'meta',m)
    return sha
def _dirs(D):return [d for d in(os.path.join(D,'files'),os.path.join(D,'photos')) if os.path.isdir(d)]
def _sig(D):
    h=hashlib.sha256();n=0
    for d in _dirs(D):
        for r,_,fs in os.walk(d):
            for f in sorted(fs):
                p=os.path.join(r,f);st=os.stat(p);h.update(('%s|%d|%d'%(os.path.relpath(p,D),st.st_size,int(st.st_mtime))).encode());n+=st.st_size
    return h.hexdigest(),n
def push_files(cf,tok,D,last,slot='a'):
    sig,n=_sig(D)
    if n==0:return sig,'no files'
    if sig==last:return sig,'unchanged'
    if n>MAXF:return sig,'skipped (files %d MB, free limit %d MB)'%(n>>20,MAXF>>20)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for d in _dirs(D):
            for r,_,fs in os.walk(d):
                for f in fs:p=os.path.join(r,f);z.write(p,os.path.relpath(p,D).replace(os.sep,'/'))
    raw=buf.getvalue();_push_blob(cf,tok,'fmeta','f'+slot+'_',base64.b64encode(raw).decode(),{'sha256':_s(hashlib.sha256(raw).hexdigest()),'bytes':_i(len(raw)),'slot':_s(slot)});return sig,'ok'
def put_link(cf,tok,url):_put(cf,tok,'link',{'url':_s(url),'ts':_s(time.strftime('%Y-%m-%d %H:%M:%S'))})
def _has_files(D):
    return any(os.listdir(d) for d in _dirs(D))
def _blob(cf,tok,pre,m):
    return ''.join(get_doc(cf,tok,'%spart_%04d'%(pre,i))['d']['stringValue'] for i in range(int(m['parts']['integerValue'])))
def restore(B,auto=False):
    """auto=True: write data/qms.db (server start-up). auto=False: write qms.db.restored + data/_restored_files (manual)."""
    cf=cfg(B)
    if not cf:return 'Firebase not configured'
    D=os.path.join(B,'data');os.makedirs(D,exist_ok=True);tok=login(cf)
    m=get_doc(cf,tok,'meta');sl=(m.get('slot') or {}).get('stringValue','');pre=(sl+'_') if sl else ''
    if (m.get('fmt') or {}).get('stringValue')=='c1':
        raw=b''.join(gzip.decompress(base64.b64decode(get_doc(cf,tok,'%spart_%04d'%(pre,i))['d']['stringValue'])) for i in range(int(m['parts']['integerValue'])))
    else:raw=gzip.decompress(base64.b64decode(_blob(cf,tok,pre,m)))
    if hashlib.sha256(raw).hexdigest()!=m['sha256']['stringValue']:raise ValueError('database copy damaged (checksum) - nothing written')
    open(os.path.join(D,'qms.db' if auto else 'qms.db.restored'),'wb').write(raw);msg='database restored (copy of '+m['ts']['stringValue']+')'
    try:fm=get_doc(cf,tok,'fmeta')
    except Exception:fm=None
    if fm and not(auto and _has_files(D)):
        fs=(fm.get('slot') or {}).get('stringValue','');fp=('f'+fs+'_') if fs else 'f'
        z=base64.b64decode(_blob(cf,tok,fp,fm))
        if hashlib.sha256(z).hexdigest()!=fm['sha256']['stringValue']:return msg+'; files copy damaged, skipped'
        out=D if auto else os.path.join(D,'_restored_files');os.makedirs(out,exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(z)) as zf:
            for n in zf.namelist():
                if n.startswith('/') or '..' in n.split('/') or not n.split('/')[0] in('files','photos'):continue
                zf.extract(n,out)
        msg+='; files/photos restored'
    return msg
