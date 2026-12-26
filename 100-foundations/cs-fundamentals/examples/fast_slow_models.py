"""Stable finite-successor proofs; table scans do not allocate an input snapshot.
Numeric states use value equality, linked states use object identity.
"""
from dataclasses import dataclass
from linked_lists import Node, cycle_entry as reviewed_cycle_entry
from two_pointer_models import middle_node as reviewed_middle, palindrome_list


def integer(value):
    if type(value) is not int:
        raise TypeError('integer required')
    return value


def array(values):
    if type(values) not in (list, tuple):
        raise TypeError('list or tuple required; input must remain stable')
    return values


def successor_table(table, start):
    array(table)
    integer(start)
    if not 0 <= start < len(table):
        raise ValueError('nonempty table and valid starting index required')
    for target in table:
        integer(target)
        if not 0 <= target < len(table):
            raise ValueError('successors must be table indices')


@dataclass(frozen=True)
class Orbit:
    entry: int
    tail: int
    period: int
    meeting: int
    successor_calls: int


def floyd(table, start=0):
    successor_table(table, start)
    calls = 0
    def advance(state):
        nonlocal calls
        calls += 1
        return table[state]
    slow = fast = start
    while True:
        slow = advance(slow)
        fast = advance(advance(fast))
        if slow == fast:
            break
    meeting = slow
    entry, tail = start, 0
    while entry != slow:
        entry, slow = advance(entry), advance(slow)
        tail += 1
    period, cursor = 1, advance(entry)
    while cursor != entry:
        cursor = advance(cursor)
        period += 1
    return Orbit(entry, tail, period, meeting, calls)


def brent(table, start=0):
    successor_table(table, start)
    calls = 0
    def advance(state):
        nonlocal calls
        calls += 1
        return table[state]
    power = period = 1
    anchor, cursor = start, advance(start)
    while anchor != cursor:
        if power == period:
            anchor, power, period = cursor, power * 2, 0
        cursor = advance(cursor)
        period += 1
    meeting = cursor
    left = right = start
    for _ in range(period):
        right = advance(right)
    tail = 0
    while left != right:
        left, right = advance(left), advance(right)
        tail += 1
    return Orbit(left, tail, period, meeting, calls)


def meeting_node(head):
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow, fast = slow.next, fast.next.next
        if slow is fast:
            return slow
    return None


@dataclass(frozen=True)
class NodeOrbit:
    entry: object
    tail: int
    period: int


def node_orbit(head):
    meeting = meeting_node(head)
    tail = 0
    if meeting is None:
        cursor = head
        while cursor is not None:
            tail, cursor = tail + 1, cursor.next
        return NodeOrbit(None, tail, 0)
    cursor = head
    while cursor is not meeting:
        cursor, meeting = cursor.next, meeting.next
        tail += 1
    period, other = 1, cursor.next
    while other is not cursor:
        other, period = other.next, period + 1
    return NodeOrbit(cursor, tail, period)


def middle(head, side='second'):
    if side not in ('first', 'second'):
        raise ValueError('first or second middle required')
    if side == 'second':
        return reviewed_middle(head)
    if reviewed_cycle_entry(head) is not None:
        raise ValueError('finite acyclic input required')
    slow = fast = head
    while fast is not None and fast.next is not None and fast.next.next is not None:
        slow, fast = slow.next, fast.next.next
    return slow


def digit_squares(value):
    integer(value)
    if value <= 0:
        raise ValueError('positive decimal integer required')
    total = 0
    while value:
        value, digit = divmod(value, 10)
        total += digit * digit
    return total


def is_happy(value):
    integer(value)
    if value <= 0:
        raise ValueError('positive decimal integer required')
    slow = fast = value
    while True:
        slow = digit_squares(slow)
        fast = digit_squares(digit_squares(fast))
        if slow == fast:
            return slow == 1


def find_duplicate(values):
    array(values)
    n = len(values) - 1
    if n < 1:
        raise ValueError('at least two positions required')
    for value in values:
        integer(value)
        if not 1 <= value <= n:
            raise ValueError('n+1 values must lie in 1..n')
    slow = fast = 0
    while True:
        slow, fast = values[slow], values[values[fast]]
        if slow == fast:
            break
    cursor = 0
    while cursor != slow:
        cursor, slow = values[cursor], values[slow]
    return cursor


if __name__ == '__main__':
    graph = [1, 2, 3, 4, 2]
    assert (floyd(graph).entry, floyd(graph).tail, floyd(graph).period) == (2, 2, 3)
    assert (brent(graph).entry, brent(graph).tail, brent(graph).period) == (2, 2, 3)
    assert floyd([0]).successor_calls == 4
    assert brent([0]).successor_calls == 2
    assert is_happy(19) and not is_happy(2)
    assert digit_squares(82) == 68
    assert find_duplicate([1, 3, 4, 2, 2]) == 2
    a, b = Node(7), Node(7)
    a.next = b
    assert meeting_node(a) is None and middle(a) is b
    print('8 fast-slow model assertions passed')
