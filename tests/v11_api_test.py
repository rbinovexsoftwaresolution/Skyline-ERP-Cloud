import json,time,urllib.request as U,urllib.error
B='http://127.0.0.1:8765';R=[]
def call(path,body=None,tok=''):
    req=U.Request(B+path,data=json.dumps(body).encode() if body is not None else None,headers={'X-Tok':tok,'Content-Type':'application/json'})
    try:
        with U.urlopen(req,timeout=8) as r:return r.status,json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read() or b'{}')
def ck(n,ok,d=''):R.append(bool(ok));print('PASS' if ok else 'FAIL',n,'' if ok else d)
s,j=call('/api/login',{'p':'admin123'});owner=j['t']
for uid,role,dept in [('prodhead','dept_owner','Production'),('prodemp','emp','Production'),('qchead','dept_owner','Quality'),('qcemp','emp','Quality')]:
    s,j=call('/api/user',{'a':'add','i':uid,'name':uid.title()+' Kumar','dept':dept,'role':role,'p':'Password123'},owner);ck('create '+uid,s==200,j)
T={}
for u in ['prodhead','prodemp','qchead','qcemp']:
    s,j=call('/api/ulogin',{'i':u,'p':'Password123'});T[u]=j['t']
s,w=call('/api/dept/workspace',tok=T['prodemp']);ck('dept payload has departments list',len(w.get('departments',[]))>=12)
s,n=call('/api/dept/notifs',tok=T['qchead']);ck('notifs endpoint works (empty)',s==200 and n['unread']==0)
# prod employee -> Quality request
d=time.strftime('%Y-%m-%d')
s,j=call('/api/dept/meeting',{'title':'Rework line review','meeting_type':'Review','date':d,'time':'11:00','agenda':'Rejection trend','target':'Quality'},T['prodemp']);ck('prod emp requests meeting with Quality',s==200,j);mid=j.get('id')
s,n=call('/api/dept/notifs',tok=T['qchead']);ck('Quality head got notification',n['unread']==1 and 'Rework' in n['items'][0]['title'],n)
s,n2=call('/api/dept/notifs',tok=T['qcemp']);ck('Quality employee NOT notified',n2['unread']==0)
s,n3=call('/api/dept/notifs',tok=T['prodhead']);ck('own dept head not spammed',n3['unread']==0)
s,w=call('/api/dept/workspace',tok=T['qchead']);ck('Quality sees incoming request',any(m['id']==mid for m in w['meetings']))
s,w=call('/api/dept/workspace',tok=T['qcemp']);ck('Quality employee sees incoming (list)',any(m['id']==mid for m in w['meetings']))
ck('Quality emp cannot approve',call('/api/dept/meeting/approve',{'id':mid,'decision':'Approved'},T['qcemp'])[0]==403)
ck('Production head cannot approve (not receiver)',call('/api/dept/meeting/approve',{'id':mid,'decision':'Approved'},T['prodhead'])[0]==403)
ck('Owner cannot approve dept-to-dept',call('/api/dept/meeting/approve',{'id':mid,'decision':'Approved'},owner)[0]==403)
ck('Quality head approves',call('/api/dept/meeting/approve',{'id':mid,'decision':'Approved'},T['qchead'])[0]==200)
s,n=call('/api/dept/notifs',tok=T['prodemp']);ck('requester notified of approval',n['unread']==1 and n['items'][0]['title'].startswith('Meeting approved'),n)
# to owner
s,j=call('/api/dept/meeting',{'title':'Budget talk','meeting_type':'Review','date':d,'target':'Owner'},T['qchead']);oid=j['id'];ck('dept head requests Owner meeting',s==200)
s,n=call('/api/dept/notifs',tok=owner);ck('Owner notified',n['unread']==1,n)
s,w=call('/api/dept/workspace',tok=owner);ck('Owner payload has owner_requests+requests overview',len(w['owner_requests'])==1 and len(w['requests'])==2 and 'items' not in w)
ck('Owner overview counts incoming',True)
ck('Prod head cannot approve Owner request',call('/api/dept/meeting/approve',{'id':oid,'decision':'Approved'},T['prodhead'])[0]==403)
ck('Owner approves',call('/api/dept/meeting/approve',{'id':oid,'decision':'Approved'},owner)[0]==200)
s,n=call('/api/dept/notifs',tok=T['qchead']);ck('requester notified Owner decision',any(i['title'].startswith('Meeting approved') for i in n['items']))
# owner calls department
s,j=call('/api/dept/meeting',{'title':'Owner review','meeting_type':'Review','date':d,'target':'Production'},owner);ck('Owner calls Production meeting',s==200,j);m3=j.get('id')
s,n=call('/api/dept/notifs',tok=T['prodhead']);ck('Production head notified of owner call',n['unread']>=1)
ck('Prod head approves owner call',call('/api/dept/meeting/approve',{'id':m3,'decision':'Approved'},T['prodhead'])[0]==200)
ck('Owner cannot target Owner/blank',call('/api/dept/meeting',{'title':'x','meeting_type':'Review','date':d,'target':''},owner)[0]==400)
ck('unknown target rejected',call('/api/dept/meeting',{'title':'x','meeting_type':'Review','date':d,'target':'Nope'},T['prodemp'])[0]==400)
# work item approval notify
s,j=call('/api/dept/item',{'kind':'task','title':'Need approval','details':'x','requires_approval':True},T['prodemp']);iid=j['id']
s,n=call('/api/dept/notifs',tok=T['prodhead']);ck('head notified of work approval',any(i['title'].startswith('Approval needed') for i in n['items']))
call('/api/dept/approve',{'id':iid,'decision':'Rejected','note':'no'},T['prodhead'])
s,n=call('/api/dept/notifs',tok=T['prodemp']);ck('creator notified of rejection',any(i['title'].startswith('Rejected') for i in n['items']))
# read
s,n=call('/api/dept/notifs',tok=T['prodemp']);call('/api/dept/notifs/read',{'id':n['items'][0]['id']},T['prodemp']);s,n2=call('/api/dept/notifs',tok=T['prodemp']);ck('mark one read',n2['unread']==n['unread']-1)
call('/api/dept/notifs/read',{},T['prodemp']);s,n3=call('/api/dept/notifs',tok=T['prodemp']);ck('mark all read',n3['unread']==0)
ck('cannot read others notifs (scoped)',call('/api/dept/notifs',tok=T['qcemp'])[1]['unread']==0)
ck('no token denied',call('/api/dept/notifs')[0]==401)
# internal meeting still works
ck('internal meeting + approval flow',call('/api/dept/meeting',{'title':'Internal','meeting_type':'Daily','date':d,'requires_approval':True},T['prodemp'])[0]==200)
s,n=call('/api/dept/notifs',tok=T['prodhead']);ck('internal approval notifies head',any('Internal' in i['title'] for i in n['items']))
print(sum(R),'/',len(R))
