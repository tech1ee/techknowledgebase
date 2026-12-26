"""Deterministic operation counts, not elapsed-time or hardware predictions."""
from dataclasses import dataclass, field
from functools import lru_cache


def natural(value: int) -> int:
    if type(value) is not int or value < 0:
        raise ValueError('expected a nonnegative integer')
    return value


def linear_search(values, target):
    probes = 0
    for index, value in enumerate(values):
        probes += 1
        if value == target:
            return index, probes
    return -1, probes


def binary_search(values, target):
    """Precondition: values are sorted ascending; counts midpoint inspections."""
    left, right = 0, len(values)
    probes = 0
    while left < right:
        mid = (left + right) // 2
        probes += 1
        if values[mid] == target:
            return mid, probes
        if values[mid] < target:
            left = mid + 1
        else:
            right = mid
    return -1, probes


def maximum(values):
    if not values:
        raise ValueError('maximum requires a nonempty sequence')
    best = values[0]
    comparisons = 0
    for index in range(1, len(values)):
        comparisons += 1
        if values[index] > best:
            best = values[index]
    return best, comparisons


def duplicates(values):
    comparisons = 0
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            comparisons += 1
            if values[i] == values[j]:
                return True, comparisons
    return False, comparisons


def consume_frontier(values):
    """A deliberately simple shared-boundary example: n body visits, not n²."""
    left = visits = 0
    for right in range(len(values)):
        while left <= right:
            left += 1
            visits += 1
    return visits


@dataclass
class DoublingBuffer:
    """Declared model: initial capacity 1, doubling, count old-entry copies/writes.
    Does not claim to reproduce a specific runtime's growth policy or allocation cost.
    """
    storage: list = field(default_factory=lambda: [None])
    size: int = 0
    copies: int = 0
    writes: int = 0
    last_cost: int = 0

    def append(self, value):
        copied = 0
        if self.size == len(self.storage):
            old = self.storage
            self.storage = [None] * (2 * len(old))
            for index in range(self.size):
                self.storage[index] = old[index]
                copied += 1
        self.storage[self.size] = value
        self.size += 1
        self.copies += copied
        self.writes += 1
        self.last_cost = copied + 1

    def values(self):
        return self.storage[:self.size]


def front_removal_shifts(n):
    """Model of contiguous tail shifts; no list implementation is timed."""
    n = natural(n)
    return n * (n - 1) // 2


def immutable_concat_copies(n):
    """Model: append one unit by copying the complete newly created result."""
    n = natural(n)
    return n * (n + 1) // 2


def naive_fibonacci(n):
    n = natural(n)
    if n > 25:
        raise ValueError('teaching execution capped at 25')
    calls = 0
    def visit(k):
        nonlocal calls
        calls += 1
        return k if k < 2 else visit(k - 1) + visit(k - 2)
    return visit(n), calls


def memo_fibonacci(n):
    n = natural(n)
    if n > 200:
        raise ValueError('recursive teaching execution capped at 200')
    states = 0
    @lru_cache(maxsize=None)
    def visit(k):
        nonlocal states
        states += 1
        return k if k < 2 else visit(k - 1) + visit(k - 2)
    value = visit(n)
    return value, states


def iterative_fibonacci(n):
    n = natural(n)
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def recurrence(level, a, work):
    """n=2**level, T(1)=1; computes the declared recurrence exactly."""
    natural(level)
    if type(a) is not int or a < 1:
        raise ValueError('a must be a positive integer')
    total = 1
    for exponent in range(1, level + 1):
        total = a * total + work(exponent)
    return total


def crossover(n):
    """Two explicit synthetic cost functions in common arbitrary work units."""
    natural(n)
    return n * n, 1_000_000 * n


if __name__ == '__main__':
    assert linear_search(list(range(16)), -1) == (-1, 16)
    assert binary_search(list(range(16)), -1) == (-1, 5)
    assert maximum([-8, -2, -5]) == (-2, 2)
    assert duplicates([1, 2, 3, 4]) == (False, 6)
    assert naive_fibonacci(10) == (55, 177)
    buffer = DoublingBuffer()
    for item in range(9):
        buffer.append(item)
    assert (buffer.writes, buffer.copies, buffer.last_cost) == (9, 15, 9)
    print('Six operation-count assertions passed; these are not timings.')
