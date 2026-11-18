"""V8 customer QR feedback tests. Run against a fresh local server on port 8765."""
import json, urllib.request as U, urllib.error, urllib.parse as P, sys
B='http://127.0.0.1:8765'; R=[]
def ck(n,x,d=''):
 R.append(bool(x)); print(('PASS' if x else 'FAIL'),n,'' if x else d)
def req(path,body=None,tok=None):
 data=json.dumps(body).encode() if body is not None else None
 h={}
 if tok:h['X-Tok']=tok
 q=U.Request(B+path,data=data,headers=h)
 try:
  with U.urlopen(q,timeout=8) as r:return r.status,r.read(),r.headers
 except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
s,b,_=req('/api/login',{'p':'admin123'}); ck('owner login',s==200); tok=json.loads(b)['t']
# Ensure the department exists for the public form.
s,b,_=req('/api/save',{'m':'dept','data':{'Department Name':'Feedback QA','Status':'Active'}},tok); ck('create feedback test department',s==200,b)
s,b,_=req('/api/pubdepts'); j=json.loads(b); ck('public department list includes department',s==200 and 'Feedback QA' in j.get('depts',[]),j)
url='http://127.0.0.1:8765/feedback.html?d=Feedback%20QA'
s,b,h=req('/api/qr.svg?data='+P.quote(url,safe=''))
ck('QR endpoint returns SVG without exposing login token',s==200 and 'image/svg+xml' in h.get('Content-Type','') and b'<svg' in b,b[:120])
ck('QR SVG includes dark QR modules',b'M' in b and b'<path' in b)
s,b,_=req('/api/qr.svg?data='+P.quote('javascript:alert(1)',safe='')); ck('reject non-http QR payload',s==400)
s,b,_=req('/api/pubfb',{'dept':'Feedback QA','rating':4,'area':'Product Quality','type':'Feedback','details':'QR scan feedback test','name':'Demo Customer'})
ck('public customer feedback submit',s==200 and json.loads(b).get('ok')==1,b)
s,b,_=req('/api/all',tok=tok); d=json.loads(b).get('d',{}); rows=d.get('cust',[])
ck('feedback appears in ERP customer register',any(x.get('Details')=='QR scan feedback test' and x.get('Area')=='Product Quality' and x.get('Department')=='Feedback QA' for x in rows))
html=open('QMS_Project/web/feedback.html',encoding='utf-8').read(); app=open('QMS_Project/web/index.html',encoding='utf-8').read(); demo=open('1_DEMO_double_click.html',encoding='utf-8').read()
ck('public form includes star rating and rating area','Select a rating' in html and 'What are you rating?' in html and 'Product Quality' in html)
ck('admin module includes QR generation and print','/api/qr.svg' in app and 'fbPrint' in app)
ck('standalone demo includes local feedback handler','/api/pubfb' in demo and 'localStorage' in demo)
print('\nFEEDBACK TOTAL',sum(R),'/',len(R),'passed'); sys.exit(0 if all(R) else 1)
