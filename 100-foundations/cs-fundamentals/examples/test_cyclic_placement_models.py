import unittest
from itertools import product, permutations
from collections import Counter
from cyclic_placement_models import *


def arrays(limit, alphabet=None):
    for n in range(limit + 1):
        yield from product(range(1, n + 1) if alphabet is None else alphabet, repeat=n)


def cycle_count(values):
    seen, cycles = set(), 0
    for i in range(len(values)):
        if i not in seen:
            cycles += 1
            while i not in seen:
                seen.add(i)
                i = values[i] - 1
    return cycles


class PlacementTests(unittest.TestCase):
    def test_01_all_bounded_multisets_preserve_keys_and_home_every_present_value(self):
        for values in arrays(6):
            a = list(values)
            report = place(a)
            self.assertEqual(Counter(a), Counter(values))
            self.assertTrue(all(a[value - 1] == value for value in values))
            self.assertLessEqual(report.swaps, len(a))
            self.assertEqual(report.advances, len(a))

    def test_02_each_trace_swap_strictly_increases_fixed_homes(self):
        for values in arrays(5):
            a = list(values)
            report = place(a, trace=True)
            self.assertEqual(len(report.events), report.swaps)
            for i, target, before, after in report.events:
                old = {j for j, v in enumerate(before) if v == j + 1}
                new = {j for j, v in enumerate(after) if v == j + 1}
                self.assertLess(old, new)
                self.assertEqual(before[i] - 1, target)
                self.assertEqual(after[target], before[i])
                self.assertEqual(Counter(before), Counter(after))

    def test_03_all_small_permutations_use_n_minus_cycles_swaps(self):
        for n in range(8):
            for values in permutations(range(1, n + 1)):
                a = list(values)
                report = place(a)
                self.assertEqual(report.swaps, n - cycle_count(values))
                self.assertEqual(a, list(range(1, n + 1)))
                self.assertIsNone(cyclic_sort(a))

    def test_04_original_traces_and_reverse_five_counts(self):
        a = [3, 1, 5, 4, 2]
        report = place(a, trace=True)
        self.assertEqual([e[3] for e in report.events], [(5, 1, 3, 4, 2), (2, 1, 3, 4, 5), (1, 2, 3, 4, 5)])
        self.assertEqual(place([3, 1, 5, 2, 4]).swaps, 4)
        self.assertEqual(place([5, 4, 3, 2, 1]).swaps, 2)

    def test_05_an_unsettled_occurrence_can_move_more_than_once(self):
        report = place([3, 1, 5, 4, 2], trace=True)
        moves = sum(before.index(5) != after.index(5) for _, _, before, after in report.events)
        self.assertEqual(moves, 2)

    def test_06_bounded_placement_is_not_unconditional_sorting(self):
        a = [3, 3, 1, 1]
        place(a)
        self.assertNotEqual(a, sorted(a))
        self.assertTrue(all(a[v - 1] == v for v in (1, 3)))
        b = [2, 2, 1]
        old = b[:]
        with self.assertRaises(ValueError): cyclic_sort(b)
        self.assertNotEqual(b, old)
        self.assertEqual(Counter(b), Counter(old))

    def test_07_missing_number_all_small_distinct_inputs(self):
        for n in range(8):
            for missing in range(n + 1):
                for values in permutations([v for v in range(n + 1) if v != missing]):
                    a = list(values)
                    self.assertEqual(missing_number(a), missing)
                    self.assertEqual(Counter(a), Counter(values))

    def test_08_range_errors_precede_writes(self):
        for function in (place, cyclic_sort, disappeared, excess_duplicates, find_duplicates, corrupt_pair):
            a = [2, 1, 0]
            with self.assertRaises(ValueError): function(a)
            self.assertEqual(a, [2, 1, 0])
        a = [1, -1]
        with self.assertRaises(ValueError): missing_number(a)
        self.assertEqual(a, [1, -1])

    def test_09_missing_distinctness_is_checked_after_placement(self):
        for n in range(6):
            for values in product(range(n + 1), repeat=n):
                a = list(values)
                if len(set(values)) == n:
                    self.assertEqual(missing_number(a), next(v for v in range(n + 1) if v not in values))
                else:
                    with self.assertRaises(ValueError): missing_number(a)
                self.assertEqual(Counter(a), Counter(values))
        a = [2, 2, 0]
        with self.assertRaises(ValueError): missing_number(a)
        self.assertEqual(a, [0, 2, 2])

    def test_10_missing_lists_match_membership(self):
        for values in arrays(5):
            self.assertEqual(disappeared(list(values)), [v for v in range(1, len(values) + 1) if v not in values])

    def test_11_excess_occurrence_counts_are_not_unique_reports(self):
        for values in arrays(5):
            counts = Counter(values)
            self.assertEqual(Counter(excess_duplicates(list(values))), Counter({v: count - 1 for v, count in counts.items() if count > 1}))

    def test_12_unique_duplicates_use_restored_home_marks(self):
        for values in arrays(5):
            a = list(values)
            result = find_duplicates(a)
            expected = {v for v, count in Counter(values).items() if count >= 2}
            self.assertEqual(set(result), expected)
            self.assertEqual(len(result), len(expected))
            self.assertTrue(all(v > 0 for v in a))
            self.assertEqual(Counter(a), Counter(values))

    def test_13_original_scan_order_is_three_then_two(self):
        values = [4, 3, 2, 7, 8, 2, 3, 1]
        self.assertEqual(excess_duplicates(values[:]), [3, 2])
        self.assertEqual(find_duplicates(values[:]), [3, 2])

    def test_14_high_multiplicity_has_one_unique_report(self):
        self.assertEqual(excess_duplicates([1, 1, 1, 1]), [1, 1, 1])
        self.assertEqual(find_duplicates([1, 1, 1, 1]), [1])
        self.assertEqual(disappeared([1, 1, 1, 1]), [2, 3, 4])

    def test_15_corrupt_pair_classification_is_complete_on_small_domains(self):
        for values in arrays(5):
            n, counts = len(values), Counter(values)
            absent = [v for v in range(1, n + 1) if v not in counts]
            repeated = [v for v, count in counts.items() if count > 1]
            if not absent:
                self.assertIsNone(corrupt_pair(list(values)))
            elif len(absent) == 1:
                self.assertEqual(corrupt_pair(list(values)), (repeated[0], absent[0]))
            else:
                with self.assertRaises(ValueError): corrupt_pair(list(values))

    def test_16_arbitrary_signed_first_missing_matches_set_oracle(self):
        for values in arrays(6, (-5, 0, 1, 2, 7)):
            expected = next(v for v in range(1, len(values) + 2) if v not in values)
            a = list(values)
            self.assertEqual(first_missing_positive(a), expected)
            self.assertEqual(Counter(a), Counter(values))

    def test_17_first_missing_canonical_and_n_plus_one_bound(self):
        for values, expected in [([3, 4, -1, 1], 2), ([7, 8, 9, 11, 12], 1), ([], 1), ([1, 2, 3], 4), ([0, 0], 1)]:
            self.assertEqual(first_missing_positive(values), expected)

    def test_18_outside_keys_are_skipped_before_index_use(self):
        a = [-(2 ** 200), 1, 2 ** 200]
        self.assertEqual(first_missing_positive(a), 2)
        self.assertEqual(Counter(a), Counter([-(2 ** 200), 1, 2 ** 200]))

    def test_19_in_place_duplicate_all_small_pigeonhole_inputs(self):
        for n in range(1, 6):
            for values in product(range(1, n + 1), repeat=n + 1):
                a = list(values)
                self.assertGreaterEqual(Counter(values)[find_duplicate_in_place(a)], 2)
                self.assertEqual(Counter(a), Counter(values))

    def test_20_duplicate_return_can_precede_complete_placement(self):
        a = [3, 1, 3, 4, 2]
        self.assertEqual(find_duplicate_in_place(a), 3)
        self.assertEqual(a, [3, 1, 3, 4, 2])
        self.assertNotEqual(a, sorted(a))
        for values in ([], [1], [0, 1], [2, 1]):
            with self.assertRaises(ValueError): find_duplicate_in_place(values)

    def test_21_selected_read_only_floyd_integration(self):
        for values in ([1, 3, 4, 2, 2], [3, 1, 3, 4, 2], [1, 1, 2, 2, 3]):
            before = values[:]
            self.assertGreaterEqual(values.count(readonly_duplicate(values)), 2)
            self.assertEqual(values, before)
            self.assertGreaterEqual(values.count(find_duplicate_in_place(values[:])), 2)

    def test_22_python_assignment_targets_need_cached_destination(self):
        bad, i = [2, 3, 1], 0
        bad[i], bad[bad[i] - 1] = bad[bad[i] - 1], bad[i]
        self.assertEqual(bad, [3, 3, 2])
        good = [2, 3, 1]
        target = good[i] - 1
        good[i], good[target] = good[target], good[i]
        self.assertEqual(good, [3, 2, 1])

    def test_23_copy_adapter_preserves_original_on_success_and_failure(self):
        a = [3, 1, 2]
        result = permutation_copy(a)
        self.assertEqual(result, [1, 2, 3])
        self.assertEqual(a, [3, 1, 2])
        self.assertIsNot(result, a)
        bad = [2, 2, 1]
        with self.assertRaises(ValueError): permutation_copy(bad)
        self.assertEqual(bad, [2, 2, 1])

    def test_24_type_domains_precede_mutation(self):
        for function in (place, cyclic_sort, missing_number, disappeared, excess_duplicates, find_duplicates, first_missing_positive, corrupt_pair):
            for value in (True, 1.0, float('nan')):
                a = [2, value, 1]
                before = a[:]
                with self.assertRaises(TypeError): function(a)
                self.assertTrue(all(x is y for x, y in zip(a, before)))
            with self.assertRaises(TypeError): function((1, 2))
        for value in (True, 1.0):
            with self.assertRaises(TypeError): find_duplicate_in_place([1, value])


if __name__ == '__main__': unittest.main()
