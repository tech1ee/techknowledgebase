import unittest
from collections import deque, Counter
from fractions import Fraction as F
from itertools import combinations, product
from greedy_models import *

def scheduling_bfs(counts, cooldown):
    root = (tuple(counts), (0,) * len(counts))
    queue = deque([(root, 0)])
    seen = {root}
    while queue:
        (remaining, wait), time = queue.popleft()
        if not any(remaining):
            return time
        actions = [i for i in range(len(counts)) if remaining[i] and (not wait[i])] + [None]
        for action in actions:
            r = list(remaining)
            w = [max(0, x - 1) for x in wait]
            if action is not None:
                r[action] -= 1
                w[action] = cooldown
            state = (tuple(r), tuple(w))
            if state not in seen:
                seen.add(state)
                queue.append((state, time + 1))
    raise AssertionError('no schedule')

def jump_bfs(values):
    if not values:
        return None
    queue = deque([(0, 0)])
    seen = {0}
    while queue:
        i, d = queue.popleft()
        if i == len(values) - 1:
            return d
        for j in range(i + 1, min(len(values), i + values[i] + 1)):
            if j not in seen:
                seen.add(j)
                queue.append((j, d + 1))
    return None

def merge_any_pair(weights):
    if len(weights) < 2:
        return 0
    return min((weights[i] + weights[j] + merge_any_pair(tuple((weights[k] for k in range(len(weights)) if k not in (i, j))) + (weights[i] + weights[j],)) for i in range(len(weights)) for j in range(i + 1, len(weights))))

class GreedyChecks(unittest.TestCase):

    def test_01_activity_against_all_subsets(self):
        universe = [(a, b) for a in range(-2, 3) for b in range(a + 1, 4)]
        for selected in combinations(universe, 4):
            expected = 0
            for mask in range(16):
                chosen = sorted((selected[i] for i in range(4) if mask >> i & 1))
                if all((a[1] <= b[0] for a, b in zip(chosen, chosen[1:]))):
                    expected = max(expected, len(chosen))
            result = select_activities(selected)
            self.assertEqual(len(result), expected)
            self.assertTrue(all((selected[a][1] <= selected[b][0] for a, b in zip(result, result[1:]))))

    def test_02_negative_times_and_indexed_duplicates(self):
        self.assertEqual(select_activities([(-5, -3), (-3, -1), (-1, 0)]), (0, 1, 2))
        self.assertEqual(len(select_activities([(0, 1), (0, 1), (1, 2)])), 2)

    def test_03_activity_duration_domain_and_removal(self):
        with self.assertRaises(ValueError):
            select_activities([(0, 0)])
        with self.assertRaises(ValueError):
            select_activities([(2, 1)])
        self.assertEqual(minimum_removals([(1, 2), (2, 3), (1, 3)]), 1)

    def test_04_interval_system_is_not_matroid(self):
        long = (0, 3)
        short = ((0, 1), (1, 3))
        self.assertTrue(short[0][1] <= short[1][0])
        self.assertTrue(all((max(long[0], x[0]) < min(long[1], x[1]) for x in short)))
        self.assertEqual(len(select_activities((long,) + short)), 2)

    def test_05_closed_stabbing_against_endpoint_cover(self):
        universe = [(0, 0), (0, 1), (1, 1), (1, 2), (2, 3), (0, 3)]
        for mask in range(64):
            values = [x for i, x in enumerate(universe) if mask >> i & 1]
            points = sorted({v for x in values for v in x})
            expected = next((k for k in range(len(points) + 1) if any((all((any((a <= p <= b for p in chosen)) for a, b in values)) for chosen in combinations(points, k)))))
            result = stab_closed(values)
            self.assertEqual(len(result.points), expected)
            self.assertTrue(all((any((a <= p <= b for p in result.points)) for a, b in values)))

    def test_06_stabbing_dual_certificate(self):
        values = [(1, 6), (2, 8), (7, 12), (10, 16)]
        result = stab_closed(values)
        self.assertEqual(result.points, (6, 12))
        self.assertEqual(len(result.witnesses), len(result.points))
        self.assertTrue(all((values[a][1] < values[b][0] for a, b in zip(result.witnesses, result.witnesses[1:]))))

    def test_07_union_against_half_integer_samples(self):
        universe = [(0, 0), (0, 1), (1, 2), (2, 3), (0, 3)]
        for mask in range(32):
            values = [x for i, x in enumerate(universe) if mask >> i & 1]
            merged = merge_closed(values)
            for numerator in range(-2, 9):
                x = F(numerator, 2)
                self.assertEqual(any((a <= x <= b for a, b in values)), any((a <= x <= b for a, b in merged)))
            self.assertTrue(all((a[1] < b[0] for a, b in zip(merged, merged[1:]))))

    def test_08_interval_input_ownership_and_touching(self):
        values = [[2, 3], [1, 2]]
        original = [x.copy() for x in values]
        self.assertEqual(merge_closed(values), ((1, 3),))
        self.assertEqual(values, original)
        self.assertEqual(len(select_activities(values)), 2)
        self.assertEqual(stab_closed(values).points, (2,))

    def test_09_fractional_against_all_extreme_points(self):
        items = [(2, 3), (3, 5), (4, 7), (1, 0)]
        for capacity in range(12):
            candidates = [F(0)]
            for mask in range(16):
                weight = sum((w for i, (w, v) in enumerate(items) if mask >> i & 1))
                value = sum((v for i, (w, v) in enumerate(items) if mask >> i & 1))
                if weight > capacity:
                    continue
                candidates.append(F(value))
                for i, (w, v) in enumerate(items):
                    if not mask >> i & 1:
                        candidates.append(F(value) + min(F(1), F(capacity - weight, w)) * v)
            actual = fractional_knapsack(items, capacity)
            self.assertEqual(actual.value, max(candidates))
            self.assertLessEqual(sum((w * f for (w, v), f in zip(items, actual.fractions))), capacity)

    def test_10_fractional_exact_witness_and_ratio_ties(self):
        result = fractional_knapsack([(10, 60), (20, 100), (30, 120)], 50)
        self.assertEqual(result, Fractional(F(240), (F(1), F(1), F(2, 3))))
        self.assertEqual(fractional_knapsack([(3, 1), (6, 2)], F(1, 2)).value, F(1, 6))

    def test_11_fractional_domain(self):
        for items, cap in [([(0, 1)], 2), ([(-1, 3)], 2), ([(1, -1)], 2), ([(1, 2)], -1), ([(1, 2)], 0.5)]:
            with self.assertRaises(ValueError):
                fractional_knapsack(items, cap)
        self.assertEqual(fractional_knapsack([], 0).value, 0)

    def test_12_whole_item_density_counterexample(self):
        items = [(10, 60), (20, 100), (30, 120)]
        capacity = 50
        density_value = 0
        for weight, value in sorted(items, key=lambda item: F(item[1], item[0]), reverse=True):
            if weight <= capacity:
                capacity -= weight
                density_value += value
        optimum = max((sum((v for i, (w, v) in enumerate(items) if mask >> i & 1)) for mask in range(8) if sum((w for i, (w, v) in enumerate(items) if mask >> i & 1)) <= 50))
        self.assertEqual(density_value, 160)
        self.assertEqual(optimum, 220)
        self.assertLess(density_value, optimum)
        self.assertEqual(fractional_knapsack(items, 50).value, 240)

    def test_13_jump_algorithms_against_bfs(self):
        for n in range(7):
            for values in product(range(3), repeat=n):
                expected = jump_bfs(values)
                self.assertEqual(minimum_jumps(values), expected)
                self.assertEqual(can_jump(values), expected is not None)

    def test_14_empty_unreachable_singleton_and_huge_jump(self):
        self.assertFalse(can_jump([]))
        self.assertIsNone(minimum_jumps([]))
        self.assertEqual(minimum_jumps([0]), 0)
        self.assertIsNone(minimum_jumps([0, 1]))
        self.assertEqual(minimum_jumps([10 ** 100, 0]), 1)
        with self.assertRaises(ValueError):
            minimum_jumps([-1, 2])

    def test_15_gas_start_against_all_starts(self):
        for nets in product((-2, -1, 0, 1, 2), repeat=5):
            gas = [max(x, 0) for x in nets]
            cost = [max(-x, 0) for x in nets]
            valid = []
            for start in range(5):
                balance = 0
                okay = True
                for offset in range(5):
                    balance += nets[(start + offset) % 5]
                    if balance < 0:
                        okay = False
                        break
                if okay:
                    valid.append(start)
            result = gas_start(gas, cost)
            self.assertEqual(result is not None, bool(valid))
            if result is not None:
                self.assertIn(result, valid)

    def test_16_gas_edges_and_large_balances(self):
        self.assertIsNone(gas_start([], []))
        self.assertEqual(gas_start([10 ** 90], [10 ** 90]), 0)
        with self.assertRaises(ValueError):
            gas_start([1], [])
        with self.assertRaises(ValueError):
            gas_start([-1], [0])

    def test_17_label_partitions_against_all_cuts(self):
        for n in range(7):
            for chars in product('ab', repeat=n):
                text = ''.join(chars)
                expected = 0
                for mask in range(1 << max(0, n - 1)):
                    cuts = [0] + [i for i in range(1, n) if mask >> i - 1 & 1] + [n]
                    parts = [set(text[a:b]) for a, b in zip(cuts, cuts[1:])]
                    if all((not a & b for i, a in enumerate(parts) for b in parts[i + 1:])):
                        expected = max(expected, len(parts) if n else 0)
                actual = partition_labels(text)
                self.assertEqual(''.join(actual), text)
                self.assertEqual(len(actual), expected)

    def test_18_label_unicode(self):
        self.assertEqual(partition_labels('😀a😀b'), ('😀a😀', 'b'))
        self.assertEqual(partition_labels(''), ())

    def test_19_scheduler_against_unrestricted_state_bfs(self):
        for counts in product(range(3), repeat=3):
            tasks = tuple((symbol for symbol, count in zip('ABC', counts) for _ in range(count)))
            for cooldown in range(4):
                self.assertEqual(cooldown_length(tasks, cooldown), scheduling_bfs(counts, cooldown))

    def test_20_constructed_schedule_matches_bounds_and_cooldown(self):
        for counts in product(range(4), repeat=3):
            tasks = tuple((symbol for symbol, count in zip('ABC', counts) for _ in range(count)))
            for cooldown in range(5):
                schedule = cooldown_schedule(tasks, cooldown)
                self.assertEqual(len(schedule), cooldown_length(tasks, cooldown))
                self.assertEqual(Counter((x for x in schedule if x is not None)), Counter(tasks))
                last = {}
                for i, x in enumerate(schedule):
                    if x is not None:
                        if x in last:
                            self.assertGreater(i - last[x], cooldown)
                        last[x] = i

    def test_21_scheduler_empty_large_and_domain(self):
        self.assertEqual(cooldown_length([], 0), 0)
        self.assertEqual(cooldown_length(['x', 'x'], 10 ** 50), 10 ** 50 + 2)
        self.assertEqual(cooldown_length(['x', 'y'], 100), 2)
        with self.assertRaises(ValueError):
            cooldown_length('AA', -1)
        with self.assertRaises(ValueError):
            cooldown_schedule([None], 2)

    def test_22_huffman_against_all_pair_merge_orders(self):
        for weights in product((1, 2, 3), repeat=5):
            frequencies = dict(zip('ABCDE', weights))
            coding = huffman(frequencies)
            self.assertEqual(coding.weighted_bits, merge_any_pair(weights))
            self.assertEqual(coding.merge_cost, coding.weighted_bits)

    def test_23_huffman_prefix_and_roundtrip(self):
        frequencies = {'A': 5, 'B': 9, 'C': 12, 'D': 13, 'E': 16, 'F': 45}
        coding = huffman(frequencies)
        codes = dict(coding.codes)
        self.assertTrue(all((not b.startswith(a) for x, a in codes.items() for y, b in codes.items() if x != y)))
        self.assertEqual(coding.weighted_bits, 224)
        for word in ('FACE', 'ABCDEF', ''):
            self.assertEqual(decode(encode(word, coding), coding), tuple(word))

    def test_24_huffman_empty_singleton_and_exact(self):
        self.assertEqual(huffman({}), Coding((), 0, 0))
        self.assertEqual(decode('', huffman({})), ())
        coding = huffman({'x': 10 ** 60})
        self.assertEqual(coding.codes, (('x', '0'),))
        self.assertEqual(coding.weighted_bits, 10 ** 60)
        self.assertEqual(decode(encode(['x'] * 3, coding), coding), ('x',) * 3)

    def test_25_huffman_bad_inputs_and_bitstreams(self):
        for values in ({'x': 0}, {'x': -1}, {1: 2}, {'x': True}):
            with self.assertRaises(ValueError):
                huffman(values)
        for codes in ((('a', '0'), ('b', '01')), (('a', ''),), (('a', '0'), ('b', '0'))):
            with self.assertRaises(ValueError):
                decode('', Coding(codes, 0, 0))
        with self.assertRaises(ValueError):
            decode('1', Coding((('a', '00'), ('b', '10')), 0, 0))
        coding = huffman({'x': 1})
        with self.assertRaises(ValueError):
            decode('1', coding)
        with self.assertRaises(ValueError):
            decode('2', coding)
        with self.assertRaises(ValueError):
            encode(['y'], coding)

    def test_26_huffman_ties_and_input_ownership(self):
        values = {'😀': 1, 'A': 1, 'B': 2}
        before = values.copy()
        coding = huffman(values)
        self.assertEqual(values, before)
        self.assertEqual(huffman(dict(reversed(list(values.items())))), coding)
        self.assertEqual(decode(encode(['😀', 'A', 'B'], coding), coding), ('😀', 'A', 'B'))

    def test_27_weighted_intervals_need_a_different_objective(self):
        slots = [(0, 3), (0, 1), (1, 3)]
        weights = [10, 3, 3]
        chosen = select_activities(slots)
        self.assertEqual(sum((weights[i] for i in chosen)), 6)
        self.assertGreater(weights[0], 6)

    def test_28_large_endpoint_ordering_and_no_mutation(self):
        huge = 10 ** 100
        slots = [(-huge, -1), (-1, 0), (0, huge)]
        before = slots.copy()
        self.assertEqual(select_activities(slots), (0, 1, 2))
        self.assertEqual(slots, before)
if __name__ == '__main__':
    unittest.main()
