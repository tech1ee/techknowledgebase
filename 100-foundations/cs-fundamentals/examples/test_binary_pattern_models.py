import itertools
import unittest
from binary_pattern_models import Record, SortedRecords, Step, Shipping, first_true_trace, pair_sum, shipping_plan
from searching_models import lower_bound, rotated_any, weak_peak, min_rate


class Patterns(unittest.TestCase):
    def test_trace_all_cuts(self):
        for n in range(129):
            for cut in range(n + 1):
                result, steps = first_true_trace(n, lambda i: i >= cut)
                self.assertEqual(result, cut)
                low, high = 0, n
                for step in steps:
                    self.assertEqual((step.low, step.high), (low, high))
                    self.assertTrue(0 <= low <= cut <= high <= n)
                    self.assertTrue(low <= step.middle < high)
                    previous = high - low
                    if step.accepted: high = step.middle
                    else: low = step.middle + 1
                    self.assertLess(high - low, previous)
                self.assertEqual((low, high), (cut, cut))
                self.assertLessEqual(len(steps), n.bit_length())

    def test_trace_absence_empty(self):
        self.assertEqual(first_true_trace(0, lambda _: self.fail()), (0, ()))
        self.assertEqual(first_true_trace(8, lambda _: False)[0], 8)
        self.assertEqual(first_true_trace(8, lambda _: True)[0], 0)

    def test_trace_bad_domain(self):
        for bad in (-1, True, 1.0, '8'):
            with self.assertRaises(ValueError): first_true_trace(bad, lambda _: True)

    def test_trace_predicate_type(self):
        for bad in (0, 1, None, 'yes'):
            with self.assertRaises(ValueError): first_true_trace(1, lambda _: bad)

    def test_nonmonotone_counterexample(self):
        flags = [False, True, False, True]
        self.assertEqual(first_true_trace(4, flags.__getitem__)[0], 3)
        self.assertEqual(flags.index(True), 1)

    def test_snapshot_record_ranges(self):
        index = SortedRecords([Record(1, 'a'), Record(4, 'b'), Record(4, 'c'), Record(8, 'd')])
        self.assertEqual(index.range_for(4), (1, 3))
        self.assertEqual(index.range_for(9), (4, 4))
        self.assertEqual(index.between(2, 8), index.records[1:])
        self.assertEqual(SortedRecords([]).range_for(0), (0, 0))

    def test_records_validation(self):
        for records in ([Record(2, 'a'), Record(1, 'b')], [Record(True, 'a')], [Record(1, 3)], [object()]):
            with self.assertRaises(ValueError): SortedRecords(records)
        with self.assertRaises(ValueError): SortedRecords([]).range_for(True)
        with self.assertRaises(ValueError): SortedRecords([]).between(2, 1)

    def test_snapshot_stability(self):
        records = [Record(1, 'a'), Record(2, 'b')]
        index = SortedRecords(records)
        records.clear()
        self.assertEqual(index.range_for(2), (1, 2))

    def test_equal_key_different_objects(self):
        a, b = Record(4, 'first'), Record(4, 'second')
        self.assertNotEqual(a, b)
        self.assertEqual(SortedRecords([a, b]).range_for(4), (0, 2))

    def test_pair_all_sorted_combinations(self):
        for n in range(7):
            for values in itertools.combinations_with_replacement((-2, 0, 3), n):
                for target in range(-5, 8):
                    expected = any(values[i] + values[j] == target for i in range(n) for j in range(i + 1, n))
                    result = pair_sum(values, target)
                    self.assertEqual(result is not None, expected)
                    if result is not None:
                        i, j = result
                        self.assertTrue(0 <= i < j < n)
                        self.assertEqual(values[i] + values[j], target)

    def test_pair_distinct(self):
        self.assertIsNone(pair_sum([2], 4))
        self.assertEqual(pair_sum([2, 2], 4), (0, 1))

    def test_pair_validation(self):
        for bad in ([2, 1], [True], [1.0]):
            with self.assertRaises(ValueError): pair_sum(bad, 2)
        with self.assertRaises(ValueError): pair_sum([], True)

    def test_shipping_all_cut_oracles(self):
        for n in range(6):
            for weights in itertools.product((1, 3), repeat=n):
                for days in range(n + 2):
                    candidates = []
                    if n:
                        for mask in range(1 << (n - 1)):
                            cuts = [0] + [i + 1 for i in range(n - 1) if mask >> i & 1] + [n]
                            if len(cuts) - 1 <= days:
                                candidates.append(max(sum(weights[a:b]) for a, b in zip(cuts, cuts[1:])))
                        expected = min(candidates) if candidates else None
                    else: expected = 0
                    plan = shipping_plan(weights, days)
                    self.assertEqual(None if plan is None else plan.capacity, expected)
                    if plan is not None:
                        self.assertEqual(tuple(i for g in plan.groups for i in g), tuple(range(n)))
                        self.assertLessEqual(len(plan.groups), days)
                        self.assertTrue(all(g and sum(weights[i] for i in g) <= plan.capacity for g in plan.groups))

    def test_shipping_witness(self):
        self.assertEqual(shipping_plan([3, 2, 2, 4, 1, 4], 3), Shipping(6, ((0, 1), (2, 3), (4, 5))))
        self.assertEqual(shipping_plan([], 0), Shipping(0, ()))

    def test_shipping_input_snapshot(self):
        weights = [3, 2, 2, 4, 1, 4]
        plan = shipping_plan(iter(weights), 3)
        weights.clear()
        self.assertEqual(plan.capacity, 6)

    def test_shipping_validation(self):
        for weights, days in (([0], 1), ([-1], 1), ([True], 1), ([1], -1), ([1], True)):
            with self.assertRaises(ValueError): shipping_plan(weights, days)

    def test_signed_greedy_counterexample(self):
        self.assertEqual(sum([4, -3]), 1)
        with self.assertRaises(ValueError): shipping_plan([4, -3], 1)

    def test_reused_rotation_degradation(self):
        values = [1, 1, 1, 0, 1]
        self.assertEqual(values[rotated_any(values, 0, True)], 0)
        class Reads:
            def __init__(self): self.reads = 0
            def __len__(self): return 128
            def __getitem__(self, i): self.reads += 1; return 1
        values = Reads()
        self.assertEqual(rotated_any(values, 0, True), -1)
        self.assertGreaterEqual(values.reads, 128)

    def test_reused_peak_certificate(self):
        values = [1, 4, 2, 3, 1]
        i = weak_peak(values)
        self.assertEqual(i, 3)
        self.assertGreater(values[i], values[i - 1])
        self.assertGreater(values[i], values[i + 1])
        self.assertLess(values[i], max(values))
        self.assertEqual(weak_peak([2, 2]), 0)
        self.assertIsNone(weak_peak([]))

    def test_reused_rate_big_integer(self):
        self.assertEqual(min_rate([1 << 200], 1), 1 << 200)
        self.assertIsNone(min_rate([3, 6, 7, 11], 3))
        self.assertEqual(min_rate([], 0), 0)


if __name__ == '__main__':
    unittest.main()
