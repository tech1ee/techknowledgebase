import unittest
from collections import Counter
from fractions import Fraction
from itertools import combinations as choose, permutations as permute, product
from math import comb, factorial
from backtracking_models import *
PUZZLE = ('53..7....', '6..195...', '.98....6.', '8...6...3', '4..8.3..1', '7...2...6', '.6....28.', '...419..5', '....8..79')
SOLVED = ('534678912', '672195348', '198342567', '859761423', '426853791', '713924856', '961537284', '287419635', '345286179')

def word_stack(rows, word):
    if not word:
        return True
    height = len(rows)
    width = len(rows[0]) if rows else 0
    for r in range(height):
        for c in range(width):
            stack = [(r, c, 0, frozenset())]
            while stack:
                y, x, index, used = stack.pop()
                if not (0 <= y < height and 0 <= x < width) or (y, x) in used or rows[y][x] != word[index]:
                    continue
                if index + 1 == len(word):
                    return True
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    stack.append((y + dy, x + dx, index + 1, used | {(y, x)}))
    return False

def row_major_sudoku(rows):
    board = [list(row) for row in rows]
    empty = [(r, c) for r in range(9) for c in range(9) if board[r][c] == '.']
    def search(index):
        if index == len(empty):
            return tuple(''.join(row) for row in board)
        r, c = empty[index]
        for digit in '123456789':
            if digit in board[r] or any(board[y][c] == digit for y in range(9)):
                continue
            if any(board[y][x] == digit for y in range((r // 3) * 3, (r // 3) * 3 + 3) for x in range((c // 3) * 3, (c // 3) * 3 + 3)):
                continue
            board[r][c] = digit
            result = search(index + 1)
            board[r][c] = '.'
            if result is not None:
                return result
        return None
    return search(0)

class BacktrackingChecks(unittest.TestCase):

    def test_01_subsets_against_bit_masks(self):
        for n in range(8):
            values = tuple(range(n))
            actual = subsets(values)
            expected = {tuple((values[i] for i in range(n) if mask >> i & 1)) for mask in range(1 << n)}
            self.assertEqual(set(actual), expected)
            self.assertEqual(len(actual), 1 << n)

    def test_02_subsets_input_and_answer_ownership(self):
        values = [3, 1, 2]
        answer = subsets(values)
        values.append(9)
        self.assertEqual(len(answer), 8)
        self.assertIn((3, 1), answer)
        self.assertEqual(answer[0], ())

    def test_03_empty_enumeration_identity(self):
        for operation in (subsets, permutations, permutations_swap, unique_subsets):
            self.assertEqual(operation([]), ((),))
        self.assertEqual(combinations(0, 0), ((),))
        self.assertEqual(combination_sum([], 0), ((),))

    def test_04_basic_identity_contract_rejects_duplicates(self):
        for operation in (subsets, permutations, permutations_swap):
            with self.assertRaises(ValueError):
                operation([1, 1])

    def test_05_both_permutations_against_library_orderings(self):
        for n in range(7):
            expected = set(permute(range(n)))
            for operation in (permutations, permutations_swap):
                actual = operation(range(n))
                self.assertEqual(set(actual), expected)
                self.assertEqual(len(actual), factorial(n))

    def test_06_swap_does_not_mutate_input(self):
        values = [3, -1, 2]
        before = values.copy()
        answer = permutations_swap(values)
        self.assertEqual(values, before)
        self.assertEqual(set(answer), set(permutations(values)))

    def test_07_integer_domain(self):
        for operation in (subsets, unique_subsets, permutations_swap):
            with self.assertRaises(ValueError):
                operation([True, 2])
        self.assertEqual(len(subsets([-10 ** 50, 10 ** 50])), 4)

    def test_08_combinations_against_library(self):
        for n in range(9):
            for k in range(n + 3):
                actual = combinations(n, k)
                self.assertEqual(set(actual), set(choose(range(1, n + 1), k)))
                self.assertEqual(len(actual), comb(n, k) if k <= n else 0)

    def test_09_unique_subsets_against_collapsed_masks(self):
        for n in range(7):
            for values in product((1, 2), repeat=n):
                expected = {tuple(sorted((values[i] for i in range(n) if mask >> i & 1))) for mask in range(1 << n)}
                actual = unique_subsets(values)
                self.assertEqual(set(actual), expected)
                self.assertEqual(len(actual), len(expected))

    def test_10_duplicate_symmetry_preserves_deeper_copies(self):
        values = [2, 1, 1]
        before = values.copy()
        actual = unique_subsets(values)
        self.assertIn((1, 1), actual)
        self.assertIn((1, 1, 2), actual)
        self.assertEqual(len(actual), 6)
        self.assertEqual(values, before)

    def test_11_repeated_sum_against_multiplicity_vectors(self):
        for mask in range(1, 16):
            values = tuple((i + 1 for i in range(4) if mask >> i & 1))
            for target in range(11):
                expected = {tuple((x for value, count in zip(values, counts) for x in [value] * count)) for counts in product(*[range(target // value + 1) for value in values]) if sum((value * count for value, count in zip(values, counts))) == target}
                actual = combination_sum(values, target)
                self.assertEqual(set(actual), expected)
                self.assertEqual(len(actual), len(expected))

    def test_12_repeated_sum_domain_and_duplicate_candidates(self):
        for values, target in [([0, 1], 2), ([-1, 2], 2), ([1], -1)]:
            with self.assertRaises(ValueError):
                combination_sum(values, target)
        self.assertEqual(combination_sum([2, 2, 3], 7), ((2, 2, 3),))
        self.assertEqual(combination_sum([], 3), ())

    def test_13_queens_against_column_permutations(self):
        for n in range(8):
            expected = {p for p in permute(range(n)) if len({r - c for r, c in enumerate(p)}) == n and len({r + c for r, c in enumerate(p)}) == n}
            actual = n_queens(n).boards
            columns = {tuple((row.index('Q') for row in board)) for board in actual}
            self.assertEqual(columns, expected)
            self.assertEqual(len(actual), len(expected))

    def test_14_queens_actual_node_and_candidate_counters(self):
        result = n_queens(8)
        self.assertEqual((len(result.boards), result.calls, result.column_trials), (92, 2057, 15720))

    def test_15_queens_empty_and_impossible(self):
        self.assertEqual(n_queens(0).boards, ((),))
        self.assertEqual(n_queens(2).boards, ())
        self.assertEqual(n_queens(3).boards, ())
        with self.assertRaises(ValueError):
            n_queens(-1)

    def test_16_sudoku_solution_constraints_and_givens(self):
        answer = solve_sudoku(PUZZLE)
        self.assertIsNotNone(answer)
        digits = set('123456789')
        for row in answer:
            self.assertEqual(set(row), digits)
        for c in range(9):
            self.assertEqual({row[c] for row in answer}, digits)
        for r in range(0, 9, 3):
            for c in range(0, 9, 3):
                self.assertEqual({answer[y][x] for y in range(r, r + 3) for x in range(c, c + 3)}, digits)
        self.assertTrue(all((given == '.' or answer[r][c] == given for r, row in enumerate(PUZZLE) for c, given in enumerate(row))))

    def test_17_filled_invalid_sudoku_is_not_a_solution(self):
        invalid = list(SOLVED)
        invalid[0] = '334678912'
        with self.assertRaises(ValueError):
            solve_sudoku(invalid)

    def test_18_locally_valid_but_unsatisfiable_givens(self):
        puzzle = ['12345678.', '........9'] + ['.........'] * 7
        self.assertIsNone(solve_sudoku(puzzle))
        wrong = list(PUZZLE)
        wrong[0] = '531.7....'
        self.assertIsNone(row_major_sudoku(wrong))
        self.assertIsNone(solve_sudoku(wrong))

    def test_19_sudoku_shape_and_alphabet(self):
        for rows in ([], ['.........'] * 8, ['0........'] + ['.........'] * 8, ['１２３４５６７８９'] * 9):
            with self.assertRaises(ValueError):
                solve_sudoku(rows)

    def test_20_sudoku_snapshots_and_repeated_calls(self):
        source = list(SOLVED)
        source[0] = '.34678912'
        before = source.copy()
        answer = solve_sudoku(source)
        self.assertEqual(answer, SOLVED)
        self.assertEqual(source, before)
        self.assertEqual(solve_sudoku(SOLVED), SOLVED)
        self.assertEqual(solve_sudoku(source), answer)

    def test_21_word_search_against_path_set_stack(self):
        for chars in product('ab', repeat=4):
            rows = [''.join(chars[:2]), ''.join(chars[2:])]
            for length in range(5):
                for letters in product('ab', repeat=length):
                    word = ''.join(letters)
                    self.assertEqual(word_exists(rows, word), word_stack(rows, word))

    def test_22_word_sentinel_collision_unicode_and_restoration(self):
        rows = ['#AB']
        before = rows.copy()
        self.assertFalse(word_exists(rows, '#A#'))
        self.assertTrue(word_exists(['#A#'], '#A#'))
        self.assertTrue(word_exists(['😀#'], '😀#'))
        self.assertEqual(rows, before)

    def test_23_empty_word_grid_and_ragged_rows(self):
        self.assertTrue(word_exists([], ''))
        self.assertFalse(word_exists([], 'A'))
        self.assertFalse(word_exists([''], 'A'))
        with self.assertRaises(ValueError):
            word_exists(['ab', 'a'], 'a')

    def test_24_parentheses_against_all_binary_strings(self):
        for n in range(6):
            expected = set()
            for chars in product('()', repeat=2 * n):
                balance = 0
                okay = True
                for c in chars:
                    balance += 1 if c == '(' else -1
                    if balance < 0:
                        okay = False
                        break
                if okay and balance == 0:
                    expected.add(''.join(chars))
            actual = parentheses(n)
            self.assertEqual(set(actual), expected)
            self.assertEqual(len(actual), len(expected))

    def test_25_phone_against_cartesian_product(self):
        self.assertEqual(set(phone_words('279')), {''.join(chars) for chars in product('abc', 'pqrs', 'wxyz')})
        self.assertEqual(len(phone_words('79')), 16)

    def test_26_phone_empty_and_invalid(self):
        self.assertEqual(phone_words(''), ())
        for digits in ('1', '20', '２', 'x'):
            with self.assertRaises(ValueError):
                phone_words(digits)

    def test_27_estimator_expectation_over_all_sampled_paths(self):
        tree = {'r': ('a', 'b'), 'a': (), 'b': ('c', 'd'), 'c': (), 'd': ()}
        samples = []

        def enumerate_paths(node, choices, probability):
            if not tree[node]:
                cursor = iter(choices)
                sample = estimate_tree('r', tree.__getitem__, lambda count: next(cursor))
                samples.append((probability, sample))
                return
            for i, child in enumerate(tree[node]):
                enumerate_paths(child, choices + [i], probability / Fraction(len(tree[node])))
        enumerate_paths('r', [], Fraction(1))
        self.assertEqual(sum((p * x for p, x in samples)), len(tree))
        self.assertEqual({x for p, x in samples}, {3, 7})

    def test_28_estimator_unary_tree_and_invalid_choices(self):
        children = lambda x: (x + 1,) if x < 10 else ()
        self.assertEqual(estimate_tree(0, children, lambda n: 0), 11)
        with self.assertRaises(ValueError):
            estimate_tree(0, children, lambda n: 1)

    def test_29_queen_diagonal_orientation(self):
        n = 4
        self.assertEqual([0 - c + n - 1 for c in range(n)], [3, 2, 1, 0])
        self.assertEqual([0 + c for c in range(n)], [0, 1, 2, 3])
        board = n_queens(4).boards[0]
        cols = [row.index('Q') for row in board]
        self.assertTrue(all((abs(a - b) != j - i for i, a in enumerate(cols) for j, b in enumerate(cols) if i < j)))

    def test_30_negative_size_contracts(self):
        for action in (lambda: combinations(-1, 0), lambda: combinations(2, -1), lambda: parentheses(-1)):
            with self.assertRaises(ValueError):
                action()
if __name__ == '__main__':
    unittest.main()
