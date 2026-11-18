# Run against a FRESH server (no owner yet). Usage: python v14_setup_live_test.py SETUP_KEY
import json,sys,urllib.request as U,urllib.error
B='http://127.0.0.1:8765';K=sys.argv[1];ok=[]
def call(p,b=None,t=''):
    r=U.Request(B+p,data=json.dumps(b).encode() if b is not None else None,headers={'X-Tok':t})
    try:x=U.urlopen(r,timeout=8);return x.status,json.loads(x.read() or b'{}')
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read() or b'{}')
def T(n,c):ok.append(c);print('PASS' if c else 'FAIL',n)
T('setup open',call('/api/setup/status')[1]['open'] is True)
T('wrong key 403',call('/api/setup/owner',{'key':'SKY-AAAA-AAAA-AAAA','name':'A B','company':'C D','password':'Strong#123'})[0]==403)
T('admin123 refused',call('/api/setup/owner',{'key':K,'name':'A B','company':'C D','password':'admin123'})[0]==400)
s,j=call('/api/setup/owner',{'key':K,'name':'Asha Rao','company':'Acme','password':'Strong#123'});T('signup ok',s==200 and bool(j.get('t')))
T('second signup 409',call('/api/setup/owner',{'key':K,'name':'X Y','company':'Z Z','password':'Strong#123'})[0]==409)
T('owner login',call('/api/login',{'p':'Strong#123'})[0]==200)
t=j['t'];T('live snapshot',call('/api/live/snapshot',t=t)[1].get('tiles') is not None)
T('onboarding',call('/api/onboarding',t=t)[1]['total']==8)
print(sum(ok),'/',len(ok))
