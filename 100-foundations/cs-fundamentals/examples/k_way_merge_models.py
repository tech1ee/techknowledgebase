"""Ordered-source frontiers. Array APIs validate before producing a result.
Lazy iterators detect observed inversions after consumption, without rollback.
"""
from contextlib import ExitStack
from pathlib import Path
import heapq
from fast_slow_models import meeting_node


def integer(x):
    if type(x) is not int:
        raise TypeError('an integer is required')
    return x


def rows_checked(rows):
    if not isinstance(rows, (list, tuple)):
        raise TypeError('a finite list or tuple of rows is required')
    for row in rows:
        if not isinstance(row, (list, tuple)):
            raise TypeError('array rows must be lists or tuples')
        previous = None
        for value in row:
            integer(value)
            if previous is not None and value < previous:
                raise ValueError('each row must be nondecreasing')
            previous = value


def frontier(rows, limit=None):
    stop = len(rows) if limit is None else min(limit, len(rows))
    heap = [(rows[i][0], i, 0) for i in range(stop) if rows[i]]
    heapq.heapify(heap)
    return heap


def entry_stream(rows, heap):
    while heap:
        value, i, j = heapq.heappop(heap)
        yield value, i, j
        if j + 1 < len(rows[i]):
            heapq.heappush(heap, (rows[i][j+1], i, j+1))


def iter_entries(rows):
    rows_checked(rows)
    return entry_stream(rows, frontier(rows))


def merge_k_sorted_arrays(rows):
    return [value for value, _, _ in iter_entries(rows)]


def iter_merge(sources):
    """Borrow sorted integer iterators; one head per source, refill after yield.
    The finite outer source collection and all child resources are caller-owned.
    """
    if not isinstance(sources, (list, tuple)):
        raise TypeError('the outer source collection must be finite')
    heap = []
    for i, source in enumerate(sources):
        iterator = iter(source)
        try:
            value = integer(next(iterator))
        except StopIteration:
            continue
        heap.append((value, i, iterator))
    heapq.heapify(heap)
    while heap:
        value, i, iterator = heapq.heappop(heap)
        yield value
        try:
            following = integer(next(iterator))
        except StopIteration:
            continue
        if following < value:
            raise ValueError('observed source inversion; earlier output is not rolled back')
        heapq.heappush(heap, (following, i, iterator))


class ListNode:
    __slots__ = ('val', 'next')
    def __init__(self, val=0, next=None):
        self.val, self.next = integer(val), next


def merge_k_lists(heads):
    """Rewire exclusively owned, sorted, finite, acyclic, disjoint chains."""
    heap = [(node.val, i, node) for i, node in enumerate(heads) if node is not None]
    heapq.heapify(heap)
    dummy = tail = ListNode()
    while heap:
        _, i, node = heapq.heappop(heap)
        following = node.next
        tail.next = node
        tail = node
        node.next = None
        if following is not None:
            heapq.heappush(heap, (following.val, i, following))
    return dummy.next


def merge_k_lists_checked(heads):
    """Cycle check plus tail identity needs O(K) retained state, not O(N)."""
    if not isinstance(heads, (list, tuple)):
        raise TypeError('a finite head array is required')
    tails = set()
    for head in heads:
        if meeting_node(head) is not None:
            raise ValueError('cyclic chain')
        node, previous, last = head, None, None
        while node is not None:
            integer(node.val)
            if previous is not None and node.val < previous:
                raise ValueError('unsorted chain')
            previous, last, node = node.val, node, node.next
        if last is not None:
            identity = id(last)
            if identity in tails:
                raise ValueError('shared tail: chains must be disjoint')
            tails.add(identity)
    return merge_k_lists(heads)


def rank_checked(rows, k):
    integer(k)
    if not 1 <= k <= sum(map(len, rows)):
        raise ValueError('rank must be in 1..N')


def kth_smallest_rows(rows, k):
    rows_checked(rows)
    rank_checked(rows, k)
    return next_rank(rows, k, len(rows))


def next_rank(rows, k, limit):
    values = entry_stream(rows, frontier(rows, limit))
    for _ in range(k):
        result, _, _ = next(values)
    return result


def kth_smallest(matrix, k):
    """The original monotone-matrix optimization, with checked shape/order."""
    rows_checked(matrix)
    width = len(matrix[0]) if matrix else 0
    if any(len(row) != width for row in matrix):
        raise ValueError('a rectangular matrix is required')
    if any(matrix[i][j] < matrix[i-1][j]
           for i in range(1, len(matrix)) for j in range(width)):
        raise ValueError('columns must also be nondecreasing')
    rank_checked(matrix, k)
    return next_rank(matrix, k, min(len(matrix), k))


def smallest_range(rows):
    rows_checked(rows)
    if not rows or any(not row for row in rows):
        return None
    heap = frontier(rows)
    high = max(item[0] for item in heap)
    best = None
    while heap:
        low, i, j = heapq.heappop(heap)
        candidate = (high-low, low, high)
        if best is None or candidate < best:
            best = candidate
        if j+1 == len(rows[i]):
            break
        value = rows[i][j+1]
        high = max(high, value)
        heapq.heappush(heap, (value, i, j+1))
    return [best[1], best[2]]


def pair_stream(a, b, k):
    rows_checked([a, b])
    integer(k)
    if k < 0:
        raise ValueError('cardinality cannot be negative')
    heap = [(a[i]+b[0], i, 0) for i in range(min(k, len(a)))] if b else []
    heapq.heapify(heap)
    emitted = 0
    while heap and emitted < k:
        total, i, j = heapq.heappop(heap)
        yield total, i, j
        emitted += 1
        if j+1 < len(b):
            heapq.heappush(heap, (a[i]+b[j+1], i, j+1))


def smallest_pair_indices(a, b, k):
    return [(i, j) for _, i, j in pair_stream(a, b, k)]


def k_smallest_pairs(a, b, k):
    return [[a[i], b[j]] for _, i, j in pair_stream(a, b, k)]


def external_plan(data_bytes, run_bytes, fan_in):
    """Ideal full materialization: initial read/write plus each merge pass."""
    for x in (data_bytes, run_bytes, fan_in):
        integer(x)
    if data_bytes < 0 or run_bytes <= 0 or fan_in < 2:
        raise ValueError('nonnegative data, positive run size and fan-in >=2 required')
    runs = (data_bytes + run_bytes - 1) // run_bytes
    remaining, passes = runs, 0
    while remaining > 1:
        remaining = (remaining + fan_in - 1) // fan_in
        passes += 1
    return {'initial_runs': runs, 'merge_passes': passes,
            'read_plus_write_bytes': 2*data_bytes*(1+passes)}


def merge_integer_files(paths, destination):
    """Small trusted fixture; caller budgets all open inputs. Not atomic output."""
    sources = [Path(p) for p in paths]
    target = Path(destination)
    for source in sources:
        if source.resolve() == target.resolve() or (target.exists() and source.samefile(target)):
            raise ValueError('destination aliases an input')
    with ExitStack() as stack:
        streams = [stack.enter_context(p.open(encoding='utf-8')) for p in sources]
        output = stack.enter_context(target.open('w', encoding='utf-8', newline='\n'))
        for value in iter_merge([map(int, stream) for stream in streams]):
            output.write(str(value)+'\n')


if __name__ == '__main__':
    assert merge_k_sorted_arrays([[1,4,7],[2,5,8],[3,6,9]]) == list(range(1,10))
    assert list(iter_merge([[1,4],[],[2,3]])) == [1,2,3,4]
    node = merge_k_lists_checked([ListNode(1, ListNode(4)), ListNode(2)])
    assert [node.val, node.next.val, node.next.next.val] == [1,2,4]
    assert kth_smallest([[1,5,9],[10,11,13],[12,13,15]],8) == 13
    assert kth_smallest_rows([[1,100],[],[0,2]],1) == 0
    assert smallest_range([[4,10,15,24,26],[0,9,12,20],[5,18,22,30]]) == [20,24]
    assert k_smallest_pairs([1,7,11],[2,4,6],3) == [[1,2],[1,4],[1,6]]
    assert external_plan(100,1,10) == {'initial_runs':100,'merge_passes':2,'read_plus_write_bytes':600}
    print('8 k-way model assertions passed')
