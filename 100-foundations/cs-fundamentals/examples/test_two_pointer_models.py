import itertools
import unittest
from collections import Counter
from two_pointer_models import *


def chain(values):
    nodes = [Node(v) for v in values]
    for a, b in zip(nodes, nodes[1:]): a.next = b
    return (nodes[0] if nodes else None), nodes


class Pointers(unittest.TestCase):
    def test_sorted_pair_oracle(self):
        for n in range(7):
            for a in itertools.combinations_with_replacement((-2, 0, 3), n):
                for target in range(-5, 8):
                    pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if a[i] + a[j] == target]
                    result = pair_sorted(a, target)
                    self.assertEqual(result is not None, bool(pairs))
                    if result is not None: self.assertIn(result, pairs)

    def test_unsorted_pair_oracle(self):
        for n in range(6):
            for a in itertools.product((-2, 0, 3), repeat=n):
                for target in (-4, 0, 1, 3, 6):
                    pairs = [(i, j) for j in range(n) for i in range(j) if a[i] + a[j] == target]
                    self.assertEqual(pair_unsorted(a, target), pairs[0] if pairs else None)

    def test_difference_oracle(self):
        for n in range(7):
            for a in itertools.combinations_with_replacement((-2, 0, 3), n):
                for gap in range(7):
                    pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if a[j] - a[i] == gap]
                    result = pair_difference(a, gap)
                    self.assertEqual(result is not None, bool(pairs))
                    if result is not None: self.assertIn(result, pairs)
        self.assertEqual(pair_difference([1, 3, 4, 8], 5), (1, 3))

    def test_count_pairs_oracle(self):
        for n in range(8):
            for a in itertools.combinations_with_replacement((-2, 0, 3), n):
                for target in (-4, -2, 0, 1, 3, 6):
                    self.assertEqual(count_pairs(a, target), sum(a[i] + a[j] == target for i in range(n) for j in range(i + 1, n)))

    def test_three_sum_oracle(self):
        for n in range(8):
            for a in itertools.product((-1, 0, 1), repeat=n):
                expected = {tuple(sorted(t)) for t in itertools.combinations(a, 3) if sum(t) == 0}
                result = three_sum(a)
                self.assertEqual(set(result), expected)
                self.assertEqual(len(result), len(expected))

    def test_closest_three_oracle(self):
        for n in range(7):
            for a in itertools.combinations_with_replacement((-2, 0, 3), n):
                for target in (-3, 0, 2, 8):
                    totals = [sum(t) for t in itertools.combinations(a, 3)]
                    expected = min(totals, key=lambda s: (abs(s - target), s)) if totals else None
                    self.assertEqual(closest_three(a, target), expected)

    def test_container_oracle(self):
        for n in range(7):
            for a in itertools.product((0, 1, 3), repeat=n):
                expected = max(((j - i) * min(a[i], a[j]) for i in range(n) for j in range(i + 1, n)), default=0)
                self.assertEqual(max_area(a), expected)

    def test_water_oracle(self):
        for n in range(7):
            for a in itertools.product((0, 1, 3), repeat=n):
                expected = sum(min(max(a[:i + 1]), max(a[i:])) - a[i] for i in range(n))
                self.assertEqual(trap(a), expected)

    def test_compaction_retention(self):
        for n in range(7):
            for a in itertools.combinations_with_replacement((-1, 0, 2), n):
                for copies in range(4):
                    data = list(a); length = compact_sorted(data, copies)
                    expected = [x for x in sorted(set(a)) for _ in range(min(copies, a.count(x)))]
                    self.assertEqual(data[:length], expected)
                    self.assertEqual(len(data), n)

    def test_zeroes_stable_variants(self):
        for n in range(7):
            for a in itertools.product((-1, 0, 2), repeat=n):
                expected = [x for x in a if x != 0] + [0] * a.count(0)
                for swap in (False, True):
                    data = list(a); move_zeroes(data, swap=swap); self.assertEqual(data, expected)

    def test_colors_oracle(self):
        for n in range(8):
            for a in itertools.product((0, 1, 2), repeat=n):
                data = list(a); sort_colors(data); self.assertEqual(data, sorted(a))

    def test_colors_invalid_atomic(self):
        for a in ([2, 0, 3], [2, True, 0], [-1, 1]):
            data = a.copy()
            with self.assertRaises(ValueError): sort_colors(data)
            self.assertEqual(data, a)

    def test_merge_join_cartesian_oracle(self):
        arrays = [a for n in range(4) for a in itertools.combinations_with_replacement((0, 2), n)]
        for a, b in itertools.product(arrays, repeat=2):
            expected = [(i, j) for i, x in enumerate(a) for j, y in enumerate(b) if x == y]
            self.assertEqual(merge_join(a, b), expected)

    def test_subsequence_oracle(self):
        words = [''.join(t) for n in range(5) for t in itertools.product('ab', repeat=n)]
        for needle, haystack in itertools.product(words, repeat=2):
            expected = any(''.join(t) == needle for t in itertools.combinations(haystack, len(needle)))
            self.assertEqual(is_subsequence(needle, haystack), expected)

    def test_ascii_contract(self):
        for text in ('', '!', 'A man, a plan, a canal: Panama', 'race a car', 'ßaSS', 'éa'):
            filtered = ''.join(c.lower() for c in text if c.isascii() and c.isalnum())
            self.assertEqual(ascii_palindrome(text), filtered == filtered[::-1])

    def test_unicode_pipeline(self):
        self.assertTrue(unicode_palindrome('ßaSS'))
        self.assertFalse(ascii_palindrome('ßaSS'))
        self.assertTrue(unicode_palindrome('e\u0301xé'))
        self.assertTrue(unicode_palindrome('\U00010400a\U00010428'))
        self.assertFalse(unicode_palindrome('éa'))

    def test_reused_cycle_entry_identity(self):
        for tail in range(7):
            for period in range(1, 7):
                head, nodes = chain([7] * (tail + period)); nodes[-1].next = nodes[tail]
                self.assertIs(cycle_entry(head), nodes[tail])
                self.assertTrue(has_cycle(head))
        head, nodes = chain([7, 7]); self.assertFalse(has_cycle(head))

    def test_middle_convention(self):
        for n in range(9):
            head, nodes = chain(range(n))
            self.assertIs(middle_node(head), nodes[n // 2] if n else None)

    def test_palindrome_restores_success(self):
        for values in ([], [1], [1, 1], [1, 2, 1], [1, 2, 2, 1]):
            head, nodes = chain(values); successors = [n.next for n in nodes]
            self.assertTrue(palindrome_list(head))
            self.assertTrue(all(n.next is s for n, s in zip(nodes, successors)))

    def test_palindrome_restores_failure(self):
        for values in ([1, 2], [1, 2, 3], [1, 2, 3, 1]):
            head, nodes = chain(values); successors = [n.next for n in nodes]
            self.assertFalse(palindrome_list(head))
            self.assertTrue(all(n.next is s for n, s in zip(nodes, successors)))

    def test_palindrome_restores_exception(self):
        class Explodes:
            def __ne__(self, other): raise RuntimeError('comparison failure')
        head, nodes = chain([Explodes(), 0, 0, Explodes()]); successors = [n.next for n in nodes]
        with self.assertRaises(RuntimeError): palindrome_list(head)
        self.assertTrue(all(n.next is s for n, s in zip(nodes, successors)))

    def test_cycle_guards_preserve_links(self):
        head, nodes = chain([1, 2, 1]); nodes[-1].next = head
        before = [n.next for n in nodes]
        for fn in (middle_node, palindrome_list):
            with self.assertRaises(ValueError): fn(head)
            self.assertTrue(all(n.next is s for n, s in zip(nodes, before)))

    def test_scalar_validation(self):
        for fn, args in ((pair_sorted, ([2, 1], 3)), (pair_sorted, ([True], 1)), (pair_difference, ([1], -1)), (trap, ([-1],)), (max_area, ([1.0],))):
            with self.assertRaises(ValueError): fn(*args)
        data = [2, 1]
        with self.assertRaises(ValueError): compact_sorted(data)
        self.assertEqual(data, [2, 1])

    def test_readonly_inputs_preserved(self):
        a = [-1, 0, 1, 2, -1, -4]; before = a.copy(); three_sum(a); closest_three(a, 4); self.assertEqual(a, before)
        a = [0, 3, 0, 2]; before = a.copy(); max_area(a); trap(a); self.assertEqual(a, before)

    def test_arbitrary_integer_arithmetic(self):
        huge = 1 << 200
        self.assertEqual(pair_sorted([huge, huge], huge * 2), (0, 1))
        self.assertEqual(three_sum([-huge, 0, huge]), [(-huge, 0, huge)])
        self.assertEqual(max_area([huge, 0, huge]), 2 * huge)
        self.assertEqual(trap([huge, 0, 0, huge]), 2 * huge)

    def test_one_based_adapter(self):
        self.assertEqual(two_sum([2, 7, 11, 15], 9), [1, 2])
        self.assertEqual(two_sum([2], 4), [-1, -1])
        self.assertEqual(two_sum([], 0), [-1, -1])


if __name__ == '__main__': unittest.main()
