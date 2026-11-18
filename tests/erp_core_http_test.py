"""HTTP integration checks for the additive Finance & Operations API.
Run against a disposable fresh server: python QMS_Project/server.py --nobrowser
"""
import json,sys,urllib.request as U,urllib.error as E
B='http://127.0.0.1:8765';R=[]
def ck(name,ok,detail=''):
 R.append(bool(ok));print(('PASS' if ok else 'FAIL'),name,'' if ok else detail)
def call(path,body=None,tok=''):
 data=json.dumps(body).encode() if body is not None else None
 headers={'Content-Type':'application/json'}
 if tok: headers['X-Tok']=tok
 req=U.Request(B+path,data=data,headers=headers)
 try:
  with U.urlopen(req,timeout=8) as r:return r.status,json.loads(r.read() or b'{}')
 except E.HTTPError as e:return e.code,json.loads(e.read() or b'{}')
s,j=call('/api/login',{'p':'admin123'});owner=j.get('t','');ck('owner login',s==200)
s,d=call('/api/erp/data',tok=owner);ck('owner reads ERP data',s==200 and len(d.get('accounts',[]))>=16)
s,j=call('/api/user',{'a':'add','i':'erpstaff','name':'ERP Staff','dept':'Accounts','role':'emp','p':'demo123'},owner);ck('create non-owner test user',s==200)
s,j=call('/api/ulogin',{'i':'erpstaff','p':'demo123'});staff=j.get('t','');ck('employee login',s==200)
s,_=call('/api/erp/data',tok=staff);ck('employee denied ERP data',s==403)
s,_=call('/api/erp/action',{'action':'item_add','sku':'DENIED','name':'Denied','uom':'EA'},staff);ck('employee denied ERP writes',s==403)
s,_=call('/api/erp/action',{'action':'item_add','sku':'CORE-RM','name':'Core Raw Material','uom':'KG','opening_qty':10,'opening_cost':20,'reorder':2},owner);ck('create item master',s==200)
s,_=call('/api/erp/action',{'action':'stock_move','sku':'CORE-RM','direction':'IN','move_type':'Receipt','date':'2026-11-20','qty':5,'unit_cost':40},owner);ck('stock receipt',s==200)
s,_=call('/api/erp/action',{'action':'stock_move','sku':'CORE-RM','direction':'OUT','move_type':'Adjustment Decrease','date':'2026-11-21','qty':2},owner);ck('stock adjustment decrease',s==200)
s,_=call('/api/erp/action',{'action':'stock_move','sku':'CORE-RM','direction':'IN','move_type':'Issue','date':'2026-11-21','qty':1},owner);ck('reject direction/type mismatch',s==400)
s,_=call('/api/erp/action',{'action':'stock_move','sku':'CORE-RM','direction':'OUT','move_type':'Issue','date':'2026-11-19','qty':11},owner);ck('reject backdated issue using future receipt',s==400)
s,d=call('/api/erp/data',tok=owner);it=next(x for x in d['items'] if x['sku']=='CORE-RM');ck('stock ledger on-hand value',it['on_hand']==13)
s,_=call('/api/erp/action',{'action':'item_add','sku':'CORE-FG','name':'Core Finished Good','uom':'EA'},owner);ck('create finished item',s==200)
s,_=call('/api/erp/action',{'action':'bom_set','parent_sku':'CORE-FG','component_sku':'CORE-RM','qty':2},owner);ck('save BOM line',s==200)
s,j=call('/api/erp/action',{'action':'mrp','sku':'CORE-FG','demand':10},owner);c=j.get('mrp',{}).get('components',[{}])[0];ck('MRP gross/net requirement',s==200 and c.get('gross_requirement')==20 and c.get('net_requirement')==7)
s,_=call('/api/erp/action',{'action':'journal_post','date':'2026-11-15','ref':'CORE-BAD','lines':[{'account_code':'1010','debit':100},{'account_code':'4000','credit':99}]},owner);ck('reject unbalanced journal',s==400)
s,_=call('/api/erp/action',{'action':'journal_post','date':'2026-11-15','ref':'CORE-BANK-1','memo':'Customer receipt','lines':[{'account_code':'1010','debit':100},{'account_code':'4000','credit':100}]},owner);ck('post balanced journal',s==200)
s,_=call('/api/erp/action',{'action':'journal_post','date':'2026-11-15','ref':'CORE-BANK-1','lines':[{'account_code':'1010','debit':100},{'account_code':'4000','credit':100}]},owner);ck('reject duplicate journal reference',s==400)
s,d=call('/api/erp/data',tok=owner);jid=next(x['id'] for x in d['journals'] if x['ref']=='CORE-BANK-1')
s,_=call('/api/erp/action',{'action':'bank_line_add','bank_account_code':'1010','date':'2026-11-15','ref':'CORE-UTR-1','description':'Customer receipt','amount':100},owner);ck('add bank statement line',s==200)
s,d=call('/api/erp/data',tok=owner);sid=next(x['id'] for x in d['bank_stmt'] if x['ref']=='CORE-UTR-1')
s,_=call('/api/erp/action',{'action':'bank_match','statement_id':sid,'journal_id':jid},owner);ck('match bank line to journal',s==200)
s,_=call('/api/erp/action',{'action':'bank_line_add','bank_account_code':'1010','date':'2026-11-15','ref':'CORE-UTR-2','description':'Duplicate journal test','amount':100},owner);ck('add second bank line',s==200)
s,d=call('/api/erp/data',tok=owner);sid2=next(x['id'] for x in d['bank_stmt'] if x['ref']=='CORE-UTR-2')
s,_=call('/api/erp/action',{'action':'bank_match','statement_id':sid2,'journal_id':jid},owner);ck('reject journal matched twice',s==400)
s,_=call('/api/erp/action',{'action':'tax_doc','doc_type':'Sales','date':'2026-11-15','doc_no':'CORE-INV-1','party':'Test Customer','taxable':100,'cgst':9,'sgst':9,'total':118,'status':'Posted'},owner);ck('save GST document',s==200)
s,j=call('/api/erp/gst?from=2026-11-01&to=2026-11-30',tok=owner);ck('GST period summary',s==200 and j.get('summary',[{}])[0].get('total')==118)
s,_=call('/api/erp/gst?from=2026-11-30&to=2026-11-01',tok=owner);ck('reject reversed GST report dates',s==400)
print('\nERP CORE HTTP TOTAL',sum(R),'/',len(R),'passed');sys.exit(0 if all(R) else 1)
