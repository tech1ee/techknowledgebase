from fractions import Fraction as F
import unittest
from cpu_models import ReadCache,TwoBitPredictor,amdahl,amat,matrix_addresses,trace_cache


class CacheTests(unittest.TestCase):
    def test_same_line_spatial_reuse(self):
        self.assertEqual(trace_cache([0,4,8,12]),{'accesses':4,'hits':3,'misses':1})
    def test_line_boundary(self):
        self.assertEqual(trace_cache([15,16,17]),{'accesses':3,'hits':1,'misses':2})
    def test_direct_mapped_conflict(self):
        self.assertEqual(trace_cache([0,32,0,32])['misses'],4)
    def test_associativity_changes_conflict(self):
        self.assertEqual(trace_cache([0,32,0,32],sets=1,ways=2)['misses'],2)
    def test_lru_refreshes_on_hit(self):
        cache=ReadCache(1,2,16)
        for address in [0,16,0,32]:cache.access(address)
        self.assertTrue(cache.access(0));self.assertFalse(cache.access(16))
    def test_capacity_repeated_working_set(self):
        self.assertEqual(trace_cache([0,16,32]*2,sets=1,ways=2)['misses'],6)
    def test_row_and_column_same_elements(self):
        self.assertEqual(sorted(matrix_addresses(4,4,'row')),sorted(matrix_addresses(4,4,'column')))
    def test_order_changes_misses_under_declared_cache(self):
        row=trace_cache(matrix_addresses(4,4,'row'));column=trace_cache(matrix_addresses(4,4,'column'))
        self.assertEqual((row['misses'],column['misses']),(4,16))
    def test_full_matrix_fits_then_column_reuses_lines(self):
        self.assertEqual(trace_cache(matrix_addresses(4,4,'column'),sets=4)['misses'],4)
    def test_selected_field_layout(self):
        aos=trace_cache([16*i for i in range(8)]);soa=trace_cache([4*i for i in range(8)])
        self.assertEqual((aos['misses'],soa['misses']),(8,2))
    def test_configuration_validation(self):
        for values in [(0,1,16),(2,0,16),(3,1,16),(2,1,12),(True,1,16)]:
            with self.subTest(values=values),self.assertRaises(ValueError):ReadCache(*values)
    def test_address_validation(self):
        for value in [-1,True,1.5]:
            with self.subTest(value=value),self.assertRaises(ValueError):ReadCache(2,1,16).access(value)
    def test_matrix_contract_validation(self):
        for args in [(0,4),(4,4,'diagonal')]:
            with self.subTest(args=args),self.assertRaises(ValueError):matrix_addresses(*args)


class PredictorTests(unittest.TestCase):
    def test_saturating_bounds(self):
        p=TwoBitPredictor(0)
        for _ in range(8):p.step(False)
        self.assertEqual(p.state,0)
        for _ in range(8):p.step(True)
        self.assertEqual(p.state,3)
    def test_weak_state_flips_prediction_after_one_error(self):
        p=TwoBitPredictor(1);self.assertEqual(p.step(True),(False,True,2))
        self.assertTrue(p.step(True)[0])
    def test_strong_state_needs_two_opposite_updates(self):
        p=TwoBitPredictor(3)
        self.assertTrue(p.step(False)[0]);self.assertEqual(p.state,2)
        self.assertTrue(p.step(False)[0]);self.assertEqual(p.state,1)
        self.assertFalse(p.step(False)[0])
    def test_frequency_alone_does_not_determine_accuracy(self):
        p=TwoBitPredictor(1);outcomes=[True,False]*8
        self.assertEqual(sum(pred!=actual for pred,actual,_ in map(p.step,outcomes)),16)
    def test_sorted_transition_not_always_one_miss(self):
        p=TwoBitPredictor(1);events=list(map(p.step,[False]*8+[True]*8))
        self.assertEqual(sum(pred!=actual for pred,actual,_ in events),2)
    def test_validation(self):
        with self.assertRaises(ValueError):TwoBitPredictor(4)
        with self.assertRaises(ValueError):TwoBitPredictor().step(1)


class CostModelTests(unittest.TestCase):
    def test_amat_conditional_rates(self):self.assertEqual(amat(1,F(1,10),10,F(1,5),100),4)
    def test_amat_no_outer_miss(self):self.assertEqual(amat(1,0,10,1,100),1)
    def test_amat_all_miss(self):self.assertEqual(amat(1,1,10,1,100),111)
    def test_amat_invalid_parameters(self):
        for args in [(-1,0,10,0,100),(1,F(11,10),10,0,100),(1,0,10,-1,100)]:
            with self.subTest(args=args),self.assertRaises(ValueError):amat(*args)
    def test_amdahl_eighty_percent_four_workers(self):self.assertEqual(amdahl(F(4,5),4),F(5,2))
    def test_amdahl_boundaries(self):
        self.assertEqual(amdahl(0,8),1);self.assertEqual(amdahl(1,8),8);self.assertEqual(amdahl(F(4,5),1),1)
    def test_amdahl_serial_ceiling(self):self.assertLess(amdahl(F(4,5),10000),5)
    def test_amdahl_validation(self):
        for args in [(F(6,5),4),(F(4,5),0),(F(4,5),True)]:
            with self.subTest(args=args),self.assertRaises(ValueError):amdahl(*args)

if __name__=='__main__':unittest.main()
