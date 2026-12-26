import itertools
import unittest
from dataclasses import FrozenInstanceError
from string_pattern_models import (kmp_concatenated, PrefixHashes, comparison_suffix_array,
    ComparisonSuffixIndex, transformed_radii, longest_palindrome, count_palindromes,
    repeated_substring_pattern)
from string_models import kmp_search, polynomial_hash, window_hashes, KMPMatcher


def words(alphabet='a#', maximum=6):
    for n in range(maximum + 1):
        for letters in itertools.product(alphabet, repeat=n):
            yield ''.join(letters)


def reference_matches(text, pattern):
    return tuple(i for i in range(len(text) - len(pattern) + 1) if text.startswith(pattern, i))


def reference_lcp(text, sa):
    out = [0] * len(sa)
    for r in range(1, len(sa)):
        a, b = text[sa[r - 1]:], text[sa[r]:]
        while out[r] < min(len(a), len(b)) and a[out[r]] == b[out[r]]:
            out[r] += 1
    return tuple(out)


def palindromes(text):
    return [(i, j) for i in range(len(text)) for j in range(i + 1, len(text) + 1)
            if text[i:j] == text[i:j][::-1]]


class StringPatternChecks(unittest.TestCase):
    def test_01_negative_offset_regression(self):
        self.assertEqual(kmp_concatenated('a', '#a'), ())
        self.assertEqual(kmp_concatenated('#', '#'), (0,))
    def test_02_text_delimiter_regression(self):
        self.assertEqual(kmp_concatenated('aa#a', 'a'), (0, 1, 3))
    def test_03_concatenated_all_small_alignments(self):
        for t in words(maximum=5):
            for p in words(maximum=3):
                self.assertEqual(kmp_concatenated(t, p), reference_matches(t, p))
    def test_04_empty_boundaries(self):
        self.assertEqual(kmp_concatenated('', ''), (0,))
        self.assertEqual(kmp_concatenated('abc', ''), (0, 1, 2, 3))
        self.assertEqual(kmp_concatenated('', 'a'), ())
    def test_05_codepoints_not_code_units(self):
        self.assertEqual(kmp_concatenated('😀a😀a', 'a'), (1, 3))
        self.assertEqual(kmp_concatenated('é\0é', 'é'), (0, 2))
    def test_06_concat_input_guard(self):
        for t, p in [(None, 'a'), ('a', []), (1, '')]:
            with self.assertRaises(ValueError): kmp_concatenated(t, p)
    def test_07_all_substring_fingerprints(self):
        for text in words('a#😀', 4):
            h = PrefixHashes(text, 3, 17)
            for i in range(len(text) + 1):
                for j in range(i, len(text) + 1):
                    self.assertEqual(h.substring_hash(i, j), polynomial_hash(text[i:j], 3, 17))
    def test_08_half_open_bounds(self):
        h = PrefixHashes('abc')
        self.assertEqual(h.substring_hash(3, 3), 0)
        for a, b in [(-1, 0), (0, 4), (2, 1), (True, 2), (0, 1.0)]:
            with self.assertRaises(ValueError): h.substring_hash(a, b)
    def test_09_real_collision_still_verified(self):
        h = PrefixHashes('abba', 1, 2)
        self.assertEqual(h.substring_hash(0, 2), h.substring_hash(2, 4))
        self.assertFalse(h.equal_ranges(0, 2, 2, 4))
    def test_10_equality_checks_length_and_contents(self):
        h = PrefixHashes('ababa')
        self.assertTrue(h.equal_ranges(0, 3, 2, 5))
        self.assertFalse(h.equal_ranges(0, 1, 0, 3))
        self.assertTrue(h.equal_ranges(1, 1, 5, 5))
        with self.assertRaises(ValueError): h.equal_ranges(0, 0, 0, 8)
    def test_11_hash_parameters(self):
        for base, mod in [(0, 7), (7, 7), (2, 1), (True, 7), (2, 7.0)]:
            with self.assertRaises(ValueError): PrefixHashes('a', base, mod)
        with self.assertRaises(ValueError): PrefixHashes(None)
    def test_12_prefix_state_is_owned_and_frozen(self):
        h = PrefixHashes('aba'); before = h.substring_hash(0, 3)
        with self.assertRaises(FrozenInstanceError): h.base = 1
        with self.assertRaises(TypeError): h.hashes[1] = 0
        self.assertEqual(h.substring_hash(0, 3), before)
    def test_13_comparison_doubling_direct_order(self):
        for t in words('ab#', 5):
            self.assertEqual(comparison_suffix_array(t), tuple(sorted(range(len(t)), key=lambda i: t[i:])))
    def test_14_lcp_independent_adjacent_expansion(self):
        for t in words(maximum=7):
            index = ComparisonSuffixIndex(t)
            self.assertEqual(index.lcp, reference_lcp(t, index.sa))
    def test_15_interval_is_exact_contiguous_suffix_range(self):
        for t in words(maximum=5):
            index = ComparisonSuffixIndex(t)
            for p in words(maximum=3):
                lo, hi = index.interval(p)
                expected = tuple(i for i in index.sa if t.startswith(p, i))
                self.assertEqual(index.sa[lo:hi], expected)
    def test_16_output_order_is_explicit(self):
        index = ComparisonSuffixIndex('banana')
        self.assertEqual(index.find_all('ana'), (3, 1))
        self.assertEqual(index.find_all('ana', text_order=True), (1, 3))
    def test_17_any_hit_is_not_first_text_hit(self):
        index = ComparisonSuffixIndex('banana')
        self.assertEqual(index.find_any('ana'), 3)
        self.assertEqual(index.find_any('xyz'), -1)
    def test_18_empty_index_and_repeat(self):
        index = ComparisonSuffixIndex('')
        self.assertEqual((index.sa, index.lcp, index.longest_repeated()), ((), (), ''))
        self.assertEqual(index.find_all(''), (0,))
        self.assertEqual(index.find_any(''), 0)
        self.assertEqual(index.distinct_count(), 0)
    def test_19_distinct_count_set_oracle(self):
        for t in words(maximum=7):
            expected = {t[i:j] for i in range(len(t)) for j in range(i + 1, len(t) + 1)}
            self.assertEqual(ComparisonSuffixIndex(t).distinct_count(), len(expected))
    def test_20_longest_repeated_occurrence_oracle(self):
        for t in words(maximum=6):
            best = 0
            for i in range(len(t)):
                for j in range(i + 1, len(t) + 1):
                    if len(reference_matches(t, t[i:j])) > 1: best = max(best, j - i)
            self.assertEqual(len(ComparisonSuffixIndex(t).longest_repeated()), best)
    def test_21_arbitrary_sentinel_characters_and_codepoints(self):
        for t in ['\0$#\0', '😀a😀', 'éaé', '\uffff\0', '$']:
            i = ComparisonSuffixIndex(t)
            self.assertEqual(i.sa, tuple(sorted(range(len(t)), key=lambda p: t[p:])))
            self.assertEqual(i.lcp, reference_lcp(t, i.sa))
    def test_22_index_owned_immutable_state(self):
        i = ComparisonSuffixIndex('banana')
        with self.assertRaises(FrozenInstanceError): i.sa = ()
        with self.assertRaises(TypeError): i.lcp[0] = 2
        self.assertEqual(i.find_all('ana'), (3, 1))
    def test_23_index_query_guards(self):
        with self.assertRaises(ValueError): ComparisonSuffixIndex(None)
        i = ComparisonSuffixIndex('a')
        for f in (i.interval, i.find_all, i.find_any):
            with self.assertRaises(ValueError): f(None)
        with self.assertRaises(ValueError): i.find_all('a', text_order=1)
    def test_24_transformed_empty_shape(self):
        self.assertEqual(transformed_radii(''), (0,))
        for t in words(): self.assertEqual(len(transformed_radii(t)), 2 * len(t) + 1)
    def test_25_radii_direct_expansion(self):
        for t in words(maximum=7):
            tokens = ['#']
            for c in t: tokens += [c, '#']
            want = []
            for i in range(len(tokens)):
                r = 0
                while i-r-1 >= 0 and i+r+1 < len(tokens) and tokens[i-r-1] == tokens[i+r+1]: r += 1
                want.append(r)
            self.assertEqual(transformed_radii(t), tuple(want))
    def test_26_palindrome_count_occurrence_oracle(self):
        for t in words('ab#', 5): self.assertEqual(count_palindromes(t), len(palindromes(t)))
    def test_27_longest_earliest_tie_oracle(self):
        for t in words(maximum=7):
            pairs = palindromes(t)
            i, j = min(pairs, key=lambda p: (-(p[1]-p[0]), p[0])) if pairs else (0, 0)
            self.assertEqual(longest_palindrome(t), t[i:j])
    def test_28_hash_separator_parity_and_unicode(self):
        for t in ['#', '##', '#a#', 'a#a', '😀#😀', 'e\u0301e', '\0#\0']:
            self.assertEqual(count_palindromes(t), len(palindromes(t)))
        with self.assertRaises(ValueError): transformed_radii(None)
    def test_29_exact_repetition_not_border_only(self):
        for t in words(maximum=8):
            expected = any(len(t) % k == 0 and t == t[:k] * (len(t)//k) for k in range(1, len(t)))
            self.assertEqual(repeated_substring_pattern(t), expected)
        self.assertFalse(repeated_substring_pattern('ababa'))
    def test_30_concat_agrees_with_independent_streaming_boundaries(self):
        t, p = 'a#a#a#a', 'a#a'
        matcher = KMPMatcher(p)
        self.assertEqual(matcher.feed('a#') + matcher.feed('') + matcher.feed('a#a#a'), kmp_concatenated(t, p))
        self.assertEqual(kmp_search(t, p).positions, kmp_concatenated(t, p))
    def test_31_prefix_and_rolling_window_polynomial_consistency(self):
        for t in words('a#', 5):
            h = PrefixHashes(t, 3, 11)
            for width in range(len(t) + 1):
                self.assertEqual(tuple((i, h.substring_hash(i, i+width)) for i in range(len(t)-width+1)), tuple(window_hashes(t, width, 3, 11)))
    def test_32_wide_distinct_sum_regression(self):
        n = 65537
        self.assertEqual(ComparisonSuffixIndex('a' * n).distinct_count(), n)


if __name__ == '__main__': unittest.main()
