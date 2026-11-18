"""Isolated tests for the additive Finance & Operations core."""
import os,sys,sqlite3,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','QMS_Project'))
import erp_core
class ERPTest(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');self.c.row_factory=sqlite3.Row;erp_core.init(self.c)
  erp_core.act(self.c,{'action':'item_add','sku':'RM1','name':'Raw material','uom':'KG','opening_qty':10,'opening_cost':50,'reorder':2},'owner')
  erp_core.act(self.c,{'action':'item_add','sku':'FG1','name':'Finished item','uom':'NOS'},'owner')
 def tearDown(self):self.c.close()
 def test_balanced_journal_and_trial_balance(self):
  erp_core.act(self.c,{'action':'journal_post','date':'2026-11-15','ref':'JV1','lines':[{'account_code':'1000','debit':100},{'account_code':'4000','credit':100}]},'owner')
  s=erp_core.snapshot(self.c);cash=next(x for x in s['accounts'] if x['code']=='1000');sales=next(x for x in s['accounts'] if x['code']=='4000')
  self.assertEqual(cash['debit_balance'],100);self.assertEqual(sales['credit_balance'],100)
 def test_unbalanced_journal_rejected(self):
  with self.assertRaises(ValueError):erp_core.act(self.c,{'action':'journal_post','date':'2026-11-15','ref':'BAD','lines':[{'account_code':'1000','debit':100},{'account_code':'4000','credit':99}]},'owner')
 def test_stock_issue_prevents_negative(self):
  with self.assertRaises(ValueError):erp_core.act(self.c,{'action':'stock_move','sku':'RM1','direction':'OUT','move_type':'Issue','date':'2026-11-15','qty':11},'owner')
 def test_weighted_average_cost_and_stock_value(self):
  erp_core.act(self.c,{'action':'stock_move','sku':'RM1','direction':'IN','move_type':'Receipt','date':'2026-11-15','qty':10,'unit_cost':70},'owner')
  erp_core.act(self.c,{'action':'stock_move','sku':'RM1','direction':'OUT','move_type':'Issue','date':'2026-11-15','qty':5},'owner')
  item=next(x for x in erp_core.snapshot(self.c)['items'] if x['sku']=='RM1')
  self.assertEqual(item['on_hand'],15);self.assertAlmostEqual(item['average_cost'],60);self.assertAlmostEqual(item['stock_value'],900)
 def test_mrp_net_requirement(self):
  erp_core.act(self.c,{'action':'bom_set','parent_sku':'FG1','component_sku':'RM1','qty':2},'owner')
  x=erp_core.act(self.c,{'action':'mrp','sku':'FG1','demand':8},'owner')['mrp']['components'][0]
  self.assertEqual(x['gross_requirement'],16);self.assertEqual(x['on_hand'],10);self.assertEqual(x['net_requirement'],6)
 def test_bank_reconciliation_exact_match(self):
  erp_core.act(self.c,{'action':'journal_post','date':'2026-11-15','ref':'BANKJV','lines':[{'account_code':'1010','debit':250},{'account_code':'4000','credit':250}]},'owner')
  jid=self.c.execute("SELECT id FROM erp_journals WHERE ref='BANKJV'").fetchone()['id']
  erp_core.act(self.c,{'action':'bank_line_add','bank_account_code':'1010','date':'2026-11-15','ref':'UTR001','description':'Customer receipt','amount':250},'owner')
  sid=self.c.execute("SELECT id FROM erp_bank_stmt WHERE ref='UTR001'").fetchone()['id']
  erp_core.act(self.c,{'action':'bank_match','statement_id':sid,'journal_id':jid},'owner')
  self.assertEqual(erp_core.snapshot(self.c)['bank_stmt'][0]['journal_id'],jid)
 def test_bank_mismatch_rejected(self):
  erp_core.act(self.c,{'action':'journal_post','date':'2026-11-15','ref':'BANKJV2','lines':[{'account_code':'1010','debit':250},{'account_code':'4000','credit':250}]},'owner')
  jid=self.c.execute("SELECT id FROM erp_journals WHERE ref='BANKJV2'").fetchone()['id']
  erp_core.act(self.c,{'action':'bank_line_add','bank_account_code':'1010','date':'2026-11-15','ref':'UTR002','description':'Customer receipt','amount':251},'owner')
  sid=self.c.execute("SELECT id FROM erp_bank_stmt WHERE ref='UTR002'").fetchone()['id']
  with self.assertRaises(ValueError):erp_core.act(self.c,{'action':'bank_match','statement_id':sid,'journal_id':jid},'owner')
 def test_gst_totals_validation(self):
  with self.assertRaises(ValueError):erp_core.act(self.c,{'action':'tax_doc','doc_type':'Sales','date':'2026-11-15','doc_no':'INV1','party':'A','taxable':100,'cgst':9,'sgst':9,'total':120},'owner')
  erp_core.act(self.c,{'action':'tax_doc','doc_type':'Sales','date':'2026-11-15','doc_no':'INV1','party':'A','taxable':100,'cgst':9,'sgst':9,'total':118,'status':'Posted'},'owner')
  self.assertEqual(erp_core.gst_summary(self.c,'2026-11-01','2026-11-30')['summary'][0]['total'],118)

 def test_stock_adjustment_decrease_and_direction_validation(self):
  erp_core.act(self.c,{'action':'stock_move','sku':'RM1','direction':'OUT','move_type':'Adjustment Decrease','date':'2026-11-15','qty':3},'owner')
  item=next(x for x in erp_core.snapshot(self.c)['items'] if x['sku']=='RM1')
  self.assertEqual(item['on_hand'],7)
  with self.assertRaises(ValueError):
   erp_core.act(self.c,{'action':'stock_move','sku':'RM1','direction':'IN','move_type':'Issue','date':'2026-11-15','qty':1},'owner')
 def test_backdated_issue_cannot_use_future_receipt(self):
  erp_core.act(self.c,{'action':'stock_move','sku':'RM1','direction':'IN','move_type':'Receipt','date':'2026-11-20','qty':10,'unit_cost':60},'owner')
  with self.assertRaises(ValueError):
   erp_core.act(self.c,{'action':'stock_move','sku':'RM1','direction':'OUT','move_type':'Issue','date':'2026-11-18','qty':15},'owner')
 def test_journal_cannot_match_two_bank_lines(self):
  erp_core.act(self.c,{'action':'journal_post','date':'2026-11-15','ref':'BANKJV3','lines':[{'account_code':'1010','debit':250},{'account_code':'4000','credit':250}]},'owner')
  jid=self.c.execute("SELECT id FROM erp_journals WHERE ref='BANKJV3'").fetchone()['id']
  for ref in ('UTR003','UTR004'):
   erp_core.act(self.c,{'action':'bank_line_add','bank_account_code':'1010','date':'2026-11-15','ref':ref,'description':'Customer receipt','amount':250},'owner')
  sid1=self.c.execute("SELECT id FROM erp_bank_stmt WHERE ref='UTR003'").fetchone()['id']
  sid2=self.c.execute("SELECT id FROM erp_bank_stmt WHERE ref='UTR004'").fetchone()['id']
  erp_core.act(self.c,{'action':'bank_match','statement_id':sid1,'journal_id':jid},'owner')
  with self.assertRaises(ValueError):
   erp_core.act(self.c,{'action':'bank_match','statement_id':sid2,'journal_id':jid},'owner')
 def test_gst_period_rejects_reversed_dates(self):
  with self.assertRaises(ValueError):
   erp_core.gst_summary(self.c,'2026-11-30','2026-11-01')

if __name__=='__main__':unittest.main(verbosity=2)
