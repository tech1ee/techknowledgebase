"""Deterministic single-owner policies with accepted-work accounting.

Times are nonnegative and nondecreasing. Instances represent one policy key;
there is no shared-store, thread-safety, persistence, or eviction mechanism.
"""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
import math


def value(x):
    if not math.isfinite(x):raise ValueError('finite value required')
    return Fraction(str(x))


def positive(x):
    x=value(x)
    if x<=0:raise ValueError('positive value required')
    return x


def count(x):
    if not isinstance(x,int) or x<=0:raise ValueError('positive integer required')
    return x


@dataclass(frozen=True)
class Decision:
    allowed: bool
    remaining: float
    retry_after: float


class Clocked:
    def __init__(self):self.last=Fraction(0)
    def time(self,now):
        now=value(now)
        if now<self.last:raise ValueError('clock must not move backwards')
        self.last=now
        return now


class FixedWindow(Clocked):
    def __init__(self,limit,window):
        super().__init__();self.limit=count(limit);self.window=positive(window)
        self.index=None;self.used=0
    def admit(self,now):
        now=self.time(now);index=now//self.window
        if index!=self.index:self.index=index;self.used=0
        allowed=self.used<self.limit
        if allowed:self.used+=1
        return Decision(allowed,self.limit-self.used,
                        0 if allowed else float((index+1)*self.window-now))


class SlidingLog(Clocked):
    def __init__(self,limit,window):
        super().__init__();self.limit=count(limit);self.window=positive(window);self.accepted=deque()
    def admit(self,now):
        now=self.time(now)
        while self.accepted and self.accepted[0]<=now-self.window:self.accepted.popleft()
        allowed=len(self.accepted)<self.limit
        if allowed:self.accepted.append(now)
        return Decision(allowed,self.limit-len(self.accepted),
                        0 if allowed else float(self.accepted[0]+self.window-now))


class WeightedWindow(Clocked):
    """Two-window estimate; not an exact rolling limit."""
    def __init__(self,limit,window):
        super().__init__();self.limit=count(limit);self.window=positive(window)
        self.index=None;self.previous=0;self.current=0
    def admit(self,now):
        now=self.time(now);index=now//self.window
        if self.index!=index:
            self.previous=self.current if self.index==index-1 else 0
            self.current=0;self.index=index
        fraction=(now-index*self.window)/self.window
        estimate=self.previous*(1-fraction)+self.current
        allowed=estimate+1<=self.limit
        if allowed:self.current+=1
        # The estimate is not an exact count of remaining rolling allowance.
        return allowed,estimate


class TokenBucket(Clocked):
    def __init__(self,rate,capacity):
        super().__init__();self.rate=positive(rate);self.capacity=positive(capacity)
        self.tokens=self.capacity
    def admit(self,now,cost=1):
        cost=positive(cost)
        if cost>self.capacity:raise ValueError('cost exceeds capacity and can never fit')
        previous=self.last;now=self.time(now)
        self.tokens=min(self.capacity,self.tokens+(now-previous)*self.rate)
        allowed=self.tokens>=cost
        if allowed:self.tokens-=cost
        return Decision(allowed,float(self.tokens),
                        0 if allowed else float((cost-self.tokens)/self.rate))


class StartShaper(Clocked):
    """Reserve starts at least 1/rate apart, with bounded waiting reservations.

    This plans start times; an external worker owns actual execution/cancellation.
    A started job no longer counts as waiting even if its handler is still active.
    """
    def __init__(self,rate,waiting_capacity,max_wait):
        super().__init__();self.interval=1/positive(rate);self.capacity=count(waiting_capacity)
        self.max_wait=positive(max_wait);self.next=Fraction(0);self.waiting=deque()
    def reserve(self,now):
        now=self.time(now)
        while self.waiting and self.waiting[0]<=now:self.waiting.popleft()
        start=max(now,self.next)
        if start-now>self.max_wait or (start>now and len(self.waiting)>=self.capacity):return None
        if start>now:self.waiting.append(start)
        self.next=start+self.interval
        return float(start)
