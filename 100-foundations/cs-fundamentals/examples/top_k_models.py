"""Exact integer ranking, stable occurrence ties and explicit selection costs."""
import heapq
import random
from collections import Counter
from dataclasses import dataclass
from heap_models import top_k as reviewed_top_k


def integer(value):
    if type(value) is not int:
        raise TypeError('integer required')


def integers(values):
    if type(values) not in (list, tuple):
        raise TypeError('stable list or tuple required')
    for value in values: integer(value)


def cardinality(k, size):
    integer(k)
    if not 0 <= k <= size: raise ValueError('cardinality outside input')


def rank(k, size):
    integer(k)
    if not 1 <= k <= size: raise ValueError('one-based rank outside input')


def largest_indices(values, k):
    integers(values); cardinality(k, len(values))
    if not k: return []
    heap = [(values[i], -i) for i in range(k)]
    heapq.heapify(heap)
    for i in range(k, len(values)):
        candidate = values[i], -i
        if candidate > heap[0]: heapq.heapreplace(heap, candidate)
    return [-negative_index for _, negative_index in sorted(heap, key=lambda item: (-item[0], -item[1]))]


def kth_heap(values, k):
    integers(values); rank(k, len(values))
    heap = [values[i] for i in range(k)]
    heapq.heapify(heap)
    for i in range(k, len(values)):
        if values[i] > heap[0]: heapq.heapreplace(heap, values[i])
    return heap[0]


@dataclass(frozen=True)
class Selection:
    value: int
    passes: int
    visited: int
    events: tuple


def quickselect(values, k, mode='random', seed=7, trace=False):
    if type(values) is not list: raise TypeError('owned list required')
    integers(values); rank(k, len(values))
    if mode not in ('random', 'last'): raise ValueError('unknown pivot policy')
    rng = random.Random(seed)
    target, left, right = len(values) - k, 0, len(values) - 1
    passes = visited = 0
    events = []
    while left <= right:
        pivot = values[right if mode == 'last' else rng.randrange(left, right + 1)]
        lo, i, hi = left, left, right
        passes += 1
        visited += right - left + 1
        while i <= hi:
            if values[i] < pivot:
                values[lo], values[i] = values[i], values[lo]
                lo += 1; i += 1
            elif values[i] > pivot:
                values[i], values[hi] = values[hi], values[i]
                hi -= 1
            else:
                i += 1
        if trace: events.append((left, right, pivot, lo, hi, tuple(values[left:right + 1])))
        if target < lo: right = lo - 1
        elif target > hi: left = hi + 1
        else: return Selection(values[target], passes, visited, tuple(events))
    raise AssertionError('partition invariant violated')


def select_deterministic(values, k):
    integers(values); rank(k, len(values))
    def pick(items, target):
        if len(items) <= 5: return sorted(items)[target]
        medians = [sorted(items[i:i + 5])[len(items[i:i + 5]) // 2] for i in range(0, len(items), 5)]
        pivot = pick(medians, len(medians) // 2)
        lower = [value for value in items if value < pivot]
        upper = [value for value in items if value > pivot]
        equal = len(items) - len(lower) - len(upper)
        if target < len(lower): return pick(lower, target)
        if target < len(lower) + equal: return pivot
        return pick(upper, target - len(lower) - equal)
    return pick(list(values), len(values) - k)


def top_frequent_heap(values, k):
    integers(values)
    counts = Counter(values)
    cardinality(k, len(counts))
    if not k: return []
    heap = []
    for first, (key, count) in enumerate(counts.items()):
        entry = count, -first, key
        if len(heap) < k: heapq.heappush(heap, entry)
        elif entry[:2] > heap[0][:2]: heapq.heapreplace(heap, entry)
    return [key for _, _, key in sorted(heap, key=lambda item: (-item[0], -item[1]))]


def top_frequent_bucket(values, k):
    integers(values)
    counts = Counter(values)
    cardinality(k, len(counts))
    if not k: return []
    buckets = [[] for _ in range(len(values) + 1)]
    for key, count in counts.items(): buckets[count].append(key)
    result = []
    for bucket in reversed(buckets):
        for key in bucket:
            result.append(key)
            if len(result) == k: return result
    raise AssertionError('frequency invariant violated')


def closest_indices(points, k):
    if type(points) not in (list, tuple): raise TypeError('stable point sequence required')
    for point in points:
        if type(point) not in (list, tuple) or len(point) != 2: raise ValueError('two coordinates required')
        for value in point: integer(value)
    cardinality(k, len(points))
    if not k: return []
    heap = []
    for i, (x, y) in enumerate(points):
        candidate = -(x*x + y*y), -i
        if len(heap) < k: heapq.heappush(heap, candidate)
        elif candidate > heap[0]: heapq.heapreplace(heap, candidate)
    return [-i for _, i in sorted(heap, key=lambda item: (-item[0], -item[1]))]


def closest_points(points, k):
    return [tuple(points[i]) for i in closest_indices(points, k)]


class KthLargest:
    def __init__(self, k, values=()):
        integer(k)
        if k <= 0: raise ValueError('positive rank required')
        integers(values)
        self.k, self.heap = k, []
        for value in values: self.add(value)
    def add(self, value):
        integer(value)
        if len(self.heap) < self.k: heapq.heappush(self.heap, value)
        elif value > self.heap[0]: heapq.heapreplace(self.heap, value)
        return self.heap[0] if len(self.heap) == self.k else None


def frequency_sort(text):
    if type(text) is not str: raise TypeError('string required')
    counts = Counter(text)
    first = {char: i for i, char in enumerate(counts)}
    heap = [(-count, first[char], char) for char, count in counts.items()]
    heapq.heapify(heap)
    result = []
    while heap:
        negative, _, char = heapq.heappop(heap)
        result.append(char * -negative)
    return ''.join(result)


def reorganize(text):
    if type(text) is not str: raise TypeError('string required')
    counts = Counter(text)
    if max(counts.values(), default=0) > (len(text) + 1) // 2: return None
    heap = [(-count, first, char) for first, (char, count) in enumerate(counts.items())]
    heapq.heapify(heap)
    held = None
    result = []
    while heap:
        negative, first, char = heapq.heappop(heap)
        result.append(char)
        if held is not None and held[0] < 0: heapq.heappush(heap, held)
        held = negative + 1, first, char
    if len(result) != len(text): return None
    return ''.join(result)


if __name__ == '__main__':
    assert largest_indices([5, 3, 8, 1, 9, 2, 7], 3) == [4, 2, 6]
    assert kth_heap([3, 2, 1, 5, 6, 4], 2) == 5
    assert quickselect([3, 2, 1, 5, 6, 4], 2).value == 5
    assert select_deterministic([3, 2, 1, 5, 6, 4], 2) == 5
    assert top_frequent_heap([1, 1, 1, 2, 2, 3], 2) == [1, 2]
    assert top_frequent_bucket([1, 1, 1, 2, 2, 3], 2) == [1, 2]
    assert closest_points([(1, 3), (-2, 2), (5, -1)], 2) == [(-2, 2), (1, 3)]
    assert frequency_sort('K🙂K🙂a') == 'KK🙂🙂a' and reorganize('aaabbc') is not None
    print('8 top-k model assertions passed')
