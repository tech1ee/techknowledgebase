"""Declared-width words, parity contracts, subset output and exact subset DP."""
from dataclasses import dataclass


def integer(x):
    if type(x) is not int:
        raise ValueError('integer required')
    return x


def full_mask(width):
    if integer(width) < 1:
        raise ValueError('positive word width required')
    return (1 << width) - 1


def word(n, width=32):
    return integer(n) & full_mask(width)


def signed(n, width=32):
    value = word(n, width)
    return value - (1 << width) if value & (1 << (width-1)) else value


def position(pos, width):
    if type(width) is not int or width < 1 or type(pos) is not int or not 0 <= pos < width:
        raise ValueError('bit position outside declared word')
    return pos


def get_bit(n, pos, width=32):
    position(pos, width)
    return (word(n, width) >> pos) & 1


def set_bit(n, pos, width=32):
    position(pos, width)
    return word(n, width) | (1 << pos)


def clear_bit(n, pos, width=32):
    position(pos, width)
    return word(n, width) & ~(1 << pos)


def toggle_bit(n, pos, width=32):
    position(pos, width)
    return word(n, width) ^ (1 << pos)


def logical_right(n, count, width=32):
    if type(width) is not int or width < 1 or type(count) is not int or not 0 <= count <= width:
        raise ValueError('shift must be between zero and declared width')
    return word(n, width) >> count


def lowest_set_bit(n, width=32):
    value = word(n, width)
    return value & -value


def clear_lowest(n, width=32):
    value = word(n, width)
    return value & (value-1)


def popcount(n, width=32):
    value = word(n, width)
    count = 0
    while value:
        value &= value-1
        count += 1
    return count


def is_power_of_two(n):
    integer(n)
    return n > 0 and (n & (n-1)) == 0


def int32_values(values):
    if len(values) == 0:
        raise ValueError('nonempty signed32 sequence required')
    for x in values:
        if type(x) is not int or not -(1 << 31) <= x < (1 << 31):
            raise ValueError('signed32 sequence required')


def single_number(values):
    """Promised one singleton, all other values occur twice; not a validator."""
    int32_values(values)
    result = 0
    for x in values:
        result ^= x
    return result


def modulo_three_trace(values):
    """Each result is unsigned32 (ones,twos), after the current input word."""
    int32_values(values)
    mask = full_mask(32)
    ones = twos = 0
    for x in values:
        ones = ((ones ^ word(x)) & ~twos) & mask
        twos = ((twos ^ word(x)) & ~ones) & mask
        yield ones, twos


def single_number_three(values):
    int32_values(values)
    ones = twos = 0
    mask = full_mask(32)
    for x in values:
        ones = ((ones ^ word(x)) & ~twos) & mask
        twos = ((twos ^ word(x)) & ~ones) & mask
    return signed(ones)


def two_singles(values):
    int32_values(values)
    if len(values) < 2:
        raise ValueError('two distinct singletons required')
    diff = 0
    for x in values:
        diff ^= word(x)
    if diff == 0:
        raise ValueError('promised distinct-singleton pattern violated')
    split = diff & -diff
    a = b = 0
    for x in values:
        if word(x) & split:
            a ^= word(x)
        else:
            b ^= word(x)
    return tuple(sorted((signed(a), signed(b))))


def missing_number(values):
    """Promised distinct elements in 0..len(values), with exactly one absent."""
    n = len(values)
    result = n
    for i, x in enumerate(values):
        if type(x) is not int or not 0 <= x <= n:
            raise ValueError('value outside declared range')
        result ^= i ^ x
    return result


def xor_through(n):
    if integer(n) < 0:
        raise ValueError('nonnegative inclusive endpoint required')
    return (n, 1, n+1, 0)[n & 3]


def count_bits(n, *, max_entries):
    if integer(n) < 0 or integer(max_entries) < 0 or n+1 > max_entries:
        raise ValueError('output exceeds entry budget or invalid size')
    result = [0] * (n+1)
    for i in range(1, n+1):
        result[i] = result[i >> 1] + (i & 1)
    return result


def subsets(values, *, max_subsets):
    n = len(values)
    if integer(max_subsets) < 1 or n >= max_subsets.bit_length():
        raise ValueError('materialized subset count exceeds budget')
    return tuple(tuple(values[i] for i in range(n) if (mask >> i) & 1) for mask in range(1 << n))


def submasks(mask):
    if integer(mask) < 0:
        raise ValueError('nonnegative set mask required')
    sub = mask
    while True:
        yield sub
        if sub == 0:
            return
        sub = (sub-1) & mask


def reverse_bits(n, width=32):
    value = word(n, width)
    result = 0
    for _ in range(width):
        result = (result << 1) | (value & 1)
        value >>= 1
    return result


def ipv4_network(address, prefix):
    if type(address) is not int or not 0 <= address < (1 << 32):
        raise ValueError('unsigned32 address required')
    if type(prefix) is not int or not 0 <= prefix <= 32:
        raise ValueError('IPv4 prefix length outside 0..32')
    mask = ((1 << 32)-1) ^ ((1 << (32-prefix))-1)
    return address & mask


@dataclass(frozen=True)
class Tour:
    cost: int
    vertices: tuple


def travelling_salesman(distances, *, max_states):
    """Dense Held-Karp states; None edge is absent; integer costs may be signed."""
    rows = tuple(tuple(row) for row in distances)
    n = len(rows)
    if any(len(row) != n or any(x is not None and type(x) is not int for x in row) for row in rows):
        raise ValueError('square integer-or-None distance matrix required')
    if integer(max_states) < 0:
        raise ValueError('nonnegative logical-state budget required')
    if n <= 1:
        return Tour(0, tuple(range(n)))
    # Compare against the budget before forming an enormous shift count/table.
    available_masks = max_states // n
    if available_masks < 1 or n >= available_masks.bit_length():
        raise ValueError('logical-state budget exceeded')
    total = 1 << n
    costs = [[None] * n for _ in range(total)]
    parent = [[None] * n for _ in range(total)]
    costs[1][0] = 0
    for mask in range(1, total):
        if not mask & 1:
            continue
        for last in range(n):
            old = costs[mask][last]
            if old is None:
                continue
            for nxt in range(n):
                weight = rows[last][nxt]
                if mask & (1 << nxt) or weight is None:
                    continue
                target = mask | (1 << nxt)
                candidate = old + weight
                if costs[target][nxt] is None or candidate < costs[target][nxt]:
                    costs[target][nxt] = candidate
                    parent[target][nxt] = last
    candidates = [(costs[-1][last]+rows[last][0], last) for last in range(1, n) if costs[-1][last] is not None and rows[last][0] is not None]
    if not candidates:
        return None
    cost, last = min(candidates)
    mask = total-1
    path = []
    while last != 0:
        path.append(last)
        before = parent[mask][last]
        mask ^= 1 << last
        last = before
    return Tour(cost, (0, *reversed(path), 0))


if __name__ == '__main__':
    assert word(-1,8)==255 and signed(255,8)==-1
    assert popcount(-1,32)==32 and lowest_set_bit(12)==4
    assert single_number([2,3,2,4,4])==3
    assert single_number_three([2,2,3,2])==3
    assert two_singles([1,2,1,3,2,5])==(3,5)
    assert list(submasks(5))==[5,4,1,0]
    assert reverse_bits(13,4)==11
    assert travelling_salesman([[0,4],[5,0]],max_states=8)==Tour(9,(0,1,0))
    print('Eight main assertions passed')
