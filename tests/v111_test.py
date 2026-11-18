"""v1.1.1 tests: personal pad, daily greeting, approval/permission/validation rules. Run against a fresh server."""
import json,urllib.request as U,urllib.error,sys
B='http://127.0.0.1:8765';R=[]
def call(p,b=None,t=''):
    r=U.Request(B+p,data=json.dumps(b).encode() if b is not None else None,headers={'X-Tok':t})
    try:
        x=U.urlopen(r,timeout=8);return x.status,json.loads(x.read() or b'{}')
    except urllib.error.HTTPError as e:
        try:return e.code,json.loads(e.read() or b'{}')
        except Exception:return e.code,{}
def ck(n,ok,d=''):R.append(bool(ok));print(('PASS' if ok else 'FAIL'),n,'' if ok else d)
s,j=call('/api/login',{'p':'admin123'});O=j['t']
for u,n,d,r in[('e1','Emp One','Production','emp'),('e2','Emp Two','Production','emp'),('a1','Acc One','Accounts','emp'),('h1','HR One','HR','hr'),('d1','Prod Head','Production','dept_owner'),('tv1','TV','Quality','tv')]:
    call('/api/user',{'a':'add','i':u,'name':n,'dept':d,'role':r,'p':'demo123'},O)
L=lambda u:call('/api/ulogin',{'i':u,'p':'demo123'})[1]['t']
E1,E2,A1,H1,D1,TV=[L(x) for x in('e1','e2','a1','h1','d1','tv1')]
# personal pad
s,j=call('/api/my/note',{'note':'e1 secret','color':'pink','pinned':True},E1);ck('emp adds personal note',s==200,j);nid=j.get('id')
call('/api/my/note',{'note':'owner secret'},O);call('/api/my/note',{'note':'hr secret'},H1)
ck('emp sees only own notes',[n['note'] for n in call('/api/my/notes',t=E1)[1]['notes']]==['e1 secret'])
ck('owner sees only own notes',[n['note'] for n in call('/api/my/notes',t=O)[1]['notes']]==['owner secret'])
ck('other emp cannot see/delete note',call('/api/my/note/delete',{'id':nid},E2)[0]==404 and len(call('/api/my/notes',t=E1)[1]['notes'])==1)
ck('other emp cannot edit note',call('/api/my/note',{'id':nid,'note':'hack'},E2)[0]==404)
ck('edit own note',call('/api/my/note',{'id':nid,'note':'e1 edited','color':'blue'},E1)[0]==200 and call('/api/my/notes',t=E1)[1]['notes'][0]['note']=='e1 edited')
ck('empty / bad colour rejected',call('/api/my/note',{'note':' '},E1)[0]==400 and call('/api/my/note',{'note':'x','color':'red'},E1)[0]==400)
ck('too long rejected',call('/api/my/note',{'note':'x'*1001},E1)[0]==400)
ck('TV has no pad',call('/api/my/notes',t=TV)[0]==403 and call('/api/my/note',{'note':'x'},TV)[0]==403)
ck('delete own note',call('/api/my/note/delete',{'id':nid},E1)[0]==200 and call('/api/my/notes',t=E1)[1]['notes']==[])
ck('pad requires login',call('/api/my/notes')[0]==401)
# daily greeting
ck('first login of day -> greet',call('/api/my/greet',t=E1)[1].get('first') is True)
ck('still first until greeting actually played',call('/api/my/greet',t=E1)[1].get('first') is True)
call('/api/my/greet/done',{},E1)
ck('after played -> no greet same day',call('/api/my/greet',t=E1)[1].get('first') is False)
ck('other user greeted separately',call('/api/my/greet',t=E2)[1].get('first') is True)
call('/api/my/greet/done',{},O)
ck('owner greeted once',call('/api/my/greet',t=O)[1].get('first') is False)
ck('TV no greet done',call('/api/my/greet/done',{},TV)[0]==403)
# approvals
s,j=call('/api/save',{'m':'apr','data':{'Request Type':'Expense','Requested By':'e1','Status':'Approved','Approved By':'e1'}},E1);ck('emp cannot self-approve on create',s==403,(s,j))
s,j=call('/api/save',{'m':'apr','data':{'Request Type':'Expense','Requested By':'e1','Status':'Pending'}},E1);ck('emp can submit pending request',s==200,j);aid=j.get('id')
ck('emp cannot flip own to Approved',call('/api/save',{'m':'apr','id':aid,'data':{'Request Type':'Expense','Status':'Approved'}},E1)[0]==403)
# dept_owner same dept: e1 record has _dept Production, d1 Production
s,j=call('/api/save',{'m':'apr','id':aid,'data':{'Request Type':'Expense','Requested By':'e1','Status':'Approved'}},D1);ck('dept owner can approve same-dept request',s==200,(s,j))
rec=[r for r in call('/api/all',t=O)[1]['d']['apr'] if r['id']==aid][0];ck('Approved By stamped with approver real name',rec.get('Approved By')=='Prod Head',rec)
s,j=call('/api/save',{'m':'apr','data':{'Request Type':'Expense','Status':'Pending'}},D1);did=j['id']
ck('dept owner cannot approve own request',call('/api/save',{'m':'apr','id':did,'data':{'Request Type':'Expense','Status':'Approved'}},D1)[0]==403)
# leave
s,j=call('/api/save',{'m':'lve','data':{'Employee':'Emp One','Leave Type':'Casual','From':'2026-12-01','To':'2026-12-02','Status':'Pending'}},E1);ck('emp can apply leave',s==200,(s,j));lid=j.get('id')
ck('emp cannot approve own leave',call('/api/save',{'m':'lve','id':lid,'data':{'Status':'Approved'}},E1)[0]==403)
ck('HR approves leave',call('/api/save',{'m':'lve','id':lid,'data':{'Employee':'Emp One','Leave Type':'Casual','From':'2026-12-01','To':'2026-12-02','Status':'Approved'}},H1)[0]==200)
ck('leave To<From rejected',call('/api/save',{'m':'lve','data':{'Employee':'x','From':'2026-12-05','To':'2026-12-01'}},O)[0]==400)
# permissions
ck('production emp cannot create Accounts voucher',call('/api/save',{'m':'acc','data':{'Voucher No':'V1','Amount':'100'}},E1)[0]==403)
ck('accounts emp can create voucher',call('/api/save',{'m':'acc','data':{'Voucher No':'V1','Amount':'100'}},A1)[0]==200)
ck('accounts emp cannot create employee master',call('/api/save',{'m':'emp','data':{'Full Name':'Z'}},A1)[0]==403)
ck('accounts emp cannot read employee master',not call('/api/all',t=A1)[1]['d'].get('emp'))
call('/api/save',{'m':'emp','data':{'Employee ID':'E001','Full Name':'Ram','Salary':'50000'}},H1)
ck('production emp cannot read employees',not call('/api/all',t=E1)[1]['d'].get('emp'))
ck('HR reads employees',bool(call('/api/all',t=H1)[1]['d'].get('emp')))
s,j=call('/api/save',{'m':'prd','data':{'Work Order No':'W1','Target Qty':'100','Done Qty':'10','Status':'Open'}},E2);pid=j['id']
ck('colleague cannot edit others record',call('/api/save',{'m':'prd','id':pid,'data':{'Done Qty':'20','Target Qty':'100'}},E1)[0]==403)
ck('colleague cannot delete others record',call('/api/del',{'id':pid},E1)[0]==403)
ck('dept owner can edit dept record',call('/api/save',{'m':'prd','id':pid,'data':{'Work Order No':'W1','Done Qty':'20','Target Qty':'100','Status':'Open'}},D1)[0]==200)
ck('owner of record can edit',call('/api/save',{'m':'prd','id':pid,'data':{'Work Order No':'W1','Done Qty':'30','Target Qty':'100','Status':'Open'}},E2)[0]==200)
ck('other dept owner cannot edit',call('/api/save',{'m':'prd','id':pid,'data':{'Done Qty':'1'}},call('/api/ulogin',{'i':'h1','p':'demo123'})[1]['t'])[0]==403)
ck('owner can delete anything',call('/api/del',{'id':pid},O)[0]==200)
# validation
V=lambda m,d:call('/api/save',{'m':m,'data':d},O)
ck('duplicate Employee ID rejected',V('emp',{'Employee ID':'e001','Full Name':'Dup'})[0]==400)
ck('Done > Target rejected',V('prd',{'Work Order No':'W9','Target Qty':'10','Done Qty':'50'})[0]==400)
ck('negative stock rejected',V('inv',{'Item':'Bolt','Stock Qty':'-5'})[0]==400)
ck('text in number rejected',V('inv',{'Item':'Bolt','Min Stock':'abc'})[0]==400)
ck('valid stock accepted',V('inv',{'Item':'Bolt','Stock Qty':'1,200','Min Stock':'50'})[0]==200)
ck('progress >100 rejected',V('pm',{'Project Name':'P','Progress %':'150'})[0]==400)
ck('project end<start rejected',V('pm',{'Project Name':'P','Start':'2026-05-01','End':'2026-01-01'})[0]==400)
ck('GRN accepted+rejected>received rejected',V('grn',{'GRN No':'G1','Qty Received':'10','Accepted Qty':'8','Rejected Qty':'5'})[0]==400)
s,j=V('pay',{'Employee':'Ram','Month':'Nov 2026','Basic':'30000','Allowances':'5000','Deductions':'1500','Net Pay':'1'});ck('payroll net pay auto-calculated',s==200)
npay=[r for r in call('/api/all',t=O)[1]['d']['pay'] if r['id']==j['id']][0]['Net Pay'];ck('net pay = 33500',npay=='33500',npay)
ck('duplicate payroll month rejected',V('pay',{'Employee':'ram','Month':'nov 2026','Basic':'1'})[0]==400)
print('\nV1.1.1 TOTAL',sum(R),'/',len(R));sys.exit(0 if all(R) else 1)
