"""Greedy algorithms with explicit feasibility, identity and numeric contracts."""
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction as F
from heapq import heappush, heappop

def integer(x):
    if type(x) is not int:
        raise ValueError('integer required')
    return x

def natural(x):
    integer(x)
    if x < 0:
        raise ValueError('nonnegative integer required')
    return x

def intervals(values, *, positive=False):
    values = tuple((tuple(x) for x in values))
    if any((len(x) != 2 or any((type(v) is not int for v in x)) or x[0] > x[1] or (positive and x[0] == x[1]) for x in values)):
        raise ValueError('ordered integer endpoints and required duration must hold')
    return values

def select_activities(values):
    values = intervals(values, positive=True)
    order = sorted(range(len(values)), key=lambda i: (values[i][1], values[i][0], i))
    result = []
    last = None
    for i in order:
        start, end = values[i]
        if last is None or start >= last:
            result.append(i)
            last = end
    return tuple(result)

def minimum_removals(values):
    values = intervals(values, positive=True)
    return len(values) - len(select_activities(values))

def merge_closed(values):
    values = sorted(intervals(values))
    result = []
    for start, end in values:
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], end))
        else:
            result.append((start, end))
    return tuple(result)

@dataclass(frozen=True)
class Stabbing:
    points: tuple
    witnesses: tuple

def stab_closed(values):
    values = intervals(values)
    order = sorted(range(len(values)), key=lambda i: (values[i][1], values[i][0], i))
    points = []
    witnesses = []
    for i in order:
        if not points or values[i][0] > points[-1]:
            points.append(values[i][1])
            witnesses.append(i)
    return Stabbing(tuple(points), tuple(witnesses))

def rational(x):
    if isinstance(x, bool) or not isinstance(x, (int, F)):
        raise ValueError('exact integer or Fraction required')
    return F(x)

@dataclass(frozen=True)
class Fractional:
    value: F
    fractions: tuple

def fractional_knapsack(items, capacity):
    capacity = rational(capacity)
    items = tuple((tuple((rational(x) for x in item)) for item in items))
    if capacity < 0 or any((len(item) != 2 or item[0] <= 0 or item[1] < 0 for item in items)):
        raise ValueError('positive weights and nonnegative values/capacity required')
    order = sorted(range(len(items)), key=lambda i: (-items[i][1] / items[i][0], i))
    remaining = capacity
    value = F(0)
    fractions = [F(0)] * len(items)
    for i in order:
        weight, worth = items[i]
        if not remaining or not worth:
            continue
        part = min(F(1), remaining / weight)
        fractions[i] = part
        value += worth * part
        remaining -= weight * part
    return Fractional(value, tuple(fractions))

def jump_values(values):
    return tuple((natural(x) for x in values))

def can_jump(values):
    values = jump_values(values)
    if not values:
        return False
    reach = 0
    for i, value in enumerate(values):
        if i > reach:
            return False
        reach = max(reach, min(len(values) - 1, i + value))
        if reach == len(values) - 1:
            return True
    return False

def minimum_jumps(values):
    values = jump_values(values)
    if not values:
        return None
    if len(values) == 1:
        return 0
    jumps = end = farthest = 0
    for i in range(len(values) - 1):
        if i > farthest:
            return None
        farthest = max(farthest, min(len(values) - 1, i + values[i]))
        if i == end:
            if farthest == end:
                return None
            jumps += 1
            end = farthest
            if end == len(values) - 1:
                return jumps
    return None

def gas_start(gas, cost):
    gas = tuple((natural(x) for x in gas))
    cost = tuple((natural(x) for x in cost))
    if len(gas) != len(cost):
        raise ValueError('matching station arrays required')
    if not gas:
        return None
    total = tank = start = 0
    for i, (available, required) in enumerate(zip(gas, cost)):
        net = available - required
        total += net
        tank += net
        if tank < 0:
            start = i + 1
            tank = 0
    return start % len(gas) if total >= 0 else None

def partition_labels(text):
    last = {char: i for i, char in enumerate(text)}
    start = end = 0
    parts = []
    for i, char in enumerate(text):
        end = max(end, last[char])
        if i == end:
            parts.append(text[start:i + 1])
            start = i + 1
    return tuple(parts)

def cooldown_length(tasks, cooldown):
    natural(cooldown)
    tasks = tuple(tasks)
    if any((not isinstance(task, str) for task in tasks)):
        raise ValueError('string task labels required')
    counts = Counter(tasks)
    if not counts:
        return 0
    frequency = max(counts.values())
    tied = sum((value == frequency for value in counts.values()))
    return max(sum(counts.values()), (frequency - 1) * (cooldown + 1) + tied)

def cooldown_schedule(tasks, cooldown):
    """Materialize an optimal unit-job schedule; None denotes an idle slot.

    Output work/storage follow the schedule length, which can exceed job count.
    """
    tasks = tuple(tasks)
    cooldown_length(tasks, cooldown)
    counts = Counter(tasks)
    if not counts:
        return ()
    frequency = max(counts.values())
    if frequency == 1:
        return tasks
    dominant = [task for task, count in counts.items() if count == frequency]
    rows = [dominant.copy() for _ in range(frequency - 1)]
    cursor = 0
    for task, count in counts.items():
        if count == frequency:
            continue
        for _ in range(count):
            row = frequency - 2 - cursor % (frequency - 1)
            rows[row].append(task)
            cursor += 1
    result = []
    for row in rows:
        result.extend(row)
        result.extend([None] * max(0, cooldown + 1 - len(row)))
    result.extend(dominant)
    return tuple(result)

@dataclass(frozen=True)
class Coding:
    codes: tuple
    weighted_bits: int
    merge_cost: int

def huffman(frequencies):
    if not isinstance(frequencies, Mapping):
        raise ValueError('a frequency mapping is required')
    values = tuple(frequencies.items())
    if any((not isinstance(symbol, str) or type(weight) is not int or weight <= 0 for symbol, weight in values)):
        raise ValueError('string symbols and positive integer frequencies required')
    values = tuple(sorted(values))
    heap = []
    serial = 0
    for symbol, weight in values:
        heappush(heap, (weight, serial, (symbol, None, None)))
        serial += 1
    if not heap:
        return Coding((), 0, 0)
    merge_cost = 0
    while len(heap) > 1:
        a = heappop(heap)
        b = heappop(heap)
        weight = a[0] + b[0]
        merge_cost += weight
        heappush(heap, (weight, serial, (None, a[2], b[2])))
        serial += 1
    codes = {}
    stack = [(heap[0][2], '')]
    while stack:
        node, prefix = stack.pop()
        symbol, left, right = node
        if symbol is not None:
            codes[symbol] = prefix or '0'
        else:
            stack.append((right, prefix + '1'))
            stack.append((left, prefix + '0'))
    weighted = sum((weight * len(codes[symbol]) for symbol, weight in values))
    return Coding(tuple(sorted(codes.items())), weighted, merge_cost)

def encode(symbols, coding):
    codes = dict(coding.codes)
    try:
        return ''.join((codes[symbol] for symbol in symbols))
    except KeyError as error:
        raise ValueError('symbol is absent from codebook') from error

def decode(bits, coding):
    if any((bit not in '01' for bit in bits)):
        raise ValueError('binary string required')
    root = {}
    terminal = object()
    for symbol, code in coding.codes:
        if not code or any((bit not in '01' for bit in code)):
            raise ValueError('nonempty binary codeword required')
        node = root
        for bit in code:
            if terminal in node:
                raise ValueError('non-prefix codebook')
            node = node.setdefault(bit, {})
        if node:
            raise ValueError('duplicate or non-prefix codebook')
        node[terminal] = symbol
    result = []
    node = root
    for bit in bits:
        if bit not in node:
            raise ValueError('invalid codeword')
        node = node[bit]
        if terminal in node:
            result.append(node[terminal])
            node = root
    if node is not root:
        raise ValueError('incomplete final codeword')
    return tuple(result)
if __name__ == '__main__':
    assert select_activities([(-4, -2), (-2, 0), (0, 3)]) == (0, 1, 2)
    assert fractional_knapsack([(10, 60), (20, 100), (30, 120)], 50).value == 240
    assert minimum_jumps([2, 3, 1, 1, 4]) == 2
    assert minimum_jumps([0, 1]) is None
    assert stab_closed([(1, 2), (2, 3)]).points == (2,)
    assert gas_start([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]) == 3
    assert cooldown_length('AAABBB', 2) == 8
    c = huffman({'A': 5, 'B': 9, 'C': 12, 'D': 13, 'E': 16, 'F': 45})
    assert c.weighted_bits == 224 and decode(encode('FACE', c), c) == tuple('FACE')
    print('Eight greedy-main assertions passed')
