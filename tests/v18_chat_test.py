"""Skyline ERP v1.8 test: internal messaging. Start a FRESH server: SKYLINE_SETUP_KEY=TEST-KEY-1234 PORT=8799 python QMS_Project/server_production.py --nobrowser ; then python tests/v18_chat_test.py"""
import json,urllib.request,urllib.error,os
BASE=os.environ.get("BASE","http://127.0.0.1:8799")
def call(path,body=None,tok=''):
    u=BASE+path+('&' if '?' in path else '?')+'tok='+tok
    d=json.dumps(body).encode() if body is not None else None
    rq=urllib.request.Request(u,data=d,method='POST' if d is not None else 'GET')
    try:
        with urllib.request.urlopen(rq,timeout=20) as r:
            b=r.read()
            try:return r.status,json.loads(b or b'{}')
            except Exception:return r.status,b
    except urllib.error.HTTPError as e:
        try:return e.code,json.loads(e.read() or b'{}')
        except Exception:return e.code,{}
def seed():
    st,j=call('/api/setup/owner',{'key':'TEST-KEY-1234','name':'BB Dahake','company':'SKYLINE PROJECT & ENGINEERS','email':'','password':'Skyline2026x'});OT=j.get('t','')
    for uid,dept,role in [('prodemp','Production','emp'),('prodhead','Production','dept_owner'),('qualemp','Quality','emp'),('saleshead','Sales','dept_owner'),('salesemp','Sales','emp'),('accemp','Accounts','emp')]:
        call('/api/user',{'a':'add','i':uid,'name':uid.title(),'dept':dept,'role':role,'p':'secret123'},OT)
    call('/api/cpa/customer',{'a':'add','uid':'acme.pune','password':'Acme2026ok','company':'Acme Power Pvt Ltd','contact':'Ravi','phone':'9999999999','email':'r@acme.com','gst':'27abcde1234f1z5','city':'Pune'},OT)
    return OT
def ul(u,p='secret123'):
    return call('/api/ulogin',{'i':u,'p':p,'o':''})[1].get('t','')
OT=seed();PE=ul('prodemp');QE=ul('qualemp');SH=ul('saleshead');CU=ul('acme.pune','Acme2026ok')
R=[]
def chk(n,c,x=''):R.append(bool(c));print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
s,j=call('/api/chat/people',None,PE);chk('people list',s==200 and any(x['uid']=='owner' for x in j) and all(x['uid']!='prodemp' for x in j) and any(x['uid']=='qualemp' for x in j),j)
s,j=call('/api/chat/send',{'th':'dm:prodemp|qualemp','body':'Please inspect WO-1182'},PE);chk('dm send',s==200,j)
s,j=call('/api/chat/send',{'th':'dm:prodemp|qualemp','body':'x'},QE);chk('reply',s==200,j)
s,j=call('/api/chat/msgs?th=dm:prodemp|qualemp&open=1',None,QE);chk('qual reads dm',s==200 and len(j['msgs'])==2,j)
s,j=call('/api/chat/msgs?th=dm:prodemp|qualemp',None,SH);chk('3rd person blocked',s==403,j)
s,j=call('/api/chat/send',{'th':'dm:prodemp|saleshead','body':'hi'},QE);chk('cannot post into others dm',s==403,j)
s,j=call('/api/chat/send',{'th':'dm:prodemp|nobody','body':'hi'},PE);chk('unknown person',s in(403,404),j)
s,j=call('/api/chat/threads',None,PE);t=j['threads'];chk('threads',s==200 and any(x['th']=='dm:prodemp|qualemp' and x['unread']==1 for x in t),j)
chk('prod sees own dept channel only',[x['th'] for x in t if x['kind']=='dept']==['dept:Production'],t)
s,j=call('/api/chat/msgs?th=dept:Quality',None,PE);chk('other dept channel blocked',s==403,j)
s,j=call('/api/chat/send',{'th':'dept:Production','body':'Shift A handover done'},PE);chk('dept send',s==200,j)
s,j=call('/api/chat/send',{'th':'all','body':'Holiday notice'},OT);chk('owner broadcast',s==200,j)
s,j=call('/api/chat/threads',None,QE);chk('qual unread all',any(x['th']=='all' and x['unread']==1 for x in j['threads']),j)
s,j=call('/api/chat/threads',None,OT);chk('owner sees all depts',len([x for x in j['threads'] if x['kind']=='dept'])>=5,[x['th'] for x in j['threads']])
s,j=call('/api/dept/notifs',None,QE);chk('banner notification created',any(n['kind']=='chat' for n in j.get('items',[])),j)
chk('customer blocked',call('/api/chat/threads',None,CU)[0]==403 and call('/api/chat/send',{'th':'all','body':'hi'},CU)[0]==403)
chk('empty rejected',call('/api/chat/send',{'th':'all','body':'  '},PE)[0]==400)
chk('long rejected',call('/api/chat/send',{'th':'all','body':'a'*1001},PE)[0]==400)
print(sum(R),'/',len(R))
