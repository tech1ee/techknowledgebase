import itertools
import unittest
from complexity_models import (linear_search, binary_search, maximum, duplicates,
    consume_frontier, DoublingBuffer, front_removal_shifts, immutable_concat_copies,
    naive_fibonacci, memo_fibonacci, iterative_fibonacci, recurrence, crossover)


class SearchCounts(unittest.TestCase):
    def test_linear_empty(self): self.assertEqual(linear_search([], 7), (-1, 0))
    def test_linear_best(self): self.assertEqual(linear_search([7, 2, 3], 7), (0, 1))
    def test_linear_absent(self): self.assertEqual(linear_search([7, 2, 3], -1), (-1, 3))
    def test_linear_first_duplicate(self): self.assertEqual(linear_search([4, 4], 4), (0, 1))
    def test_binary_empty(self): self.assertEqual(binary_search([], 7), (-1, 0))
    def test_binary_sixteen_example(self): self.assertEqual(binary_search(list(range(16)), -1), (-1, 5))
    def test_binary_bounded_membership_and_probes(self):
        for n in range(65):
            values = list(range(0, 2*n, 2))
            for target in range(-1, 2*n+1):
                index, probes = binary_search(values, target)
                self.assertEqual(index != -1, target in values)
                if index != -1: self.assertEqual(values[index], target)
                self.assertLessEqual(probes, n.bit_length())
    def test_maximum_negative(self): self.assertEqual(maximum([-8, -2, -5]), (-2, 2))
    def test_maximum_singleton(self): self.assertEqual(maximum([9]), (9, 0))
    def test_maximum_empty_refused(self):
        with self.assertRaises(ValueError): maximum([])
    def test_duplicate_best(self): self.assertEqual(duplicates([3, 3, 5]), (True, 1))
    def test_duplicate_distinct_exact_triangular(self):
        for n in range(25): self.assertEqual(duplicates(list(range(n))), (False, n*(n-1)//2))
    def test_duplicate_bounded_oracle(self):
        for n in range(6):
            for values in itertools.product(range(3), repeat=n):
                self.assertEqual(duplicates(values)[0], len(values) != len(set(values)))
    def test_nested_shared_frontier(self):
        for n in range(50): self.assertEqual(consume_frontier([0]*n), n)


class GrowthModels(unittest.TestCase):
    def test_empty_buffer(self):
        b = DoublingBuffer(); self.assertEqual((b.values(), b.copies, b.writes), ([], 0, 0))
    def test_buffer_nine_example(self):
        b = DoublingBuffer()
        for i in range(9): b.append(i)
        self.assertEqual((len(b.storage), b.copies, b.writes, b.last_cost), (16, 15, 9, 9))
        self.assertEqual(b.values(), list(range(9)))
    def test_doubling_aggregate_bound(self):
        b = DoublingBuffer()
        for n in range(1, 257):
            b.append(n)
            self.assertLess(b.copies + b.writes, 3*n)
            self.assertLessEqual(n, len(b.storage))
            self.assertLess(len(b.storage), 2*n)
    def test_resize_single_operation_is_not_constant(self):
        b = DoublingBuffer()
        for i in range(65): b.append(i)
        self.assertEqual(b.last_cost, 65)
    def test_front_shifts_sum_matches_formula(self):
        for n in range(40): self.assertEqual(front_removal_shifts(n), sum(range(n)))
    def test_concat_copy_model(self):
        for n in range(40): self.assertEqual(immutable_concat_copies(n), sum(range(1, n+1)))
    def test_negative_count_refused(self):
        with self.assertRaises(ValueError): front_removal_shifts(-1)
    def test_boolean_count_refused(self):
        with self.assertRaises(ValueError): immutable_concat_copies(True)
    def test_fractional_count_refused(self):
        with self.assertRaises(ValueError): crossover(1.5)
    def test_crossover_below(self): self.assertLess(*crossover(100_000))
    def test_crossover_at(self): self.assertEqual(*crossover(1_000_000))
    def test_crossover_above(self): self.assertGreater(*crossover(10_000_000))


class RecurrenceModels(unittest.TestCase):
    def test_naive_base_zero(self): self.assertEqual(naive_fibonacci(0), (0, 1))
    def test_naive_base_one(self): self.assertEqual(naive_fibonacci(1), (1, 1))
    def test_naive_exact_call_formula(self):
        for n in range(15):
            self.assertEqual(naive_fibonacci(n), (iterative_fibonacci(n), 2*iterative_fibonacci(n+1)-1))
    def test_naive_execution_cap(self):
        with self.assertRaises(ValueError): naive_fibonacci(26)
    def test_memo_unique_states(self):
        for n in range(2, 50): self.assertEqual(memo_fibonacci(n), (iterative_fibonacci(n), n+1))
    def test_memo_small_cases(self):
        self.assertEqual(memo_fibonacci(0), (0, 1)); self.assertEqual(memo_fibonacci(1), (1, 1))
    def test_memo_execution_cap(self):
        with self.assertRaises(ValueError): memo_fibonacci(201)
    def test_merge_recurrence_exact(self):
        for k in range(12): self.assertEqual(recurrence(k, 2, lambda e: 2**e), 2**k*(k+1))
    def test_halving_recurrence_exact(self):
        for k in range(12): self.assertEqual(recurrence(k, 1, lambda e: 1), k+1)
    def test_leaf_dominated_exact(self):
        for k in range(12): self.assertEqual(recurrence(k, 4, lambda e: 1), (4**(k+1)-1)//3)
    def test_root_dominated_exact(self):
        for k in range(12):
            self.assertEqual(recurrence(k, 2, lambda e: 4**e), 2*4**k-2**k)
    def test_missing_regularity_counterexample(self):
        def f(k): return (2**k)**(2 if k % 2 == 0 else 4)
        ratios = []
        for k in [4, 6, 8, 10]:
            n = 2**k
            self.assertEqual(f(k), n*n)
            self.assertGreaterEqual(recurrence(k, 2, f), 2*(n//2)**4)
            ratios.append(recurrence(k, 2, f)/f(k))
        self.assertTrue(all(a < b for a, b in zip(ratios, ratios[1:])))
    def test_negative_recurrence_level_refused(self):
        with self.assertRaises(ValueError): recurrence(-1, 2, lambda e: 1)


if __name__ == '__main__': unittest.main()
