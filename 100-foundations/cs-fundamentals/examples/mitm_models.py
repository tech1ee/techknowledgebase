"""Exact split/join subset witnesses, cardinality states and indexed pair joins."""
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from advanced_models import bidirectional_bfs


def integer(x):
    if type(x) is not int:
        raise ValueError('integer required')
    return x


def values_snapshot(values):
    result = tuple(values)
    if any(type(x) is not int for x in result):
        raise ValueError('integer sequence required')
    return result


def budget_size(n, max_entries):
    if integer(max_entries) < 2:
        raise ValueError('two identity entries are required')
    a, b = n//2, n-n//2
    if a >= max_entries.bit_length() or b >= max_entries.bit_length():
        raise ValueError('half-entry budget exceeded')
    if (1 << a)+(1 << b) > max_entries:
        raise ValueError('combined half-entry budget exceeded')
    return a


@dataclass(frozen=True)
class Entry:
    total: int
    mask: int
    count: int


@dataclass(frozen=True)
class Subset:
    total: int
    indices: tuple


@dataclass(frozen=True)
class Closest:
    difference: int
    subset: Subset


@dataclass(frozen=True)
class Partition:
    left: Subset
    right: Subset


def half_entries(values):
    result = [Entry(0, 0, 0)]
    for i, value in enumerate(values):
        old_size = len(result)
        for j in range(old_size):
            old = result[j]
            result.append(Entry(old.total+value, old.mask | (1 << i), old.count+1))
    return result


def prepare(values, max_entries):
    values = values_snapshot(values)
    middle = budget_size(len(values), max_entries)
    return values, middle, half_entries(values[:middle]), half_entries(values[middle:])


def witness(values, middle, left, right):
    mask = left.mask | (right.mask << middle)
    return Subset(left.total+right.total, tuple(i for i in range(len(values)) if (mask >> i) & 1))


def closest_subset(values, target, *, max_entries):
    integer(target)
    values, middle, left, right = prepare(values, max_entries)
    right.sort(key=lambda e: e.total)
    keys = [e.total for e in right]
    best = None
    chosen = None
    for a in left:
        pos = bisect_left(keys, target-a.total)
        for j in (pos, pos-1):
            if 0 <= j < len(right):
                delta = abs(a.total+right[j].total-target)
                if best is None or delta < best:
                    best, chosen = delta, (a, right[j])
        if best == 0:
            break
    return Closest(best, witness(values, middle, *chosen))


def max_subset_leq(values, target, *, max_entries):
    integer(target)
    values, middle, left, right = prepare(values, max_entries)
    right.sort(key=lambda e: e.total)
    keys = [e.total for e in right]
    best = None
    chosen = None
    for a in left:
        pos = bisect_right(keys, target-a.total)-1
        if pos >= 0:
            total = a.total+right[pos].total
            if best is None or total > best:
                best, chosen = total, (a, right[pos])
    return None if chosen is None else witness(values, middle, *chosen)


def exact_subset(values, target, *, max_entries):
    integer(target)
    values, middle, left, right = prepare(values, max_entries)
    by_sum = {}
    for entry in right:
        by_sum.setdefault(entry.total, entry)
    for a in left:
        b = by_sum.get(target-a.total)
        if b is not None:
            return witness(values, middle, a, b)
    return None


def complement(values, subset):
    selected = set(subset.indices)
    indices = tuple(i for i in range(len(values)) if i not in selected)
    return Subset(sum(values[i] for i in indices), indices)


def equal_partition(values, *, max_entries):
    values = values_snapshot(values)
    if integer(max_entries) < 2:
        raise ValueError('two identity entries are required')
    total = sum(values)
    if total % 2:
        return None
    chosen = exact_subset(values, total//2, max_entries=max_entries)
    return None if chosen is None else Partition(chosen, complement(values, chosen))


def balanced_partition(values, *, max_entries):
    values = values_snapshot(values)
    if len(values) % 2:
        raise ValueError('even number of elements required')
    values, middle, left, right = prepare(values, max_entries)
    groups = {}
    for entry in right:
        groups.setdefault(entry.count, []).append(entry)
    for group in groups.values():
        group.sort(key=lambda e: e.total)
    keys = {count: [2*e.total for e in group] for count, group in groups.items()}
    total = sum(values)
    best = None
    chosen = None
    for a in left:
        count = middle-a.count
        group = groups.get(count)
        if group is None:
            continue
        pos = bisect_left(keys[count], total-2*a.total)
        for j in (pos, pos-1):
            if 0 <= j < len(group):
                delta = abs(total-2*(a.total+group[j].total))
                if best is None or delta < best:
                    best, chosen = delta, (a, group[j])
    picked = witness(values, middle, *chosen)
    return Partition(picked, complement(values, picked))


def same_average_split(values, *, max_entries):
    values = values_snapshot(values)
    if integer(max_entries) < 2:
        raise ValueError('two identity entries are required')
    n, total = len(values), sum(values)
    if n < 2:
        return None
    transformed = tuple(n*x-total for x in values)
    _, middle, left, right = prepare(transformed, max_entries)
    by_state = {}
    for entry in right:
        by_state.setdefault((entry.total, entry.count), entry)
    for a in left:
        for count in range(n-middle+1):
            if not 0 < a.count+count < n:
                continue
            b = by_state.get((-a.total, count))
            if b is not None:
                mask = a.mask | (b.mask << middle)
                indices = tuple(i for i in range(n) if (mask >> i) & 1)
                picked = Subset(sum(values[i] for i in indices), indices)
                return Partition(picked, complement(values, picked))
    return None


def four_array_count(a, b, c, d, *, target=0, max_pair_probes):
    integer(target)
    if integer(max_pair_probes) < 0:
        raise ValueError('nonnegative pair-probe budget required')
    a, b, c, d = [values_snapshot(row) for row in (a,b,c,d)]
    if not a or not b or not c or not d:
        return 0
    p, q = len(a)*len(b), len(c)*len(d)
    if p+q > max_pair_probes:
        raise ValueError('pair-probe budget exceeded')
    if p > q:
        a,b,c,d = c,d,a,b
    counts = Counter(x+y for x in a for y in b)
    return sum(counts.get(target-x-y,0) for x in c for y in d)


def four_distinct_indices(values, target, *, max_pair_probes):
    values = values_snapshot(values)
    integer(target)
    if integer(max_pair_probes) < 0:
        raise ValueError('nonnegative pair-probe budget required')
    n = len(values)
    if n < 4:
        return None
    if n*(n-1) > max_pair_probes:
        raise ValueError('pair-probe budget exceeded')
    earlier = {}
    for k in range(n):
        for last in range(k+1,n):
            pair = earlier.get(target-values[k]-values[last])
            if pair is not None:
                return (*pair,k,last)
        # Insert only after the queries: every stored pair ends before the next k.
        for first in range(k):
            earlier.setdefault(values[first]+values[k], (first,k))
    return None


if __name__ == '__main__':
    assert closest_subset([5,8,3,1,7,2],15,max_entries=16).difference == 0
    assert max_subset_leq([8,-5],4,max_entries=4).total == 3
    assert max_subset_leq([1,2],-1,max_entries=4) is None
    assert exact_subset([],0,max_entries=2) == Subset(0,())
    assert equal_partition([1,5,11,5],max_entries=8).left.total == 11
    assert four_array_count([1,2],[-2,-1],[-1,2],[0,2],max_pair_probes=8) == 2
    assert four_distinct_indices([1,2,3,4],10,max_pair_probes=12) == (0,1,2,3)
    assert same_average_split([1,2,3,4,5,6,7,8],max_entries=32) is not None
    print('Eight main assertions passed')
