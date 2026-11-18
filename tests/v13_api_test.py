"""Skyline ERP v1.3.0 API test: MD tasks / decisions / follow-ups / targets / reviews / approvals + permissions.
Usage: start a FRESH server (python server.py --nobrowser) then: python tests/v13_api_test.py [base_url] [owner_password]"""
import json,sys,urllib.request,urllib.error,time
BASE=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8765').rstrip('/');OWNPW=sys.argv[2] if len(sys.argv)>2 else 'admin123'
R=[];SUF=str(int(time.time()))[-6:];HU,EU,QU='prodhead'+SUF,'prodemp'+SUF,'qualemp'+SUF;
def call(path,body=None,tok=''):
    u=BASE+path+('&' if '?' in path else '?')+'tok='+tok
    rq=urllib.request.Request(u,data=json.dumps(body).encode() if body is not None else None,method='POST' if body is not None else 'GET',headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(rq,timeout=20) as r:return r.status,json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        try:return e.code,json.loads(e.read() or b'{}')
        except Exception:return e.code,{}
def chk(name,cond,extra=''):
    R.append((name,bool(cond)));print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if (extra and not cond) else ''))
st,j=call('/api/login',{'i':'','p':OWNPW,'o':''});OT=j.get('t','');chk('owner login',st==200 and OT)
def mk(uid,name,dept,role):
    s,j=call('/api/user',{'a':'add','i':uid,'name':name,'dept':dept,'role':role,'p':'secret123'},OT);return s
chk('create dept owner Production',mk(HU,'Priya Sahu','Production','dept_owner')==200)
chk('create employee Production',mk(EU,'Ravi Das','Production','emp')==200)
chk('create employee Quality',mk(QU,'Sita Rout','Quality','emp')==200)
def ulogin(u):
    s,j=call('/api/ulogin',{'i':u,'p':'secret123','o':''});return j.get('t','')
PT,PE,QE=ulogin(HU),ulogin(EU),ulogin(QU);chk('employee logins',PT and PE and QE)
s,w=call('/api/dept/workspace',tok=OT);chk('owner workspace has md block',s==200 and 'md' in w and set(w['md'])>={'work','targets','reviews','reports'})
# assign task to department
s,j=call('/api/dept/md/work',{'kind':'task','title':'Reduce rejection to 2%','details':'Weekly report','dept':'Production','priority':'High','due_date':'2099-01-31'},OT);tid=j.get('id');chk('MD assign task to department',s==200 and tid,j)
s,j=call('/api/dept/md/work',{'kind':'decision','title':'Approve second shift','dept':'All'},OT);did=j.get('id');chk('MD record decision (all depts)',s==200 and did,j)
s,j=call('/api/dept/md/work',{'kind':'followup','title':'Vendor delivery status','dept':'Quality','assignee':QU,'due_date':'2000-01-01'},OT);fid=j.get('id');chk('MD follow-up to a person (overdue date)',s==200 and fid,j)
chk('bad kind rejected',call('/api/dept/md/work',{'kind':'x','title':'a'},OT)[0]==400)
chk('bad department rejected',call('/api/dept/md/work',{'kind':'task','title':'a','dept':'Nope'},OT)[0]==400)
chk('bad assignee rejected',call('/api/dept/md/work',{'kind':'task','title':'a','dept':'All','assignee':'ghost'},OT)[0]==400)
chk('bad date rejected',call('/api/dept/md/work',{'kind':'task','title':'a','dept':'All','due_date':'31-01-2099'},OT)[0]==400)
# notifications
s,n=call('/api/dept/notifs',tok=PT);chk('dept head notified of MD task',any(x['kind']=='md_task' for x in n.get('items',[])))
s,n=call('/api/dept/notifs',tok=QE);chk('assignee notified of follow-up',any(x['kind']=='md_followup' for x in n.get('items',[])))
s,n=call('/api/dept/notifs',tok=PE);chk('production employee NOT notified of dept-head task',not any(x['kind']=='md_task' for x in n.get('items',[])))
# visibility
s,w=call('/api/dept/workspace',tok=PE);ids={x['id'] for x in w.get('md_work',[])};chk('prod employee sees dept task + decision, not Quality follow-up',tid in ids and did in ids and fid not in ids,ids)
s,w=call('/api/dept/workspace',tok=QE);ids={x['id'] for x in w.get('md_work',[])};chk('quality employee sees own follow-up + decision, not Production task',fid in ids and did in ids and tid not in ids,ids)
chk('employee cannot see owner md block',('md' not in w))
# permissions
chk('employee cannot assign MD task',call('/api/dept/md/work',{'kind':'task','title':'hack','dept':'All'},PE)[0]==403)
chk('employee cannot set target',call('/api/dept/md/target',{'title':'x','target':1},PE)[0]==403)
chk('employee cannot review',call('/api/dept/md/review',{'dept':'Production','rating':5},PE)[0]==403)
chk('employee cannot decide approvals',call('/api/dept/md/decide',{'m':'apr','id':1,'decision':'Approved'},PE)[0]==403)
chk('employee cannot delete MD item',call('/api/dept/md/work/delete',{'id':tid},PE)[0]==403)
chk('other dept cannot update task',call('/api/dept/md/work/update',{'id':tid,'status':'Done'},QE)[0]==403)
chk('employee cannot update decision',call('/api/dept/md/work/update',{'id':did,'status':'Done'},PE)[0]==403)
chk('invalid status rejected',call('/api/dept/md/work/update',{'id':tid,'status':'Hacked'},PE)[0]==400)
# progress back to MD
s,j=call('/api/dept/md/work/update',{'id':tid,'status':'In Progress','note':'Started'},PE);chk('dept employee updates task status',s==200,j)
s,j=call('/api/dept/md/work/update',{'id':tid,'status':'Done','note':'Rejection now 1.8%'},PT);chk('dept head completes task',s==200,j)
s,n=call('/api/dept/notifs',tok=OT);chk('MD notified of progress',any(x['kind']=='md_update' and 'Done' in x['title'] for x in n.get('items',[])))
s,w=call('/api/dept/workspace',tok=OT);t=[x for x in w['md']['work'] if x['id']==tid][0];chk('owner sees Done + note',t['status']=='Done' and 'Rejection' in t['note'])
s,j=call('/api/dept/md/work/status',{'id':fid,'status':'Blocked'},OT);chk('owner changes status',s==200)
s,j=call('/api/dept/md/work',{'id':tid,'kind':'task','title':'Reduce rejection to 1.5%','dept':'Production','priority':'Critical','status':'Done','note':'Rejection now 1.8%'},OT);chk('owner edits task',s==200)
# targets
s,j=call('/api/dept/md/target',{'title':'Monthly revenue','dept':'Company','source':'revenue','unit':'INR','target':100000,'period':'Monthly','due_date':'2099-12-31'},OT);g1=j.get('id');chk('create auto target',s==200 and g1,j)
s,j=call('/api/dept/md/target',{'title':'Customer visits','dept':'Sales','source':'manual','unit':'nos','target':20,'actual':12},OT);g2=j.get('id');chk('create manual target',s==200 and g2,j)
chk('bad source rejected',call('/api/dept/md/target',{'title':'x','source':'evil','target':1},OT)[0]==400)
chk('negative target rejected',call('/api/dept/md/target',{'title':'x','source':'manual','target':-5},OT)[0]==400)
chk('text number rejected',call('/api/dept/md/target',{'title':'x','source':'manual','target':'abc'},OT)[0]==400)
s,j=call('/api/dept/md/target',{'id':g2,'title':'Customer visits','dept':'Sales','source':'manual','unit':'nos','target':20,'actual':21},OT);chk('update manual actual',s==200)
s,w=call('/api/dept/workspace',tok=OT);gg=[x for x in w['md']['targets'] if x['id']==g2][0];chk('target persisted actual=21',gg['actual']==21 and len(w['md']['targets'])==2)
# reviews
s,j=call('/api/dept/md/review',{'dept':'Production','rating':4,'remarks':'Good month','period':'November 2026'},OT);rv=j.get('id');chk('review department head',s==200 and rv,j)
s,w=call('/api/dept/workspace',tok=OT);r0=w['md']['reviews'][0];chk('review auto-fills head name',bool(r0['head']) and r0['rating']==4)
chk('rating 6 rejected',call('/api/dept/md/review',{'dept':'Production','rating':6},OT)[0]==400)
chk('unknown department review rejected',call('/api/dept/md/review',{'dept':'Nope','rating':3},OT)[0]==400)
# approvals (apr + pur)
s,j=call('/api/save',{'m':'apr','data':{'Request Type':'Expense','Reference':'EXP-1','Requested By':'Ravi','Date':'2026-11-15','Comments':'Tool purchase','Status':'Pending'}},OT);ap=j.get('id');chk('create apr record',s==200 and ap,j)
s,j=call('/api/save',{'m':'pur','data':{'PO No':'PO-9','Vendor':'ABC','Item':'Steel','Qty':'10','Amount':'50000','Date':'2026-11-15','Remarks':'','Status':'Pending Approval'}},OT);pu=j.get('id');chk('create pur record',s==200 and pu,j)
s,j=call('/api/dept/md/decide',{'m':'apr','id':ap,'decision':'Approved','note':'ok go'},OT);chk('MD approves approval request',s==200,j)
s,j=call('/api/dept/md/decide',{'m':'pur','id':pu,'decision':'Rejected','note':'price high'},OT);chk('MD rejects purchase order',s==200,j)
s,all_=call('/api/all',tok=OT);a=[x for x in all_['d']['apr'] if x['id']==ap][0];p=[x for x in all_['d']['pur'] if x['id']==pu][0]
chk('approval stored Approved + approver + comment',a['Status']=='Approved' and a.get('Approved By') and 'MD: ok go' in a['Comments'],a)
chk('PO stored Rejected + remark',p['Status']=='Rejected' and 'MD: price high' in p['Remarks'],p)
chk('double decision blocked (409)',call('/api/dept/md/decide',{'m':'apr','id':ap,'decision':'Rejected'},OT)[0]==409)
chk('invalid module blocked',call('/api/dept/md/decide',{'m':'emp','id':1,'decision':'Approved'},OT)[0]==400)
# cleanup deletes
chk('delete MD item',call('/api/dept/md/work/delete',{'id':did},OT)[0]==200)
chk('delete missing item 404',call('/api/dept/md/work/delete',{'id':did},OT)[0]==404)
chk('delete target',call('/api/dept/md/target/delete',{'id':g1},OT)[0]==200)
chk('delete review',call('/api/dept/md/review/delete',{'id':rv},OT)[0]==200)
chk('unauthenticated blocked',call('/api/dept/md/work',{'kind':'task','title':'x'},'')[0]==401)
chk('audit trail records MD actions',any('md ' in str(x.get('act','')) for x in (call('/api/audit',tok=OT)[1] if isinstance(call('/api/audit',tok=OT)[1],list) else [])))
bad=[n for n,ok in R if not ok];print('\n%d checks, %d failed'%(len(R),len(bad)));sys.exit(1 if bad else 0)
