import itertools
import unittest
from problem_solving import (two_sum, two_sum_reference, longest_unique,
                            longest_unique_jump, longest_unique_reference, trace_unique)


class PairContracts(unittest.TestCase):
    def test_negative_correction(self):
        self.assertEqual(two_sum([-1, -2, -3], -4), (0, 2))

    def test_duplicates_are_distinct_positions(self):
        self.assertEqual(two_sum([3, 3], 6), (0, 1))

    def test_one_position_cannot_match_itself(self):
        self.assertIsNone(two_sum([3], 6))

    def test_empty(self):
        self.assertIsNone(two_sum([], 0))

    def test_absent(self):
        self.assertIsNone(two_sum([1, 2, 4], 20))

    def test_zero_index_is_not_false_missing(self):
        self.assertEqual(two_sum([0, 1], 1), (0, 1))

    def test_earliest_closing_index(self):
        self.assertEqual(two_sum([1, 2, 3, 4], 5), (1, 2))

    def test_earliest_duplicate_index(self):
        self.assertEqual(two_sum([1, 1, 4], 5), (0, 2))

    def test_arbitrary_precision(self):
        self.assertEqual(two_sum([10**100, -(10**100) + 7], 7), (0, 1))

    def test_source_not_changed(self):
        source = [2, 7, 11, 15]
        self.assertEqual(two_sum(source, 9), (0, 1))
        self.assertEqual(source, [2, 7, 11, 15])

    def test_bounded_exhaustive_pair_oracle(self):
        for size in range(6):
            for values in itertools.product(range(-2, 3), repeat=size):
                for target in range(-4, 5):
                    self.assertEqual(two_sum(values, target), two_sum_reference(values, target))

    def test_insert_before_lookup_mutant_is_detected(self):
        def wrong(values, target):
            seen = {}
            for j, value in enumerate(values):
                seen[value] = j
                if target - value in seen:
                    return seen[target - value], j
        self.assertEqual(wrong([3], 6), (0, 0))
        self.assertIsNone(two_sum_reference([3], 6))


class WindowContracts(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(longest_unique(''), 0)

    def test_one(self):
        self.assertEqual(longest_unique('a'), 1)

    def test_all_equal(self):
        self.assertEqual(longest_unique('aaaa'), 1)

    def test_all_distinct(self):
        self.assertEqual(longest_unique('abcd'), 4)

    def test_repeated_prefix(self):
        self.assertEqual(longest_unique('abcabcbb'), 3)

    def test_multiple_removals(self):
        self.assertEqual(trace_unique('abba')[2]['removed'], ['a', 'b'])

    def test_backwards_jump_counterexample(self):
        self.assertEqual(longest_unique_jump('abba'), 2)
        def wrong(text):
            last = {}
            left = best = 0
            for right, char in enumerate(text):
                if char in last:
                    left = last[char] + 1
                last[char] = right
                best = max(best, right - left + 1)
            return best
        self.assertEqual(wrong('abba'), 3)

    def test_supplementary_code_points(self):
        self.assertEqual(longest_unique('😀a😀'), 2)

    def test_combining_marks_are_separate(self):
        self.assertEqual(longest_unique('e\u0301e\u0301'), 2)

    def test_normalization_is_not_implicit(self):
        self.assertEqual(longest_unique('é' + 'e\u0301'), 3)

    def test_bounded_exhaustive_window_oracle(self):
        for size in range(7):
            for symbols in itertools.product('ab😀', repeat=size):
                text = ''.join(symbols)
                expected = longest_unique_reference(text)
                self.assertEqual(longest_unique(text), expected)
                self.assertEqual(longest_unique_jump(text), expected)

    def test_trace_matches_proof_invariants(self):
        for text in ['', 'abba', 'abcabcbb', '😀a😀', 'tmmzuxt']:
            previous_left = previous_best = 0
            for row in trace_unique(text):
                self.assertGreaterEqual(row['left'], previous_left)
                self.assertEqual(len(row['window']), len(set(row['window'])))
                self.assertEqual(row['window'], text[row['left']:row['right'] + 1])
                self.assertGreaterEqual(row['best'], previous_best)
                self.assertLessEqual(row['best'], row['right'] + 1)
                previous_left, previous_best = row['left'], row['best']
            self.assertEqual(previous_best, longest_unique_reference(text))


if __name__ == '__main__':
    unittest.main()
