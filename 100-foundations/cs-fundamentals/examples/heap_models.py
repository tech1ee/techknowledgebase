"""Integer heap/pattern models with explicit empty, rank and ownership policies."""
import heapq,itertools
from fractions import Fraction

class MinHeap:
    def __init__(self,values=()):
        self.data=list(values)
        if any(type(v)is not int for v in self.data):raise ValueError('exact integer keys')
        self.comparisons=0
        for i in range(len(self.data)//2-1,-1,-1):self._down(i)
    def _less(self,a,b):self.comparisons+=1;return a<b
    def _down(self,i):
        a=self.data
        while i<len(a)//2:
            child=2*i+1
            if child+1<len(a)and self._less(a[child+1],a[child]):child+=1
            if not self._less(a[child],a[i]):return
            a[i],a[child]=a[child],a[i];i=child
    def push(self,value):
        if type(value)is not int:raise ValueError('exact integer keys')
        a=self.data;a.append(value);i=len(a)-1
        while i:
            parent=(i-1)//2
            if not self._less(a[i],a[parent]):break
            a[i],a[parent]=a[parent],a[i];i=parent
    def peek(self):
        if not self.data:raise IndexError('empty heap')
        return self.data[0]
    def pop(self):
        answer=self.peek();last=self.data.pop()
        if self.data:self.data[0]=last;self._down(0)
        return answer
    def validate(self):
        assert all(self.data[(i-1)//2]<=self.data[i]for i in range(1,len(self.data)))

def top_k(values,k):
    if type(k)is not int or k<0:raise ValueError('nonnegative integer k')
    if k==0:return []
    heap=[]
    for value in values:
        if len(heap)<k:heapq.heappush(heap,value)
        elif value>heap[0]:heapq.heapreplace(heap,value)
    return sorted(heap,reverse=True)

def kth_largest(values,k):
    values=list(values)
    if type(k)is not int or not 1<=k<=len(values):raise ValueError('rank outside input')
    return top_k(values,k)[-1]

class Median:
    """Append-only integer stream; exact arithmetic result, all observations retained."""
    def __init__(self):self.lower=[];self.upper=[]
    def add(self,value):
        if type(value)is not int:raise ValueError('integer stream required')
        heapq.heappush(self.lower,-value)
        heapq.heappush(self.upper,-heapq.heappop(self.lower))
        if len(self.upper)>len(self.lower):heapq.heappush(self.lower,-heapq.heappop(self.upper))
    def median(self):
        if not self.lower:raise IndexError('empty stream')
        if len(self.lower)>len(self.upper):return Fraction(-self.lower[0])
        return Fraction(-self.lower[0]+self.upper[0],2)
    def validate(self):
        assert len(self.lower)in (len(self.upper),len(self.upper)+1)
        assert not self.upper or -self.lower[0]<=self.upper[0]

def merge_sorted(sequences):
    """Copying result from finite sorted sequences; input remains untouched."""
    heap=[];result=[]
    for source,values in enumerate(sequences):
        if any(values[i]>values[i+1]for i in range(len(values)-1)):raise ValueError('sorted inputs required')
        if values:heap.append((values[0],source,0))
    heapq.heapify(heap)
    while heap:
        value,source,index=heapq.heappop(heap);result.append(value);index+=1
        if index<len(sequences[source]):heapq.heappush(heap,(sequences[source][index],source,index))
    return result

def total_waiting_shortest_first(durations):
    values=list(durations)
    if any(type(v)is not int or v<0 for v in values):raise ValueError('nonnegative integer durations')
    heapq.heapify(values);elapsed=wait=0
    while values:wait+=elapsed;elapsed+=heapq.heappop(values)
    return wait

def height_budget(n):
    """Sum of complete-tree node heights, equal to sum floor(n / 2**j)."""
    if type(n)is not int or n<0:raise ValueError('nonnegative exact size')
    total=0;n//=2
    while n:total+=n;n//=2
    return total

class IndexedMinQueue:
    """Integer IDs/priority, unique ID->position mapping, decrease-only changes."""
    def __init__(self):self.entries=[];self.position={}
    def _swap(self,a,b):
        x=self.entries;x[a],x[b]=x[b],x[a]
        self.position[x[a][1]]=a;self.position[x[b][1]]=b
    def _up(self,i):
        while i:
            p=(i-1)//2
            if self.entries[p]<=self.entries[i]:break
            self._swap(i,p);i=p
    def insert(self,key,priority):
        if type(key)is not int or type(priority)is not int:raise ValueError('integer IDs and priorities')
        if key in self.position:raise ValueError('duplicate ID')
        self.position[key]=len(self.entries);self.entries.append((priority,key));self._up(len(self.entries)-1)
    def decrease(self,key,priority):
        if key not in self.position:raise KeyError(key)
        if type(priority)is not int:raise ValueError('integer priority')
        i=self.position[key]
        if priority>self.entries[i][0]:raise ValueError('increase is not decrease')
        self.entries[i]=(priority,key);self._up(i)
    def pop(self):
        if not self.entries:raise IndexError('empty indexed queue')
        result=self.entries[0];last=self.entries.pop();del self.position[result[1]]
        if self.entries:
            self.entries[0]=last;self.position[last[1]]=0;i=0
            while i<len(self.entries)//2:
                c=2*i+1
                if c+1<len(self.entries)and self.entries[c+1]<self.entries[c]:c+=1
                if self.entries[i]<=self.entries[c]:break
                self._swap(i,c);i=c
        return result
    def validate(self):
        assert len(self.position)==len(self.entries)
        assert all(self.position[key]==i for i,(_,key)in enumerate(self.entries))
        assert all(self.entries[(i-1)//2]<=self.entries[i]for i in range(1,len(self.entries)))

class LazyQueue:
    """Stable integer-ID task updates with versioned snapshots; no compaction policy."""
    def __init__(self):self.heap=[];self.current={};self.sequence=itertools.count()
    def put(self,key,priority):
        if type(key)is not int or type(priority)is not int:raise ValueError('integer IDs and priorities')
        sequence=next(self.sequence);record=(priority,sequence,key)
        self.current[key]=record;heapq.heappush(self.heap,record)
    def cancel(self,key):return self.current.pop(key,None)is not None
    def pop(self):
        while self.heap:
            record=heapq.heappop(self.heap);key=record[2]
            if self.current.get(key)==record:
                del self.current[key];return key,record[0]
        raise IndexError('no live tasks')

def heap_sort_in_place(values,key=lambda value:value):
    """Ascending comparison sort, constant auxiliary indices, unstable."""
    def down(i,end):
        while i<end//2:
            child=2*i+1
            if child+1<end and key(values[child])<key(values[child+1]):child+=1
            if not key(values[i])<key(values[child]):return
            values[i],values[child]=values[child],values[i];i=child
    for i in range(len(values)//2-1,-1,-1):down(i,len(values))
    for end in range(len(values)-1,0,-1):
        values[0],values[end]=values[end],values[0];down(0,end)

if __name__=='__main__':
    heap=MinHeap([4,10,3,5,1]);heap.validate()
    assert [heap.pop()for _ in range(5)]==[1,3,4,5,10]
    assert top_k([5,2,9,1,7,8,3],3)==[9,8,7]
    median=Median();median.add(2**31-1);median.add(2**31-1)
    assert median.median()==2**31-1
    assert merge_sorted([[1,4],[],[1,3]])==[1,1,3,4]
    assert total_waiting_shortest_first([3,1,2])==4
    assert height_budget(10)==8
    print('Six heap-model main assertions passed.')
