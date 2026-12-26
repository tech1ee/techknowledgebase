import unittest
from itertools import product
from collections import Counter
from functools import lru_cache
from top_k_models import *


def arrays(limit):
    for n in range(limit + 1): yield from product((-1, 0, 2), repeat=n)


def frequency_reference(values, k):
    counts = Counter(values)
    return sorted(counts, key=lambda key: (-counts[key], values.index(key)))[:k]


def feasible(text):
    keys = sorted(set(text))
    counts = tuple(text.count(key) for key in keys)
    @lru_cache(None)
    def visit(state, last):
        if not any(state): return True
        for i, count in enumerate(state):
            if count and i != last:
                work = list(state); work[i] -= 1
                if visit(tuple(work), i): return True
        return False
    return visit(counts, -1)


class TopKTests(unittest.TestCase):
    def test_01_every_small_numeric_cardinality_with_occurrence_provenance(self):
        for values in arrays(7):
            for k in range(len(values) + 1):
                self.assertEqual(largest_indices(values, k), sorted(range(len(values)), key=lambda i: (-values[i], i))[:k])

    def test_02_ties_retain_earliest_occurrences(self):
        self.assertEqual(largest_indices([5, 5, 5, 4], 2), [0, 1])
        self.assertEqual(largest_indices([2, 1, 2, 1, 2], 2), [0, 2])

    def test_03_kth_heap_matches_sorted_multiplicity_rank(self):
        for values in arrays(6):
            for k in range(1, len(values) + 1): self.assertEqual(kth_heap(values, k), sorted(values, reverse=True)[k - 1])
        self.assertEqual(kth_heap([5, 5, 4], 2), 5)

    def test_04_random_three_way_selection_matches_sort(self):
        for values in arrays(6):
            for k in range(1, len(values) + 1):
                for seed in (1, 7):
                    work = list(values)
                    self.assertEqual(quickselect(work, k, seed=seed).value, sorted(values, reverse=True)[k - 1])
                    self.assertEqual(Counter(work), Counter(values))

    def test_05_three_way_band_and_shrinking_interval_certificates(self):
        for values in arrays(5):
            for k in range(1, len(values) + 1):
                result = quickselect(list(values), k, trace=True)
                prior_left, prior_right, target = 0, len(values) - 1, len(values) - k
                for left, right, pivot, lo, hi, band in result.events:
                    self.assertTrue(prior_left <= left <= target <= right <= prior_right)
                    self.assertTrue(all(v < pivot for v in band[:lo - left]))
                    self.assertTrue(all(v == pivot for v in band[lo - left:hi - left + 1]))
                    self.assertTrue(all(v > pivot for v in band[hi - left + 1:]))
                    if target < lo: prior_right = lo - 1
                    elif target > hi: prior_left = hi + 1

    def test_06_all_equal_values_form_one_band(self):
        result = quickselect([7] * 200, 100, mode='last')
        self.assertEqual((result.value, result.passes, result.visited), (7, 1, 200))

    def test_07_last_pivot_still_has_quadratic_distinct_input(self):
        result = quickselect(list(range(80)), 80, mode='last')
        self.assertEqual(result.visited, 80 * 81 // 2)
        self.assertEqual((result.value, result.passes), (0, 80))

    def test_08_deterministic_selection_on_every_small_rank(self):
        for values in arrays(6):
            for k in range(1, len(values) + 1): self.assertEqual(select_deterministic(values, k), sorted(values, reverse=True)[k - 1])

    def test_09_deterministic_incomplete_groups_and_large_duplicate_bands(self):
        for n in (6, 9, 26, 51, 127, 1027):
            values = [(i * 37) % 101 - 50 for i in range(n)]
            for k in (1, n // 2, n): self.assertEqual(select_deterministic(values, k), sorted(values, reverse=True)[k - 1])
        self.assertEqual(select_deterministic([4] * 8193, 4000), 4)

    def test_10_domain_and_rank_errors_precede_partition_writes(self):
        for function in (kth_heap, quickselect, select_deterministic):
            for k in (0, -1, 4):
                values = [3, 1, 2]
                with self.assertRaises(ValueError): function(values, k)
                self.assertEqual(values, [3, 1, 2])
            for value in (True, 1.0, float('nan')):
                values = [3, value, 2]
                old = values[:]
                with self.assertRaises(TypeError): function(values, 1)
                self.assertTrue(all(a is b for a, b in zip(values, old)))
        with self.assertRaises(ValueError): quickselect([1], 1, mode='unknown')

    def test_11_full_max_heap_is_valid_and_current_heapq_max_api_runs(self):
        data = [3, 1, 4, 4, 2]
        heap = [-v for v in data]; heapq.heapify(heap)
        self.assertEqual([-heapq.heappop(heap) for _ in range(3)], [4, 4, 3])
        native = data[:]; heapq.heapify_max(native)
        self.assertEqual(heapq.heappop_max(native), 4)

    def test_12_frequency_methods_share_an_explicit_tie_order(self):
        for values in arrays(6):
            for k in range(len(set(values)) + 1):
                expected = frequency_reference(values, k)
                self.assertEqual(top_frequent_heap(values, k), expected)
                self.assertEqual(top_frequent_bucket(values, k), expected)

    def test_13_zero_cardinality_and_invalid_unique_count(self):
        for function in (top_frequent_heap, top_frequent_bucket):
            self.assertEqual(function([1, 1], 0), [])
            self.assertEqual(function([], 0), [])
            with self.assertRaises(ValueError): function([1, 1], 2)
        self.assertEqual(largest_indices([], 0), [])
        with self.assertRaises(ValueError): largest_indices([1], 2)

    def test_14_first_occurrence_tie_is_not_lexicographic_word_tie(self):
        self.assertEqual(top_frequent_heap([9, 1], 1), [9])
        words = ['z', 'a']; counts = Counter(words)
        self.assertEqual(sorted(counts, key=lambda word: (-counts[word], word))[:1], ['a'])

    def test_15_closest_occurrences_match_exact_distance_sort(self):
        choices = ((-1, 0), (0, 1), (0, 0), (2, 2))
        for n in range(6):
            for points in product(choices, repeat=n):
                for k in range(n + 1):
                    self.assertEqual(closest_indices(points, k), sorted(range(n), key=lambda i: (sum(v*v for v in points[i]), i))[:k])

    def test_16_squared_native_extremes_exceed_signed_long(self):
        minimum = -(2**31)
        self.assertEqual(minimum**2 + minimum**2, 2**63)
        self.assertEqual(closest_indices([(minimum, minimum), (1, 0)], 1), [1])
        self.assertEqual(closest_indices([(2**200, 2**200), (2**200, 0)], 1), [1])

    def test_17_point_results_do_not_alias_mutable_inputs(self):
        points = [[1, 3], [-2, 2], [5, -1]]
        result = closest_points(points, 2)
        self.assertEqual(result, [(-2, 2), (1, 3)])
        points[1][0] = 99
        self.assertEqual(result[0], (-2, 2))
        with self.assertRaises(ValueError): closest_indices([[1]], 1)
        with self.assertRaises(TypeError): closest_indices([[True, 0]], 1)

    def test_18_stream_warmup_and_original_append_trace(self):
        stream = KthLargest(3)
        self.assertEqual([stream.add(v) for v in [4, 5, 8, 2, 3, 10]], [None, None, 4, 4, 4, 5])

    def test_19_every_stream_prefix_has_correct_rank_and_bounded_retention(self):
        for values in arrays(6):
            for k in range(1, 5):
                stream, prefix, ready = KthLargest(k), [], []
                for value in values:
                    prefix.append(value)
                    actual = stream.add(value)
                    self.assertEqual(actual, sorted(prefix, reverse=True)[k - 1] if len(prefix) >= k else None)
                    self.assertLessEqual(len(stream.heap), k)
                    if actual is not None: ready.append(actual)
                self.assertEqual(ready, sorted(ready))

    def test_20_invalid_stream_add_is_atomic(self):
        stream = KthLargest(2, [3, 1])
        before = stream.heap[:]
        for value in (True, 1.0, float('nan')):
            with self.assertRaises(TypeError): stream.add(value)
            self.assertEqual(stream.heap, before)
        with self.assertRaises(ValueError): KthLargest(0)
        with self.assertRaises(TypeError): KthLargest(True)

    def test_21_frequency_sort_groups_match_counts_and_first_occurrence(self):
        for n in range(8):
            for values in product('abc', repeat=n):
                text = ''.join(values); counts = Counter(text)
                expected = ''.join(c * counts[c] for c in sorted(counts, key=lambda c: (-counts[c], text.index(c))))
                self.assertEqual(frequency_sort(text), expected)

    def test_22_codepoint_examples_preserve_emoji_and_combining_units(self):
        self.assertEqual(frequency_sort('K🙂K🙂a'), 'KK🙂🙂a')
        self.assertEqual(Counter(frequency_sort('e\u0301e')), Counter('e\u0301e'))
        result = reorganize('🙂🙂ab')
        self.assertEqual(Counter(result), Counter('🙂🙂ab'))
        self.assertTrue(all(a != b for a, b in zip(result, result[1:])))

    def test_23_reorganization_matches_independent_count_state_search(self):
        for n in range(8):
            for values in product('abc', repeat=n):
                text = ''.join(values); result = reorganize(text)
                self.assertEqual(result is not None, feasible(text))
                if result is not None:
                    self.assertEqual(Counter(result), Counter(text))
                    self.assertTrue(all(a != b for a, b in zip(result, result[1:])))

    def test_24_reorganization_empty_failure_and_exact_threshold(self):
        self.assertEqual(reorganize(''), '')
        self.assertIsNone(reorganize('aaaabc'))
        self.assertIsNotNone(reorganize('aaabc'))

    def test_25_numeric_shard_candidates_compose_by_multiplicity(self):
        for values in arrays(5):
            for split in range(len(values) + 1):
                for k in range(len(values) + 1):
                    candidates = []
                    for part in (values[:split], values[split:]):
                        candidates.extend(part[i] for i in largest_indices(part, min(k, len(part))))
                    actual = [candidates[i] for i in largest_indices(candidates, k)]
                    self.assertEqual(actual, sorted(values, reverse=True)[:k])

    def test_26_local_frequency_winners_hide_global_heavy_key(self):
        a, b = ['a'] * 10 + ['x'] * 9, ['b'] * 10 + ['x'] * 9
        local = [Counter(part).most_common(1)[0][0] for part in (a, b)]
        self.assertEqual(local, ['a', 'b'])
        self.assertEqual(Counter(a + b).most_common(1), [('x', 18)])
        self.assertNotIn('x', local)

    def test_27_selected_unchanged_heap_integration(self):
        for values in ([3, 1, 4, 4, 2], [-1, -1, 0], []):
            for k in range(len(values) + 1):
                self.assertEqual(reviewed_top_k(values, k), [values[i] for i in largest_indices(values, k)])
        self.assertEqual(reviewed_top_k([2, 1], 3), [2, 1])  # Valid clamping policy in that API.

    def test_28_read_only_apis_and_selection_multisets(self):
        values = [3, 1, 3, 2]
        before = values[:]
        kth_heap(values, 2); select_deterministic(values, 2)
        top_frequent_heap(values, 2); top_frequent_bucket(values, 2)
        largest_indices(values, 2)
        self.assertEqual(values, before)
        quickselect(values, 2)
        self.assertEqual(Counter(values), Counter(before))


if __name__ == '__main__': unittest.main()
