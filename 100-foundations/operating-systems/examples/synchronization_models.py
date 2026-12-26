"""Declared single-owner dependency,permit-lifetime and queue-predicate models.

These synchronous helpers are not thread-safe primitives,kernel inspection or
security authorities. They expose assumptions for the accompanying native lab.
"""
from dataclasses import dataclass


def wait_cycle(waits):
    """Each key is currently blocked on the one owner named by its value.

    A cycle diagnoses only this declared exclusive single-instance wait model,
    with no timeout/preemption/alternative release. Counting resources differ.
    """
    if not isinstance(waits,dict)or any(not isinstance(x,str)or not x for pair in waits.items()for x in pair):
        raise ValueError('nonempty thread/owner names required')
    finished=set()
    for start in waits:
        path=[];positions={};node=start
        while node in waits and node not in finished:
            if node in positions:return tuple(path[positions[node]:]+[node])
            positions[node]=len(path);path.append(node);node=waits[node]
        finished.update(path)
    return ()


def ordered_locks(first,second):
    if any(type(x)is not int or x<0 for x in (first,second)):raise ValueError('nonnegative stable lock IDs required')
    return tuple(sorted({first,second}))


@dataclass(frozen=True)
class Permit:
    owner:object
    sequence:int


class PermitPool:
    """Application lease accounting with exact-once return,not POSIX semaphore."""
    def __init__(self,capacity):
        if type(capacity)is not int or capacity<=0:raise ValueError('positive integer capacity required')
        self.capacity=capacity;self.owner=object();self.live=set();self.sequence=0;self.closed=False
    @property
    def available(self):return self.capacity-len(self.live)
    def acquire(self):
        if self.closed or self.available==0:return None
        self.sequence+=1;self.live.add(self.sequence);return Permit(self.owner,self.sequence)
    def release(self,permit):
        if not isinstance(permit,Permit)or permit.owner is not self.owner or permit.sequence not in self.live:
            raise ValueError('live permit from this pool required')
        self.live.remove(permit.sequence)
    def close(self):self.closed=True


def pop_action(count,closed):
    if type(count)is not int or count<0 or type(closed)is not bool:raise ValueError('valid count and boolean close state required')
    return 'take'if count else('drained'if closed else'wait')


def push_action(count,capacity,closed):
    if type(capacity)is not int or capacity<=0 or type(count)is not int or not 0<=count<=capacity or type(closed)is not bool:
        raise ValueError('valid bounded queue state required')
    return 'reject'if closed else('wait'if count==capacity else'put')
