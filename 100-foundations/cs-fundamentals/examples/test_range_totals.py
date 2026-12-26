import unittest
from range_totals import RangeTotals, compare_queries

class RangeTotalsTests(unittest.TestCase):
    def test_worked_answers(self):
        self.assertEqual(compare_queries([3,1,4,1,5],[(0,5),(1,4),(2,2)])['answers'],[14,6,0])
    def test_worked_operation_counts(self):
        r=compare_queries([3,1,4,1,5],[(0,5),(1,4),(2,2)])
        self.assertEqual((r['naive_value_visits_and_additions'],r['prefix_build_additions'],r['prefix_query_subtractions']),(8,5,3))
    def test_empty_input_empty_range(self):self.assertEqual(RangeTotals.build([]).query(0,0),0)
    def test_empty_query_collection(self):self.assertEqual(compare_queries([1,2],[])['answers'],[])
    def test_whole_range(self):self.assertEqual(RangeTotals.build([2,4,6]).query(0,3),12)
    def test_single_element(self):self.assertEqual(RangeTotals.build([2,4,6]).query(1,2),4)
    def test_empty_at_end(self):self.assertEqual(RangeTotals.build([2,4,6]).query(3,3),0)
    def test_negative_values(self):self.assertEqual(RangeTotals.build([4,-3,2]).query(0,3),3)
    def test_zero_values(self):self.assertEqual(RangeTotals.build([0,0,0]).query(0,3),0)
    def test_repeated_queries(self):self.assertEqual(compare_queries([2,3],[(0,2)]*3)['answers'],[5,5,5])
    def test_snapshot_does_not_track_source_mutation(self):
        source=[1,2,3];index=RangeTotals.build(source);source[0]=10
        self.assertEqual(index.query(0,3),6);self.assertEqual(RangeTotals.build(source).query(0,3),15)
    def test_repeated_full_queries_count_n_times_q(self):
        r=compare_queries(range(100),[(0,100)]*20);self.assertEqual(r['naive_value_visits_and_additions'],2000);self.assertEqual(r['prefix_build_additions']+r['prefix_query_subtractions'],120)
    def test_one_small_query_can_favor_scan_work(self):
        r=compare_queries(range(100),[(0,1)]);self.assertEqual(r['naive_value_visits_and_additions'],1);self.assertEqual(r['prefix_build_additions']+r['prefix_query_subtractions'],101)
    def test_all_ranges_against_independent_sum(self):
        values=[3,-1,7,0,-4];index=RangeTotals.build(values)
        for left in range(len(values)+1):
            for right in range(left,len(values)+1):self.assertEqual(index.query(left,right),sum(values[left:right]))
    def test_negative_index_refused(self):
        with self.assertRaises(ValueError):RangeTotals.build([1]).query(-1,1)
    def test_reversed_range_refused(self):
        with self.assertRaises(ValueError):RangeTotals.build([1,2]).query(2,1)
    def test_out_of_range_refused(self):
        with self.assertRaises(ValueError):RangeTotals.build([1]).query(0,2)
    def test_boolean_index_refused(self):
        with self.assertRaises(TypeError):RangeTotals.build([1]).query(False,1)
    def test_noninteger_value_refused(self):
        with self.assertRaises(TypeError):RangeTotals.build([1,2.5])
    def test_malformed_query_refused(self):
        with self.assertRaises(ValueError):compare_queries([1],[(0,1,2)])
if __name__=='__main__':unittest.main()
