"""Half-open window witnesses, exact objectives and bounded streaming state."""
from collections import Counter, deque
from dataclasses import dataclass
from array_strings import min_length_at_least


def integer(x):
    if type(x) is not int: raise ValueError('exact integer required')
    return x


def numbers(values, nonnegative=False, positive=False):
    result = tuple(integer(v) for v in values)
    if nonnegative and any(v < 0 for v in result): raise ValueError('nonnegative values required')
    if positive and any(v <= 0 for v in result): raise ValueError('positive values required')
    return result


def width(k):
    if integer(k) <= 0: raise ValueError('positive width required')


@dataclass(frozen=True)
class Span:
    start: int
    end: int

    @property
    def length(self): return self.end - self.start


def max_sum_subarray(values, k):
    values = numbers(values); width(k)
    if k > len(values): return None
    total = sum(values[:k]); best = total
    for i in range(k, len(values)):
        total -= values[i-k]
        total += values[i]
        best = max(best, total)
    return best


def _maxima(values, k, trace):
    values = numbers(values); width(k)
    q = deque(); result = []; events = []
    for i, value in enumerate(values):
        expired = dominated = 0
        while q and q[0] <= i-k: q.popleft(); expired += 1
        while q and values[q[-1]] <= value: q.pop(); dominated += 1
        q.append(i)
        if i >= k-1: result.append(values[q[0]])
        if trace: events.append((i, tuple(q), expired, dominated))
    return result, events


def max_sliding_window(values, k): return _maxima(values, k, False)[0]
def maximum_trace(values, k): return _maxima(values, k, True)


def longest_unique_span(text):
    last = {}; left = 0; best = Span(0, 0)
    for right, symbol in enumerate(text):
        left = max(left, last.get(symbol, -1)+1)
        last[symbol] = right
        if right+1-left > best.length: best = Span(left, right+1)
    return best


def length_of_longest_substring(text): return longest_unique_span(text).length


def minimum_cover_span(text, target):
    if not target: return Span(0, 0)
    need = Counter(target); counts = {}; missing = len(target)
    left = 0; best = None
    for right, symbol in enumerate(text):
        if symbol in need:
            old = counts.get(symbol, 0)
            counts[symbol] = old+1
            if old < need[symbol]: missing -= 1
        while missing == 0:
            candidate = Span(left, right+1)
            if best is None or candidate.length < best.length: best = candidate
            symbol = text[left]
            if symbol in need:
                counts[symbol] -= 1
                if counts[symbol] < need[symbol]: missing += 1
            left += 1
    return best


def min_window(text, target):
    result = minimum_cover_span(text, target)
    return '' if result is None else text[result.start:result.end]


def min_sub_array_len(target, values):
    integer(target); values = numbers(values, nonnegative=True)
    if target <= 0: raise ValueError('positive target required')
    # Reuse the reviewed nonnegative core; snapshot/domain validation is above.
    return min_length_at_least(values, target)


def shortest_signed_span(values, target):
    values = numbers(values); integer(target)
    if target <= 0: raise ValueError('positive target required')
    prefixes = [0]
    for value in values: prefixes.append(prefixes[-1]+value)
    q = deque(); best = None
    for j, total in enumerate(prefixes):
        while q and total-prefixes[q[0]] >= target:
            i = q.popleft(); candidate = Span(i, j)
            if best is None or (candidate.length, candidate.start) < (best.length, best.start): best = candidate
        while q and total <= prefixes[q[-1]]: q.pop()
        q.append(j)
    return best


def count_exact_sum(values, target):
    values = numbers(values); integer(target)
    counts = {0: 1}; prefix = result = 0
    for value in values:
        prefix += value
        result += counts.get(prefix-target, 0)
        counts[prefix] = counts.get(prefix, 0)+1
    return result


def character_replacement(text, k):
    if integer(k) < 0 or any(not 'A' <= c <= 'Z' for c in text): raise ValueError('uppercase ASCII and nonnegative budget required')
    counts = [0]*26; left = best = 0
    for right, c in enumerate(text):
        counts[ord(c)-65] += 1
        while right-left+1-max(counts) > k:
            counts[ord(text[left])-65] -= 1
            left += 1
        best = max(best, right-left+1)
    return best


def replacement_lazy_trace(text, k):
    if integer(k) < 0 or any(not 'A' <= c <= 'Z' for c in text): raise ValueError('uppercase ASCII and nonnegative budget required')
    counts = [0]*26; left = high = best = 0; trace = []
    for right, c in enumerate(text):
        counts[ord(c)-65] += 1; high = max(high, counts[ord(c)-65])
        while right-left+1-high > k:
            counts[ord(text[left])-65] -= 1; left += 1
        best = max(best, right-left+1)
        trace.append((left, right+1, high, max(counts)))
    return best, trace


def num_subarray_product_less_than_k(values, k):
    values = numbers(values, positive=True); integer(k)
    if k <= 1: return 0
    product = 1; left = result = 0
    for right, value in enumerate(values):
        if value >= k: product = 1; left = right+1; continue
        while product > (k-1)//value:
            product //= values[left]; left += 1
        product *= value
        result += right-left+1
    return result


def find_anagrams(text, pattern):
    if not pattern: return list(range(len(text)+1))
    need = Counter(pattern); counts = {}; result = []; size = len(pattern)
    for right, c in enumerate(text):
        counts[c] = counts.get(c, 0)+1
        if right >= size:
            old = text[right-size]; counts[old] -= 1
            if counts[old] == 0: del counts[old]
        if right >= size-1 and counts == need: result.append(right-size+1)
    return result


def at_most_distinct(text, k):
    if integer(k) < 0: return 0
    counts = {}; left = result = 0
    for right, c in enumerate(text):
        counts[c] = counts.get(c, 0)+1
        while len(counts) > k:
            c = text[left]; counts[c] -= 1
            if counts[c] == 0: del counts[c]
            left += 1
        result += right-left+1
    return result


def exactly_distinct(text, k):
    if integer(k) < 0: raise ValueError('nonnegative distinct count required')
    return at_most_distinct(text, k)-at_most_distinct(text, k-1)


class RollingSum:
    def __init__(self, k):
        width(k); self.width = k; self.queue = deque(); self.total = 0

    def add(self, value):
        integer(value)
        if len(self.queue) == self.width: self.total -= self.queue.popleft()
        self.queue.append(value); self.total += value
        return self.total if len(self.queue) == self.width else None


if __name__ == '__main__':
    assert max_sum_subarray([2,1,5,1,3,2],3) == 9
    assert max_sliding_window([1,3,-1,-3,5,3,6,7],3) == [3,3,5,5,6,7]
    assert length_of_longest_substring('abba') == 2
    assert min_window('ADOBECODEBANC','ABC') == 'BANC'
    assert min_sub_array_len(7,[2,3,1,2,4,3]) == 2
    assert shortest_signed_span([1,-1,3],3) == Span(2,3)
    assert character_replacement('AABABBA',1) == replacement_lazy_trace('AABABBA',1)[0] == 4
    assert num_subarray_product_less_than_k([10,5,2,6],100) == 8
    print('8 sliding-window main assertions passed')


def value_deque_max(values, k):
    """Valid alternative: retain equal occurrences; outgoing value is available."""
    values = numbers(values); width(k); q = deque(); result = []
    for i, value in enumerate(values):
        if i >= k and q and q[0] == values[i-k]: q.popleft()
        while q and q[-1] < value: q.pop()
        q.append(value)
        if i >= k-1: result.append(q[0])
    return result
