"""V8 smoke tests for new registers, shell version, and hybrid client assets.
Requires the server running on a fresh data folder: python QMS_Project/server.py --nobrowser
"""
import json, os, urllib.request as U, sys
B='http://127.0.0.1:8765'; results=[]
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS' if ok else 'FAIL'), name, '' if ok else detail)
def get(path):
    with U.urlopen(B+path, timeout=8) as r: return r.status, r.read(), r.headers

def post(path, body, token):
    req=U.Request(B+path, data=json.dumps(body).encode(), headers={'X-Tok':token, 'Content-Type':'application/json'})
    with U.urlopen(req, timeout=8) as r: return r.status, json.loads(r.read() or b'{}')

status, raw, _ = get('/api/ping'); ping=json.loads(raw)
check('server ping reports V8', status==200 and ping.get('v')==8, ping)
_, login=post('/api/login', {'p':'admin123'}, '')
tok=login['t']
records={
 'prq': {'Request No':'PRQ-V7-001','Requesting Department':'Production','Quantity':'25','Status':'Pending Approval'},
 'grn': {'GRN No':'GRN-V7-001','PO No':'PO-V7-001','Qty Received':'25','Incoming QC':'Pending'},
 'miv': {'Transaction No':'MIV-V7-001','Transaction Type':'Issue','Quantity':'5','Status':'Draft'},
 'ast': {'Asset ID':'AST-V7-001','Asset Name':'Demo machine','Status':'Active'}
}
for module, data in records.items():
    status, out=post('/api/save', {'m':module,'data':data}, tok)
    check(module+' register accepts and stores records', status==200 and bool(out.get('id')), out)
status, raw, _=get('/api/all?tok='+tok); all_data=json.loads(raw).get('d',{})
for module, data in records.items():
    check(module+' record readable after save', any(r.get('id') and r.get('Request No',r.get('GRN No',r.get('Transaction No',r.get('Asset ID')))) in [data.get('Request No'),data.get('GRN No'),data.get('Transaction No'),data.get('Asset ID')] for r in all_data.get(module,[])), all_data.get(module,[]))
root=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
html=open(os.path.join(root,'QMS_Project','web','index.html'),encoding='utf-8').read()
demo=open(os.path.join(root,'1_DEMO_double_click.html'),encoding='utf-8').read()
for key in ['prq','grn','miv','ast']:
    check('main UI defines '+key, key+':[' in html, key)
    check('standalone demo includes '+key, key+':[' in demo, key)
check('demo has local-storage fallback', "location.protocol==='file:'" in demo and 'qms_off_v1' in demo)
sw=open(os.path.join(root,'QMS_Project','web','sw.js'),encoding='utf-8').read();check('service worker v1.1.1 caches department workspace', 'skyline-shell-v1.1.1' in sw and '/department_workspace.html' in sw)
check('Windows launcher supports LOCAL and shared URL', 'LOCAL' in open(os.path.join(root,'Windows_Client','SKYLINE_APP.bat'),encoding='utf-8').read() and 'url.txt' in open(os.path.join(root,'Windows_Client','SKYLINE_APP.bat'),encoding='utf-8').read())
print('\nV8 TOTAL',sum(results),'/',len(results),'passed')
sys.exit(0 if all(results) else 1)
