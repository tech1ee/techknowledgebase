import unittest
from itertools import product
from collections import Counter
from fast_slow_models import *


def oracle(table, start):
    first, path = {}, []
    while start not in first:
        first[start] = len(path)
        path.append(start)
        start = table[start]
    return start, first[start], len(path) - first[start]


def nodes(values, entry=None, cls=Node):
    result = [cls(value) for value in values]
    for left, right in zip(result, result[1:]):
        left.next = right
    if result and entry is not None:
        result[-1].next = result[entry]
    return (result[0] if result else None), result


def topology(items):
    return [(id(node), id(node.next) if node.next is not None else None) for node in items]


class FastSlowTests(unittest.TestCase):
    def test_01_floyd_all_small_functional_graphs(self):
        for n in range(1, 6):
            for table in product(range(n), repeat=n):
                for start in range(n):
                    result = floyd(table, start)
                    self.assertEqual((result.entry, result.tail, result.period), oracle(table, start))

    def test_02_brent_all_small_functional_graphs(self):
        for n in range(1, 6):
            for table in product(range(n), repeat=n):
                for start in range(n):
                    result = brent(table, start)
                    self.assertEqual((result.entry, result.tail, result.period), oracle(table, start))

    def test_03_floyd_phase_alignment_and_exact_successor_calls(self):
        for tail in range(12):
            for period in range(1, 13):
                table = list(range(1, tail + period)) + [tail]
                result = floyd(table)
                rounds = period * max(1, (tail + period - 1) // period)
                self.assertLessEqual(rounds, tail + period)
                self.assertEqual(result.successor_calls, 3 * rounds + 2 * tail + period)
                cursor = 0
                for _ in range(rounds):
                    cursor = table[cursor]
                self.assertEqual(result.meeting, cursor)

    def test_04_canonical_trace_and_reset(self):
        table = [1, 2, 3, 4, 2]
        slow = fast = 0
        trace = []
        for _ in range(3):
            slow, fast = table[slow], table[table[fast]]
            trace.append((slow, fast))
        self.assertEqual(trace, [(1, 2), (2, 4), (3, 3)])
        self.assertEqual((floyd(table).entry, floyd(table).tail, floyd(table).period), (2, 2, 3))

    def test_05_pure_cycles_include_singleton(self):
        for n in range(1, 51):
            table = list(range(1, n)) + [0]
            for method in (floyd, brent):
                result = method(table)
                self.assertEqual((result.entry, result.tail, result.period), (0, 0, n))

    def test_06_long_tail_is_iterative(self):
        table = list(range(1, 1127)) + [1000]
        for method in (floyd, brent):
            result = method(table)
            self.assertEqual((result.entry, result.tail, result.period), (1000, 1000, 127))
            self.assertLess(result.successor_calls, 12 * len(table))

    def test_07_table_and_start_domain(self):
        for method in (floyd, brent):
            for table, start in [([], 0), ([0], 1), ([1], 0), ([-1], 0)]:
                with self.assertRaises(ValueError): method(table, start)
            for table, start in [([False], 0), ([0.0], 0), ([0], False), (iter([0]), 0)]:
                with self.assertRaises(TypeError): method(table, start)

    def test_08_read_only_table_and_successor_cost_units(self):
        table = [1, 2, 0]
        old = table[:]
        self.assertEqual(floyd(table).successor_calls, 12)
        self.assertEqual(brent(table).successor_calls, 9)
        self.assertEqual(table, old)

    def test_09_speed_three_meeting_does_not_justify_reset(self):
        table = [1, 0]
        slow = table[0]
        fast = table[table[table[0]]]
        self.assertEqual(slow, fast)
        reset = 0
        for _ in range(6):
            self.assertNotEqual(reset, slow)
            reset, slow = table[reset], table[slow]

    def test_10_shifted_initialization_needs_matching_reset_origin(self):
        table = [1, 0]
        slow, fast = table[0], table[table[1]]
        self.assertEqual(slow, fast)
        reset = 0
        for _ in range(6):
            self.assertNotEqual(reset, fast)
            reset, fast = table[reset], table[fast]

    def test_11_linked_lassos_and_acyclic_oracle(self):
        for tail in range(7):
            for period in range(1, 8):
                head, items = nodes([4] * (tail + period), tail)
                before = topology(items)
                result = node_orbit(head)
                self.assertIs(result.entry, items[tail])
                self.assertEqual((result.tail, result.period), (tail, period))
                self.assertEqual(topology(items), before)
        for n in range(15):
            head, _ = nodes([4] * n)
            result = node_orbit(head)
            self.assertIsNone(result.entry)
            self.assertEqual((result.tail, result.period), (n, 0))

    def test_12_identity_and_falsey_nodes(self):
        class Hostile(Node):
            def __eq__(self, other): raise AssertionError('node value equality used')
            def __bool__(self): return False
        head, items = nodes([1, 1, 1, 1], cls=Hostile)
        self.assertIsNone(meeting_node(head))
        items[-1].next = items[1]
        self.assertIs(node_orbit(head).entry, items[1])

    def test_13_zero_one_and_self_loop(self):
        self.assertIsNone(meeting_node(None))
        node = Node(1)
        self.assertIsNone(meeting_node(node))
        node.next = node
        self.assertIs(meeting_node(node), node)
        self.assertEqual((node_orbit(node).tail, node_orbit(node).period), (0, 1))

    def test_14_middle_positions_both_even_conventions(self):
        for n in range(21):
            head, items = nodes(range(n))
            before = topology(items)
            self.assertIs(middle(head), items[n // 2] if n else None)
            self.assertIs(middle(head, 'first'), items[(n - 1) // 2] if n else None)
            self.assertEqual(topology(items), before)

    def test_15_middle_rejects_cycles_before_traversal(self):
        head, items = nodes(range(5), 2)
        before = topology(items)
        for side in ('first', 'second'):
            with self.assertRaises(ValueError): middle(head, side)
        with self.assertRaises(ValueError): middle(None, 'unknown')
        self.assertEqual(topology(items), before)

    def test_16_selected_restoring_palindrome_integration(self):
        for n in range(8):
            for values in product((0, 1), repeat=n):
                head, items = nodes(values)
                before = topology(items)
                self.assertEqual(palindrome_list(head), values == values[::-1])
                self.assertEqual(topology(items), before)

    def test_17_exception_and_cycle_palindrome_topology(self):
        class Bomb:
            def __ne__(self, other): raise RuntimeError('injected comparison')
        head, items = nodes([Bomb(), 2, 3, 2, Bomb()])
        before = topology(items)
        with self.assertRaises(RuntimeError): palindrome_list(head)
        self.assertEqual(topology(items), before)
        items[-1].next = items[1]
        before = topology(items)
        with self.assertRaises(ValueError): palindrome_list(head)
        self.assertEqual(topology(items), before)

    def test_18_happy_numbers_against_decimal_visited_oracle(self):
        for n in range(1, 2001):
            state, seen = n, set()
            while state != 1 and state not in seen:
                seen.add(state)
                state = sum(int(digit) ** 2 for digit in str(state))
            self.assertEqual(is_happy(n), state == 1)

    def test_19_digit_trace_and_finite_happy_subgraph(self):
        state, trace = 19, []
        while state != 1:
            trace.append(state)
            state = digit_squares(state)
        self.assertEqual(trace + [state], [19, 82, 68, 100, 1])
        table = [sum(int(d) ** 2 for d in str(n)) for n in range(244)]
        result = floyd(table, 2)
        self.assertEqual((result.entry, result.tail, result.period), (4, 1, 8))

    def test_20_unbounded_integer_digit_storage_is_not_fixed_bytes(self):
        self.assertTrue(is_happy(10 ** 1000))
        self.assertEqual(digit_squares(10 ** 1000 + 1), 2)
        self.assertFalse(is_happy(10 ** 1000 + 1))

    def test_21_happy_positive_integer_domain(self):
        for method in (is_happy, digit_squares):
            for n in (0, -1):
                with self.assertRaises(ValueError): method(n)
            for n in (True, 1.0, float('nan')):
                with self.assertRaises(TypeError): method(n)

    def test_22_duplicate_reduction_all_small_bounded_arrays(self):
        for n in range(1, 6):
            for values in product(range(1, n + 1), repeat=n + 1):
                counts = Counter(values)
                result = find_duplicate(values)
                self.assertGreaterEqual(counts[result], 2)
                repeated = [v for v, count in counts.items() if count > 1]
                if len(repeated) == 1: self.assertEqual(result, repeated[0])

    def test_23_duplicate_contract_preservation_and_invalid_inputs(self):
        for values in ([1, 3, 4, 2, 2], [3, 1, 3, 4, 2], [2, 2, 2, 2, 2], [1, 1, 2, 2, 3]):
            before = values[:]
            self.assertGreaterEqual(values.count(find_duplicate(values)), 2)
            self.assertEqual(values, before)
        for values in ([], [1], [0, 1], [1, 3], [-1, 1]):
            with self.assertRaises(ValueError): find_duplicate(values)
        for values in ([True, 1], [1.0, 1], iter([1, 1])):
            with self.assertRaises(TypeError): find_duplicate(values)

    def test_24_selected_unchanged_cycle_entry_integration(self):
        for tail, period in ((0, 1), (0, 4), (3, 2), (5, 1)):
            head, items = nodes(range(tail + period), tail)
            self.assertIs(reviewed_cycle_entry(head), node_orbit(head).entry)
            self.assertIs(node_orbit(head).entry, items[tail])


if __name__ == '__main__':
    unittest.main()
