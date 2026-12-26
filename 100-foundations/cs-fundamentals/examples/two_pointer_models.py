"""Different exclusion, compaction and identity proofs under explicit contracts."""
from unicodedata import normalize
from linked_lists import Node, cycle_entry, reverse


def integer(value):
    if type(value) is not int:
        raise ValueError('exact integer required')
    return value


def snapshot(values, *, ordered=False, nonnegative=False):
    values = tuple(integer(v) for v in values)
    if ordered and any(a > b for a, b in zip(values, values[1:])):
        raise ValueError('nondecreasing input required')
    if nonnegative and any(v < 0 for v in values):
        raise ValueError('nonnegative values required')
    return values


def pair_sorted(values, target):
    values = snapshot(values, ordered=True)
    integer(target)
    left, right = 0, len(values) - 1
    while left < right:
        total = values[left] + values[right]
        if total == target:
            return left, right
        if total < target:
            left += 1
        else:
            right -= 1
    return None


def two_sum(values, target):
    pair = pair_sorted(values, target)
    return [-1, -1] if pair is None else [pair[0] + 1, pair[1] + 1]


def pair_unsorted(values, target):
    values = snapshot(values)
    integer(target)
    seen = {}
    for j, value in enumerate(values):
        i = seen.get(target - value)
        if i is not None:
            return i, j
        seen.setdefault(value, j)
    return None


def pair_difference(values, gap):
    values = snapshot(values, ordered=True)
    integer(gap)
    if gap < 0:
        raise ValueError('nonnegative difference required')
    i, j = 0, 1
    while j < len(values):
        if i == j:
            j += 1
            continue
        difference = values[j] - values[i]
        if difference == gap:
            return i, j
        if difference < gap:
            j += 1
        else:
            i += 1
    return None


def count_pairs(values, target):
    values = snapshot(values, ordered=True)
    integer(target)
    left, right, count = 0, len(values) - 1, 0
    while left < right:
        total = values[left] + values[right]
        if total < target:
            left += 1
        elif total > target:
            right -= 1
        elif values[left] == values[right]:
            size = right - left + 1
            return count + size * (size - 1) // 2
        else:
            a, b = values[left], values[right]
            l, r = left, right
            while left <= r and values[left] == a:
                left += 1
            while right >= left and values[right] == b:
                right -= 1
            count += (left - l) * (r - right)
    return count


def three_sum(values):
    values = sorted(snapshot(values))
    result = []
    for i in range(len(values) - 2):
        if i and values[i] == values[i - 1]:
            continue
        if values[i] > 0:
            break
        left, right = i + 1, len(values) - 1
        while left < right:
            total = values[i] + values[left] + values[right]
            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                result.append((values[i], values[left], values[right]))
                a, b = values[left], values[right]
                while left < right and values[left] == a:
                    left += 1
                while left < right and values[right] == b:
                    right -= 1
    return result


def closest_three(values, target):
    values = sorted(snapshot(values))
    integer(target)
    best = None
    for i in range(len(values) - 2):
        left, right = i + 1, len(values) - 1
        while left < right:
            total = values[i] + values[left] + values[right]
            if best is None or (abs(total - target), total) < (abs(best - target), best):
                best = total
            if total == target:
                return total
            if total < target:
                left += 1
            else:
                right -= 1
    return best


def max_area(heights):
    heights = snapshot(heights, nonnegative=True)
    left, right, best = 0, len(heights) - 1, 0
    while left < right:
        best = max(best, (right - left) * min(heights[left], heights[right]))
        if heights[left] <= heights[right]:
            left += 1
        else:
            right -= 1
    return best


def trap(heights):
    heights = snapshot(heights, nonnegative=True)
    left, right = 0, len(heights) - 1
    left_max = right_max = total = 0
    while left <= right:
        left_max = max(left_max, heights[left])
        right_max = max(right_max, heights[right])
        if left_max <= right_max:
            total += left_max - heights[left]
            left += 1
        else:
            total += right_max - heights[right]
            right -= 1
    return total


def compact_sorted(values, copies=1):
    integer(copies)
    if copies < 0 or any(type(v) is not int for v in values):
        raise ValueError('integer values and nonnegative retention limit required')
    if any(values[i - 1] > values[i] for i in range(1, len(values))):
        raise ValueError('sorted input required')
    write = 0
    if copies:
        for read in range(len(values)):
            if write < copies or values[read] != values[write - copies]:
                values[write] = values[read]
                write += 1
    return write


def move_zeroes(values, *, swap=False):
    if any(type(v) is not int for v in values):
        raise ValueError('integer values required')
    write = 0
    for read in range(len(values)):
        if values[read] != 0:
            if swap:
                values[write], values[read] = values[read], values[write]
            else:
                values[write] = values[read]
            write += 1
    if not swap:
        for i in range(write, len(values)):
            values[i] = 0


def sort_colors(values):
    if any(type(v) is not int or v not in (0, 1, 2) for v in values):
        raise ValueError('only integer categories 0, 1, 2 are permitted')
    low = middle = 0
    high = len(values)
    while middle < high:
        if values[middle] == 0:
            values[low], values[middle] = values[middle], values[low]
            low += 1
            middle += 1
        elif values[middle] == 2:
            high -= 1
            values[middle], values[high] = values[high], values[middle]
        else:
            middle += 1


def merge_join(left, right):
    """Original-position pairs, retaining duplicate occurrence multiplicity."""
    left, right = snapshot(left, ordered=True), snapshot(right, ordered=True)
    i = j = 0
    result = []
    while i < len(left) and j < len(right):
        if left[i] < right[j]:
            i += 1
        elif left[i] > right[j]:
            j += 1
        else:
            a, b = i, j
            key = left[i]
            while i < len(left) and left[i] == key:
                i += 1
            while j < len(right) and right[j] == key:
                j += 1
            result.extend((x, y) for x in range(a, i) for y in range(b, j))
    return result


def is_subsequence(needle, haystack):
    matched = 0
    for value in haystack:
        if matched < len(needle) and needle[matched] == value:
            matched += 1
    return matched == len(needle)


def ascii_palindrome(text):
    def kept(c):
        return 'a' <= c <= 'z' or 'A' <= c <= 'Z' or '0' <= c <= '9'
    left, right = 0, len(text) - 1
    while left < right:
        while left < right and not kept(text[left]): left += 1
        while left < right and not kept(text[right]): right -= 1
        if text[left].lower() != text[right].lower():
            return False
        left += 1
        right -= 1
    return True


def unicode_palindrome(text):
    folded = normalize('NFC', normalize('NFC', text).casefold())
    symbols = [c for c in folded if c.isalnum()]
    return symbols == symbols[::-1]


def has_cycle(head):
    return cycle_entry(head) is not None


def middle_node(head):
    if has_cycle(head):
        raise ValueError('finite acyclic input required')
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow, fast = slow.next, fast.next.next
    return slow


def palindrome_list(head):
    if has_cycle(head):
        raise ValueError('finite acyclic input required')
    if head is None or head.next is None:
        return True
    split = fast = head
    while fast.next is not None and fast.next.next is not None:
        split, fast = split.next, fast.next.next
    second = reverse(split.next)
    split.next = second
    try:
        first, other = head, second
        while other is not None:
            if first.value != other.value:
                return False
            first, other = first.next, other.next
        return True
    finally:
        split.next = reverse(second)


if __name__ == '__main__':
    assert pair_sorted([18, 22, 25, 30, 35, 40, 45], 60) == (2, 4)
    assert two_sum([2, 7, 11, 15], 9) == [1, 2]
    assert pair_difference([1, 3, 4, 8], 5) == (1, 3)
    assert three_sum([-1, 0, 1, 2, -1, -4]) == [(-1, -1, 2), (-1, 0, 1)]
    assert count_pairs([0, 0, 0, 0], 0) == 6
    assert max_area([1, 8, 6, 2, 5, 4, 8, 3, 7]) == 49
    assert trap([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]) == 6
    assert unicode_palindrome('ßaSS') and not ascii_palindrome('ßaSS')
    print('8 two-pointer model assertions passed')
