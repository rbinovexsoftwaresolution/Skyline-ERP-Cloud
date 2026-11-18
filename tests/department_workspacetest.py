"""Department workspace API integration test. Run against a fresh disposable server/database."""
import json, time, urllib.request as U, urllib.error, sys
B='http://127.0.0.1:8765'; results=[]
def call(path,body=None,tok=''):
    req=U.Request(B+path,data=json.dumps(body).encode() if body is not None else None,headers={'X-Tok':tok,'Content-Type':'application/json'})
    try:
        with U.urlopen(req,timeout=8) as r:return r.status,json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read() or b'{}')
def ck(name,ok,detail=''):
    results.append(bool(ok));print(('PASS' if ok else 'FAIL'),name,'' if ok else detail)

s,j=call('/api/login',{'p':'admin123'});ck('owner login',s==200);owner=j.get('t','')
s,w=call('/api/dept/workspace',tok=owner);ck('owner overview only',s==200 and len(w.get('departments',[]))>=12 and 'items' not in w and 'notes' not in w)
ck('default departments have sample feed',all(x.get('demo_items',0)>=3 for x in w.get('overview',[]) if x['department'] in ('Safety','HR','Quality')))
ck('demo rows do not create false pending approvals',sum(x.get('pending_approvals',0) for x in w.get('overview',[]))==0)
name='Dept QA '+str(int(time.time()))
s,j=call('/api/dept/department',{'name':name},owner);ck('owner creates department',s==200,j)
s,w=call('/api/dept/workspace',tok=owner);row=next((x for x in w.get('overview',[]) if x['department']==name),{})
ck('new department seeded with demo feed',row.get('demo_items',0)>=2)
for uid,role in [('deptheadqa','dept_owner'),('deptempqa','emp'),('deptadminqa','hr')]:
    s,j=call('/api/user',{'a':'add','i':uid,'name':uid,'dept':name if role!='hr' else 'HR','role':role,'p':'Password123'},owner);ck('create '+role+' login',s==200,j)
s,all_data=call('/api/all',tok=owner);ck('Department Owner is linked as department head',any(x.get('Department Name')==name and x.get('Head')=='deptheadqa' for x in all_data.get('d',{}).get('dept',[])))
ck('reject login for unknown department',call('/api/user',{'a':'add','i':'baddeptqa','name':'Bad Dept','dept':'No Such Dept','role':'emp','p':'Password123'},owner)[0]==400)
s,j=call('/api/ulogin',{'i':'deptempqa','p':'Password123'});emp=j.get('t','');ck('employee login',s==200)
s,w=call('/api/dept/workspace',tok=emp);ck('employee receives own department only',s==200 and w.get('department')==name and 'overview' not in w and 'items' in w and all(isinstance(x,str) for x in w.get('departments',[])))  # v1.1: department NAMES only (for meeting-request dropdown)
s,j=call('/api/dept/item',{'kind':'purchase_request','title':'Approval test','details':'Need approval','requires_approval':True},emp);iid=j.get('id');ck('employee creates approval request',s==200)
ck('employee cannot create department',call('/api/dept/department',{'name':'Blocked'},emp)[0]==403)
ck('employee cannot approve',call('/api/dept/approve',{'id':iid,'decision':'Approved'},emp)[0]==403)
ck('owner cannot approve department work',call('/api/dept/approve',{'id':iid,'decision':'Approved'},owner)[0]==403)
s,j=call('/api/ulogin',{'i':'deptheadqa','p':'Password123'});head=j.get('t','');ck('department owner login',s==200)
s,w=call('/api/dept/workspace',tok=head);ck('department owner sees approval controls',s==200 and w.get('can_approve') is True and w.get('department')==name)
ck('department owner approves own department request',call('/api/dept/approve',{'id':iid,'decision':'Approved','note':'Checked'},head)[0]==200)
s,j=call('/api/dept/item',{'kind':'task','title':'Self approval block','details':'test','requires_approval':True},head);iid2=j.get('id')
ck('department owner cannot self approve',call('/api/dept/approve',{'id':iid2,'decision':'Approved'},head)[0]==403)
ck('employee creates sticky note',call('/api/dept/note',{'note':'Handover note','color':'blue','pinned':True},emp)[0]==200)
ck('employee creates weekly meeting',call('/api/dept/meeting',{'title':'Weekly review','meeting_type':'Weekly','date':time.strftime('%Y-%m-%d'),'agenda':'Open actions'},emp)[0]==200)
s,j=call('/api/ulogin',{'i':'deptadminqa','p':'Password123'});hr=j.get('t','');ck('HR login',s==200)
ck('HR creates department',call('/api/dept/department',{'name':name+' HR'},hr)[0]==200)
ck('HR cannot approve another department',call('/api/dept/approve',{'id':iid2,'decision':'Rejected'},hr)[0]==403)
try:
    with U.urlopen(B+'/department_workspace.html',timeout=8) as r:served=r.status==200 and b'Skyline ERP' in r.read()
except Exception:served=False
ck('department workspace page served',served)
print('\nDEPARTMENT WORKSPACE TOTAL',sum(results),'/',len(results),'passed')
sys.exit(0 if all(results) else 1)
