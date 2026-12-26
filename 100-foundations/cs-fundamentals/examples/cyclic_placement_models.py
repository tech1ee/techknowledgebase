"""Dense-key placement with declared mutation and output multiplicity.
Range/type failures precede writes; shape failures can follow rearrangement.
"""
from dataclasses import dataclass
from fast_slow_models import find_duplicate as readonly_duplicate


def mutable_integers(values):
    if type(values) is not list:
        raise TypeError('owned stable list required')
    if any(type(value) is not int for value in values):
        raise TypeError('integer keys required')


def bounded(values, low, high):
    mutable_integers(values)
    if any(not low <= value <= high for value in values):
        raise ValueError('key outside declared range')


@dataclass(frozen=True)
class Placement:
    swaps: int
    advances: int
    events: tuple


def _place(values, base=1, trace=False):
    i = swaps = 0
    events = []
    n = len(values)
    while i < n:
        value = values[i]
        if base <= value < base + n:
            target = value - base
            if values[target] != value:
                before = tuple(values) if trace else None
                # Cache target: assigning values[i] can change its old key.
                values[i], values[target] = values[target], values[i]
                swaps += 1
                if trace:
                    events.append((i, target, before, tuple(values)))
                continue
        i += 1
    return Placement(swaps, i, tuple(events))


def place(values, trace=False):
    bounded(values, 1, len(values))
    return _place(values, trace=trace)


def cyclic_sort(values):
    place(values)
    if any(value != i + 1 for i, value in enumerate(values)):
        raise ValueError('not a permutation; input may already be rearranged')


def permutation_copy(values):
    if type(values) not in (list, tuple):
        raise TypeError('finite list or tuple required')
    result = list(values)
    cyclic_sort(result)
    return result


def missing_number(values):
    n = len(values)
    bounded(values, 0, n)
    _place(values, base=0)
    missing = None
    for i, value in enumerate(values):
        if value != i:
            if value != n or missing is not None:
                raise ValueError('keys are not distinct; input may be rearranged')
            missing = i
    return n if missing is None else missing


def disappeared(values):
    place(values)
    return [i + 1 for i, value in enumerate(values) if value != i + 1]


def excess_duplicates(values):
    place(values)
    return [value for i, value in enumerate(values) if value != i + 1]


def find_duplicates(values):
    place(values)
    result = []
    try:
        for i in range(len(values)):
            value = abs(values[i])
            if value != i + 1:
                home = value - 1
                if values[home] > 0:
                    result.append(value)
                    values[home] = -values[home]
        return result
    finally:
        for i, value in enumerate(values):
            if value < 0:
                values[i] = -value


def find_duplicate_in_place(values):
    n = len(values) - 1
    if n < 1:
        raise ValueError('n+1 positions with n>=1 required')
    bounded(values, 1, n)
    i = 0
    while i < len(values):
        value = values[i]
        if value == i + 1:
            i += 1
        else:
            target = value - 1
            if values[target] == value:
                return value
            values[i], values[target] = values[target], values[i]
    raise AssertionError('pigeonhole invariant violated')


def first_missing_positive(values):
    mutable_integers(values)
    _place(values)
    return next((i + 1 for i, value in enumerate(values) if value != i + 1), len(values) + 1)


def corrupt_pair(values):
    place(values)
    pair = None
    for i, value in enumerate(values):
        if value != i + 1:
            if pair is not None:
                raise ValueError('more than one missing key; input may be rearranged')
            pair = value, i + 1
    return pair


if __name__ == '__main__':
    a = [3, 1, 5, 4, 2]
    cyclic_sort(a)
    assert a == [1, 2, 3, 4, 5]
    assert missing_number([3, 0, 1]) == 2
    assert disappeared([4, 3, 2, 7, 8, 2, 3, 1]) == [5, 6]
    assert find_duplicate_in_place([1, 3, 4, 2, 2]) == 2
    assert set(find_duplicates([4, 3, 2, 7, 8, 2, 3, 1])) == {2, 3}
    assert first_missing_positive([3, 4, -1, 1]) == 2
    assert corrupt_pair([3, 1, 2, 5, 2]) == (2, 4)
    assert excess_duplicates([1, 1, 1]) == [1, 1]
    print('8 cyclic-placement model assertions passed')
