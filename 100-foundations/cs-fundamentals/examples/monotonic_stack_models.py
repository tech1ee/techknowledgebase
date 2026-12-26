"""Nearest-neighbour predicates, geometric witnesses and duplicate ownership."""
from dataclasses import dataclass
from operator import gt, ge, lt, le
from stacks_queues import next_greater_indices as reviewed_next_greater
from stacks_queues import largest_rectangle as reviewed_histogram


def integer(value):
    if type(value) is not int: raise ValueError('exact integer required')
    return value


def snapshot(values, heights=False):
    a=tuple(integer(v) for v in values)
    if heights and any(v<0 for v in a): raise ValueError('nonnegative heights required')
    return a


def neighbours(values, side='next', relation='>'):
    a=snapshot(values)
    if side not in ('next','previous') or relation not in ('>','>=','<','<='): raise ValueError('invalid neighbour query')
    accept={'>':gt,'>=':ge,'<':lt,'<=':le}[relation]
    stack=[]; result=[None]*len(a)
    scan=range(len(a)-1,-1,-1) if side=='next' else range(len(a))
    for i in scan:
        while stack and not accept(a[stack[-1]],a[i]): stack.pop()
        if stack: result[i]=stack[-1]
        stack.append(i)
    return result


def forward_greater(values, or_equal=False, trace=False):
    a=snapshot(values); stack=[]; result=[None]*len(a); events=[]
    for i,value in enumerate(a):
        popped=[]
        while stack and (a[stack[-1]]<=value if or_equal else a[stack[-1]]<value):
            j=stack.pop();result[j]=i
            if trace:popped.append(j)
        stack.append(i)
        if trace:events.append((i,tuple(popped),tuple(stack)))
    return (result,events) if trace else result


def daily_temperatures(values):
    return [0 if j is None else j-i for i,j in enumerate(forward_greater(values))]


def circular_greater(values):
    a=snapshot(values); result=[None]*len(a);stack=[]
    for pass_number in range(2):
        for i,value in enumerate(a):
            while stack and a[stack[-1]]<value:result[stack.pop()]=i
            if pass_number==0:stack.append(i)
    return result


@dataclass(frozen=True)
class Rectangle:
    area:int
    left:int
    right:int
    height:int
    anchor:int|None


def histogram_rectangle(values):
    a=snapshot(values,heights=True); stack=[]; best=Rectangle(0,0,0,0,None)
    def finish(right):
        nonlocal best
        anchor=stack.pop();left=stack[-1]+1 if stack else 0
        candidate=Rectangle(a[anchor]*(right-left),left,right,a[anchor],anchor)
        if candidate.area>best.area:best=candidate
    for i,value in enumerate(a):
        while stack and a[stack[-1]]>value:finish(i)
        stack.append(i)
    while stack:finish(len(a))
    return best


def trap_layers(values):
    a=snapshot(values,heights=True);stack=[];water=0
    for right,value in enumerate(a):
        while stack and a[stack[-1]]<value:
            bottom=stack.pop()
            if not stack:break
            left=stack[-1]
            water+=(right-left-1)*(min(a[left],value)-a[bottom])
        stack.append(right)
    return water


class StockSpanner:
    def __init__(self):self.stack=[];self.seen=0;self.total_pops=0;self.last_pops=0
    def next(self,price):
        integer(price)
        span=1;pops=0
        while self.stack and self.stack[-1][0]<=price:
            span+=self.stack.pop()[1];pops+=1
        self.stack.append((price,span));self.seen+=1;self.last_pops=pops;self.total_pops+=pops
        return span


@dataclass(frozen=True)
class Contribution:
    index:int
    left:int
    right:int
    count:int


def minimum_contributions(values):
    a=snapshot(values)
    previous=neighbours(a,'previous','<')
    following=neighbours(a,'next','<=')
    result=[]
    for i in range(len(a)):
        left=-1 if previous[i] is None else previous[i]
        right=len(a)if following[i] is None else following[i]
        result.append(Contribution(i,left,right,(i-left)*(right-i)))
    return result


def sum_subarray_minima(values):
    a=snapshot(values)
    return sum(a[c.index]*c.count for c in minimum_contributions(a))


@dataclass(frozen=True)
class Cartesian:
    root:int|None
    parent:tuple
    left:tuple
    right:tuple


def cartesian_tree(values):
    a=snapshot(values);parent=[None]*len(a);left=[None]*len(a);right=[None]*len(a);stack=[]
    for i,value in enumerate(a):
        last=None
        while stack and (value,i)<(a[stack[-1]],stack[-1]):last=stack.pop()
        if stack:parent[i]=stack[-1];right[stack[-1]]=i
        if last is not None:parent[last]=i;left[i]=last
        stack.append(i)
    return Cartesian(stack[0]if stack else None,tuple(parent),tuple(left),tuple(right))


def tree_rmq(tree,left,right):
    n=len(tree.parent)
    if type(left)is not int or type(right)is not int or not 0<=left<=right<n:raise ValueError('ordered inclusive range required')
    ancestors=set();cursor=left
    while cursor is not None:ancestors.add(cursor);cursor=tree.parent[cursor]
    cursor=right
    while cursor not in ancestors:cursor=tree.parent[cursor]
    return cursor


if __name__=='__main__':
    assert neighbours([2,1,2,4,3])==[3,2,3,None,None]
    assert forward_greater([2,1,2,4,3])==neighbours([2,1,2,4,3])
    assert daily_temperatures([73,74,75,71,69,72,76,73])==[1,1,4,2,1,1,0,0]
    assert histogram_rectangle([2,1,5,6,2,3])==Rectangle(10,2,4,5,2)
    assert trap_layers([0,1,0,2,1,0,1,3,2,1,2,1])==6
    stock=StockSpanner();assert [stock.next(p)for p in [100,80,60,70,60,75,85]]==[1,1,1,2,1,4,6]
    assert sum_subarray_minima([2,2])==6
    assert tree_rmq(cartesian_tree([2,1,5,6,2,3]),2,5)==4
    print('8 monotonic-stack model assertions passed')
