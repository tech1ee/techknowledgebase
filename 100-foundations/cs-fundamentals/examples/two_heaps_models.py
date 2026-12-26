"""Exact rank boundaries, bounded lazy expiration and eligibility frontiers."""
from collections import OrderedDict
from fractions import Fraction
import heapq


def integer(x):
    if type(x) is not int:
        raise TypeError('integer values required')
    return x


def array(values):
    if not isinstance(values, (list, tuple)):
        raise TypeError('resident list or tuple required')
    for x in values:
        integer(x)


class MedianFinder:
    def __init__(self):
        self.lower, self.upper = [], []

    def addNum(self, value):
        integer(value)
        if not self.lower or value <= -self.lower[0]:
            heapq.heappush(self.lower, -value)
        else:
            heapq.heappush(self.upper, value)
        if len(self.lower) > len(self.upper)+1:
            heapq.heappush(self.upper, -heapq.heappop(self.lower))
        elif len(self.upper) > len(self.lower):
            heapq.heappush(self.lower, -heapq.heappop(self.upper))

    def median_exact(self):
        if not self.lower:
            raise ValueError('median of empty input')
        if len(self.lower) > len(self.upper):
            return Fraction(-self.lower[0])
        return Fraction(-self.lower[0]+self.upper[0],2)

    def findMedian(self):
        return float(self.median_exact())


class SlidingMedian:
    """Logical cardinalities, immutable (value,id) keys and bounded rebuilding.
    compact=False is a diagnostic variant without the O(width) storage bound.
    """
    def __init__(self, width, *, compact=True):
        integer(width)
        if width < 1:
            raise ValueError('positive width required')
        self.width, self.compact = width, compact
        self.lower, self.upper = [], []
        self.live, self.side = OrderedDict(), {}
        self.lower_size = self.upper_size = self.next_id = 0
        self.rebuilds = self.stale_pops = self.peak_physical = 0

    @property
    def physical(self):
        return len(self.lower)+len(self.upper)

    def _prune(self, lower):
        heap = self.lower if lower else self.upper
        while heap:
            identity = -heap[0][1] if lower else heap[0][1]
            if identity in self.live:
                break
            heapq.heappop(heap)
            self.stale_pops += 1

    def _balance(self):
        self._prune(True)
        self._prune(False)
        while self.lower_size > self.upper_size+1:
            self._prune(True)
            negative, neg_id = heapq.heappop(self.lower)
            identity, value = -neg_id, -negative
            heapq.heappush(self.upper,(value,identity))
            self.side[identity] = False
            self.lower_size -= 1
            self.upper_size += 1
        while self.upper_size > self.lower_size:
            self._prune(False)
            value, identity = heapq.heappop(self.upper)
            heapq.heappush(self.lower,(-value,-identity))
            self.side[identity] = True
            self.upper_size -= 1
            self.lower_size += 1
        self._prune(True)
        self._prune(False)

    def _rebuild(self):
        keys = sorted((value,identity)for identity,value in self.live.items())
        cut = (len(keys)+1)//2
        self.lower = [(-value,-identity)for value,identity in keys[:cut]]
        self.upper = keys[cut:]
        heapq.heapify(self.lower)
        heapq.heapify(self.upper)
        self.side = {identity:True for _,identity in keys[:cut]}
        self.side.update((identity,False)for _,identity in keys[cut:])
        self.lower_size, self.upper_size = cut, len(keys)-cut
        self.rebuilds += 1

    def push(self, value):
        integer(value)  # Failure leaves even the oldest live item untouched.
        if len(self.live) == self.width:
            identity, _ = self.live.popitem(last=False)
            if self.side.pop(identity):
                self.lower_size -= 1
            else:
                self.upper_size -= 1
            self._balance()
        identity = self.next_id
        self.next_id += 1
        self.live[identity] = value
        self._prune(True)
        if not self.lower or (value,identity) <= (-self.lower[0][0],-self.lower[0][1]):
            heapq.heappush(self.lower,(-value,-identity))
            self.side[identity] = True
            self.lower_size += 1
        else:
            heapq.heappush(self.upper,(value,identity))
            self.side[identity] = False
            self.upper_size += 1
        self._balance()
        self.peak_physical = max(self.peak_physical,self.physical)
        if self.compact and self.physical > 2*self.width:
            self._rebuild()
        return self.median_exact()

    def median_exact(self):
        if not self.live:
            raise ValueError('median of empty input')
        if self.lower_size > self.upper_size:
            return Fraction(-self.lower[0][0])
        return Fraction(-self.lower[0][0]+self.upper[0][0],2)


def _windows(values, width):
    array(values)
    integer(width)
    if not 1 <= width <= len(values):
        raise ValueError('window width must be in 1..N')
    state = SlidingMedian(width)
    for value in values:
        median = state.push(value)
        if len(state.live) == width:
            yield median


def median_sliding_exact(values, width):
    return list(_windows(values,width))


def medianSlidingWindow(values, width):
    return [float(median) for median in _windows(values,width)]


def findMaximizedCapital(k, w, profits, capital):
    """At most k independent single-use projects; requirements are not spent."""
    integer(k);integer(w);array(profits);array(capital)
    if k < 0 or w < 0 or len(profits) != len(capital) or any(c < 0 for c in capital):
        raise ValueError('invalid project domain')
    locked = [(c,p,i)for i,(c,p)in enumerate(zip(capital,profits))]
    heapq.heapify(locked)
    available = []
    for _ in range(min(k,len(profits))):
        while locked and locked[0][0] <= w:
            _,profit,identity = heapq.heappop(locked)
            heapq.heappush(available,(-profit,identity))
        if not available or available[0][0] >= 0:
            break
        profit,_ = heapq.heappop(available)
        w -= profit
    return w


def findRightInterval(intervals):
    if not isinstance(intervals,(list,tuple)):
        raise TypeError('resident interval rows required')
    for row in intervals:
        if not isinstance(row,(list,tuple)) or len(row) != 2:
            raise ValueError('each interval needs two endpoints')
        array(row)
        if row[0] > row[1]:
            raise ValueError('start must not exceed end')
    starts = [(row[0],i)for i,row in enumerate(intervals)]
    ends = [(row[1],i)for i,row in enumerate(intervals)]
    heapq.heapify(starts);heapq.heapify(ends)
    result = [-1]*len(intervals)
    while ends:
        end,identity = heapq.heappop(ends)
        while starts and starts[0][0] < end:
            heapq.heappop(starts)
        if starts:
            result[identity] = starts[0][1]
    return result


if __name__ == '__main__':
    finder=MedianFinder(); observed=[]
    for value in [1,5,2,10,3]:finder.addNum(value);observed.append(finder.findMedian())
    assert observed == [1,3,2,3.5,3]
    finder=MedianFinder();finder.addNum(2**31-1);finder.addNum(2**31-1)
    assert finder.median_exact() == 2**31-1
    assert medianSlidingWindow([1,3,-1,-3,5,3,6,7],3) == [1,-1,-1,3,5,6]
    assert medianSlidingWindow([1,2,3,4],3) == [2,3]
    assert findMaximizedCapital(2,0,[1,2,3],[0,1,1]) == 4
    assert findMaximizedCapital(2,0,[-1,0],[0,0]) == 0
    assert findRightInterval([[1,2],[2,3],[3,4]]) == [1,2,-1]
    assert findRightInterval([[1,1],[1,2]]) == [0,-1]
    print('8 two-heaps model assertions passed')
