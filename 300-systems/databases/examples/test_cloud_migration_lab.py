from dataclasses import replace
from decimal import Decimal
from pathlib import Path
import tempfile,unittest
from cloud_migration_lab import Source,Target,cutover_problem,compute_cost,connection_budget

class CutoverTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.a=Path(self.tmp.name)/'source.db';self.b=Path(self.tmp.name)/'target.db';self.s=Source(self.a);self.t=Target(self.b)
    def tearDown(self):self.tmp.cleanup()
    def ready(self):return cutover_problem(self.s,self.t,compatibility_checked=True)
    def test_live_source_not_ready_even_when_empty(self):self.assertEqual(self.ready(),'source_writable')
    def test_frozen_empty_source_can_be_ready(self):self.s.freeze();self.assertIsNone(self.ready())
    def test_barrier_refuses_missing_final_change(self):
        self.s.write('a','1','hello');self.assertEqual(self.s.freeze(),1);self.assertEqual(self.ready(),'position_mismatch')
    def test_duplicate_is_idempotent(self):
        e=self.s.write('a','1','hello');self.t.apply(e);self.t.apply(e);self.assertEqual(self.t.state(),(1,[('a','1','hello')]))
    def test_changed_duplicate_is_rejected(self):
        e=self.s.write('a','1','hello');self.t.apply(e)
        with self.assertRaises(ValueError):self.t.apply(replace(e,value='different'))
    def test_gap_is_rejected(self):
        self.s.write('a','1','hello');e=self.s.write('a','2','next')
        with self.assertRaises(ValueError):self.t.apply(e)
        self.assertEqual(self.t.state(),(0,[]))
    def test_effect_and_position_commit_atomically(self):
        e=self.s.write('a','1','hello')
        with self.assertRaises(RuntimeError):self.t.apply(e,True)
        self.assertEqual(Target(self.b).state(),(0,[]));self.t.apply(e)
    def test_freeze_survives_reopening_and_refuses_write(self):
        self.s.freeze()
        with self.assertRaises(RuntimeError):Source(self.a).write('a','1','late')
    def test_tenant_identity_is_preserved(self):
        for tenant in ['a','b']:self.t.apply(self.s.write(tenant,'1',tenant))
        self.s.freeze();self.assertIsNone(self.ready());self.assertEqual(len(self.t.state()[1]),2)
    def test_delete_does_not_resurrect_after_retry(self):
        e=self.s.write('a','1','old');self.t.apply(e);self.t.apply(self.s.write('a','1',None));self.t.apply(e)
        self.s.freeze();self.assertIsNone(self.ready());self.assertEqual(self.t.state(),(2,[]))
    def test_equal_counts_do_not_prove_equal_content(self):
        self.t.apply(self.s.write('a','1','right'));self.s.freeze()
        with self.t.connect() as db:db.execute("UPDATE rows SET value='wrong'")
        self.assertEqual(self.ready(),'row_mismatch')
    def test_wrong_key_is_not_hidden_by_equal_count(self):
        self.t.apply(self.s.write('a','1','right'));self.s.freeze()
        with self.t.connect() as db:db.execute("UPDATE rows SET key='other'")
        self.assertEqual(self.ready(),'row_mismatch')
    def test_compatibility_is_an_independent_gate(self):
        self.s.freeze();self.assertEqual(cutover_problem(self.s,self.t),'compatibility_unverified')
    def test_applied_future_position_refused(self):
        self.t.apply(self.s.write('a','1','one'));self.s.freeze()
        with self.t.connect() as db:db.execute("INSERT INTO applied VALUES(2,'[]')")
        self.assertEqual(self.ready(),'position_mismatch')
    def test_resume_after_partial_delivery(self):
        es=[self.s.write('a',str(i),str(i)) for i in range(4)];self.t.apply(es[0]);self.s.freeze()
        for e in es:Target(self.b).apply(e)
        self.assertIsNone(cutover_problem(Source(self.a),Target(self.b),compatibility_checked=True))

class BudgetTests(unittest.TestCase):
    def test_integral_and_paused_interval(self):self.assertEqual(compute_cost([('0','1800','2'),('1800','3600','0')],'0.12'),Decimal('0.12'))
    def test_idle_floor_costs_more_than_paused(self):self.assertGreater(compute_cost([('0','3600','0.5')],'0.12'),compute_cost([('0','3600','0')],'0.12'))
    def test_equal_unit_hours_same_compute_cost(self):self.assertEqual(compute_cost([('0','3600','1')],'0.12'),compute_cost([('0','1800','2')],'0.12'))
    def test_invalid_samples_refused(self):
        for s in [[('1','2','1')],[('0','0','1')],[('0','2','1'),('1','3','1')],[('0','2','NaN')],[('0','2','-1')]]:
            with self.subTest(s=s),self.assertRaises(ValueError):compute_cost(s,'0.12')
    def test_invalid_rate_refused(self):
        for rate in ['NaN','Infinity','-0.1']:
            with self.subTest(rate=rate),self.assertRaises(ValueError):compute_cost([],rate)
    def test_connection_scaling_can_exhaust_budget(self):self.assertTrue(connection_budget(10,8,100,20));self.assertFalse(connection_budget(11,8,100,20))
    def test_invalid_connection_budget(self):
        for args in [(1,2,10,11),(True,2,10,1),(1,-1,10,1)]:
            with self.subTest(args=args),self.assertRaises(ValueError):connection_budget(*args)
if __name__=='__main__':unittest.main()
