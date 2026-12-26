"""Boundary traces, immutable record indexes and positional shipping certificates.

Stable monotone predicates remain a caller obligation; checking them by scanning
would change a logarithmic search into a linear validation pass.
"""
from dataclasses import dataclass
from searching_models import lower_bound, upper_bound, min_capacity


def integer(value):
    if type(value) is not int:
        raise ValueError('an exact integer is required')
    return value


@dataclass(frozen=True)
class Step:
    low: int
    high: int
    middle: int
    accepted: bool


def first_true_trace(length, predicate):
    integer(length)
    if length < 0:
        raise ValueError('nonnegative length required')
    low, high = 0, length
    steps = []
    while low < high:
        middle = low + (high - low) // 2
        accepted = predicate(middle)
        if type(accepted) is not bool:
            raise ValueError('predicate must return a Boolean')
        steps.append(Step(low, high, middle, accepted))
        if accepted:
            high = middle
        else:
            low = middle + 1
    return low, tuple(steps)


@dataclass(frozen=True)
class Record:
    key: int
    label: str


class SortedRecords:
    def __init__(self, records):
        self.records = tuple(records)
        if any(type(r) is not Record or type(r.key) is not int or
               type(r.label) is not str for r in self.records):
            raise ValueError('immutable integer-keyed records required')
        self.keys = tuple(r.key for r in self.records)
        if any(x > y for x, y in zip(self.keys, self.keys[1:])):
            raise ValueError('nondecreasing keys required')

    def range_for(self, key):
        integer(key)
        return lower_bound(self.keys, key), upper_bound(self.keys, key)

    def between(self, low, high):
        integer(low)
        integer(high)
        if low > high:
            raise ValueError('ordered query endpoints required')
        return self.records[lower_bound(self.keys, low):upper_bound(self.keys, high)]


def pair_sum(values, target):
    """One distinct-position witness; O(n log n), including snapshot validation."""
    values = tuple(integer(x) for x in values)
    integer(target)
    if any(x > y for x, y in zip(values, values[1:])):
        raise ValueError('sorted values required')
    for i, value in enumerate(values):
        j = lower_bound(values, target - value, left=i + 1)
        if j < len(values) and values[j] == target - value:
            return i, j
    return None


@dataclass(frozen=True)
class Shipping:
    capacity: int
    groups: tuple[tuple[int, ...], ...]


def shipping_plan(weights, days):
    """Positive weights, original order, at most days contiguous nonempty groups."""
    weights = tuple(integer(x) for x in weights)
    integer(days)
    if days < 0 or any(w <= 0 for w in weights):
        raise ValueError('positive weights and nonnegative days required')
    capacity = min_capacity(weights, days)
    if capacity is None:
        return None
    groups = []
    current = []
    load = 0
    for i, weight in enumerate(weights):
        if load + weight > capacity:
            groups.append(tuple(current))
            current, load = [], 0
        current.append(i)
        load += weight
    if current:
        groups.append(tuple(current))
    return Shipping(capacity, tuple(groups))


if __name__ == '__main__':
    boundary, steps = first_true_trace(8, lambda i: i >= 2)
    assert boundary == 2 and [(s.low, s.high, s.middle) for s in steps] == [(0, 8, 4), (0, 4, 2), (0, 2, 1)]
    assert first_true_trace(0, lambda _: False) == (0, ())
    assert first_true_trace(3, lambda _: False)[0] == 3
    index = SortedRecords([Record(1, 'a'), Record(4, 'b'), Record(4, 'c')])
    assert index.range_for(4) == (1, 3)
    assert index.between(2, 4) == (Record(4, 'b'), Record(4, 'c'))
    assert pair_sum([2, 2], 4) == (0, 1)
    assert shipping_plan([3, 2, 2, 4, 1, 4], 3) == Shipping(6, ((0, 1), (2, 3), (4, 5)))
    assert shipping_plan([1], 0) is None
    print('8 binary-pattern model assertions passed')
