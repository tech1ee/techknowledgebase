from decimal import Decimal
import itertools
import unittest
from database_selection_lab import Candidate,Change,Projection,assess,scenario_cost

class Decision(unittest.TestCase):
    def test_known_requirements_pass(self):
        self.assertTrue(assess(Candidate('fixture',{'atomic':True}),['atomic'])['eligible'])
    def test_unknown_is_not_success(self):
        result=assess(Candidate('fixture',{'atomic':None}),['atomic'])
        self.assertFalse(result['eligible']);self.assertEqual(result['unknown'],['atomic'])
    def test_missing_fact_is_unknown(self):
        self.assertEqual(assess(Candidate('fixture',{}),['restore'])['unknown'],['restore'])
    def test_failure_and_unknown_separate(self):
        r=assess(Candidate('fixture',{'restore':False}),['restore','freshness'])
        self.assertEqual(r['failed'],['restore']);self.assertEqual(r['unknown'],['freshness'])
    def test_truthy_string_is_not_evidence(self):
        self.assertFalse(assess(Candidate('fixture',{'atomic':'yes'}),['atomic'])['eligible'])
    def test_fast_score_cannot_override_required_failure(self):
        c=Candidate('fast-fixture',{'latency_target':True,'restore':False})
        self.assertFalse(assess(c,['latency_target','restore'])['eligible'])
    def test_decimal_cost_exact(self):
        self.assertEqual(scenario_cost({'request_millions':'1.5','operator_hours':2},{'request_millions':'0.1','operator_hours':'30.25'}),Decimal('60.65'))
    def test_different_quantity_units_rejected(self):
        with self.assertRaises(ValueError):scenario_cost({'bytes':1},{'GiB_month':1})
    def test_negative_or_nonfinite_cost_rejected(self):
        for x in [-1,'NaN','Infinity']:
            with self.subTest(x=x),self.assertRaises(ValueError):scenario_cost({'units':x},{'units':1})
    def test_zero_work_is_zero(self):
        self.assertEqual(scenario_cost({'units':0},{'units':'2.5'}),0)

class DerivedView(unittest.TestCase):
    def test_out_of_order_keeps_newest(self):
        p=Projection();p.apply(Change('t','p',2,'new'));self.assertEqual(p.apply(Change('t','p',1,'old')),'stale');self.assertEqual(p.read('t','p'),'new')
    def test_exact_duplicate(self):
        p=Projection();c=Change('t','p',1,'value');p.apply(c);self.assertEqual(p.apply(c),'duplicate')
    def test_same_version_conflict_rejected(self):
        p=Projection();p.apply(Change('t','p',1,'value'))
        with self.assertRaises(ValueError):p.apply(Change('t','p',1,'other'))
    def test_tombstone_stops_old_replay(self):
        p=Projection();p.apply(Change('t','p',2,None));p.apply(Change('t','p',1,'old'));self.assertIsNone(p.read('t','p'))
    def test_dropping_tombstone_resurrects_data(self):
        p=Projection();p.apply(Change('t','p',2,None));p.rows.clear();p.apply(Change('t','p',1,'old'));self.assertEqual(p.read('t','p'),'old')
    def test_later_recreation_explicit(self):
        p=Projection();p.apply(Change('t','p',2,None));p.apply(Change('t','p',3,'new'));self.assertEqual(p.read('t','p'),'new')
    def test_tenant_is_part_of_key(self):
        p=Projection();p.apply(Change('t1','p',1,'private'));self.assertIsNone(p.read('t2','p'))
    def test_receipt_can_require_minimum_view_version(self):
        p=Projection();p.apply(Change('t','p',1,'old'))
        with self.assertRaises(ValueError):p.read('t','p',minimum_version=2)
        p.apply(Change('t','p',2,'new'));self.assertEqual(p.read('t','p',2),'new')
    def test_unknown_is_not_fresh(self):
        with self.assertRaises(ValueError):Projection().read('t','p',1)
    def test_invalid_version(self):
        for v in [0,-1,True,1.5]:
            with self.subTest(v=v),self.assertRaises(ValueError):Projection().apply(Change('t','p',v,'x'))
    def test_all_delivery_orders_converge_for_one_source(self):
        changes=[Change('t','p',1,'old'),Change('t','p',2,'edited'),Change('t','p',3,None)]
        for order in itertools.permutations(changes):
            p=Projection()
            for c in order:p.apply(c);p.apply(c)
            self.assertEqual(p.rows[('t','p')],changes[-1])
    def test_separate_authorities_cannot_invent_shared_version(self):
        p=Projection();p.apply(Change('t','p',1,'writer-A'))
        with self.assertRaises(ValueError):p.apply(Change('t','p',1,'writer-B'))

if __name__=='__main__':unittest.main()
