"""Backtracking contracts: immutable answers, private working state, exact counters."""
from dataclasses import dataclass
from random import randrange

def natural(value):
    if type(value) is not int or value < 0:
        raise ValueError('nonnegative integer required')
    return value

def integers(values, distinct=False):
    values = tuple(values)
    if any((type(value) is not int for value in values)):
        raise ValueError('integer values required')
    if distinct and len(set(values)) != len(values):
        raise ValueError('distinct values required; use the duplicate-aware model')
    return values

def subsets(values):
    values = integers(values, distinct=True)
    answers, path = ([], [])

    def search(start):
        answers.append(tuple(path))
        for i in range(start, len(values)):
            path.append(values[i])
            try:
                search(i + 1)
            finally:
                path.pop()
    search(0)
    return tuple(answers)

def permutations(values):
    values = integers(values, distinct=True)
    answers, path, used = ([], [], [False] * len(values))

    def search():
        if len(path) == len(values):
            answers.append(tuple(path))
            return
        for i, value in enumerate(values):
            if used[i]:
                continue
            path.append(value)
            used[i] = True
            try:
                search()
            finally:
                used[i] = False
                path.pop()
    search()
    return tuple(answers)

def permutations_swap(values):
    work = list(integers(values, distinct=True))
    answers = []

    def search(start):
        if start == len(work):
            answers.append(tuple(work))
            return
        for i in range(start, len(work)):
            work[start], work[i] = (work[i], work[start])
            try:
                search(start + 1)
            finally:
                work[start], work[i] = (work[i], work[start])
    search(0)
    return tuple(answers)

def combinations(n, k):
    natural(n)
    natural(k)
    answers, path = ([], [])

    def search(start):
        needed = k - len(path)
        if needed == 0:
            answers.append(tuple(path))
            return
        for value in range(start, n - needed + 2):
            path.append(value)
            try:
                search(value + 1)
            finally:
                path.pop()
    if k <= n:
        search(1)
    return tuple(answers)

def combination_sum(candidates, target):
    values = tuple(sorted(set(integers(candidates))))
    natural(target)
    if any((value <= 0 for value in values)):
        raise ValueError('positive candidates are required for finite repeated use')
    answers, path = ([], [])

    def search(start, remaining):
        if remaining == 0:
            answers.append(tuple(path))
            return
        for i in range(start, len(values)):
            value = values[i]
            if value > remaining:
                break
            path.append(value)
            try:
                search(i, remaining - value)
            finally:
                path.pop()
    search(0, target)
    return tuple(answers)

def unique_subsets(values):
    values = tuple(sorted(integers(values)))
    answers, path = ([], [])

    def search(start):
        answers.append(tuple(path))
        for i in range(start, len(values)):
            if i > start and values[i] == values[i - 1]:
                continue
            path.append(values[i])
            try:
                search(i + 1)
            finally:
                path.pop()
    search(0)
    return tuple(answers)

@dataclass(frozen=True)
class Queens:
    boards: tuple
    calls: int
    column_trials: int

def n_queens(n):
    natural(n)
    answers, path = ([], [])
    columns, down, up = (set(), set(), set())
    calls = trials = 0

    def search(row):
        nonlocal calls, trials
        calls += 1
        if row == n:
            answers.append(tuple(('.' * col + 'Q' + '.' * (n - col - 1) for col in path)))
            return
        for col in range(n):
            trials += 1
            if col in columns or row - col in down or row + col in up:
                continue
            columns.add(col)
            down.add(row - col)
            up.add(row + col)
            path.append(col)
            try:
                search(row + 1)
            finally:
                path.pop()
                columns.remove(col)
                down.remove(row - col)
                up.remove(row + col)
    search(0)
    return Queens(tuple(answers), calls, trials)

def solve_sudoku(rows):
    rows = tuple(rows)
    if len(rows) != 9 or any((not isinstance(row, str) or len(row) != 9 or any((c not in '.123456789' for c in row)) for row in rows)):
        raise ValueError('nine strings of nine ASCII digits or dots required')
    board = [list(row) for row in rows]
    row_used, col_used, box_used = ([0] * 9, [0] * 9, [0] * 9)
    for r in range(9):
        for c in range(9):
            if board[r][c] == '.':
                continue
            bit = 1 << int(board[r][c]) - 1
            box = r // 3 * 3 + c // 3
            if (row_used[r] | col_used[c] | box_used[box]) & bit:
                raise ValueError('contradictory Sudoku givens')
            row_used[r] |= bit
            col_used[c] |= bit
            box_used[box] |= bit

    def search():
        best = None
        for r in range(9):
            for c in range(9):
                if board[r][c] != '.':
                    continue
                box = r // 3 * 3 + c // 3
                options = 511 & ~(row_used[r] | col_used[c] | box_used[box])
                if not options:
                    return None
                if best is None or options.bit_count() < best[3].bit_count():
                    best = (r, c, box, options)
        if best is None:
            return tuple((''.join(row) for row in board))
        r, c, box, options = best
        while options:
            bit = options & -options
            options -= bit
            board[r][c] = str(bit.bit_length())
            row_used[r] |= bit
            col_used[c] |= bit
            box_used[box] |= bit
            try:
                result = search()
                if result is not None:
                    return result
            finally:
                row_used[r] ^= bit
                col_used[c] ^= bit
                box_used[box] ^= bit
                board[r][c] = '.'
        return None
    return search()

def word_exists(rows, word):
    rows = tuple(rows)
    if not isinstance(word, str) or any((not isinstance(row, str) for row in rows)):
        raise ValueError('string rows and word required')
    width = len(rows[0]) if rows else 0
    if any((len(row) != width for row in rows)):
        raise ValueError('rectangular code-point grid required')
    if not word:
        return True
    if len(word) > len(rows) * width:
        return False
    visited = set()

    def search(r, c, index):
        if not (0 <= r < len(rows) and 0 <= c < width) or (r, c) in visited or rows[r][c] != word[index]:
            return False
        if index + 1 == len(word):
            return True
        visited.add((r, c))
        try:
            return any((search(r + dr, c + dc, index + 1) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))))
        finally:
            visited.remove((r, c))
    return any((search(r, c, 0) for r in range(len(rows)) for c in range(width)))

def parentheses(n):
    natural(n)
    answers, path = ([], [])

    def search(opened, closed):
        if opened == closed == n:
            answers.append(''.join(path))
            return
        if opened < n:
            path.append('(')
            try:
                search(opened + 1, closed)
            finally:
                path.pop()
        if closed < opened:
            path.append(')')
            try:
                search(opened, closed + 1)
            finally:
                path.pop()
    search(0, 0)
    return tuple(answers)
PHONE = dict(zip('23456789', ('abc', 'def', 'ghi', 'jkl', 'mno', 'pqrs', 'tuv', 'wxyz')))

def phone_words(digits):
    if not isinstance(digits, str) or any((digit not in PHONE for digit in digits)):
        raise ValueError('digits 2 through 9 required')
    if not digits:
        return ()
    answers, path = ([], [])

    def search(index):
        if index == len(digits):
            answers.append(''.join(path))
            return
        for letter in PHONE[digits[index]]:
            path.append(letter)
            try:
                search(index + 1)
            finally:
                path.pop()
    search(0)
    return tuple(answers)

def estimate_tree(root, children, choose=randrange):
    """One Knuth node-count sample for a finite rooted tree.

    Unbiased only when each choice is uniform over the current children.
    The caller supplies a terminating tree, not a cyclic state graph.
    """
    total = product = 1
    node = root
    while True:
        options = tuple(children(node))
        if not options:
            return total
        branch = choose(len(options))
        if type(branch) is not int or not 0 <= branch < len(options):
            raise ValueError('choice must index a current child')
        product *= len(options)
        total += product
        node = options[branch]
if __name__ == '__main__':
    assert len(subsets([1, 2, 3])) == 8
    assert set(permutations([1, 2])) == {(1, 2), (2, 1)}
    assert len(combinations(4, 2)) == 6
    assert combination_sum([2, 3, 6, 7], 7) == ((2, 2, 3), (7,))
    assert len(unique_subsets([1, 1, 2])) == 6
    assert len(n_queens(4).boards) == 2
    assert word_exists(['😀#'], '😀#') and (not word_exists(['#A'], '#A#'))
    assert parentheses(2) == ('(())', '()()') and len(phone_words('23')) == 9
    print('Eight backtracking-main assertions passed')
