import unittest, os, copy
from audit import audit,load,payroll,rate
class FormTests(unittest.TestCase):
    def test_round(self): self.assertEqual(rate(5,1,2),3)
    def test_cap(self):self.assertEqual(payroll(180000,10000,200000)['SE 12'],268)
    def test_additional(self):self.assertEqual(payroll(50000,10000,260000)['8959 line 18'],173)
    def test_min(self):self.assertRaises(ValueError,payroll,50000,100,200000)
@unittest.skipUnless(os.getenv('CASE_ZIP'),'Original case required')
class CaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.case=load(os.environ['CASE_ZIP'])
    def test_blind(self):
        a=audit(copy.deepcopy(self.case))
        b=audit(copy.deepcopy({k:d for k,d in self.case.items() if d['role']=='input'}))
        self.assertEqual([r['candidate'] for r in a['source_checks']],[r['candidate'] for r in b['source_checks']])
        self.assertFalse(a['release'])
    def test_missing_wage(self):
        case=copy.deepcopy(self.case)
        del case[next(k for k,v in case.items() if v['form']=='W-2')]
        r=audit(case)
        self.assertTrue(all(x['status']=='held' for x in r['source_checks'] if x['field'] in ('1040 1a','SE 12','8959 line 18')))
    def test_conflicts(self):
        r=audit(copy.deepcopy(self.case))
        self.assertEqual({x['field'] for x in r['source_checks']+r['reference_only'] if x['status']=='difference'},{'A 11','A 5b','Voucher amount'})
        self.assertEqual(sum(x['source']!=x['reference'] for x in r['dates']),4)
    def test_holds(self):
        r=audit(copy.deepcopy(self.case))
        self.assertEqual({x['field'] for x in r['source_checks'] if x['status']=='held'},{'E 32','E 41','Sch 1 5','Sch 1 10','1040 8','Allowed rental','1040 9','1040 24'})
    def test_reviewed_synthetic(self):
        from reviewed import calculate,keys
        from unittest.mock import patch
        v={'E 30':300,'1040 1a':5000,'1040 2b':200,'1040 3b':100,'1040 7a':100,'SE 13':100}
        d=dict(reviewer='synthetic',scope_verified=True,reviewed_taxable_income_cents=5600,**{k:dict(cents=0,evidence='fixture') for k in keys})
        d['tax_line16']['cents']=600
        with patch('reviewed.candidates',return_value=v):
            self.assertEqual(calculate({},d)['cents']['1040 24'],600)
            d['reviewed_taxable_income_cents']=5601
            self.assertRaises(ValueError,calculate,{},d)
            d['scope_verified']=False
            self.assertRaises(ValueError,calculate,{},d)
