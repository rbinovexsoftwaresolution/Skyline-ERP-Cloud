# Skyline QMS - local server (only Python standard library, no extra install)
DEMO_ON=False  # sample/demo data is OFF in this build
import re,smtplib,ssl,html as hz,base64,hmac,struct,http.server,socketserver,sqlite3,json,os,sys,hashlib,secrets,shutil,zipfile,webbrowser,io,time,threading,urllib.parse as U
# Writable runtime home: beside the EXE when frozen, beside this script in source mode.
B=os.path.dirname(os.path.abspath(sys.executable if getattr(sys,'frozen',False) else __file__))
# Keep imported vendor packages and browser assets beside the EXE. PyInstaller 6 may
# also extract bundled resources into _internal; the fallback supports that layout.
RESOURCE_ROOT=getattr(sys,'_MEIPASS',B) if getattr(sys,'frozen',False) else B
VENDOR=os.path.join(B,'vendor')
if not os.path.isdir(VENDOR):
    VENDOR=os.path.join(RESOURCE_ROOT,'vendor')
sys.path.insert(0,VENDOR)
import qrcode
import erp_core
import portal as PT   # v1.6: customer portal (customer logins, orders, documents, invoices, support)
import cloud;CLOUD=cloud.CLOUD   # v1.5.0: SKYLINE_CLOUD=1 -> free cloud hosting mode (see cloud.py)
D=os.path.join(B,'data');F=os.path.join(D,'files');PH=os.path.join(D,'photos')
K=os.path.join(B,'backups')
W=os.path.join(B,'web')
if not os.path.isdir(W):
    W=os.path.join(RESOURCE_ROOT,'web')
PORT=int(os.environ.get('PORT') or 8765)
for p in(D,F,K,PH):os.makedirs(p,exist_ok=True)
def db():
    c=sqlite3.connect(D+'/qms.db',timeout=15);c.row_factory=sqlite3.Row;return c
h=lambda p:hashlib.sha256(p.encode()).hexdigest()
# New passwords use salted PBKDF2. Legacy SHA-256 hashes are upgraded at next login.
def pw_hash(p):
    salt=secrets.token_bytes(16)
    rounds=310000
    digest=hashlib.pbkdf2_hmac('sha256',str(p).encode('utf-8'),salt,rounds)
    return 'pbkdf2$%d$%s$%s'%(rounds,base64.urlsafe_b64encode(salt).decode(),base64.urlsafe_b64encode(digest).decode())
def pw_check(stored,p):
    if not stored:return False
    if stored.startswith('pbkdf2$'):
        try:
            _,rounds,salt,digest=stored.split('$',3)
            got=hashlib.pbkdf2_hmac('sha256',str(p).encode('utf-8'),base64.urlsafe_b64decode(salt),int(rounds))
            return hmac.compare_digest(base64.urlsafe_b64encode(got).decode(),digest)
        except Exception:return False
    return hmac.compare_digest(stored,h(str(p)))
def safe_file(name):return os.path.basename(str(name).replace('\\','/'))
def totp(sec,t=None):
    d=hmac.new(base64.b32decode(sec),struct.pack('>Q',int((t or time.time())//30)),'sha1').digest();o=d[-1]&15
    return '%06d'%((struct.unpack('>I',d[o:o+4])[0]&0x7fffffff)%1000000)
def vt(sec,code):return bool(sec) and any(hmac.compare_digest(totp(sec,time.time()+i*30),str(code).strip()) for i in(-1,0,1))
def gs(c,k):
    r=c.execute('select v from s where k=?',(k,)).fetchone();return r[0] if r else ''
def ss(c,k,v):c.execute('insert or replace into s values(?,?)',(k,v));c.commit()

NF_PAGE=b"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Skyline ERP</title><body style='font-family:Segoe UI,Arial,sans-serif;background:#0b1530;color:#fff;display:grid;place-items:center;min-height:100vh;margin:0;text-align:center'><div><h1 style='margin:0 0 8px'>Page not found</h1><p style='opacity:.75'>This link is not available. Use the buttons below.</p><p><a href='/' style='color:#fff;background:#2563eb;padding:12px 20px;border-radius:10px;text-decoration:none;font-weight:600'>Staff / Owner login</a> &nbsp; <a href='/customer.html' style='color:#fff;background:#b91c1c;padding:12px 20px;border-radius:10px;text-decoration:none;font-weight:600'>Customer portal</a></p></div>"
DEPT_KINDS={'daily_report','weekly_report','task','safety_inspection','hazard','meeting_action','quality_ncr','production_log','maintenance','purchase_request','dispatch','leave_request','expense_request','design_change','stock_request','sales_followup','training','handover','inspection','pdi','customer_issue','rework','grn','vendor_eval','payment_followup','drawing_approval','gate_pass','quotation','order_review','recruitment','site_visit','installation','service_call','amc','oee_log','material_issue','calibration','audit','stock_audit','scrap_disposal','po_followup','rate_contract','gst_task','budget_review','appraisal','attendance_exception','bom_release','incident','transport_booking','pod_followup','lead','tender','pm_schedule','spare_request','snag_list'}
DEPT_PRIORITIES={'Low','Normal','High','Critical'}
DEPT_STATUSES={'Open','In Progress','Waiting','Completed','Cancelled'}
MD_KINDS=('task','followup','decision')
MD_STATUSES=('Assigned','In Progress','Blocked','Done','Decided','Cancelled')
MD_SOURCES=('manual','revenue','expenses','profit','projects_completed','won_orders','reports_month')
def _vdate(x):
    x=str(x or '')[:10]
    if not x:return ''
    time.strptime(x,'%Y-%m-%d');return x
DEPT_FILE_BAD=('.exe','.bat','.cmd','.com','.scr','.msi','.js','.vbs','.ps1','.dll','.jar','.sh','.html','.htm','.svg')
def dept_files_map(c,ids):
    m={}
    ids=[int(i) for i in ids if i]
    if not ids:return m
    for r in c.execute('select id,item_id,name,size,created_by,created_at from dept_files where item_id in (%s) order by id'%','.join('?'*len(ids)),ids):
        m.setdefault(r['item_id'],[]).append({'id':r['id'],'n':r['name'],'s':r['size'],'by':r['created_by'],'at':r['created_at']})
    return m
def dept_init(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS dept_items(id INTEGER PRIMARY KEY AUTOINCREMENT,dept TEXT NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',assignee TEXT NOT NULL DEFAULT '',due_date TEXT NOT NULL DEFAULT '',priority TEXT NOT NULL DEFAULT 'Normal',status TEXT NOT NULL DEFAULT 'Open',approval_status TEXT NOT NULL DEFAULT 'Not Required',approval_note TEXT NOT NULL DEFAULT '',created_by TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,is_demo INTEGER NOT NULL DEFAULT 0);
    CREATE INDEX IF NOT EXISTS dept_items_scope ON dept_items(dept,created_at DESC);
    CREATE TABLE IF NOT EXISTS dept_files(id INTEGER PRIMARY KEY AUTOINCREMENT,item_id INTEGER NOT NULL,dept TEXT NOT NULL,name TEXT NOT NULL,stored TEXT NOT NULL,mime TEXT NOT NULL DEFAULT '',size INTEGER NOT NULL DEFAULT 0,created_by TEXT NOT NULL DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS dept_files_item ON dept_files(item_id);
    CREATE TABLE IF NOT EXISTS dept_notes(id INTEGER PRIMARY KEY AUTOINCREMENT,dept TEXT NOT NULL,note TEXT NOT NULL,color TEXT NOT NULL DEFAULT 'yellow',pinned INTEGER NOT NULL DEFAULT 0,created_by TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS dept_notes_scope ON dept_notes(dept,created_at DESC);
    CREATE TABLE IF NOT EXISTS dept_meetings(id INTEGER PRIMARY KEY AUTOINCREMENT,dept TEXT NOT NULL,meeting_type TEXT NOT NULL DEFAULT 'Weekly',title TEXT NOT NULL,meeting_date TEXT NOT NULL,meeting_time TEXT NOT NULL DEFAULT '10:00',agenda TEXT NOT NULL DEFAULT '',minutes TEXT NOT NULL DEFAULT '',attendees TEXT NOT NULL DEFAULT '',status TEXT NOT NULL DEFAULT 'Scheduled',approval_status TEXT NOT NULL DEFAULT 'Not Required',created_by TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,is_demo INTEGER NOT NULL DEFAULT 0);
    CREATE INDEX IF NOT EXISTS dept_meetings_scope ON dept_meetings(dept,meeting_date DESC);
    CREATE TABLE IF NOT EXISTS meeting_rsvp(mid INTEGER NOT NULL,dept TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Pending',decided_by TEXT NOT NULL DEFAULT '',at TEXT NOT NULL DEFAULT '',PRIMARY KEY(mid,dept));
    CREATE TABLE IF NOT EXISTS dept_notifs(id INTEGER PRIMARY KEY AUTOINCREMENT,uid TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL DEFAULT '',kind TEXT NOT NULL DEFAULT 'info',ref_id INTEGER NOT NULL DEFAULT 0,is_read INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS dept_notifs_uid ON dept_notifs(uid,id DESC);
    CREATE TABLE IF NOT EXISTS chat_msgs(id INTEGER PRIMARY KEY AUTOINCREMENT,th TEXT NOT NULL,from_uid TEXT NOT NULL,from_name TEXT NOT NULL DEFAULT '',from_dept TEXT NOT NULL DEFAULT '',body TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS chat_msgs_th ON chat_msgs(th,id);
    CREATE TABLE IF NOT EXISTS chat_reads(uid TEXT NOT NULL,th TEXT NOT NULL,last_id INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(uid,th));
    CREATE TABLE IF NOT EXISTS my_notes(id INTEGER PRIMARY KEY AUTOINCREMENT,uid TEXT NOT NULL,note TEXT NOT NULL,color TEXT NOT NULL DEFAULT 'yellow',pinned INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS my_notes_uid ON my_notes(uid,id DESC);
    CREATE TABLE IF NOT EXISTS daily_greet(uid TEXT NOT NULL,day TEXT NOT NULL,PRIMARY KEY(uid,day));
    CREATE TABLE IF NOT EXISTS md_work(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL DEFAULT 'task',title TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',dept TEXT NOT NULL DEFAULT 'All',assignee TEXT NOT NULL DEFAULT '',priority TEXT NOT NULL DEFAULT 'Normal',due_date TEXT NOT NULL DEFAULT '',status TEXT NOT NULL DEFAULT 'Assigned',note TEXT NOT NULL DEFAULT '',created_by TEXT NOT NULL DEFAULT 'owner',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS md_work_dept ON md_work(dept,id DESC);
    CREATE TABLE IF NOT EXISTS md_targets(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,dept TEXT NOT NULL DEFAULT 'Company',source TEXT NOT NULL DEFAULT 'manual',unit TEXT NOT NULL DEFAULT '',target REAL NOT NULL DEFAULT 0,actual REAL NOT NULL DEFAULT 0,period TEXT NOT NULL DEFAULT 'Monthly',due_date TEXT NOT NULL DEFAULT '',note TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS md_reviews(id INTEGER PRIMARY KEY AUTOINCREMENT,dept TEXT NOT NULL,head TEXT NOT NULL DEFAULT '',period TEXT NOT NULL DEFAULT '',rating INTEGER NOT NULL DEFAULT 3,remarks TEXT NOT NULL DEFAULT '',created_by TEXT NOT NULL DEFAULT 'owner',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS md_reviews_dept ON md_reviews(dept,id DESC);
    """)
    _mc={x['name'] for x in c.execute('pragma table_info(dept_meetings)')}
    if 'target' not in _mc:c.execute("ALTER TABLE dept_meetings ADD COLUMN target TEXT NOT NULL DEFAULT ''")
    if 'decided_by' not in _mc:c.execute("ALTER TABLE dept_meetings ADD COLUMN decided_by TEXT NOT NULL DEFAULT ''")
    defaults=['Quality','Production','Stores','Purchase','Accounts','HR','Design','Safety','Dispatch','Sales','Maintenance','Projects','Service','Common']
    have={str(json.loads(r['d']).get('Department Name','')).casefold() for r in c.execute("select d from r where m='dept'")}
    for name in defaults:
        if name.casefold() not in have:
            c.execute('insert into r(m,d,t) values(?,?,?)',('dept',json.dumps({'Department Name':name,'Head':'','Phone':'','Status':'Active'},ensure_ascii=False),time.strftime('%Y-%m-%d %H:%M')))
    if DEMO_ON and not c.execute('select 1 from dept_items where is_demo=1 limit 1').fetchone():
        today=time.strftime('%Y-%m-%d')
        samples={
          'Safety':[('safety_inspection','Daily PPE & housekeeping inspection','Check PPE, exits, fire extinguishers, electrical cables and walkways.'),('hazard','Near-miss / hazard follow-up','Sample hazard report. Assign corrective action and verify closure.'),('weekly_report','Weekly toolbox talk','Discuss one hazard topic, attendance and action owners.')],
          'HR':[('daily_report','Attendance exception review','Review late marks, absences and pending corrections.'),('training','Training & onboarding follow-up','Check induction, training matrix and expiring skill records.'),('task','Leave and employee query queue','Review leave requests and employee helpdesk items.')],
          'Quality':[('daily_report','Daily incoming / in-process quality review','Review inspection lots, rejections and first-off checks.'),('quality_ncr','NCR / CAPA follow-up','Sample non-conformance with root-cause and corrective action.'),('weekly_report','Weekly quality review meeting','Review defects, customer complaints and audit actions.')],
          'Production':[('production_log','Shift production report','Record plan vs actual output, rejection, downtime and manpower.'),('task','Production plan follow-up','Check work orders, material availability and shift handover.'),('weekly_report','Weekly production review','Review output, OEE loss, bottlenecks and recovery actions.')],
          'Stores':[('daily_report','Daily stock movement check','Review receipts, issues, returns and pending GRNs.'),('stock_request','Material shortage / reorder request','Sample request for replenishment with required date.'),('task','Cycle count and bin-location check','Verify selected bins and investigate stock variances.')],
          'Purchase':[('purchase_request','Purchase requisition follow-up','Track RFQs, supplier quotes, approvals and promised dates.'),('daily_report','Supplier delivery status','Review overdue purchase orders and supplier commitments.'),('weekly_report','Weekly supplier review','Review delivery, quality, cost and open corrective actions.')],
          'Accounts':[('daily_report','Daily payable / receivable review','Review due invoices, collections and payment commitments.'),('expense_request','Expense / payment approval request','Sample expense request for department-owner review.'),('weekly_report','Weekly cash and bank review','Review cash position, bank matching and overdue balances.')],
          'Design':[('design_change','Drawing revision / ECO review','Check drawing changes, BOM impact and release approvals.'),('task','Engineering query follow-up','Track open technical clarifications and customer approvals.'),('weekly_report','Weekly design review','Review drawing release plan, changes and project milestones.')],
          'Dispatch':[('dispatch','Dispatch readiness checklist','Check packing, quantity, documents, vehicle and proof of delivery.'),('daily_report','Daily dispatch plan','Review planned vs actual shipments and pending deliveries.'),('weekly_report','Weekly logistics review','Review delivery performance, transit issues and claims.')],
          'Sales':[('sales_followup','Customer enquiry / quotation follow-up','Track enquiry, quotation due date and next customer action.'),('daily_report','Daily sales pipeline update','Review leads, orders, collections and customer escalations.'),('weekly_report','Weekly sales review','Review order intake, conversion and forecast risks.')],
          'Maintenance':[('maintenance','Preventive maintenance due list','Review PM schedule, machine condition and spare requirements.'),('daily_report','Breakdown and downtime log','Record machine, start/end time, cause and corrective action.'),('weekly_report','Weekly maintenance review','Review PM compliance, repeat failures and MTTR/MTBF.')],
          'Common':[('handover','Daily department handover','Record open issues, owner, due time and next-shift handover.'),('weekly_report','Weekly coordination meeting','Review cross-functional blockers and action closure.'),('task','Continuous improvement action','Sample 5S / Kaizen improvement with owner and target date.')]
        }
        for dept,rows in samples.items():
            for ix,(kind,title,details) in enumerate(rows):
                appr='Not Required'
                status=['Open','In Progress','Completed'][ix%3]
                c.execute("insert into dept_items(dept,kind,title,details,due_date,priority,status,approval_status,created_by,is_demo) values(?,?,?,?,?,?,?,?,?,1)",(dept,kind,title,details,today,('High' if ix==0 else 'Normal'),status,appr,'DEMO SAMPLE'))
            c.execute('insert into dept_notes(dept,note,color,pinned,created_by) values(?,?,?,?,?)',(dept,'DEMO NOTE · Replace this sample with your department reminder.','yellow',1,'DEMO SAMPLE'))
            c.execute('insert into dept_meetings(dept,meeting_type,title,meeting_date,meeting_time,agenda,status,approval_status,created_by,is_demo) values(?,?,?,?,?,?,?,?,?,1)',(dept,'Toolbox' if dept=='Safety' else 'Weekly','Weekly Safety Toolbox Talk' if dept=='Safety' else 'Weekly '+dept+' review',today,'10:00','Review hazards, toolbox topic, actions and attendance.' if dept=='Safety' else 'Review KPIs, open actions, risks and support required.','Scheduled','Not Required','DEMO SAMPLE'))
    c.commit()

def attach_rsvp(c,rows):
    """v1.6: add the list of invited departments and who accepted to every meeting dict."""
    if not rows:return rows
    ids=[r['id'] for r in rows];mp={}
    for x in c.execute('select mid,dept,status from meeting_rsvp where mid in (%s) order by rowid'%','.join('?'*len(ids)),ids):mp.setdefault(x['mid'],[]).append({'dept':x['dept'],'status':x['status']})
    for r in rows:
        L=mp.get(r['id'],[]);r['rsvp']=L;r['invited']=len(L);r['accepted']=sum(1 for x in L if x['status']=='Accepted');r['declined']=sum(1 for x in L if x['status']=='Declined')
    return rows
def notify_users(c,uids,title,body='',kind='info',ref=0,skip=''):
    for u in sorted(set(x for x in uids if x and x!=skip)):
        c.execute('insert into dept_notifs(uid,title,body,kind,ref_id) values(?,?,?,?,?)',(u,str(title)[:140],str(body)[:400],kind,int(ref or 0)))
# ---- v1.8.0 internal messaging: company channel, department channels, direct messages (staff only) ----
CHAT_ROLES=('owner','dept_owner','emp','hr')
def chat_dm(a,b):return 'dm:'+'|'.join(sorted([str(a).lower(),str(b).lower()]))
def chat_people(c):
    L=[dict(uid='owner',name=SL.owner_name() or 'Owner',dept='All',role='owner')]
    for r in c.execute("select uid,name,dept,role from u where role in ('dept_owner','emp','hr') and coalesce(status,'active')='active' order by dept,name"):L.append(dict(r))
    return L
def chat_can(w,th):
    th=str(th or '')
    if th=='all':return True
    if th.startswith('dept:'):
        d=th[5:]
        return (d in pdepts()) if w['role']=='owner' else (bool(d) and w.get('dept','').casefold()==d.casefold())
    if th.startswith('dm:'):
        a=th[3:].split('|');return len(a)==2 and w['uid'] in a and a[0]<a[1]
    return False
def chat_members(c,th,sender):
    if th=='all':return [x['uid'] for x in chat_people(c)]
    if th.startswith('dept:'):
        d=th[5:];return ['owner']+[r['uid'] for r in c.execute("select uid from u where dept=? and coalesce(status,'active')='active'",(d,))]
    return [x for x in th[3:].split('|')]
def chat_label(th,w):
    if th=='all':return 'Whole company'
    if th.startswith('dept:'):return th[5:]+' team'
    return 'Direct message'
def approvers_for(c,target):
    """Who must be told about a request addressed to `target` ('Owner' or a department name)."""
    if target=='Owner':return ['owner']
    L=[r['uid'] for r in c.execute("select uid from u where role='dept_owner' and dept=?",(target,))]
    return L or [r['uid'] for r in c.execute("select uid from u where role='hr'")]
def dept_summary(c, dept):
    rows=list(c.execute('select status,approval_status,kind,is_demo,created_at from dept_items where dept=?',(dept,)))
    live=[x for x in rows if not x['is_demo']]
    today=time.strftime('%Y-%m-%d');week_start=time.strftime('%Y-%m-%d',time.localtime(time.time()-6*86400));month_start=time.strftime('%Y-%m-01')
    report_kinds=('daily_report','weekly_report','production_log','safety_inspection')
    report_rows=[x for x in rows if x['kind'] in report_kinds and x['is_demo']==0]
    return {'department':dept,'open':sum(1 for x in live if x['status'] in ('Open','In Progress','Waiting')),'pending_approvals':sum(1 for x in live if x['approval_status']=='Pending'),'today_reports':sum(1 for x in report_rows if str(x['created_at'])[:10]==today),'week_reports':sum(1 for x in report_rows if str(x['created_at'])[:10]>=week_start),'month_reports':sum(1 for x in report_rows if str(x['created_at'])[:10]>=month_start),'demo_items':sum(1 for x in rows if x['is_demo']),'meetings':c.execute('select count(*) from dept_meetings where dept=?',(dept,)).fetchone()[0],'incoming_meetings':c.execute("select count(*) from dept_meetings where target=? and approval_status='Pending' and is_demo=0",(dept,)).fetchone()[0]}

def init():
    c=db();c.executescript("create table if not exists r(id integer primary key,m text,d text,t text);create table if not exists f(id integer primary key,r int,n text,s text);create table if not exists s(k text primary key,v text);create table if not exists u(uid text primary key,pw text,name text,dept text,role text);create table if not exists a(id integer primary key,ts text,uid text,act text,m text,rid text,info text);create table if not exists sy(cid text primary key,rid integer,ts text)")
    # v1.4: no factory password any more. The owner creates the account on first open (see setup_live.py).
    if not c.execute("select 1 from s where k='dseed'").fetchone():
        if not c.execute("select 1 from r where m='dept'").fetchone():
            for n in ['Quality','Production','Stores','Purchase','Accounts','HR','Design','Safety','Dispatch','Sales']:c.execute('insert into r(m,d,t) values(?,?,?)',('dept',json.dumps({'Department Name':n,'Head':'','Phone':'','Status':'Active'}),time.strftime('%Y-%m-%d %H:%M')))
        c.execute("insert into s values('dseed','1')")
    c.commit();c.close()
def _fb_autorestore():
    # v1.3.3: if the database is missing/damaged and Firebase is configured, bring the last copy back automatically
    try:
        import fb_sync
        if not fb_sync.cfg(B):return
        p=D+'/qms.db';bad=not os.path.exists(p)
        if not bad:
            try:
                x=sqlite3.connect(p);bad=x.execute('pragma integrity_check').fetchone()[0]!='ok';x.close()
            except Exception:bad=True
        if bad:
            if os.path.exists(p):os.replace(p,p+'.corrupt-'+time.strftime('%Y%m%d%H%M%S'))
            print('Database missing or damaged - restoring from Firebase...');print(fb_sync.restore(B,auto=True))
    except Exception as ex:print('Firebase auto-restore skipped:',type(ex).__name__,ex)
if CLOUD:cloud.boot(B)
else:_fb_autorestore()
init();_dc=db();dept_init(_dc);_dc.close();T=set();TX={};UT={};LK={}
import setup_live as SL;SL.attach(globals());SL.after_init()
PT.attach(globals());_pc=db();PT.init(_pc);_pc.close()
def aud(uid,act,m='',rid='',info=''):
    # Audit trail: who did what and when (kept in the database, owner can view it)
    try:
        c=db();c.execute('insert into a(ts,uid,act,m,rid,info) values(?,?,?,?,?,?)',(time.strftime('%Y-%m-%d %H:%M:%S'),str(uid)[:60],act,str(m)[:20],str(rid)[:20],str(info)[:300]));c.execute('delete from a where id<(select max(id) from a)-20000');c.commit();c.close()
    except Exception:pass
def locked(ip):
    v=LK.get(ip);return bool(v and time.time()<v[1])
def failed(ip,n):
    v=LK.setdefault(ip,[0,0]);v[0]+=1
    if v[0]>=n:v[0]=0;v[1]=time.time()+60
def cleared(ip):LK.pop(ip,None)
ROLES=('emp','hr','tv','dept_owner')
TVM=('doc','qc','ncr','capa','audit','risk','sup','trn','eqp','prj','obj','mr','dept','prd','inv','mnt','dsp','pm','saf','kzn','ann','cust')
def who(s,q):
    t=s.headers.get('X-Tok') or q.get('tok',[''])[0]
    if t in T:
        if TX.get(t,1e99)<time.time():T.discard(t);TX.pop(t,None);return None
        v={'uid':'owner','name':SL.owner_name(),'dept':'All','role':'owner'};SL.seen(v);return v
    v=UT.get(t)
    if v and v.get('x',1e99)<time.time():UT.pop(t,None);return None
    if v:SL.seen(v)
    return v
QA=re.compile('quality|qa|qc|sales|market|crm',re.I);HRQ=re.compile('^hr|human|admin|account|financ',re.I);RL={}
def vis(w,d):
    return w['role'] in('owner','tv') or (d.get('_dept') or d.get('Department'))==w['dept'] or d.get('_by')==w['uid'] or str(d.get('To','')).lower() in(w['uid'],w['dept'].lower(),'all')
# ---- v1.1.1 permission + validation rules ----
HRR=re.compile('^hr|human|admin',re.I);ACCR=re.compile('account|financ',re.I)
HRM=('emp','att','lve','pay','dept')
APPROVAL_MODS=('apr','lve','doc','eng','prq')
NUMF=('Stock Qty','Min Stock','Qty','Quantity','Target Qty','Done Qty','Amount','Basic','Allowances','Deductions','Net Pay','Salary','Budget','Spent','Qty Received','Accepted Qty','Rejected Qty','Purchase Cost','Quotation Value','Workers','Saving (Rs / month)','Quality Score','Delivery Score','GST')
def _num(v):
    return float(str(v).replace(',','').strip())
def is_hr(w):return w['role']=='hr' or bool(HRR.search(w.get('dept','')))
def is_acc(w):return bool(ACCR.search(w.get('dept','')))
def can_read_module(w,m):
    if w['role'] in('owner',):return True
    if m=='emp':return is_hr(w)
    if m=='pay':return is_hr(w) or is_acc(w)
    return True
def can_create_module(w,m):
    if w['role']=='tv':return False
    if m in('emp','att','dept'):return is_hr(w)
    if m=='pay':return is_hr(w) or is_acc(w)
    if m=='acc':return is_acc(w)
    return True
def can_change_record(w,m,d):
    if w['role']=='tv':return False
    if d.get('_by')==w['uid']:return True
    if m in HRM and m not in('lve','pay') and is_hr(w):return True
    if m=='lve' and w['role']=='hr':return True
    if m=='pay' and (is_hr(w) or is_acc(w)):return True
    if w['role']=='dept_owner' and (d.get('_dept') or d.get('Department'))==w['dept']:return True
    return False
def validate_record(c,m,d,rid):
    for k in NUMF:
        v=d.get(k)
        if v not in(None,''):
            try:f=_num(v)
            except Exception:return k+' must be a number'
            if f<0:return k+' cannot be negative'
    v=d.get('Progress %')
    if v not in(None,''):
        try:
            if not 0<=_num(v)<=100:return 'Progress % must be between 0 and 100'
        except Exception:return 'Progress % must be a number'
    for a,b in(('From','To'),('Start','End')):
        x=str(d.get(a) or '');y=str(d.get(b) or '')
        if re.match(r'^\d{4}-\d\d-\d\d$',x) and re.match(r'^\d{4}-\d\d-\d\d$',y) and x>y:return '%s date cannot be after %s date'%(a,b)
    if m=='prd' and d.get('Done Qty') not in(None,'') and d.get('Target Qty') not in(None,''):
        try:
            if _num(d['Done Qty'])>_num(d['Target Qty']):return 'Done Qty cannot be more than Target Qty - raise the target first'
        except Exception:pass
    if m=='grn':
        try:
            if _num(d.get('Accepted Qty') or 0)+_num(d.get('Rejected Qty') or 0)>_num(d.get('Qty Received') or 0)+1e-9 and d.get('Qty Received') not in(None,''):return 'Accepted + Rejected cannot be more than Qty Received'
        except Exception:pass
    if m=='emp' and str(d.get('Employee ID') or '').strip():
        eid=str(d['Employee ID']).strip().lower()
        for r in c.execute("select id,d from r where m='emp'"):
            if r['id']!=rid and str(json.loads(r['d']).get('Employee ID','')).strip().lower()==eid:return 'Employee ID '+str(d['Employee ID'])+' already exists'
    if m=='pay':
        if d.get('Basic') not in(None,''):
            try:
                net=round(_num(d.get('Basic') or 0)+_num(d.get('Allowances') or 0)-_num(d.get('Deductions') or 0),2)
                d['Net Pay']=('%d'%net) if net==int(net) else ('%.2f'%net)
            except Exception:pass
        if str(d.get('Employee') or '').strip() and str(d.get('Month') or '').strip():
            key=(str(d['Employee']).strip().lower(),str(d['Month']).strip().lower())
            for r in c.execute("select id,d from r where m='pay'"):
                o=json.loads(r['d'])
                if r['id']!=rid and (str(o.get('Employee','')).strip().lower(),str(o.get('Month','')).strip().lower())==key:return 'Payroll for this employee and month already exists'
    return ''
def rate(ip,n,per=3600):
    t=time.time();L=[x for x in RL.get(ip,[]) if t-x<per]
    if len(L)>=n:RL[ip]=L;return False
    L.append(t);RL[ip]=L;return True
def pdepts():
    c=db();L=[json.loads(r['d']) for r in c.execute("select d from r where m='dept'")];c.close()
    return [x.get('Department Name') for x in L if x.get('Status','Active')!='Inactive' and x.get('Department Name')]
def mk():
    n='backup_'+time.strftime('%Y%m%d_%H%M%S')+'.zip'
    snap=D+'/qms_backup_snapshot.tmp'
    try:
        src=sqlite3.connect(D+'/qms.db');dst=sqlite3.connect(snap)
        src.backup(dst);dst.close();src.close()
        with zipfile.ZipFile(K+'/'+n,'w',zipfile.ZIP_DEFLATED) as z:
            for a,_,fs in os.walk(D):
                for f in fs:
                    if f=='qms.db' or f.endswith('.tmp'):continue
                    fp=os.path.join(a,f);z.write(fp,os.path.relpath(fp,D))
            z.write(snap,'qms.db')
    finally:
        try:os.remove(snap)
        except OSError:pass
    old=sorted(x for x in os.listdir(K) if x.endswith('.zip'))[:-30]
    for x in old:os.remove(K+'/'+x)
    return n
def loop():
    while True:
        time.sleep(6*3600)
        try:mk()
        except Exception:pass
from email.message import EmailMessage
HOST='0.0.0.0' if ('--lan' in sys.argv or CLOUD) else '127.0.0.1'  # Production: keep loopback; publish only through HTTPS reverse proxy
e=lambda x:hz.escape(str(x))
def mailcfg():
    c=db();v=json.loads(gs(c,'mail') or '{}');c.close();return v
def company():
    try:return json.load(open(W+'/config.json',encoding='utf-8')).get('company','QMS')
    except Exception:return 'QMS'
def rec_html(m,d):
    return '<div style="font-family:Segoe UI,Arial"><h3>%s - %s</h3><table cellpadding=6 border=1 style="border-collapse:collapse">%s</table><p>- QMS Team, %s</p></div>'%(e(company()),e(m.upper()),''.join('<tr><td><b>%s</b><td>%s'%(e(k),e(v)) for k,v in d.items() if k not in('id','_t')),e(company()))
def report_html():
    c=db();rows=[(r['m'],json.loads(r['d'])) for r in c.execute('select m,d from r')];c.close()
    today=time.strftime('%Y-%m-%d');d30=time.strftime('%Y-%m-%d',time.localtime(time.time()+30*86400));g=lambda m:[d for k,d in rows if k==m]
    ncr=[d for d in g('ncr') if d.get('Status')!='Closed'];capa=[d for d in g('capa') if d.get('Status')!='Closed']
    od=[d for d in capa if d.get('Due Date') and d['Due Date']<today];due=[d for d in g('eqp') if d.get('Next Due') and d['Next Due']<=d30];qc=g('qc')
    ps=round(100*sum(1 for d in qc if d.get('Result')=='Pass')/len(qc)) if qc else 0
    li=lambda t,L,f:'<h3>%s (%d)</h3><ul>%s</ul>'%(t,len(L),''.join('<li>%s</li>'%e(f(d)) for d in L[:15]))
    return '<div style="font-family:Segoe UI,Arial"><h2>%s - Quality Summary</h2><p>%s &nbsp; QC pass rate: <b>%d%%</b></p>'%(e(company()),today,ps)+li('Open NCR',ncr,lambda d:'%s - %s (%s)'%(d.get('NCR No',''),d.get('Project / Process',''),d.get('Status','')))+li('Open CAPA',capa,lambda d:'%s - %s (due %s)'%(d.get('CAPA No',''),d.get('Responsible',''),d.get('Due Date','')))+li('Overdue CAPA',od,lambda d:'%s due %s'%(d.get('CAPA No',''),d.get('Due Date','')))+li('Calibration due in 30 days',due,lambda d:'%s %s - %s'%(d.get('Equipment ID',''),d.get('Name',''),d.get('Next Due','')))+'<p>- QMS Team</p></div>'
def send(subj,body,to=None):
    if cloud.brevo_on():
        _c=db();_t=to or mailcfg().get('to') or gs(_c,'owner_email');_c.close()
        if not _t:raise Exception('No recipient: save the owner email first')
        return cloud.send_brevo(subj,body,_t,company())
    m=mailcfg()
    if not m.get('host') or not (to or m.get('to')):raise Exception('Email settings are incomplete (server and recipient needed)')
    g=EmailMessage();g['Subject']=subj;g['From']=m.get('from') or m.get('user');g['To']=to or m['to'];g.set_content('Please open this email in an HTML viewer.');g.add_alternative(body,subtype='html')
    port=int(m.get('port') or 587)
    if port==465:v=smtplib.SMTP_SSL(m['host'],port,context=ssl.create_default_context(),timeout=20)
    else:
        v=smtplib.SMTP(m['host'],port,timeout=20)
        if port!=25:v.starttls(context=ssl.create_default_context())
    if m.get('user'):v.login(m['user'],m.get('pw',''))
    v.send_message(g);v.quit()
# ===== v1.3.1 GATE: owner email login code + owner-approved onboarding + Firebase mirror =====
def _gate_migrate():
    c=db()
    cols=[r[1] for r in c.execute('pragma table_info(u)')]
    for col,ddl in(('email',"text default ''"),('status',"text default 'active'"),('ocode',"text default ''"),('oexp',"real default 0")):
        if col not in cols:c.execute('alter table u add column %s %s'%(col,ddl))
    c.commit();c.close()
_gate_migrate()
CH={}   # owner login challenges  {id:{code,exp,tries}}
EP={}   # owner email verification {code,email,exp}
def _otp():return '%06d'%secrets.randbelow(1000000)
def _hc(code):return hashlib.sha256(('skygate:'+str(code).strip()).encode()).hexdigest()
def gate_on():
    c=db();v=gs(c,'owner_email');c.close();return bool(v)
def _bg(fn):
    def run():
        try:fn()
        except Exception as ex:
            try:aud('system','mail failed','','',type(ex).__name__+': '+str(ex)[:120])
            except Exception:pass
    threading.Thread(target=run,daemon=True).start()
def _mail_html(title,line,code=None):
    cd='<p style="font-size:30px;letter-spacing:6px;font-weight:700;background:#eef4ff;padding:12px 18px;display:inline-block;border-radius:8px">%s</p>'%e(code) if code else ''
    return '<div style="font-family:Segoe UI,Arial"><h3>%s - %s</h3><p>%s</p>%s<p style="color:#667">If you did not expect this email, ignore it.</p></div>'%(e(company()),e(title),line,cd)
def direct_local(s):
    # direct connection from the server PC itself (no reverse proxy header) = recovery path
    return s.client_address[0] in('127.0.0.1','::1') and not s.headers.get('X-Real-IP') and not s.headers.get('X-Forwarded-For') and not s.headers.get('CF-Connecting-IP')
def owner_challenge(s):
    c=db();to=gs(c,'owner_email');c.close()
    if not to or os.environ.get('SKYLINE_DISABLE_EMAIL_OTP')=='1' or direct_local(s):return None
    for k in [k for k,v in CH.items() if v['exp']<time.time()]:CH.pop(k,None)
    cid=secrets.token_hex(12);code=_otp();CH[cid]={'h':_hc(code),'exp':time.time()+600,'tries':0}
    send('Owner login code',_mail_html('Owner login','Someone entered the correct owner password. Use this code to finish signing in (valid 10 minutes).',code),to)
    return cid
def approve_user(c,uid,by):
    r=c.execute('select email,name,status from u where uid=?',(uid,)).fetchone()
    if not r:return 'User not found'
    if not r['email']:return 'This login has no email address'
    code=_otp();c.execute("update u set status='approved',ocode=?,oexp=? where uid=?",(_hc(code),time.time()+172800,uid));c.commit()
    em=r['email'];nm=r['name']
    _bg(lambda:send('Your %s ERP activation code'%company(),_mail_html('Account approved','Hello %s, the owner approved your login <b>%s</b>. Use this code with your password at first sign-in (valid 48 hours).'%(e(nm),e(uid)),code),em))
    aud(by,'user approved','user',uid);return None

# ---- Firebase (Firestore, free Spark plan) mirror: stdlib only ----
import urllib.request,gzip
FBC=os.path.join(B,'firebase_config.json')
def _fbcfg():
    import fb_sync;return fb_sync.cfg(B)
def _fbreq(url,data=None,method='GET',tok=None):
    rq=urllib.request.Request(url,data=json.dumps(data).encode() if data is not None else None,method=method,headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+tok} if tok else {})})
    return json.loads(urllib.request.urlopen(rq,timeout=30).read().decode() or '{}')
def _fbtoken(cf):
    r=_fbreq('https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key='+cf['apiKey'],{'email':cf['syncEmail'],'password':cf['syncPassword'],'returnSecureToken':True},'POST');return r['idToken']
def fb_push():
    if CLOUD:
        try:cloud.mark_dirty(True);cloud.flush();return None
        except Exception as ex:return type(ex).__name__+' '+str(ex)[:100]
    cf=_fbcfg()
    if not cf:return 'Firebase not configured'
    import fb_sync
    tok=fb_sync.login(cf);fb_sync.push_db(cf,tok,D)
    c=db();last=gs(c,'fb_files_sig') or '';c.close()
    sig,st=fb_sync.push_files(cf,tok,D,last)
    c=db()
    if st in('ok','unchanged','no files'):ss(c,'fb_files_sig',sig)
    ss(c,'fb_last',time.strftime('%Y-%m-%d %H:%M:%S')+' OK (files: '+st+')');c.close();return None
def fb_status():
    cf=_fbcfg();c=db();l=gs(c,'fb_last');c.close();return {'configured':bool(cf),'last':(cloud.status()['last_ok'] if CLOUD else l) or '','cloud':cloud.status()}
def _fb_loop():
    time.sleep(60)
    while True:
        if _fbcfg():
            try:fb_push()
            except Exception as ex:
                try:c=db();ss(c,'fb_last',time.strftime('%Y-%m-%d %H:%M:%S')+' FAILED '+type(ex).__name__);c.close()
                except Exception:pass
        time.sleep(900)
if not CLOUD:threading.Thread(target=_fb_loop,daemon=True).start()
def inbox(n=15):
    import imaplib,email
    from email.header import decode_header,make_header
    m=mailcfg();h=(m.get('host') or '').lower()
    if not m.get('user') or not m.get('pw'):return {'e':'Save your email login in Email settings first.'}
    ih='imap.gmail.com' if ('gmail' in h or 'google' in h) else 'outlook.office365.com' if any(x in h for x in('office365','outlook','hotmail','live.com')) else ('imap.'+h[5:] if h.startswith('smtp.') else h)
    try:
        v=imaplib.IMAP4_SSL(ih,993,timeout=20);v.login(m['user'],m.get('pw',''));v.select('INBOX',readonly=True)
        t,d=v.search(None,'ALL');out=[]
        for i in d[0].split()[-n:][::-1]:
            t,x=v.fetch(i,'(FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])')
            g=email.message_from_bytes(x[0][1]);dc=lambda k:str(make_header(decode_header(g.get(k,''))))[:120]
            out.append({'from':dc('From'),'subject':dc('Subject'),'date':dc('Date'),'unread':b'\\Seen' not in x[0][0]})
        v.logout();return {'items':out,'host':ih}
    except Exception as e:return {'e':'Inbox login failed ('+type(e).__name__+'). Gmail needs an App Password; Microsoft 365 may block password sign-in.'}
def _try(f):
    try:f()
    except Exception:pass
def mailloop():
    last=''
    while True:
        time.sleep(60)
        m=mailcfg();n=time.strftime('%Y-%m-%d')
        if m.get('daily') and last!=n and int(time.strftime('%H'))==int(m.get('hour',9)):
            last=n;_try(lambda:send('Daily Quality Summary',report_html()))
def launch(u):
    import subprocess
    for x in(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe'):
        if os.path.exists(x):
            subprocess.Popen([x,'--app='+u,'--start-maximized','--force-device-scale-factor=1','--high-dpi-support=1','--user-data-dir='+B+'/.appprofile']);return
    webbrowser.open(u)
def cip(s):
    if CLOUD:return cloud.client_ip(s)
    # Behind the Caddy reverse proxy (--proxy) the real client IP comes from X-Real-IP set by Caddy.
    ip=s.client_address[0]
    if '--proxy' in sys.argv and ip=='127.0.0.1':ip=(s.headers.get('CF-Connecting-IP') or s.headers.get('X-Real-IP') or ip).strip()[:45]
    return ip
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,b,ct='application/json',code=200,x=None):
        s._sent=True
        if not isinstance(b,bytes):b=json.dumps(b).encode()
        s.send_response(code);s.send_header('Content-Type',ct);s.send_header('Content-Length',str(len(b)));s.send_header('X-Content-Type-Options','nosniff');s.send_header('Referrer-Policy','same-origin');s.send_header('X-Frame-Options','DENY');s.send_header('Cache-Control','no-store')
        if CLOUD:s.send_header('Strict-Transport-Security','max-age=31536000')
        for k,v in(x or{}).items():s.send_header(k,v)
        s.end_headers();s.wfile.write(b)
    def ok(s,q):return bool(who(s,q))
    def _wrap(s,f):
        s._sent=False
        try:f()
        except (BrokenPipeError,ConnectionResetError):return
        except (ValueError,KeyError,IndexError,TypeError):
            if not s._sent:s.out({'e':'Bad request'},code=400)
            return
        except FileNotFoundError:
            if not s._sent:s.out({'e':'Not found'},code=404)
            return
        except Exception as ex:
            if not s._sent:
                try:s.out({'e':'Server error: '+type(ex).__name__},code=500)
                except Exception:pass
            return
        if not s._sent:s.out({'e':'Not found'},code=404)
    def do_GET(s):s._wrap(s._get)
    def do_POST(s):
        _p0=U.urlparse(s.path).path
        if _p0 not in('/api/login','/api/ulogin','/api/login/verify','/api/setup/check'):cloud.mark_dirty(_p0 in('/api/up','/api/cpa/doc','/api/cpa/doc/delete','/api/photo','/api/del','/api/user','/api/restore'))   # before AND after, so a shutdown in between still saves it
        s._wrap(s._post);SL.bump();_pp=U.urlparse(s.path).path
        if _pp not in('/api/login','/api/ulogin','/api/login/verify','/api/setup/check'):cloud.mark_dirty(_pp in('/api/up','/api/cpa/doc','/api/cpa/doc/delete','/api/photo','/api/del','/api/user','/api/restore'))
    def _get(s):
        u=U.urlparse(s.path);q=U.parse_qs(u.query);p=u.path
        if not p.startswith('/api/'):
            if p.rstrip('/').lower() in('/portal','/customer','/customer-login','/supplier','/vendor','/customer.htm'):p='/customer.html'
            f=os.path.normpath(W+('/index.html' if p=='/' else U.unquote(p)))
            if not f.startswith(os.path.normpath(W)+os.sep) or not os.path.isfile(f):return s.out(NF_PAGE,'text/html; charset=utf-8',404)
            ct={'html':'text/html;charset=utf-8','jpg':'image/jpeg','png':'image/png','svg':'image/svg+xml','json':'application/json','css':'text/css','js':'text/javascript','ico':'image/x-icon','webp':'image/webp','gif':'image/gif','jpeg':'image/jpeg','woff2':'font/woff2','pdf':'application/pdf'}.get(f.rsplit('.',1)[-1],'application/octet-stream')
            return s.out(open(f,'rb').read(),ct)
        if p=='/api/need2fa':
            c=db();v=bool(gs(c,'totp'));c.close();return s.out({'on':v})
        if p=='/api/pubdepts':return s.out({'company':company(),'depts':pdepts()})
        if p=='/api/ping':return s.out({'ok':1,'v':8,'t':int(time.time())})
        if p.startswith('/api/setup/'):return SL.get(s,p,q)
        if p=='/api/qr.svg':
            data=(q.get('data') or [''])[0]
            if not rate('qr:'+cip(s),30) or not data.startswith(('http://','https://')) or len(data)>1800:return s.out({'e':'invalid QR data or rate limit'},code=400)
            qr=qrcode.QRCode(version=None,error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=1,border=3);qr.add_data(data);qr.make(fit=True)
            matrix=qr.get_matrix();n=len(matrix);parts=['<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 %d %d\" shape-rendering=\"crispEdges\"><rect width=\"100%%\" height=\"100%%\" fill=\"white\"/><path fill=\"#111827\" d=\"' % (n,n)]
            for y,row in enumerate(matrix):
                for x,v in enumerate(row):
                    if v:parts.append('M%d %dh1v1h-1z'%(x,y))
            parts.append('\"/></svg>');return s.out(''.join(parts).encode(),'image/svg+xml;charset=utf-8')
        if not s.ok(q):return s.out({'e':'auth'},code=401)
        _w0=who(s,q)
        if _w0['role']=='customer' and not PT.customer_allowed(p):return s.out({'e':'denied'},code=403)
        if p.startswith(('/api/cp/','/api/cpa/')) and PT.route(s,p,q,b'',_w0,False):return
        c=db()
        w=who(s,q);full=w['role'] in('owner','tv')
        if p=='/api/live':c.close();return SL.live(s,w,q)
        if p=='/api/live/snapshot':c.close();return SL.snapshot_http(s,w)
        if p=='/api/onboarding':c.close();return SL.onboarding_get(s,w)
        if p=='/api/dept/notifs':
            if w['role']=='tv':c.close();return s.out({'e':'denied'},code=403)
            dept_init(c);items=[dict(x) for x in c.execute('select * from dept_notifs where uid=? order by id desc limit 40',(w['uid'],))]
            unread=c.execute('select count(*) from dept_notifs where uid=? and is_read=0',(w['uid'],)).fetchone()[0];mx=c.execute('select coalesce(max(id),0) from dept_notifs where uid=?',(w['uid'],)).fetchone()[0]
            c.close();return s.out({'items':items,'unread':unread,'max_id':mx})
        if p=='/api/dept/file':
            dept_init(c)
            try:fid=int(q.get('id',['0'])[0])
            except ValueError:fid=0
            fr=c.execute('select * from dept_files where id=?',(fid,)).fetchone()
            ok=bool(fr) and w['role'] in ('owner','hr','emp','dept_owner') and (w['role']=='owner' or fr['dept']==w.get('dept',''))
            c.close()
            if not ok:return s.out({'e':'denied'},code=403)
            fp=F+'/'+safe_file(fr['stored'])
            if not os.path.isfile(fp):return s.out({'e':'File missing on server'},code=404)
            img=fr['name'].lower().endswith(('.jpg','.jpeg','.png','.webp','.gif'))
            ct={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gif':'image/gif'}.get(os.path.splitext(fr['name'].lower())[1],'application/octet-stream')
            return s.out(open(fp,'rb').read(),ct,x={'Content-Disposition':("inline" if img else "attachment")+"; filename*=UTF-8''"+U.quote(fr['name'])})
        if p=='/api/dept/workspace':
            dept_init(c);depts=pdepts();role=w['role']
            if role=='tv':c.close();return s.out({'e':'denied'},code=403)
            if role in ('owner','hr'):
                overview=[dept_summary(c,d) for d in depts]
                own=w.get('dept','HR') if role=='hr' else ''
                payload={'me':w,'departments':depts,'overview':overview,'can_create_department':role in ('owner','hr'),'owner_view':role=='owner'}
                payload['requests']=attach_rsvp(c,[dict(x) for x in c.execute("select id,dept,target,title,meeting_type,meeting_date,meeting_time,approval_status,created_by from dept_meetings where (target!='' or id in (select mid from meeting_rsvp)) and is_demo=0 order by id desc limit 40")])
                if role=='owner':
                    payload['md']={'work':[dict(x) for x in c.execute('select * from md_work order by (status in (\'Done\',\'Decided\',\'Cancelled\')) asc,id desc limit 300')],'targets':[dict(x) for x in c.execute('select * from md_targets order by id desc limit 100')],'reviews':[dict(x) for x in c.execute('select * from md_reviews order by id desc limit 60')],'reports':[dict(x) for x in c.execute("select id,dept,kind,title,created_by,created_at,status from dept_items where is_demo=0 and kind in ('daily_report','weekly_report','production_log','safety_inspection') order by id desc limit 15")]}
                if role=='hr':payload['md_work']=[dict(x) for x in c.execute("select * from md_work where kind in ('task','followup','decision') and (dept in (?,'All') or assignee=?) order by (status in ('Done','Decided','Cancelled')) asc,id desc limit 60",(own,w['uid']))]
                if role=='owner':payload['owner_requests']=attach_rsvp(c,[dict(x) for x in c.execute("select * from dept_meetings where (target='Owner' or id in (select mid from meeting_rsvp where dept='Owner')) and is_demo=0 order by (approval_status='Pending') desc,id desc limit 40")])
                if role=='hr':
                    payload['items']=[dict(x) for x in c.execute('select * from dept_items where dept=? order by created_at desc limit 100',(own,))]
                    payload['notes']=[dict(x) for x in c.execute('select * from dept_notes where dept=? order by pinned desc,id desc',(own,))]
                    payload['meetings']=attach_rsvp(c,[dict(x) for x in c.execute('select * from dept_meetings where dept=? or (target=? and is_demo=0) or id in (select mid from meeting_rsvp where dept=?) order by meeting_date desc,id desc limit 50',(own,own,own))])
                if role=='hr':payload['files']=dept_files_map(c,[x['id'] for x in payload.get('items',[])])
                c.close();return s.out(payload)
            dept=w.get('dept','')
            if not dept or dept not in depts:c.close();return s.out({'e':'Your login is not assigned to an active department'},code=403)
            items=[dict(x) for x in c.execute('select * from dept_items where dept=? order by is_demo asc,created_at desc,id desc limit 200',(dept,))]
            notes=[dict(x) for x in c.execute('select * from dept_notes where dept=? order by pinned desc,id desc limit 100',(dept,))]
            meetings=attach_rsvp(c,[dict(x) for x in c.execute('select * from dept_meetings where dept=? or (target=? and is_demo=0) or id in (select mid from meeting_rsvp where dept=?) order by meeting_date desc,id desc limit 100',(dept,dept,dept))])
            mdw=[dict(x) for x in c.execute("select * from md_work where (dept in (?,'All') or assignee=?) order by (status in ('Done','Decided','Cancelled')) asc,id desc limit 60",(dept,w['uid']))]
            payload={'me':w,'department':dept,'departments':depts,'summary':dept_summary(c,dept),'items':items,'notes':notes,'meetings':meetings,'can_approve':role=='dept_owner','can_create_department':False,'md_work':mdw,'files':dept_files_map(c,[x['id'] for x in items])}
            c.close();return s.out(payload)
        if p=='/api/dept/overview':
            if w['role'] not in ('owner','hr'):c.close();return s.out({'e':'Owner/HR permission required'},code=403)
            depts=pdepts();out=[dept_summary(c,d) for d in depts];c.close();return s.out({'departments':depts,'overview':out})
        if p.startswith('/api/chat/'):
            if w['role'] not in CHAT_ROLES:c.close();return s.out({'e':'Staff login required'},code=403)
            dept_init(c);me=w['uid']
            if p=='/api/chat/people':
                L=[x for x in chat_people(c) if x['uid']!=me];c.close();return s.out(L)
            if p=='/api/chat/threads':
                ths=['all']+(['dept:'+d for d in pdepts()] if w['role']=='owner' else (['dept:'+w['dept']] if w.get('dept') else []))
                for r in c.execute("select distinct th from chat_msgs where th like 'dm:%'"):
                    if chat_can(w,r['th']):ths.append(r['th'])
                names={x['uid']:x for x in chat_people(c)};out=[];tot=0
                for th in ths:
                    last=c.execute('select id,body,from_name,created_at from chat_msgs where th=? order by id desc limit 1',(th,)).fetchone()
                    rd=c.execute('select last_id from chat_reads where uid=? and th=?',(me,th)).fetchone();rd=rd['last_id'] if rd else 0
                    un=c.execute('select count(*) from chat_msgs where th=? and id>? and from_uid<>?',(th,rd,me)).fetchone()[0];tot+=un
                    t={'th':th,'kind':th.split(':')[0],'label':chat_label(th,w),'unread':un,'last':dict(last) if last else None}
                    if th.startswith('dm:'):
                        o=[x for x in th[3:].split('|') if x!=me];o=o[0] if o else me;t['with']=o;t['label']=names.get(o,{}).get('name',o);t['sub']=names.get(o,{}).get('dept','')
                    out.append(t)
                c.close();return s.out({'threads':out,'unread':tot})
            if p=='/api/chat/msgs':
                th=q.get('th',[''])[0]
                if not chat_can(w,th):c.close();return s.out({'e':'No access to this conversation'},code=403)
                try:after=int(q.get('after',['0'])[0])
                except Exception:after=0
                if after>0:rows=[dict(x) for x in c.execute('select id,from_uid,from_name,from_dept,body,created_at from chat_msgs where th=? and id>? order by id limit 200',(th,after))]
                else:rows=[dict(x) for x in c.execute('select id,from_uid,from_name,from_dept,body,created_at from (select * from chat_msgs where th=? order by id desc limit 100) order by id',(th,))]
                if q.get('open',['0'])[0]=='1' and rows:
                    c.execute('insert into chat_reads(uid,th,last_id) values(?,?,?) on conflict(uid,th) do update set last_id=max(last_id,excluded.last_id)',(me,th,rows[-1]['id']));c.commit()
                c.close();return s.out({'msgs':rows})
            c.close();return s.out({'e':'Unknown chat request'},code=404)
        if p=='/api/dept/users':
            if w['role'] not in ('owner','hr'):c.close();return s.out({'e':'Owner/HR permission required'},code=403)
            rows=[dict(x) for x in c.execute("select uid,name,dept,role,coalesce(status,'active') as status from u where role in ('dept_owner','emp','hr') order by dept,role,uid")];c.close();return s.out(rows)
        if p in('/api/erp/data','/api/erp/gst'):
            if w['role']!='owner':c.close();return s.out({'e':'Owner permission required'},code=403)
            try:
                if p=='/api/erp/data': out=erp_core.snapshot(c)
                else:
                    start=q.get('from',[''])[0];end=q.get('to',[''])[0]
                    out=erp_core.gst_summary(c,start,end)
                c.close();return s.out(out)
            except Exception as ex:
                c.close();return s.out({'e':str(ex)},code=400)
        if p=='/api/my/notes':
            if w['role']=='tv':c.close();return s.out({'e':'denied'},code=403)
            dept_init(c);L=[dict(x) for x in c.execute('select id,note,color,pinned,created_at from my_notes where uid=? order by pinned desc,id desc limit 100',(w['uid'],))];c.close();return s.out({'notes':L})
        if p=='/api/my/greet':
            if w['role']=='tv':c.close();return s.out({'e':'denied'},code=403)
            dept_init(c);day=time.strftime('%Y-%m-%d');first=c.execute('select 1 from daily_greet where uid=? and day=?',(w['uid'],day)).fetchone() is None
            c.close();return s.out({'first':first,'day':day})
        if p=='/api/me':c.close();return s.out(w)
        if p=='/api/users' and w['role'] in('owner','hr'):
            L=[dict(r) for r in c.execute("select uid,name,dept,role from u where role!='customer' order by dept,uid")];c.close();return s.out(L)
        if p=='/api/all':
            if w['role']=='tv':c.close();return s.out({'e':'TV accounts can only view the TV display'},code=403)
            o={};fl={};ids=set()
            for r in c.execute('select * from r order by id desc'):
                d=json.loads(r['d']);m=r['m']
                if not can_read_module(w,m):continue
                if vis(w,d) or m=='dept' or (m=='cust' and QA.search(w['dept'])) or (m in('emp','att','lve') and is_hr(w)) or (m=='pay' and (is_hr(w) or is_acc(w))):ids.add(r['id']);o.setdefault(m,[]).append(dict(d,id=r['id'],_t=r['t']))
            for r in c.execute('select * from f'):
                if r['r'] in ids:fl.setdefault(r['r'],[]).append({'id':r['id'],'n':r['n']})
            c.close();return s.out({'d':o,'f':fl})
        if p=='/api/photo':
            pu=safe_file(q.get('u',[''])[0])
            if pu!=w['uid'] and w['role'] not in('owner','hr'):c.close();return s.out({'e':'denied'},code=403)
            c.close();f=PH+'/'+pu+'.jpg'
            return s.out(open(f,'rb').read(),'image/jpeg',x={'Cache-Control':'no-cache'}) if os.path.isfile(f) else s.out(b'404','text/plain',404)
        if p=='/api/file':
            r=c.execute('select * from f where id=?',(q['id'][0],)).fetchone()
            if r and w['role']!='owner':
                if w['role']=='tv':r=None
            if r and w['role']!='owner':
                rr=c.execute('select d from r where id=?',(r['r'],)).fetchone()
                if not rr or not vis(w,json.loads(rr['d'])):r=None
            c.close()
            if not r:return s.out({'e':'denied'},code=403)
            return s.out(open(F+'/'+safe_file(r['s']),'rb').read(),'application/octet-stream',x={'Content-Disposition':"attachment; filename*=UTF-8''"+U.quote(r['n'])})
        if p=='/api/tv' and w['role'] in('tv','owner'):
            o={}
            for r in c.execute('select * from r order by id desc'):
                if r['m'] not in TVM:continue
                d=json.loads(r['d'])
                if r['m']=='cust':d={k:v for k,v in d.items() if k in('Rating','Type','Status','Date','Department')}
                o.setdefault(r['m'],[]).append(dict(d,id=r['id'],_t=r['t']))
            c.close();return s.out({'d':o,'f':{}})
        if p=='/api/audit' and w['role']=='owner':
            L=[dict(r) for r in c.execute('select ts,uid,act,m,rid,info from a order by id desc limit 1000')];c.close();return s.out(L)
        if w['role']!='owner' and not(w['role']=='tv' and p=='/api/slides'):c.close();return s.out({'e':'denied'},code=403)
        if p=='/api/slides':
            v=gs(c,'slides');c.close();return s.out(json.loads(v or '{}'))
        if p=='/api/mailcfg':
            c.close();v=mailcfg();v['haspw']=bool(v.pop('pw',''));return s.out(v)
        if p=='/api/inbox':
            c.close();return s.out(inbox())
        if p=='/api/all':
            o={};fl={}
            for r in c.execute('select * from r order by id desc'):o.setdefault(r['m'],[]).append(dict(json.loads(r['d']),id=r['id'],_t=r['t']))
            for r in c.execute('select * from f'):fl.setdefault(r['r'],[]).append({'id':r['id'],'n':r['n']})
            c.close();return s.out({'d':o,'f':fl})
        if p=='/api/file':
            r=c.execute('select * from f where id=?',(q['id'][0],)).fetchone();c.close()
            return s.out(open(F+'/'+safe_file(r['s']),'rb').read(),'application/octet-stream',x={'Content-Disposition':"attachment; filename*=UTF-8''"+U.quote(r['n'])})
        if p=='/api/dl':
            n=os.path.basename(q['n'][0]);c.close()
            if not os.path.isfile(K+'/'+n):return s.out({'e':'Backup not found'},code=404)
            return s.out(open(K+'/'+n,'rb').read(),'application/zip',x={'Content-Disposition':'attachment; filename='+n})
    def _post(s):
        u=U.urlparse(s.path);q=U.parse_qs(u.query);p=u.path
        try:ln=int(s.headers.get('Content-Length',0))
        except ValueError:ln=0
        if ln<0 or ln>42*1024*1024:return s.out({'e':'Request too large'},code=413)
        b=s.rfile.read(ln)
        c=db()
        if p=='/api/setup/owner':c.close();return SL.signup(s,b)
        if p=='/api/setup/check':c.close();return SL.check(s,b)
        if p=='/api/pubfb':
            c.close()
            try:j=json.loads(b)
            except Exception:return s.out({'e':1},code=400)
            dp=str(j.get('dept',''))[:60]
            if dp not in pdepts() or not rate('fb:'+cip(s),10):return s.out({'e':'invalid department or too many requests'},code=400)
            try:rt=max(1,min(5,int(j.get('rating',5))))
            except Exception:rt=5
            nm=(str(j.get('name',''))[:80] or 'Customer')+((' / '+str(j.get('mobile',''))[:20]) if j.get('mobile') else '')
            d={'Customer':nm,'Date':time.strftime('%Y-%m-%d'),'Type':j.get('type') if j.get('type') in('Feedback','Complaint','Appreciation') else 'Feedback','Rating':str(rt),'Details':str(j.get('details',''))[:1500],'Area':str(j.get('area','Overall'))[:40],'Status':'Open','Department':dp,'_dept':dp,'_pub':1,'Email':str(j.get('email',''))[:80]}
            c=db();c.execute('insert into r(m,d,t) values(?,?,?)',('cust',json.dumps(d,ensure_ascii=False),time.strftime('%Y-%m-%d %H:%M')));c.commit();c.close()
            if rt<=2 or str(d['Type'])=='Complaint':threading.Thread(target=lambda:_try(lambda:send('Customer %s: %s (%d/5)'%(d['Type'],dp,rt),'<div style="font-family:Segoe UI,Arial"><h3>%s - %s</h3><p><b>Rating:</b> %d/5 &middot; %s</p><p>%s</p><p><b>From:</b> %s %s</p></div>'%(hz.escape(str(d['Type'])),hz.escape(dp),rt,hz.escape(d['Area']),hz.escape(d['Details']),hz.escape(nm),hz.escape(d['Email'])))),daemon=True).start()
            return s.out({'ok':1})
        if p=='/api/ulogin':
            j=json.loads(b);u=c.execute('select * from u where uid=?',(str(j.get('i','')).strip().lower(),)).fetchone();c.close();ip=cip(s)
            if locked(ip):return s.out({'e':'locked'},code=429)
            if u and pw_check(u['pw'],j.get('p','')):
                st=u['status'] if 'status' in u.keys() and u['status'] else 'active'
                if st=='pending':return s.out({'e':'pending','m':'Waiting for owner approval. You will get a code by email after the owner approves.'},code=403)
                if st=='rejected':return s.out({'e':'rejected','m':'This login was not approved by the owner.'},code=403)
                if st=='approved':
                    if not (u['oexp']>time.time() and hmac.compare_digest(u['ocode'] or '',_hc(j.get('o','')))):
                        failed(ip,8);aud(u['uid'],'activation code failed','','',ip);return s.out({'e':'code','m':'Enter the 6-digit code that was emailed to you after owner approval.'},code=401)
                    c3=db();c3.execute("update u set status='active',ocode='',oexp=0 where uid=?",(u['uid'],));c3.commit();c3.close();aud(u['uid'],'account activated','','',ip)
                if not u['pw'].startswith('pbkdf2$'):
                    c2=db();c2.execute('update u set pw=? where uid=?',(pw_hash(j.get('p','')),u['uid']));c2.commit();c2.close()
                cleared(ip);t=secrets.token_hex(16);UT[t]={'uid':u['uid'],'name':u['name'],'dept':u['dept'],'role':u['role'],'x':time.time()+43200};aud(u['uid'],'login','','',ip);return s.out({'t':t})
            failed(ip,8);aud(str(j.get('i',''))[:40],'login failed','','',ip)
            return s.out({'e':1},code=401)
        if p=='/api/login/verify':
            j=json.loads(b);c.close();ip=cip(s)
            if locked(ip):return s.out({'e':'locked'},code=429)
            v=CH.get(str(j.get('c','')))
            if v and v['exp']>time.time() and v['tries']<5 and hmac.compare_digest(v['h'],_hc(j.get('code',''))):
                CH.pop(j['c'],None);cleared(ip);t=secrets.token_hex(16);T.add(t);TX[t]=time.time()+43200;aud('owner','login (email code)','','',ip);return s.out({'t':t})
            if v:v['tries']+=1
            failed(ip,5);aud('owner','login code failed','','',ip);return s.out({'e':1},code=401)
        if p=='/api/login':
            j=json.loads(b);r=gs(c,'pw');sec=gs(c,'totp');c.close();ip=cip(s)
            if locked(ip):return s.out({'e':'locked'},code=429)
            if pw_check(r,j.get('p','')) and (not sec or vt(sec,j.get('o',''))):
                if not r.startswith('pbkdf2$'):
                    c2=db();ss(c2,'pw',pw_hash(j.get('p','')));c2.close()
                try:cid=owner_challenge(s)
                except Exception as ex:
                    aud('owner','login code mail failed','','',type(ex).__name__);return s.out({'e':'mail','m':'Could not send the email code. Check Email settings, or sign in on the server PC.'},code=503)
                if cid:
                    cleared(ip);aud('owner','login code sent','','',ip);return s.out({'need':'email','c':cid})
                cleared(ip);t=secrets.token_hex(16);T.add(t);TX[t]=time.time()+43200;aud('owner','login','','',ip);return s.out({'t':t})
            failed(ip,5);aud('owner','login failed','','',ip)
            return s.out({'e':1},code=401)
        if not s.ok(q):c.close();return s.out({'e':'auth'},code=401)
        w=who(s,q);rl=w['role']
        if rl=='customer' and not PT.customer_allowed(p):c.close();return s.out({'e':'denied'},code=403)
        if p.startswith(('/api/cp/','/api/cpa/')):
            c.close()
            if PT.route(s,p,q,b,w,True):return
            return s.out({'e':'Not found'},code=404)
        if p=='/api/onboarding':c.close();return SL.onboarding_post(s,w,b)
        if p=='/api/my/greet/done':
            if rl=='tv':c.close();return s.out({'e':'denied'},code=403)
            dept_init(c);c.execute('insert or ignore into daily_greet(uid,day) values(?,?)',(w['uid'],time.strftime('%Y-%m-%d')))
            c.execute("delete from daily_greet where day<date('now','-60 day')");c.commit();c.close();return s.out({'ok':1})
        if p in('/api/my/note','/api/my/note/delete'):
            if rl=='tv':c.close();return s.out({'e':'denied'},code=403)
            try:j=json.loads(b or b'{}')
            except Exception:c.close();return s.out({'e':'Invalid JSON'},code=400)
            dept_init(c);uid=w['uid']
            if p=='/api/my/note/delete':
                try:nid=int(j.get('id',0))
                except Exception:nid=0
                n=c.execute('delete from my_notes where id=? and uid=?',(nid,uid)).rowcount;c.commit();c.close()
                return s.out({'ok':1}) if n else s.out({'e':'Note not found'},code=404)
            note=str(j.get('note','')).strip();color=j.get('color','yellow')
            if not note or len(note)>1000 or color not in('yellow','blue','green','pink'):c.close();return s.out({'e':'Personal note must be 1-1000 characters'},code=400)
            if j.get('id'):
                try:nid=int(j['id'])
                except Exception:nid=0
                n=c.execute('update my_notes set note=?,color=?,pinned=? where id=? and uid=?',(note,color,1 if j.get('pinned') else 0,nid,uid)).rowcount;c.commit();c.close()
                return s.out({'ok':1,'id':nid}) if n else s.out({'e':'Note not found'},code=404)
            if c.execute('select count(*) from my_notes where uid=?',(uid,)).fetchone()[0]>=200:c.close();return s.out({'e':'Personal pad is full (200 notes). Delete old notes first.'},code=400)
            cur=c.execute('insert into my_notes(uid,note,color,pinned) values(?,?,?,?)',(uid,note,color,1 if j.get('pinned') else 0));c.commit();nid=cur.lastrowid;c.close()
            return s.out({'ok':1,'id':nid})
        if p.startswith('/api/chat/'):
            if w['role'] not in CHAT_ROLES:c.close();return s.out({'e':'Staff login required'},code=403)
            try:j=json.loads(b or b'{}')
            except Exception:c.close();return s.out({'e':'Invalid JSON'},code=400)
            dept_init(c);me=w['uid']
            if p=='/api/chat/send':
                th=str(j.get('th','')).strip();body=str(j.get('body','')).strip()
                if not body or len(body)>1000:c.close();return s.out({'e':'Message must be 1-1000 characters'},code=400)
                if not chat_can(w,th):c.close();return s.out({'e':'No access to this conversation'},code=403)
                if th.startswith('dm:'):
                    o=[x for x in th[3:].split('|') if x!=me]
                    if not o or o[0] not in [x['uid'] for x in chat_people(c)]:c.close();return s.out({'e':'Person not found'},code=404)
                if c.execute("select count(*) from chat_msgs where from_uid=? and created_at>datetime('now','-10 seconds')",(me,)).fetchone()[0]>=15:c.close();return s.out({'e':'Too many messages. Wait a few seconds.'},code=429)
                cur=c.execute('insert into chat_msgs(th,from_uid,from_name,from_dept,body) values(?,?,?,?,?)',(th,me,w.get('name',me),w.get('dept',''),body));mid=cur.lastrowid
                c.execute('insert into chat_reads(uid,th,last_id) values(?,?,?) on conflict(uid,th) do update set last_id=max(last_id,excluded.last_id)',(me,th,mid))
                lab=w.get('name',me)+('' if th.startswith('dm:') else ' · '+chat_label(th,w))
                notify_users(c,chat_members(c,th,me),'Message from '+lab,body[:200],'chat',mid,skip=me)
                c.commit();c.close();return s.out({'ok':1,'id':mid})
            if p=='/api/chat/read':
                th=str(j.get('th','')).strip()
                if not chat_can(w,th):c.close();return s.out({'e':'No access to this conversation'},code=403)
                m=c.execute('select coalesce(max(id),0) from chat_msgs where th=?',(th,)).fetchone()[0]
                c.execute('insert into chat_reads(uid,th,last_id) values(?,?,?) on conflict(uid,th) do update set last_id=max(last_id,excluded.last_id)',(me,th,m));c.commit();c.close();return s.out({'ok':1})
            c.close();return s.out({'e':'Unknown chat request'},code=404)
        if p in('/api/dept/file','/api/dept/file/delete'):
            role=w['role'];uid=w['uid'];dept=w.get('dept','')
            if role not in ('emp','dept_owner','hr'):c.close();return s.out({'e':'Department login required'},code=403)
            dept_init(c)
            if p=='/api/dept/file/delete':
                try:fid=int(json.loads(b or b'{}').get('id',0))
                except Exception:c.close();return s.out({'e':'Invalid request'},code=400)
                fr=c.execute('select * from dept_files where id=?',(fid,)).fetchone()
                if not fr or fr['dept']!=dept or (role=='emp' and fr['created_by']!=uid):c.close();return s.out({'e':'File not found or not allowed'},code=403)
                c.execute('delete from dept_files where id=?',(fid,));c.commit();c.close()
                try:os.remove(F+'/'+safe_file(fr['stored']))
                except OSError:pass
                aud(uid,'department file delete','dept_files',fid,fr['name']);return s.out({'ok':1})
            try:iid=int(q.get('item',['0'])[0])
            except ValueError:iid=0
            row=c.execute('select dept from dept_items where id=?',(iid,)).fetchone()
            if not row or row['dept']!=dept:c.close();return s.out({'e':'Work item not found in your department'},code=404)
            nm=safe_file(q.get('n',['file'])[0]).strip()[:120] or 'file'
            if nm.lower().endswith(DEPT_FILE_BAD):c.close();return s.out({'e':'This file type is not allowed'},code=400)
            if not b or len(b)>25*1024*1024:c.close();return s.out({'e':'File must be between 1 byte and 25 MB'},code=413)
            if c.execute('select count(*) from dept_files where item_id=?',(iid,)).fetchone()[0]>=20:c.close();return s.out({'e':'Maximum 20 files per work item'},code=400)
            sn='dept_'+secrets.token_hex(8)+'_'+re.sub(r'[^A-Za-z0-9._-]','_',nm)
            open(F+'/'+sn,'wb').write(b)
            cur=c.execute('insert into dept_files(item_id,dept,name,stored,mime,size,created_by) values(?,?,?,?,?,?,?)',(iid,dept,nm,sn,str(q.get('t',[''])[0])[:60],len(b),uid))
            c.commit();c.close();aud(uid,'department file upload','dept_files',cur.lastrowid,nm);return s.out({'ok':1,'id':cur.lastrowid})
        if p.startswith('/api/dept/'):
            try:j=json.loads(b or b'{}')
            except Exception:c.close();return s.out({'e':'Invalid JSON'},code=400)
            role=w['role'];uid=w['uid'];dept=w.get('dept','')
            if p=='/api/dept/department':
                if role not in ('owner','hr'):c.close();return s.out({'e':'Only Owner or HR can create departments'},code=403)
                name=str(j.get('name','')).strip();head=str(j.get('head','')).strip()
                if not name or len(name)>60 or any(ch in name for ch in '\\<>'):
                    c.close();return s.out({'e':'Enter a valid department name (1-60 characters)'},code=400)
                if any(x.casefold()==name.casefold() for x in pdepts()):c.close();return s.out({'e':'Department already exists'},code=409)
                if head:
                    hrow=c.execute('select uid,dept,role from u where uid=?',(head.lower(),)).fetchone()
                    if not hrow or hrow['dept'].casefold()!=name.casefold() or hrow['role']!='dept_owner':c.close();return s.out({'e':'Department head must be a Department Owner login assigned to this department'},code=400)
                c.execute('insert into r(m,d,t) values(?,?,?)',('dept',json.dumps({'Department Name':name,'Head':head,'Phone':'','Status':'Active'},ensure_ascii=False),time.strftime('%Y-%m-%d %H:%M')))
                today=time.strftime('%Y-%m-%d')
                if DEMO_ON: c.execute("insert into dept_items(dept,kind,title,details,due_date,priority,status,approval_status,created_by,is_demo) values(?,?,?,?,?,?,?,?,?,1)",(name,'daily_report','DEMO SAMPLE · Daily team report','Replace this sample with the department’s real daily report.',today,'Normal','Open','Not Required','DEMO SAMPLE'))
                if DEMO_ON: c.execute("insert into dept_items(dept,kind,title,details,due_date,priority,status,approval_status,created_by,is_demo) values(?,?,?,?,?,?,?,?,?,1)",(name,'weekly_report','DEMO SAMPLE · Weekly team review','Review KPIs, open actions, risks and support required.',today,'Normal','Open','Not Required','DEMO SAMPLE'))
                if DEMO_ON: c.execute('insert into dept_notes(dept,note,color,pinned,created_by) values(?,?,?,?,?)',(name,'DEMO NOTE · Replace this sample with a real reminder.','yellow',1,'DEMO SAMPLE'))
                if DEMO_ON: c.execute('insert into dept_meetings(dept,meeting_type,title,meeting_date,meeting_time,agenda,status,approval_status,created_by,is_demo) values(?,?,?,?,?,?,?,?,?,1)',(name,'Weekly','DEMO SAMPLE · Weekly department review',today,'10:00','Review KPIs, open actions, risks and support required.','Scheduled','Not Required','DEMO SAMPLE'))
                c.commit();c.close();aud(uid,'department create','dept','',name);return s.out({'ok':1,'department':name})
            if p=='/api/dept/item':
                if role not in ('emp','dept_owner','hr'):c.close();return s.out({'e':'Department login required'},code=403)
                if not dept or dept not in pdepts():c.close();return s.out({'e':'No active department assigned'},code=403)
                kind=str(j.get('kind','task'));title=str(j.get('title','')).strip();details=str(j.get('details','')).strip()
                if kind not in DEPT_KINDS or not title or len(title)>140 or len(details)>3000:c.close();return s.out({'e':'Choose a valid work type and title; details max 3000 characters'},code=400)
                priority=j.get('priority','Normal');status='Open';due=str(j.get('due_date',''))[:10]
                if priority not in DEPT_PRIORITIES:c.close();return s.out({'e':'Invalid priority'},code=400)
                if due:
                    try:time.strptime(due,'%Y-%m-%d')
                    except ValueError:c.close();return s.out({'e':'Due date must be YYYY-MM-DD'},code=400)
                approval='Pending' if bool(j.get('requires_approval')) else 'Not Required'
                assignee=str(j.get('assignee',''))[:80]
                cur=c.execute('insert into dept_items(dept,kind,title,details,assignee,due_date,priority,status,approval_status,created_by) values(?,?,?,?,?,?,?,?,?,?)',(dept,kind,title,details,assignee,due,priority,status,approval,uid))
                iid=cur.lastrowid
                if approval=='Pending':notify_users(c,approvers_for(c,dept),'Approval needed: '+title,dept+' · requested by '+uid,'approval',iid,skip=uid)
                c.commit();c.close();aud(uid,'department item create','dept_items',iid,kind+' · '+title);return s.out({'ok':1,'id':iid})
            if p=='/api/dept/item/update':
                if role not in ('emp','dept_owner','hr'):c.close();return s.out({'e':'Department login required'},code=403)
                iid=int(j.get('id',0));row=c.execute('select * from dept_items where id=?',(iid,)).fetchone()
                if not row or row['dept']!=dept or row['is_demo']:c.close();return s.out({'e':'Item not found or read-only demo item'},code=404)
                status=j.get('status',row['status'])
                if status not in DEPT_STATUSES:c.close();return s.out({'e':'Invalid status'},code=400)
                if role=='emp' and row['created_by']!=uid and row['assignee']!=uid:c.close();return s.out({'e':'Only creator or assignee can update this item'},code=403)
                c.execute('update dept_items set status=?,updated_at=CURRENT_TIMESTAMP where id=?',(status,iid));c.commit();c.close();aud(uid,'department item update','dept_items',iid,status);return s.out({'ok':1})
            if p=='/api/dept/approve':
                if role!='dept_owner':c.close();return s.out({'e':'Only this department owner can approve'},code=403)
                iid=int(j.get('id',0));decision=j.get('decision');note=str(j.get('note',''))[:500]
                if decision not in ('Approved','Rejected'):c.close();return s.out({'e':'Decision must be Approved or Rejected'},code=400)
                row=c.execute('select * from dept_items where id=?',(iid,)).fetchone()
                if not row or row['dept']!=dept or row['is_demo'] or row['approval_status']!='Pending':c.close();return s.out({'e':'Pending approval not found'},code=404)
                if row['created_by']==uid:c.close();return s.out({'e':'Self-approval is not allowed'},code=403)
                c.execute('update dept_items set approval_status=?,approval_note=?,updated_at=CURRENT_TIMESTAMP where id=?',(decision,note,iid))
                notify_users(c,[row['created_by']],decision+': '+row['title'],'Decision by '+uid+(' · '+note if note else ''),'approval_result',iid)
                c.commit();c.close();aud(uid,'department '+decision.lower(),'dept_items',iid,note);return s.out({'ok':1})
            if p=='/api/dept/note':
                if role not in ('emp','dept_owner','hr'):c.close();return s.out({'e':'Department login required'},code=403)
                note=str(j.get('note','')).strip();color=j.get('color','yellow')
                if not note or len(note)>700 or color not in ('yellow','blue','green','pink'):c.close();return s.out({'e':'Sticky note must be 1-700 characters'},code=400)
                cur=c.execute('insert into dept_notes(dept,note,color,pinned,created_by) values(?,?,?,?,?)',(dept,note,color,1 if j.get('pinned') else 0,uid));c.commit();nid=cur.lastrowid;c.close();aud(uid,'sticky note create','dept_notes',nid,note[:120]);return s.out({'ok':1,'id':nid})
            if p=='/api/dept/note/delete':
                if role not in ('emp','dept_owner','hr'):c.close();return s.out({'e':'Department login required'},code=403)
                nid=int(j.get('id',0));row=c.execute('select * from dept_notes where id=?',(nid,)).fetchone()
                if not row or row['dept']!=dept or (role=='emp' and row['created_by']!=uid):c.close();return s.out({'e':'Note not found'},code=404)
                c.execute('delete from dept_notes where id=?',(nid,));c.commit();c.close();return s.out({'ok':1})
            if p=='/api/dept/meeting':
                if role not in ('emp','dept_owner','hr','owner'):c.close();return s.out({'e':'Department login required'},code=403)
                title=str(j.get('title','')).strip();date=str(j.get('date',''))[:10];mt=j.get('meeting_type','Weekly')
                if not title or len(title)>140 or mt not in ('Daily','Weekly','Monthly','Review','Toolbox'):
                    c.close();return s.out({'e':'Enter meeting title and valid meeting type'},code=400)
                try:time.strptime(date,'%Y-%m-%d')
                except ValueError:c.close();return s.out({'e':'Meeting date must be YYYY-MM-DD'},code=400)
                tl=j.get('targets');tl=[str(x).strip() for x in tl] if isinstance(tl,list) else []
                if not tl and str(j.get('target','')).strip():tl=[str(j.get('target')).strip()]
                tl=list(dict.fromkeys(x for x in tl if x))[:30]
                if role=='owner':
                    origin='Owner'
                    if not tl or any(x=='Owner' or x not in pdepts() for x in tl):c.close();return s.out({'e':'Choose the department(s) you want to call'},code=400)
                else:
                    origin=dept
                    if not dept or dept not in pdepts():c.close();return s.out({'e':'No active department assigned'},code=403)
                    tl=[x for x in tl if x!=dept]
                    if any(x!='Owner' and x not in pdepts() for x in tl):c.close();return s.out({'e':'Unknown target department'},code=400)
                target=tl[0] if len(tl)==1 else ('Multiple' if tl else '')
                approval='Pending' if (len(tl)==1 or (not tl and j.get('requires_approval'))) else 'Not Required'
                cur=c.execute('insert into dept_meetings(dept,meeting_type,title,meeting_date,meeting_time,agenda,attendees,status,approval_status,created_by,target) values(?,?,?,?,?,?,?,?,?,?,?)',(origin,mt,title,date,str(j.get('time','10:00'))[:5],str(j.get('agenda',''))[:2000],str(j.get('attendees',''))[:500],'Scheduled',approval,uid,target))
                mid=cur.lastrowid
                for x in tl:c.execute('insert or ignore into meeting_rsvp(mid,dept) values(?,?)',(mid,x))
                if tl:
                    label='Meeting invitation' if len(tl)>1 else ('Meeting request to Owner' if tl==['Owner'] else 'Meeting request')
                    for x in tl:notify_users(c,approvers_for(c,x),label+': '+title,origin+' · '+date+' '+str(j.get('time','10:00'))[:5]+' · from '+(w.get('name') or uid),'meeting_request',mid,skip=uid)
                elif approval=='Pending':
                    notify_users(c,approvers_for(c,dept),'Meeting request: '+title,origin+' · '+date+' '+str(j.get('time','10:00'))[:5]+' · from '+(w.get('name') or uid),'meeting_request',mid,skip=uid)
                c.commit();c.close();aud(uid,'department meeting create','dept_meetings',mid,title+(' -> '+', '.join(tl) if tl else ''));return s.out({'ok':1,'id':mid})
            if p=='/api/dept/meeting/approve':
                if role not in ('dept_owner','owner'):c.close();return s.out({'e':'Only the receiving department owner (or the Owner for Owner requests) can approve'},code=403)
                mid=int(j.get('id',0));decision=j.get('decision')
                if decision not in ('Approved','Rejected'):c.close();return s.out({'e':'Invalid decision'},code=400)
                row=c.execute('select * from dept_meetings where id=?',(mid,)).fetchone()
                if not row or row['is_demo'] or row['approval_status']!='Pending' or row['created_by']==uid:c.close();return s.out({'e':'Pending meeting approval not found'},code=404)
                recv=row['target'] if row['target'] else row['dept']
                if (role=='owner' and recv!='Owner') or (role=='dept_owner' and recv!=dept):c.close();return s.out({'e':'This request is not addressed to you'},code=403)
                c.execute('update dept_meetings set approval_status=?,decided_by=? where id=?',(decision,uid,mid))
                c.execute('update meeting_rsvp set status=?,decided_by=?,at=? where mid=? and dept=?',('Accepted' if decision=='Approved' else 'Declined',uid,time.strftime('%Y-%m-%d %H:%M'),mid,recv))
                notify_users(c,[row['created_by']],'Meeting '+decision.lower()+': '+row['title'],('Owner' if role=='owner' else dept)+' decided · '+row['meeting_date']+' '+row['meeting_time'],'meeting_result',mid)
                c.commit();c.close();aud(uid,'meeting '+decision.lower(),'dept_meetings',mid);return s.out({'ok':1})
            if p=='/api/dept/meeting/rsvp':
                if role not in ('dept_owner','owner','hr'):c.close();return s.out({'e':'Only the invited department owner (or the Owner) can answer a meeting invitation'},code=403)
                mid=int(j.get('id',0));dec=j.get('decision')
                if dec not in ('Accepted','Declined'):c.close();return s.out({'e':'Choose Accept or Decline'},code=400)
                row=c.execute('select * from dept_meetings where id=?',(mid,)).fetchone()
                me_d='Owner' if role=='owner' else dept
                rv=c.execute('select * from meeting_rsvp where mid=? and dept=?',(mid,me_d)).fetchone()
                if not row or row['is_demo'] or not rv or row['created_by']==uid:c.close();return s.out({'e':'No invitation for your department on this meeting'},code=404)
                if role=='hr' and c.execute("select 1 from u where role='dept_owner' and dept=?",(me_d,)).fetchone():c.close();return s.out({'e':'Your department owner answers meeting invitations'},code=403)
                c.execute('update meeting_rsvp set status=?,decided_by=?,at=? where mid=? and dept=?',(dec,uid,time.strftime('%Y-%m-%d %H:%M'),mid,me_d))
                if c.execute('select count(*) from meeting_rsvp where mid=?',(mid,)).fetchone()[0]==1:c.execute('update dept_meetings set approval_status=?,decided_by=? where id=?',('Approved' if dec=='Accepted' else 'Rejected',uid,mid))
                tot=c.execute('select count(*) n,sum(status=\'Accepted\') a from meeting_rsvp where mid=?',(mid,)).fetchone()
                notify_users(c,[row['created_by']],'Meeting '+dec.lower()+' by '+me_d+': '+row['title'],str(tot['a'] or 0)+' of '+str(tot['n'])+' accepted · '+row['meeting_date']+' '+row['meeting_time'],'meeting_result',mid)
                c.commit();c.close();aud(uid,'meeting rsvp '+dec.lower(),'dept_meetings',mid,me_d);return s.out({'ok':1})
            if p=='/api/dept/notifs/read':
                if role=='tv':c.close();return s.out({'e':'denied'},code=403)
                nid=int(j.get('id',0) or 0)
                if nid:c.execute('update dept_notifs set is_read=1 where id=? and uid=?',(nid,uid))
                else:c.execute('update dept_notifs set is_read=1 where uid=?',(uid,))
                c.commit();c.close();return s.out({'ok':1})
            if p=='/api/dept/department/status':
                if role not in ('owner','hr'):c.close();return s.out({'e':'Only Owner or HR can change department status'},code=403)
                name=str(j.get('name',''));status=j.get('status')
                if status not in ('Active','Inactive'):c.close();return s.out({'e':'Invalid status'},code=400)
                row=c.execute("select id,d from r where m='dept'").fetchall();found=None
                for rr in row:
                    dd=json.loads(rr['d'])
                    if dd.get('Department Name','').casefold()==name.casefold():found=(rr['id'],dd);break
                if not found:c.close();return s.out({'e':'Department not found'},code=404)
                found[1]['Status']=status;c.execute('update r set d=? where id=?',(json.dumps(found[1],ensure_ascii=False),found[0]));c.commit();c.close();aud(uid,'department status','dept',found[0],status);return s.out({'ok':1})
            if p.startswith('/api/dept/md/'):
                def _bad(m,code=400):
                    c.close();return s.out({'e':m},code=code)
                if p=='/api/dept/md/work/update' and role in ('dept_owner','emp','hr'):
                    try:wid=int(j.get('id',0))
                    except Exception:wid=0
                    row=c.execute('select * from md_work where id=?',(wid,)).fetchone()
                    if not row:return _bad('MD item not found',404)
                    if row['kind'] not in ('task','followup') or not (row['dept']==dept or row['dept']=='All' or row['assignee']==uid):return _bad('This item is not assigned to you',403)
                    if role=='emp' and row['assignee'] and row['assignee']!=uid:return _bad('This item is assigned to another person',403)
                    st=j.get('status')
                    if st not in ('Assigned','In Progress','Blocked','Done'):return _bad('Invalid status')
                    note=str(j.get('note',row['note']) or '').strip()[:500]
                    c.execute('update md_work set status=?,note=?,updated_at=CURRENT_TIMESTAMP where id=?',(st,note,wid))
                    notify_users(c,['owner'],'MD '+('task' if row['kind']=='task' else 'follow-up')+' '+st+': '+row['title'],(w.get('name') or uid)+' · '+(dept or 'Department')+(' · '+note if note else ''),'md_update',wid,skip=uid)
                    c.commit();c.close();aud(uid,'md item '+st.lower(),'md_work',wid,row['title']);return s.out({'ok':1})
                if role!='owner':return _bad('Only the Owner / MD can use this',403)
                if p=='/api/dept/md/work':
                    kind=j.get('kind','task');title=str(j.get('title','')).strip()[:160];details=str(j.get('details','')).strip()[:2000]
                    tdept=str(j.get('dept') or 'All').strip();assignee=str(j.get('assignee','')).strip().lower()[:60];prio=j.get('priority','Normal')
                    try:due=_vdate(j.get('due_date'))
                    except Exception:return _bad('Due date must be YYYY-MM-DD')
                    if kind not in MD_KINDS or not title:return _bad('Type and title are required')
                    if tdept!='All' and tdept not in pdepts():return _bad('Select an active department')
                    if prio not in DEPT_PRIORITIES:return _bad('Invalid priority')
                    if assignee and not c.execute('select 1 from u where uid=?',(assignee,)).fetchone():return _bad('Assignee login ID not found')
                    wid=0
                    try:wid=int(j.get('id',0) or 0)
                    except Exception:wid=0
                    status=j.get('status') or ('Decided' if kind=='decision' else 'Assigned')
                    if status not in MD_STATUSES:return _bad('Invalid status')
                    if wid:
                        if not c.execute('select 1 from md_work where id=?',(wid,)).fetchone():return _bad('MD item not found',404)
                        c.execute('update md_work set kind=?,title=?,details=?,dept=?,assignee=?,priority=?,due_date=?,status=?,note=?,updated_at=CURRENT_TIMESTAMP where id=?',(kind,title,details,tdept,assignee,prio,due,status,str(j.get('note','')).strip()[:500],wid))
                        c.commit();c.close();aud(uid,'md item edit','md_work',wid,title);return s.out({'ok':1,'id':wid})
                    cur=c.execute('insert into md_work(kind,title,details,dept,assignee,priority,due_date,status,created_by) values(?,?,?,?,?,?,?,?,?)',(kind,title,details,tdept,assignee,prio,due,status,uid));wid=cur.lastrowid
                    if assignee:rcp=[assignee]
                    elif tdept!='All':rcp=approvers_for(c,tdept)
                    else:rcp=[r['uid'] for r in c.execute("select uid from u where role='dept_owner'")]
                    lab={'task':'MD task','followup':'MD follow-up','decision':'MD decision'}[kind]
                    notify_users(c,rcp,lab+': '+title,(tdept if tdept!='All' else 'All departments')+(' · due '+due if due else '')+(' · '+prio if prio!='Normal' else ''),'md_'+kind,wid,skip=uid)
                    c.commit();c.close();aud(uid,'md '+kind+' create','md_work',wid,title+' -> '+(assignee or tdept));return s.out({'ok':1,'id':wid})
                if p=='/api/dept/md/work/delete':
                    try:wid=int(j.get('id',0))
                    except Exception:wid=0
                    n=c.execute('delete from md_work where id=?',(wid,)).rowcount;c.commit();c.close()
                    if n:aud(uid,'md item delete','md_work',wid)
                    return s.out({'ok':1}) if n else s.out({'e':'MD item not found'},code=404)
                if p=='/api/dept/md/work/status':
                    try:wid=int(j.get('id',0))
                    except Exception:wid=0
                    st=j.get('status')
                    if st not in MD_STATUSES:return _bad('Invalid status')
                    n=c.execute('update md_work set status=?,updated_at=CURRENT_TIMESTAMP where id=?',(st,wid)).rowcount;c.commit();c.close()
                    if n:aud(uid,'md item '+st.lower(),'md_work',wid)
                    return s.out({'ok':1}) if n else s.out({'e':'MD item not found'},code=404)
                if p=='/api/dept/md/target':
                    title=str(j.get('title','')).strip()[:140];tdept=str(j.get('dept') or 'Company').strip()[:60];src=j.get('source','manual');unit=str(j.get('unit','')).strip()[:20];period=str(j.get('period','Monthly')).strip()[:30];note=str(j.get('note','')).strip()[:300]
                    try:due=_vdate(j.get('due_date'));tv=float(j.get('target',0));av=float(j.get('actual',0) or 0)
                    except Exception:return _bad('Target / actual must be numbers and the date YYYY-MM-DD')
                    if not title or src not in MD_SOURCES or tv<0 or av<0 or tv>1e13 or av>1e13:return _bad('Title, valid source and non-negative numbers are required')
                    if tdept!='Company' and tdept not in pdepts():return _bad('Select Company or an active department')
                    try:tid=int(j.get('id',0) or 0)
                    except Exception:tid=0
                    if tid:
                        if not c.execute('select 1 from md_targets where id=?',(tid,)).fetchone():return _bad('Target not found',404)
                        c.execute('update md_targets set title=?,dept=?,source=?,unit=?,target=?,actual=?,period=?,due_date=?,note=?,updated_at=CURRENT_TIMESTAMP where id=?',(title,tdept,src,unit,tv,av,period,due,note,tid))
                    else:
                        tid=c.execute('insert into md_targets(title,dept,source,unit,target,actual,period,due_date,note) values(?,?,?,?,?,?,?,?,?)',(title,tdept,src,unit,tv,av,period,due,note)).lastrowid
                    c.commit();c.close();aud(uid,'md target save','md_targets',tid,title);return s.out({'ok':1,'id':tid})
                if p=='/api/dept/md/target/delete':
                    try:tid=int(j.get('id',0))
                    except Exception:tid=0
                    n=c.execute('delete from md_targets where id=?',(tid,)).rowcount;c.commit();c.close()
                    if n:aud(uid,'md target delete','md_targets',tid)
                    return s.out({'ok':1}) if n else s.out({'e':'Target not found'},code=404)
                if p=='/api/dept/md/review':
                    rd=str(j.get('dept','')).strip();head=str(j.get('head','')).strip()[:80];period=str(j.get('period','')).strip()[:40];remarks=str(j.get('remarks','')).strip()[:1000]
                    try:rating=int(j.get('rating',0))
                    except Exception:rating=0
                    if rd not in pdepts():return _bad('Select an active department')
                    if rating<1 or rating>5:return _bad('Rating must be 1 to 5')
                    if not head:
                        hr_=c.execute("select name from u where role='dept_owner' and dept=? order by uid limit 1",(rd,)).fetchone();head=hr_['name'] if hr_ else ''
                    rid=c.execute('insert into md_reviews(dept,head,period,rating,remarks,created_by) values(?,?,?,?,?,?)',(rd,head,period or time.strftime('%B %Y'),rating,remarks,uid)).lastrowid
                    c.commit();c.close();aud(uid,'md review','md_reviews',rid,rd+' '+str(rating)+'/5');return s.out({'ok':1,'id':rid})
                if p=='/api/dept/md/review/delete':
                    try:rid=int(j.get('id',0))
                    except Exception:rid=0
                    n=c.execute('delete from md_reviews where id=?',(rid,)).rowcount;c.commit();c.close()
                    if n:aud(uid,'md review delete','md_reviews',rid)
                    return s.out({'ok':1}) if n else s.out({'e':'Review not found'},code=404)
                if p=='/api/dept/md/decide':
                    m=j.get('m');decision=j.get('decision');note=str(j.get('note','')).strip()[:300]
                    try:rid=int(j.get('id',0))
                    except Exception:rid=0
                    if m not in ('apr','pur') or decision not in ('Approved','Rejected'):return _bad('Invalid approval request')
                    row=c.execute('select * from r where id=? and m=?',(rid,m)).fetchone()
                    if not row:return _bad('Approval record not found',404)
                    d=json.loads(row['d']);pending='Pending' if m=='apr' else 'Pending Approval'
                    if str(d.get('Status',''))!=pending:return _bad('This record is not waiting for approval',409)
                    d['Status']=decision
                    if m=='apr':
                        d['Approved By']=(w.get('name') or 'Owner')
                        if note:d['Comments']=(str(d.get('Comments','')).strip()+' | MD: '+note).strip(' |')[:500]
                    elif note:d['Remarks']=(str(d.get('Remarks','')).strip()+' | MD: '+note).strip(' |')[:500]
                    c.execute('update r set d=? where id=?',(json.dumps(d,ensure_ascii=False),rid))
                    req=str(d.get('_by','')).strip()
                    if req and req!='owner' and c.execute('select 1 from u where uid=?',(req,)).fetchone():
                        notify_users(c,[req],'Approval '+decision.lower()+': '+str(d.get('Reference') or d.get('PO No') or d.get('Request Type') or 'request'),'Decided by MD'+(' · '+note if note else ''),'approval',rid)
                    c.commit();c.close();aud(uid,'md approval '+decision.lower(),m,rid,str(d.get('Reference') or d.get('PO No') or '')[:100]);return s.out({'ok':1})
                return _bad('Unknown MD action',404)
            c.close();return s.out({'e':'Unknown department action'},code=404)
        if p=='/api/erp/action':
            if rl!='owner':c.close();return s.out({'e':'Owner permission required'},code=403)
            try:
                j=json.loads(b);result=erp_core.act(c,j,w['uid']);c.close();aud(w['uid'],'erp '+str(j.get('action','')),'erp','',str(j.get('ref') or j.get('sku') or j.get('doc_no') or '')[:100]);return s.out(result)
            except (ValueError,KeyError,TypeError,sqlite3.IntegrityError) as ex:
                c.rollback();c.close();return s.out({'e':str(ex)},code=400)
            except Exception as ex:
                c.rollback();c.close();return s.out({'e':'ERP operation failed: '+type(ex).__name__},code=500)
        if p=='/api/logout':
            t=s.headers.get('X-Tok') or q.get('tok',[''])[0];T.discard(t);UT.pop(t,None);c.close();return s.out({})
        if rl!='owner' and p not in('/api/save','/api/user','/api/up','/api/del','/api/photo','/api/mypw'):c.close();return s.out({'e':'denied'},code=403)
        if p=='/api/gate/status':
            if rl!='owner':c.close();return s.out({'e':'denied'},code=403)
            L=[dict(x) for x in c.execute("select uid,name,dept,role,email,status from u where status in('pending','approved','rejected') order by status,uid")]
            o={'owner_email':gs(c,'owner_email'),'pending':L,'mail_ok':bool(json.loads(gs(c,'mail') or '{}').get('host')) or cloud.brevo_on(),'firebase':fb_status()};c.close();return s.out(o)
        if p=='/api/gate/owner_email':
            if rl!='owner':c.close();return s.out({'e':'denied'},code=403)
            j=json.loads(b);a=j.get('a');em=str(j.get('email','')).strip().lower()[:120]
            if a=='off':
                ss(c,'owner_email','');c.close();aud('owner','owner email gate off');return s.out({'ok':1})
            if a=='start':
                if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',em):c.close();return s.out({'e':'Enter a valid email'},code=400)
                code=_otp();EP.update({'h':_hc(code),'email':em,'exp':time.time()+600,'tries':0})
                try:send('Verify owner email',_mail_html('Verify owner email','Enter this code in the app to turn on email login protection.',code),em)
                except Exception as ex:c.close();return s.out({'e':'Mail not sent: '+str(ex)[:150]+' (save Email settings first)'},code=400)
                c.close();return s.out({'ok':1})
            if a=='confirm':
                if EP.get('exp',0)>time.time() and EP.get('tries',0)<5 and hmac.compare_digest(EP.get('h',''),_hc(j.get('code',''))):
                    ss(c,'owner_email',EP['email']);EP.clear();c.close();aud('owner','owner email gate on');return s.out({'ok':1})
                EP['tries']=EP.get('tries',0)+1;c.close();return s.out({'e':'Wrong or expired code'},code=400)
            c.close();return s.out({'e':'Invalid action'},code=400)
        if p=='/api/gate/decide':
            if rl!='owner':c.close();return s.out({'e':'denied'},code=403)
            j=json.loads(b);uid=str(j.get('uid','')).strip().lower();a=j.get('a')
            r=c.execute('select status from u where uid=?',(uid,)).fetchone()
            if not r:c.close();return s.out({'e':'User not found'},code=404)
            if a in('approve','resend'):
                er=approve_user(c,uid,'owner');c.close()
                return s.out({'e':er},code=400) if er else s.out({'ok':1})
            if a=='reject':
                c.execute("update u set status='rejected',ocode='',oexp=0 where uid=?",(uid,));c.commit()
                for t in [t for t,v in UT.items() if v['uid']==uid]:UT.pop(t)
                aud('owner','user rejected','user',uid);c.close();return s.out({'ok':1})
            c.close();return s.out({'e':'Invalid action'},code=400)
        if p=='/api/user':
            j=json.loads(b);a=j.get('a');uid=str(j.get('i','')).strip().lower()
            if rl not in('owner','hr'):c.close();return s.out({'e':'denied'},code=403)
            old=c.execute('select role from u where uid=?',(uid,)).fetchone()
            if rl=='hr' and (j.get('role') in('owner','hr') or (old and old['role']=='hr')):c.close();return s.out({'e':'HR can manage employee/Department Owner/TV IDs only'},code=403)
            if a in('add',) and j.get('role','emp') not in ROLES:c.close();return s.out({'e':'Invalid role'},code=400)
            if a not in('add','pw','del'):c.close();return s.out({'e':'Invalid action'},code=400)
            try:
                if a=='add':
                    if not uid or uid=='owner' or len(j.get('p',''))<6 or not j.get('dept'):raise ValueError('ID, department and password (min 6) needed')
                    if j.get('dept') not in pdepts():raise ValueError('Select an active department first')
                    em=str(j.get('email','')).strip().lower()[:120];gate=bool(gs(c,'owner_email')) and j.get('role','emp')!='tv'
                    if gate and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',em):raise ValueError('A valid email address is required for this login')
                    c.execute("insert into u(uid,pw,name,dept,role,email,status) values(?,?,?,?,?,?,?)",(uid,pw_hash(j['p']),j.get('name',uid),j['dept'],j.get('role','emp'),em,'pending' if gate else 'active'))
                    if gate:
                        if rl=='owner':
                            c.commit();er=approve_user(c,uid,'owner')
                            if er:raise ValueError(er)
                        else:
                            ow=gs(c,'owner_email');_bg(lambda:send('Approval needed: '+uid,_mail_html('Approval needed','HR created login <b>%s</b> (%s, %s). Open the app, go to Approvals &amp; Security and approve or reject it.'%(e(uid),e(j.get('name',uid)),e(j.get('dept',''))),None),ow))
                    if j.get('role')=='dept_owner':
                        for dr in c.execute("select id,d from r where m='dept'").fetchall():
                            dd=json.loads(dr['d'])
                            if dd.get('Department Name','').casefold()==str(j['dept']).casefold():
                                dd['Head']=str(j.get('name',uid))[:80];c.execute('update r set d=? where id=?',(json.dumps(dd,ensure_ascii=False),dr['id']));break
                elif a=='pw':
                    if len(j.get('p',''))<6:raise ValueError('Password min 6')
                    c.execute('update u set pw=? where uid=?',(pw_hash(j['p']),uid))
                elif a=='del':c.execute('delete from u where uid=?',(uid,))
                c.commit()
            except sqlite3.IntegrityError:c.close();return s.out({'e':'ID already exists'},code=400)
            except ValueError as ex:c.close();return s.out({'e':str(ex)},code=400)
            for t in [t for t,v in UT.items() if v['uid']==uid and a!='add']:UT.pop(t)
            if a=='del':
                try:os.remove(PH+'/'+safe_file(uid)+'.jpg')
                except OSError:pass
            aud(w['uid'],'user '+a,'user',uid,'role='+str(j.get('role','')) if a=='add' else '')
            c.close();return s.out({})
        if p=='/api/quit' and not CLOUD:
            c.close();s.out({});threading.Thread(target=lambda:(time.sleep(.5),os._exit(0))).start();return
        if p=='/api/save':
            j=json.loads(b)
            if not j.get('m') or not isinstance(j.get('data'),dict):c.close();return s.out({'e':'Invalid record'},code=400)
            o0=None;actual_m=j.get('m','')
            if j.get('id'):
                r0=c.execute('select m,d from r where id=?',(j['id'],)).fetchone()
                if not r0:c.close();return s.out({'e':'Record not found'},code=404)
                actual_m=r0['m'];o0=json.loads(r0['d'])
            if rl!='owner':
                if rl=='tv':c.close();return s.out({'e':'denied'},code=403)
                if o0 is not None:
                    if not can_change_record(w,actual_m,o0):c.close();return s.out({'e':'You can edit only your own records (or your department\'s if you are its Department Owner)'},code=403)
                elif not can_create_module(w,actual_m):
                    c.close();return s.out({'e':'Your department is not permitted to create records in this module'},code=403)
                if actual_m in APPROVAL_MODS:
                    d_=j['data'];od=o0 or {}
                    new_st=str(d_.get('Status') or '');old_st=str(od.get('Status') or '');new_ab=str(d_.get('Approved By') or '').strip();old_ab=str(od.get('Approved By') or '').strip()
                    deciding=(new_st in('Approved','Rejected') and new_st!=old_st) or (new_ab and new_ab!=old_ab)
                    if deciding:
                        if rl not in('hr','dept_owner'):c.close();return s.out({'e':'Only a Department Owner, HR or the Owner can approve or reject'},code=403)
                        if od.get('_by')==w['uid'] or (not od and True):c.close();return s.out({'e':'You cannot approve or reject your own request'},code=403)
                        d_['Approved By']=w['name']
                j['data'].update(_dept=(o0 or {}).get('_dept') or w['dept'],_by=(o0 or {}).get('_by') or w['uid'])
                if 'Department' in j['data'] and o0 is None:j['data']['Department']=w['dept']
            if not j.get('m') or not isinstance(j.get('data'),dict):c.close();return s.out({'e':'Invalid record'},code=400)
            cid=str(j.get('_cid') or '')[:60]
            if cid:
                dup=c.execute('select rid from sy where cid=?',(cid,)).fetchone()
                if dup:c.close();return s.out({'id':dup[0],'dup':1})
            if actual_m in APPROVAL_MODS and o0 and o0.get('Approved By') and not str(j['data'].get('Approved By') or '').strip():j['data']['Approved By']=o0['Approved By']
            verr=validate_record(c,actual_m,j['data'],j.get('id'))
            if verr:c.close();return s.out({'e':verr},code=400)
            d=json.dumps(j['data'],ensure_ascii=False)
            chg=''
            if j.get('id'):
                ro=c.execute('select d from r where id=?',(j['id'],)).fetchone()
                if ro:
                    od=json.loads(ro['d']);chg='changed: '+', '.join(k for k in j['data'] if not k.startswith('_') and od.get(k)!=j['data'][k])[:250]
                c.execute('update r set d=? where id=?',(d,j['id']));i=j['id']
            else:i=c.execute('insert into r(m,d,t) values(?,?,?)',(j['m'],d,time.strftime('%Y-%m-%d %H:%M'))).lastrowid
            if cid:
                c.execute('insert or ignore into sy(cid,rid,ts) values(?,?,?)',(cid,i,time.strftime('%Y-%m-%d')));c.execute("delete from sy where ts<date('now','-45 day')")
            c.commit();c.close()
            aud(w['uid'],'update' if j.get('id') else 'create',j['m'],i,chg or str(next(iter(j['data'].values()),''))[:120])
            if not j.get('id') and j['m'] in('ncr','capa') and mailcfg().get('notify'):
                threading.Thread(target=lambda:_try(lambda:send('New %s created'%j['m'].upper(),rec_html(j['m'],j['data']))),daemon=True).start()
            return s.out({'id':i})
        if p=='/api/photo':
            u=os.path.basename(q.get('u',[w['uid']])[0])
            if u!=w['uid'] and rl not in('owner','hr'):c.close();return s.out({'e':'denied'},code=403)
            if len(b)>600000 or b[:3]!=b'\xff\xd8\xff':c.close();return s.out({'e':'Photo must be JPEG under 600 KB'},code=400)
            open(PH+'/'+u+'.jpg','wb').write(b);c.close();return s.out({})
        if p=='/api/mypw':
            j=json.loads(b);u=c.execute('select pw from u where uid=?',(w['uid'],)).fetchone()
            if not u or not pw_check(u['pw'],j.get('o','')) or len(j.get('p',''))<6:c.close();return s.out({'e':1},code=400)
            c.execute('update u set pw=? where uid=?',(pw_hash(j['p']),w['uid']));c.commit();c.close();return s.out({})
        if p=='/api/del':
            i=json.loads(b)['id']
            if json.loads(b).get('_cid') and not c.execute('select 1 from r where id=?',(i,)).fetchone():c.close();return s.out({'dup':1})
            if rl!='owner':
                r0=c.execute('select m,d from r where id=?',(i,)).fetchone()
                if rl=='tv' or not r0 or not can_change_record(w,r0['m'],json.loads(r0['d'])):c.close();return s.out({'e':'denied'},code=403)
            r1=c.execute('select m,d from r where id=?',(i,)).fetchone()
            if r1:aud(w['uid'],'delete',r1['m'],i,str(next(iter(json.loads(r1['d']).values()),''))[:120])
            for r in c.execute('select s from f where r=?',(i,)).fetchall():
                try:os.remove(F+'/'+r[0])
                except Exception:pass
            c.execute('delete from f where r=?',(i,));c.execute('delete from r where id=?',(i,));c.commit();c.close();return s.out({})
        if p=='/api/up':
            if rl!='owner':
                if rl=='tv':c.close();return s.out({'e':'TV accounts cannot upload files'},code=403)
                r0=c.execute('select d from r where id=?',(q['r'][0],)).fetchone()
                if rl=='tv' or not r0 or not vis(w,json.loads(r0['d'])):c.close();return s.out({'e':'denied'},code=403)
            if len(b)>40*1024*1024:c.close();return s.out({'e':'File too big (max 40 MB)'},code=413)
            sn=secrets.token_hex(6)+'_'+os.path.basename(q['n'][0]);open(F+'/'+sn,'wb').write(b)
            c.execute('insert into f(r,n,s) values(?,?,?)',(q['r'][0],q['n'][0],sn));c.commit();c.close();return s.out({})
        if p=='/api/slides':
            json.loads(b);ss(c,'slides',b.decode());c.close();return s.out({})
        if p=='/api/pw':
            j=json.loads(b)
            if not pw_check(gs(c,'pw'),j.get('o','')) or len(j.get('p',''))<6:c.close();return s.out({'e':1},code=400)
            ss(c,'pw',pw_hash(j['p']));T.clear();c.close();aud('owner','owner password changed');return s.out({})
        if p=='/api/2fa':
            j=json.loads(b);a=j.get('a')
            if a=='new':
                sc=base64.b32encode(secrets.token_bytes(10)).decode();ss(c,'totp_p',sc);c.close();return s.out({'k':sc})
            if a=='on' and vt(gs(c,'totp_p'),j.get('o','')):ss(c,'totp',gs(c,'totp_p'));c.close();return s.out({})
            if a=='off' and vt(gs(c,'totp'),j.get('o','')):ss(c,'totp','');c.close();return s.out({})
            c.close();return s.out({'e':1},code=400)
        c.close()
        if p=='/api/mail':
            j=json.loads(b);a=j.get('a')
            try:
                if a=='save':
                    n=j['cfg'];n['pw']=n.get('pw') or mailcfg().get('pw','');c2=db();ss(c2,'mail',json.dumps(n));c2.close();return s.out({'ok':1})
                if a=='test':send('QMS test email','<h3>Test email from Skyline QMS works</h3>')
                elif a=='report':send('Quality Summary',report_html())
                elif a=='record':
                    c2=db();r=c2.execute('select m,d from r where id=?',(j['id'],)).fetchone();c2.close();send('QMS record',rec_html(r['m'],json.loads(r['d'])),j.get('to') or None)
                return s.out({'ok':1})
            except Exception as ex:return s.out({'e':str(ex)},code=400)
        if p=='/api/backup':
            n=mk();aud('owner','backup','','',n);return s.out({'n':n})
        if p=='/api/restore':
            tmp=B+'/restore_tmp';shutil.rmtree(tmp,ignore_errors=True)
            try:
                z=zipfile.ZipFile(io.BytesIO(b))
                infos=z.infolist()
                if not infos or len(infos)>10000 or sum(i.file_size for i in infos)>250*1024*1024:raise ValueError('archive limits')
                names=set()
                for i in infos:
                    n=i.filename.replace('\\','/')
                    parts=n.split('/')
                    mode=(i.external_attr >> 16) & 0o170000
                    if n.startswith('/') or (len(n)>1 and n[1]==':') or any(x in ('..','') for x in parts if x!='') or mode==0o120000:raise ValueError('unsafe archive path')
                    if n in names:raise ValueError('duplicate archive path')
                    names.add(n)
                if 'qms.db' not in names or z.testzip():raise ValueError('bad')
                z.extractall(tmp);t2=sqlite3.connect(tmp+'/qms.db');t2.execute('select count(*) from r');t2.execute('select count(*) from s');t2.close()
            except Exception:
                shutil.rmtree(tmp,ignore_errors=True);return s.out({'e':'Invalid backup file - nothing was changed'},code=400)
            mk();shutil.rmtree(D);shutil.move(tmp,D);os.makedirs(F,exist_ok=True);os.makedirs(PH,exist_ok=True);init();SL.after_init();_pc=db();PT.init(_pc);_pc.close();T.clear();UT.clear();aud('owner','restore backup');return s.out({})
class S(socketserver.ThreadingMixIn,http.server.HTTPServer):daemon_threads=True
if __name__=='__main__':
    # v1.4: there is no factory password. If no owner exists yet, the sign-up page (protected by the setup key) is shown.
    if '--lan' in sys.argv:
        print('WARNING: --lan enables unencrypted HTTP. Use only on an isolated trusted network; prefer Caddy HTTPS.')
    mk();threading.Thread(target=loop,daemon=True).start();threading.Thread(target=mailloop,daemon=True).start()
    print('Skyline ERP running at http://127.0.0.1:%d  (close this window to stop)'%PORT)
    if HOST=='0.0.0.0' and not CLOUD:print('LAN mode: use only on a trusted private network. HTTP is not encrypted; never expose this port to the public internet.')
    sv=S((HOST,PORT),H)
    if CLOUD:cloud.start(globals());print('Cloud mode: ready on port',PORT,flush=True)
    if '--nobrowser' not in sys.argv and not CLOUD:launch('http://127.0.0.1:%d'%PORT)
    sv.serve_forever()
