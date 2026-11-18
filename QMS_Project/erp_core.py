"""Additive transactional ERP core for Skyline ERP. Standard library + SQLite only."""
import sqlite3, json, datetime

SCHEMA = '''
CREATE TABLE IF NOT EXISTS erp_accounts(code TEXT PRIMARY KEY,name TEXT NOT NULL,kind TEXT NOT NULL CHECK(kind IN('Asset','Liability','Equity','Income','Expense')),opening REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS erp_journals(id INTEGER PRIMARY KEY AUTOINCREMENT,doc_date TEXT NOT NULL,ref TEXT NOT NULL UNIQUE,memo TEXT NOT NULL DEFAULT '',status TEXT NOT NULL DEFAULT 'Posted',created_by TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS erp_lines(id INTEGER PRIMARY KEY AUTOINCREMENT,journal_id INTEGER NOT NULL REFERENCES erp_journals(id) ON DELETE CASCADE,account_code TEXT NOT NULL REFERENCES erp_accounts(code),debit REAL NOT NULL DEFAULT 0,credit REAL NOT NULL DEFAULT 0,party TEXT NOT NULL DEFAULT '',tax_rate REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS erp_items(sku TEXT PRIMARY KEY,name TEXT NOT NULL,uom TEXT NOT NULL,reorder REAL NOT NULL DEFAULT 0,opening_qty REAL NOT NULL DEFAULT 0,opening_cost REAL NOT NULL DEFAULT 0,active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS erp_stock_moves(id INTEGER PRIMARY KEY AUTOINCREMENT,move_date TEXT NOT NULL,sku TEXT NOT NULL REFERENCES erp_items(sku),qty REAL NOT NULL CHECK(qty<>0),unit_cost REAL NOT NULL DEFAULT 0,move_type TEXT NOT NULL,ref TEXT NOT NULL DEFAULT '',memo TEXT NOT NULL DEFAULT '',created_by TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS erp_bom(parent_sku TEXT NOT NULL REFERENCES erp_items(sku),component_sku TEXT NOT NULL REFERENCES erp_items(sku),qty REAL NOT NULL CHECK(qty>0),PRIMARY KEY(parent_sku,component_sku),CHECK(parent_sku<>component_sku));
CREATE TABLE IF NOT EXISTS erp_tax_docs(id INTEGER PRIMARY KEY AUTOINCREMENT,doc_type TEXT NOT NULL CHECK(doc_type IN('Sales','Purchase')),doc_date TEXT NOT NULL,doc_no TEXT NOT NULL,party TEXT NOT NULL,gstin TEXT NOT NULL DEFAULT '',place_of_supply TEXT NOT NULL DEFAULT '',taxable REAL NOT NULL,cgst REAL NOT NULL DEFAULT 0,sgst REAL NOT NULL DEFAULT 0,igst REAL NOT NULL DEFAULT 0,total REAL NOT NULL,status TEXT NOT NULL DEFAULT 'Draft',UNIQUE(doc_type,doc_no));
CREATE INDEX IF NOT EXISTS erp_lines_journal ON erp_lines(journal_id);
CREATE INDEX IF NOT EXISTS erp_stock_sku_date ON erp_stock_moves(sku,move_date);
CREATE INDEX IF NOT EXISTS erp_tax_date ON erp_tax_docs(doc_date,doc_type);
CREATE TABLE IF NOT EXISTS erp_bank_stmt(id INTEGER PRIMARY KEY AUTOINCREMENT,bank_account_code TEXT NOT NULL REFERENCES erp_accounts(code),txn_date TEXT NOT NULL,ref TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',amount REAL NOT NULL CHECK(amount<>0),UNIQUE(bank_account_code,txn_date,ref,amount));
CREATE TABLE IF NOT EXISTS erp_bank_match(stmt_id INTEGER PRIMARY KEY REFERENCES erp_bank_stmt(id) ON DELETE CASCADE,journal_id INTEGER NOT NULL REFERENCES erp_journals(id),matched_by TEXT NOT NULL,matched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
'''
DEFAULT_ACCOUNTS = [
 ('1000','Cash','Asset'),('1010','Bank','Asset'),('1100','Trade Receivables','Asset'),('1200','Inventory','Asset'),('1500','Fixed Assets','Asset'),
 ('2000','Trade Payables','Liability'),('2100','Output CGST','Liability'),('2110','Output SGST','Liability'),('2120','Output IGST','Liability'),('2200','Input GST Credit','Asset'),('3000','Owner Capital','Equity'),
 ('4000','Sales Revenue','Income'),('4100','Other Income','Income'),('5000','Material Purchases','Expense'),('5100','Direct Labour','Expense'),('6000','Operating Expenses','Expense')]

def init(conn):
 conn.execute('PRAGMA foreign_keys=ON')
 conn.executescript(SCHEMA)
 for code,name,kind in DEFAULT_ACCOUNTS: conn.execute('INSERT OR IGNORE INTO erp_accounts(code,name,kind) VALUES(?,?,?)',(code,name,kind))
 conn.commit()

def _date(v):
 try: datetime.date.fromisoformat(str(v)); return str(v)
 except Exception: raise ValueError('Date must be YYYY-MM-DD')
def _num(v,label,minimum=0):
 try: n=float(v)
 except Exception: raise ValueError(label+' must be numeric')
 if n<minimum or n!=n or n==float('inf'): raise ValueError(label+' is invalid')
 return round(n,4)
def snapshot(c):
 init(c)
 ac=[dict(x) for x in c.execute('SELECT code,name,kind,opening FROM erp_accounts ORDER BY code')]
 for a in ac:
  sums=c.execute("SELECT COALESCE(SUM(debit),0) dr,COALESCE(SUM(credit),0) cr FROM erp_lines l JOIN erp_journals j ON j.id=l.journal_id WHERE l.account_code=? AND j.status='Posted'",(a['code'],)).fetchone()
  normal_debit=a['kind'] in ('Asset','Expense')
  raw=(a['opening'] if normal_debit else -a['opening'])+sums['dr']-sums['cr']
  a['debit_balance']=round(max(raw,0),2);a['credit_balance']=round(max(-raw,0),2)
 journals=[]
 for j in c.execute('SELECT * FROM erp_journals ORDER BY id DESC LIMIT 100'):
  d=dict(j); d['lines']=[dict(x) for x in c.execute('SELECT account_code,debit,credit,party,tax_rate FROM erp_lines WHERE journal_id=?',(j['id'],))]; journals.append(d)
 items=[]
 for x in c.execute('SELECT * FROM erp_items ORDER BY sku'):
  d=dict(x); moves=list(c.execute('SELECT qty,unit_cost FROM erp_stock_moves WHERE sku=? ORDER BY move_date,id',(x['sku'],)))
  qty=float(x['opening_qty']); value=qty*float(x['opening_cost'])
  for mv in moves:
   q=float(mv['qty']); cost=float(mv['unit_cost'])
   if q>0: qty+=q; value+=q*cost
   else:
    used=min(abs(q),qty); avg=(value/qty) if qty>0 else 0; qty+=q; value=max(0,value-used*avg)
  d['on_hand']=round(qty,4);d['stock_value']=round(value,2);d['average_cost']=round(value/qty,4) if qty>0 else 0;d['reorder_alert']=d['on_hand']<=d['reorder'];items.append(d)
 moves=[dict(x) for x in c.execute('SELECT * FROM erp_stock_moves ORDER BY id DESC LIMIT 100')]
 boms=[dict(x) for x in c.execute('SELECT * FROM erp_bom ORDER BY parent_sku,component_sku')]
 tax=[dict(x) for x in c.execute('SELECT * FROM erp_tax_docs ORDER BY doc_date DESC,id DESC LIMIT 100')]
 bank=[dict(x) for x in c.execute('SELECT s.*,m.journal_id,m.matched_at FROM erp_bank_stmt s LEFT JOIN erp_bank_match m ON m.stmt_id=s.id ORDER BY s.txn_date DESC,s.id DESC LIMIT 200')]
 return {'accounts':ac,'journals':journals,'items':items,'stock_moves':moves,'bom':boms,'tax_docs':tax,'bank_stmt':bank}

def act(c,j,uid):
 init(c); a=j.get('action')
 if a=='account_add':
  code=str(j.get('code','')).strip(); name=str(j.get('name','')).strip(); kind=j.get('kind')
  if not code or len(code)>20 or not name or len(name)>100 or kind not in ('Asset','Liability','Equity','Income','Expense'): raise ValueError('Valid account code, name and type are required')
  c.execute('INSERT INTO erp_accounts(code,name,kind,opening) VALUES(?,?,?,?)',(code,name,kind,_num(j.get('opening',0),'Opening balance')))
 elif a=='journal_post':
  ref=str(j.get('ref','')).strip(); date=_date(j.get('date')); memo=str(j.get('memo',''))[:300]; lines=j.get('lines')
  if not ref or len(ref)>60 or not isinstance(lines,list) or len(lines)<2 or len(lines)>100: raise ValueError('Reference and 2-100 journal lines required')
  clean=[]; debit=credit=0
  for x in lines:
   code=str(x.get('account_code','')); dr=_num(x.get('debit',0),'Debit'); cr=_num(x.get('credit',0),'Credit')
   if (dr>0)==(cr>0): raise ValueError('Each line must have either debit or credit, not both')
   if not c.execute('SELECT 1 FROM erp_accounts WHERE code=?',(code,)).fetchone(): raise ValueError('Unknown account: '+code)
   debit+=dr;credit+=cr;clean.append((code,dr,cr,str(x.get('party',''))[:100],_num(x.get('tax_rate',0),'Tax rate')))
  if abs(debit-credit)>0.005: raise ValueError('Journal is not balanced: debit and credit totals must match')
  cur=c.execute('INSERT INTO erp_journals(doc_date,ref,memo,created_by) VALUES(?,?,?,?)',(date,ref,memo,uid)); jid=cur.lastrowid
  c.executemany('INSERT INTO erp_lines(journal_id,account_code,debit,credit,party,tax_rate) VALUES(?,?,?,?,?,?)',[(jid,*x) for x in clean])
 elif a=='item_add':
  sku=str(j.get('sku','')).strip().upper(); name=str(j.get('name','')).strip();uom=str(j.get('uom','')).strip()
  if not sku or len(sku)>40 or not name or not uom: raise ValueError('SKU, item name and unit are required')
  c.execute('INSERT INTO erp_items(sku,name,uom,reorder,opening_qty,opening_cost) VALUES(?,?,?,?,?,?)',(sku,name[:120],uom[:20],_num(j.get('reorder',0),'Reorder level'),_num(j.get('opening_qty',0),'Opening quantity'),_num(j.get('opening_cost',0),'Opening cost')))
 elif a=='stock_move':
  sku=str(j.get('sku','')).upper(); qty=_num(j.get('qty'),'Quantity',0.0001); direction=j.get('direction'); typ=j.get('move_type','Adjustment')
  expected={'Receipt':'IN','Issue':'OUT','Customer Return':'IN','Supplier Return':'OUT','Transfer In':'IN','Transfer Out':'OUT','Adjustment Increase':'IN','Adjustment Decrease':'OUT','Production In':'IN','Production Out':'OUT'}
  if typ not in expected or direction!=expected[typ]: raise ValueError('Select a movement type with its matching stock direction')
  item=c.execute('SELECT * FROM erp_items WHERE sku=? AND active=1',(sku,)).fetchone()
  if not item: raise ValueError('Active item not found')
  move_date=_date(j.get('date'))
  signed=qty if direction=='IN' else -qty
  current=item['opening_qty']+c.execute('SELECT COALESCE(SUM(qty),0) q FROM erp_stock_moves WHERE sku=? AND move_date<=?',(sku,move_date)).fetchone()['q']
  if direction=='OUT' and current+0.000001<qty: raise ValueError('Insufficient stock on movement date; available '+str(round(current,4)))
  cost=_num(j.get('unit_cost',0),'Unit cost')
  if direction=='OUT':
   opening_value=item['opening_qty']*item['opening_cost']; opening_qty=item['opening_qty']
   for mv in c.execute('SELECT qty,unit_cost FROM erp_stock_moves WHERE sku=? AND move_date<=? ORDER BY move_date,id',(sku,move_date)):
    mq=float(mv['qty']);mc=float(mv['unit_cost'])
    if mq>0: opening_qty+=mq;opening_value+=mq*mc
    else:
     used=min(abs(mq),opening_qty);avg=opening_value/opening_qty if opening_qty>0 else 0;opening_qty+=mq;opening_value=max(0,opening_value-used*avg)
   cost=opening_value/opening_qty if opening_qty>0 else 0
  c.execute('INSERT INTO erp_stock_moves(move_date,sku,qty,unit_cost,move_type,ref,memo,created_by) VALUES(?,?,?,?,?,?,?,?)',(move_date,sku,signed,cost,typ,str(j.get('ref',''))[:60],str(j.get('memo',''))[:250],uid))
 elif a=='bom_set':
  parent=str(j.get('parent_sku','')).upper(); comp=str(j.get('component_sku','')).upper(); qty=_num(j.get('qty'),'BOM quantity',0.0001)
  if parent==comp or not c.execute('SELECT 1 FROM erp_items WHERE sku=?',(parent,)).fetchone() or not c.execute('SELECT 1 FROM erp_items WHERE sku=?',(comp,)).fetchone(): raise ValueError('Parent and component must be different existing items')
  c.execute('INSERT INTO erp_bom(parent_sku,component_sku,qty) VALUES(?,?,?) ON CONFLICT(parent_sku,component_sku) DO UPDATE SET qty=excluded.qty',(parent,comp,qty))
 elif a=='tax_doc':
  typ=j.get('doc_type'); no=str(j.get('doc_no','')).strip();party=str(j.get('party','')).strip(); taxable=_num(j.get('taxable'),'Taxable value');cg=_num(j.get('cgst',0),'CGST');sg=_num(j.get('sgst',0),'SGST');ig=_num(j.get('igst',0),'IGST');total=_num(j.get('total'),'Invoice total')
  if typ not in ('Sales','Purchase') or not no or not party: raise ValueError('Document type, number and party are required')
  if (cg>0 or sg>0) and ig>0: raise ValueError('Use either CGST/SGST or IGST, not both')
  if abs(total-(taxable+cg+sg+ig))>0.02: raise ValueError('Invoice total must equal taxable plus GST components')
  c.execute('INSERT INTO erp_tax_docs(doc_type,doc_date,doc_no,party,gstin,place_of_supply,taxable,cgst,sgst,igst,total,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(typ,_date(j.get('date')),no,party,str(j.get('gstin',''))[:15].upper(),str(j.get('place_of_supply',''))[:80],taxable,cg,sg,ig,total,j.get('status','Posted') if j.get('status') in ('Draft','Posted','Cancelled') else 'Draft'))
 elif a=='bank_line_add':
  code=str(j.get('bank_account_code','')); account=c.execute('SELECT kind FROM erp_accounts WHERE code=?',(code,)).fetchone()
  if not account or account['kind']!='Asset': raise ValueError('Select an existing Asset-type bank/cash account')
  amount=float(j.get('amount',0))
  if amount==0 or amount!=amount or abs(amount)>1e12: raise ValueError('Statement amount must be a valid non-zero number; positive=debit to bank, negative=credit from bank')
  ref=str(j.get('ref','')).strip();
  if not ref: raise ValueError('Bank statement reference is required')
  c.execute('INSERT INTO erp_bank_stmt(bank_account_code,txn_date,ref,description,amount) VALUES(?,?,?,?,?)',(code,_date(j.get('date')),ref[:100],str(j.get('description',''))[:250],round(amount,2)))
 elif a=='bank_match':
  sid=int(j.get('statement_id')); jid=int(j.get('journal_id'))
  stmt=c.execute('SELECT * FROM erp_bank_stmt WHERE id=?',(sid,)).fetchone(); journal=c.execute("SELECT * FROM erp_journals WHERE id=? AND status='Posted'",(jid,)).fetchone()
  if not stmt or not journal: raise ValueError('Statement line or posted journal not found')
  if c.execute('SELECT 1 FROM erp_bank_match WHERE stmt_id=?',(sid,)).fetchone(): raise ValueError('Statement line is already matched')
  if c.execute('SELECT 1 FROM erp_bank_match WHERE journal_id=?',(jid,)).fetchone(): raise ValueError('Journal is already matched to another statement line')
  line=c.execute('SELECT COALESCE(SUM(debit-credit),0) amount FROM erp_lines WHERE journal_id=? AND account_code=?',(jid,stmt['bank_account_code'])).fetchone()['amount']
  if abs(float(line)-float(stmt['amount']))>0.01: raise ValueError('Journal bank amount does not match statement amount')
  c.execute('INSERT INTO erp_bank_match(stmt_id,journal_id,matched_by) VALUES(?,?,?)',(sid,jid,uid))
 elif a=='mrp':
  parent=str(j.get('sku','')).upper(); demand=_num(j.get('demand'),'Demand',0.0001)
  if not c.execute('SELECT 1 FROM erp_items WHERE sku=?',(parent,)).fetchone(): raise ValueError('Finished item not found')
  result=[]
  for x in c.execute('SELECT b.component_sku,b.qty,i.name,i.uom,i.opening_qty,i.reorder FROM erp_bom b JOIN erp_items i ON i.sku=b.component_sku WHERE b.parent_sku=?',(parent,)):
   onhand=x['opening_qty']+c.execute('SELECT COALESCE(SUM(qty),0) q FROM erp_stock_moves WHERE sku=?',(x['component_sku'],)).fetchone()['q']; gross=demand*x['qty']; net=max(0,gross-onhand)
   result.append({'sku':x['component_sku'],'name':x['name'],'uom':x['uom'],'per_unit':x['qty'],'gross_requirement':round(gross,4),'on_hand':round(onhand,4),'net_requirement':round(net,4),'shortage':net>0})
  return {'mrp':{'parent_sku':parent,'demand':demand,'components':result}}
 else: raise ValueError('Unknown ERP action')
 c.commit(); return {'ok':True}

def gst_summary(c,start,end):
 _date(start);_date(end)
 if end<start: raise ValueError('GST report end date must be on or after start date')
 rows=[dict(x) for x in c.execute('SELECT doc_type,COUNT(*) documents,ROUND(SUM(taxable),2) taxable,ROUND(SUM(cgst),2) cgst,ROUND(SUM(sgst),2) sgst,ROUND(SUM(igst),2) igst,ROUND(SUM(total),2) total FROM erp_tax_docs WHERE status=\'Posted\' AND doc_date BETWEEN ? AND ? GROUP BY doc_type',(start,end))]
 return {'period':{'from':start,'to':end},'summary':rows,'disclaimer':'Management register only. Reconcile with books and GST portal before filing; this is not an electronic GST return or e-invoice.'}
