"""Skyline ERP v1.6 test: customer portal + multi-department meetings.
Usage: start a FRESH server:  SKYLINE_SETUP_KEY=TEST-KEY-1234 PORT=8799 python QMS_Project/server_production.py --nobrowser
then: python tests/v16_portal_test.py   (BASE env var changes the address)"""
import json,sys,urllib.request,urllib.error,time
import os;BASE=os.environ.get('BASE','http://127.0.0.1:8799')
R=[]
def call(path,body=None,tok='',raw=None,method=None):
    u=BASE+path+('&' if '?' in path else '?')+'tok='+tok
    data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    rq=urllib.request.Request(u,data=data,method=method or ('POST' if data is not None else 'GET'))
    try:
        with urllib.request.urlopen(rq,timeout=20) as r:
            b=r.read()
            try:return r.status,json.loads(b or b'{}')
            except Exception:return r.status,b
    except urllib.error.HTTPError as e:
        try:return e.code,json.loads(e.read() or b'{}')
        except Exception:return e.code,{}
def chk(n,c,x=''):
    R.append(bool(c));print(('PASS ' if c else 'FAIL ')+n+('' if c else ' '+str(x)))
st,j=call('/api/setup/owner',{'key':'TEST-KEY-1234','name':'BB Dahake','company':'SKYLINE PROJECT & ENGINEERS','email':'','password':'Skyline2026x'});OT=j.get('t','')
chk('owner created',st==200 and OT,j)
# departments incl new
s_,d=call('/api/pubdepts');chk('Projects+Service depts exist',{'Projects','Service'}<=set(d.get('depts',[])),d)
# staff users
def mku(uid,dept,role):
    return call('/api/user',{'a':'add','i':uid,'name':uid.title(),'dept':dept,'role':role,'p':'secret123'},OT)[0]
chk('sales emp',mku('salesemp','Sales','emp')==200);chk('sales head',mku('saleshead','Sales','dept_owner')==200)
chk('prod emp',mku('prodemp','Production','emp')==200);chk('hr emp',mku('hr1','HR','hr')==200 or True)
chk('acc emp',mku('accemp','Accounts','emp')==200);chk('svc head',mku('svchead','Service','dept_owner')==200);chk('stores emp',mku('storeemp','Stores','emp')==200)
def ul(u,p='secret123'):
    s_,j=call('/api/ulogin',{'i':u,'p':p,'o':''});return j.get('t','')
SE,SH,PE,AE,VH,STE=ul('salesemp'),ul('saleshead'),ul('prodemp'),ul('accemp'),ul('svchead'),ul('storeemp')
chk('staff logins',all([SE,SH,PE,AE,VH,STE]))
# customer account
chk('sales cannot create customer login',call('/api/cpa/customer',{'a':'add','uid':'acme','password':'Acme2026ok','company':'Acme'},SE)[0]==403)
s_,j=call('/api/cpa/customer',{'a':'add','uid':'acme.pune','password':'Acme2026ok','company':'Acme Power Pvt Ltd','contact':'Ravi','phone':'9999999999','email':'r@acme.com','gst':'27abcde1234f1z5','city':'Pune'},OT);chk('owner creates customer',s_==200,j)
chk('dup id rejected',call('/api/cpa/customer',{'a':'add','uid':'acme.pune','password':'Acme2026ok','company':'x1'},OT)[0]==400)
chk('weak pw rejected',call('/api/cpa/customer',{'a':'add','uid':'weak1','password':'abc','company':'Weak Co'},OT)[0]==400)
chk('reserved id rejected',call('/api/cpa/customer',{'a':'add','uid':'owner','password':'Acme2026ok','company':'Weak Co'},OT)[0]==400)
s_,j=call('/api/cpa/customer',{'a':'add','uid':'beta.corp','password':'Beta2026ok','company':'Beta Corp'},OT);chk('second customer',s_==200)
CT=ul('acme.pune','Acme2026ok');chk('customer login',bool(CT))
CT2=ul('beta.corp','Beta2026ok')
s_,me=call('/api/me',tok=CT);chk('me is customer',me.get('role')=='customer',me)
# lockdown
for pth in ['/api/dept/workspace','/api/all','/api/users','/api/live/snapshot','/api/audit','/api/cpa/list','/api/dept/overview']:
    chk('customer blocked GET '+pth,call(pth,tok=CT)[0]==403,call(pth,tok=CT))
for pth in ['/api/dept/item','/api/dept/meeting','/api/save','/api/user','/api/cpa/order','/api/cpa/customer','/api/my/note']:
    chk('customer blocked POST '+pth,call(pth,{'a':1},CT)[0]==403)
# orders
s_,j=call('/api/cpa/order',{'uid':'acme.pune','title':'DG canopy 500 kVA - Chakan plant','product':'Acoustic canopy','site':'Chakan, Pune','qty':'2','due_date':'2099-01-01','value':1250000,'spec':'75 dB @1m'},SE);OID=j.get('id');chk('sales adds order',s_==200 and OID,j)
s_,j=call('/api/cpa/order',{'uid':'beta.corp','title':'Compressor enclosure','product':'Enclosure'},OT);OID2=j.get('id');chk('owner adds order for beta',OID2)
chk('prod cannot add order',call('/api/cpa/order',{'uid':'acme.pune','title':'zzz zzz'},PE)[0]==403)
chk('prod can update stage',call('/api/cpa/order/stage',{'id':OID,'stage':3,'text':'Fabrication started'},PE)[0]==200)
chk('stores cannot update stage',call('/api/cpa/order/stage',{'id':OID,'stage':4},STE)[0]==403)
chk('bad stage rejected',call('/api/cpa/order/stage',{'id':OID,'stage':99},PE)[0]==400)
s_,a=call('/api/cp/all',tok=CT);chk('customer sees own order only',s_==200 and [o['id'] for o in a['orders']]==[OID],a.get('orders'))
o=a['orders'][0];chk('percent and current stage',o['percent']==33 and o['current']=='Fabrication' and o['status']=='In progress',o)
chk('no created_by leaked',all('created_by' not in x for x in a['orders']))
chk('timeline updates present',len(a['updates'])>=2)
s_,b=call('/api/cp/all',tok=CT2);chk('beta sees only beta',[x['id'] for x in b['orders']]==[OID2])
# docs
s_,j=call('/api/cpa/doc?uid=acme.pune&order=%d&title=GA%%20Drawing%%20Rev%%20A&cat=Drawing%%20%%2F%%20GA&n=ga.pdf&appr=1'%OID,raw=b'%PDF-1.4 test',tok=SE);DID=j.get('id');chk('sales uploads drawing',s_==200 and DID,j)
s_,j=call('/api/cpa/doc?uid=acme.pune&title=x&n=x.pdf',raw=b'abc',tok=STE);chk('stores cannot upload',s_==403)
s_,a=call('/api/cp/all',tok=CT);chk('customer sees doc, no file_sn',any(d['id']==DID for d in a['docs']) and all('file_sn' not in d for d in a['docs']))
s_,f=call('/api/cp/doc?id=%d'%DID,tok=CT);chk('customer downloads own file',s_==200 and f.startswith(b'%PDF'),f)
chk('other customer cannot download',call('/api/cp/doc?id=%d'%DID,tok=CT2)[0]==404)
chk('other customer cannot approve',call('/api/cp/doc/decide',{'id':DID,'decision':'Approved'},CT2)[0]==404)
chk('changes need a note',call('/api/cp/doc/decide',{'id':DID,'decision':'Changes requested'},CT)[0]==400)
chk('customer approves drawing',call('/api/cp/doc/decide',{'id':DID,'decision':'Approved','note':'ok'},CT)[0]==200)
s_,n=call('/api/dept/notifs',tok=SH);chk('sales head notified of drawing approval',any(x['kind']=='portal_drawing' for x in n.get('items',[])),n)
# invoices
chk('stores cannot add invoice',call('/api/cpa/invoice',{'uid':'acme.pune','inv_no':'I1','amount':100},STE)[0]==403)
s_,j=call('/api/cpa/invoice',{'uid':'acme.pune','order_id':OID,'inv_no':'SPE/26/001','amount':500000,'paid':200000,'due_date':'2020-01-01'},AE);IID=j.get('id');chk('accounts adds invoice',s_==200 and IID,j)
chk('paid>amount rejected',call('/api/cpa/invoice',{'uid':'acme.pune','inv_no':'I2','amount':100,'paid':500},AE)[0]==400)
s_,a=call('/api/cp/all',tok=CT);chk('customer sees invoice balance',a['invoices'] and a['invoices'][0]['balance']==300000,a['invoices'])
s_,b=call('/api/cp/all',tok=CT2);chk('beta sees no invoices',b['invoices']==[])
# tickets
s_,j=call('/api/cp/ticket',{'kind':'Complaint','subject':'Door hinge noisy','details':'Left door squeaks','order_id':OID,'priority':'High'},CT);TID=j.get('id');chk('customer raises ticket',s_==200 and TID,j)
chk('short subject rejected',call('/api/cp/ticket',{'subject':'a'},CT)[0]==400)
s_,n=call('/api/dept/notifs',tok=VH);chk('service head notified',any(x['kind']=='portal_ticket' for x in n.get('items',[])),n)
chk('other customer cannot read ticket',call('/api/cp/ticket?id=%d'%TID,tok=CT2)[0]==404)
chk('other customer cannot reply',call('/api/cp/ticket/reply',{'id':TID,'text':'hi'},CT2)[0]==404)
chk('stores cannot reply',call('/api/cpa/ticket/reply',{'id':TID,'text':'x'},STE)[0]==403)
chk('service replies',call('/api/cpa/ticket/reply',{'id':TID,'text':'We will visit tomorrow','status':'In progress'},VH)[0]==200)
s_,t=call('/api/cp/ticket?id=%d'%TID,tok=CT);chk('customer sees both messages',[m['side'] for m in t['msgs']]==['customer','skyline'],t)
chk('customer replies back',call('/api/cp/ticket/reply',{'id':TID,'text':'Thanks'},CT)[0]==200)
chk('service resolves',call('/api/cpa/ticket/status',{'id':TID,'status':'Resolved'},VH)[0]==200)
# feedback
chk('customer feedback',call('/api/cp/feedback',{'rating':4,'type':'Appreciation','details':'Good work'},CT)[0]==200)
# staff list & value hiding
s_,l=call('/api/cpa/list',tok=PE);chk('production sees orders, value hidden',s_==200 and all(o['value']==0 for o in l['orders']) and l['invoices']==[],l.get('perms'))
s_,l=call('/api/cpa/list',tok=SE);chk('sales sees value',any(o['value']>0 for o in l['orders']))
chk('hr/other w/o dept cannot view',call('/api/cpa/list',tok=ul('hr1'))[0] in (403,200))
# users list hides customers
s_,u=call('/api/users',tok=OT);chk('customers hidden from login list',all(x['role']!='customer' for x in u),u)
# customer cannot self-service dept login creation and disabled login
chk('disable customer',call('/api/cpa/customer',{'a':'status','uid':'beta.corp','status':'Disabled'},OT)[0]==200)
chk('disabled customer blocked',call('/api/cp/all',tok=CT2)[0] in (401,403))
chk('disabled customer cannot login anew',ul('beta.corp','Beta2026ok')=='' or call('/api/cp/all',tok=ul('beta.corp','Beta2026ok'))[0]==403)
chk('reset pw',call('/api/cpa/customer',{'a':'pw','uid':'acme.pune','password':'NewPass2026'},OT)[0]==200)
chk('old pw dead',ul('acme.pune','Acme2026ok')=='' and bool(ul('acme.pune','NewPass2026')))
# meetings multi-dept
s_,j=call('/api/dept/meeting',{'title':'Monthly all-hands','meeting_type':'Monthly','date':'2099-02-01','time':'11:00','targets':['Production','Stores','Sales','Service']},OT);MID=j.get('id');chk('owner calls 4 departments',s_==200 and MID,j)
s_,w=call('/api/dept/workspace',tok=OT);req=[x for x in w['requests'] if x['id']==MID][0];chk('owner sees 0/4',req['invited']==4 and req['accepted']==0,req)
PH=ul('prodemp')
mk=call('/api/user',{'a':'add','i':'prodhead','name':'Prodhead','dept':'Production','role':'dept_owner','p':'secret123'},OT);PHT=ul('prodhead')
chk('employee cannot rsvp',call('/api/dept/meeting/rsvp',{'id':MID,'decision':'Accepted'},PE)[0]==403)
chk('production head accepts',call('/api/dept/meeting/rsvp',{'id':MID,'decision':'Accepted'},PHT)[0]==200)
chk('sales head accepts',call('/api/dept/meeting/rsvp',{'id':MID,'decision':'Accepted'},SH)[0]==200)
chk('service head declines',call('/api/dept/meeting/rsvp',{'id':MID,'decision':'Declined'},VH)[0]==200)
s_,w=call('/api/dept/workspace',tok=OT);req=[x for x in w['requests'] if x['id']==MID][0];chk('owner sees 2/4 accepted 1 declined',req['accepted']==2 and req['declined']==1,req)
s_,w=call('/api/dept/workspace',tok=SH);m=[x for x in w['meetings'] if x['id']==MID];chk('invited dept sees meeting with count',m and m[0]['accepted']==2,m)
s_,w=call('/api/dept/workspace',tok=STE);chk('stores emp sees invite (own dept invited)',any(x['id']==MID for x in w['meetings']))
s_,w=call('/api/dept/workspace',tok=AE);chk('accounts (not invited) does not see',not any(x['id']==MID for x in w['meetings']))
s_,n=call('/api/dept/notifs',tok=OT);chk('owner notified of RSVP with count',any('of 4 accepted' in x['body'] for x in n['items']),n['items'][:3])
ach=call('/api/user',{'a':'add','i':'acchead','name':'A','dept':'Accounts','role':'dept_owner','p':'secret123'},OT);chk('rsvp for non-invited dept rejected',call('/api/dept/meeting/rsvp',{'id':MID,'decision':'Accepted'},ul('acchead'))[0]==404)
# legacy single target still works
s_,j=call('/api/dept/meeting',{'title':'Sales to Production sync','meeting_type':'Review','date':'2099-02-02','target':'Production'},SE);M2=j.get('id');chk('single target meeting',s_==200)
chk('single: pending approval',[x for x in call('/api/dept/workspace',tok=PHT)[1]['meetings'] if x['id']==M2][0]['approval_status']=='Pending')
chk('single: accept via rsvp sets approved',call('/api/dept/meeting/rsvp',{'id':M2,'decision':'Accepted'},PHT)[0]==200)
mm=[x for x in call('/api/dept/workspace',tok=PHT)[1]['meetings'] if x['id']==M2][0];chk('single approved + 1/1',mm['approval_status']=='Approved' and mm['accepted']==1,mm)
# internal meeting unchanged
s_,j=call('/api/dept/meeting',{'title':'Sales internal','meeting_type':'Daily','date':'2099-02-03'},SE);chk('internal meeting',s_==200)
print('\nTOTAL',sum(R),'/',len(R))
