"""Owner-level CRUD smoke test for every module key declared in the ERP UI."""
import json,re,urllib.request as U,urllib.error,sys,os
B='http://127.0.0.1:8765'; root=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
html=open(os.path.join(root,'QMS_Project','web','index.html'),encoding='utf-8').read()
block=html.split('const M={',1)[1].split('\n};',1)[0]
mods=re.findall(r'^([A-Za-z][A-Za-z0-9_]*):\[',block,re.M)
results=[]
def ck(n,ok,detail=''):
 results.append(bool(ok));print(('PASS' if ok else 'FAIL'),n,'' if ok else detail)
def call(path,body=None,tok=''):
 data=json.dumps(body).encode() if body is not None else None
 req=U.Request(B+path,data=data,headers={'X-Tok':tok})
 try:
  with U.urlopen(req,timeout=10) as r:return r.status,json.loads(r.read() or b'{}')
 except urllib.error.HTTPError as e:return e.code,json.loads(e.read() or b'{}')
s,j=call('/api/login',{'p':'admin123'});ck('owner login',s==200,j);tok=j.get('t','')
ids=[]
for k in mods:
 s,j=call('/api/save',{'m':k,'data':{'_Module Smoke Test':'V8-'+k}},tok)
 ok=s==200 and bool(j.get('id'));ck(k+' create',ok,j);ids.append((k,j.get('id')) if ok else (k,None))
s,allj=call('/api/all',tok=tok);data=allj.get('d',{})
for k,i in ids:
 ck(k+' read',i is not None and any(r.get('id')==i and r.get('_Module Smoke Test')=='V8-'+k for r in data.get(k,[])))
for k,i in ids:
 if i is not None:
  s,j=call('/api/save',{'m':k,'id':i,'data':{'_Module Smoke Test':'V8-UPDATED-'+k}},tok);ck(k+' update',s==200,j)
s,allj=call('/api/all',tok=tok);updated=allj.get('d',{})
for k,i in ids:
 ck(k+' updated value persisted',i is not None and any(r.get('id')==i and r.get('_Module Smoke Test')=='V8-UPDATED-'+k for r in updated.get(k,[])))
for k,i in ids:
 if i is not None:
  s,j=call('/api/del',{'id':i},tok);ck(k+' delete',s==200,j)
print('\nMODULE TOTAL',sum(results),'/',len(results),'passed across',len(mods),'modules');sys.exit(0 if all(results) else 1)
