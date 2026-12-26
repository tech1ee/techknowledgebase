"""Zero-based public points and half-open prefixes; one-based internal cells."""
import bisect,math

def lowbit(i):
    if type(i)is not int or i<=0:raise ValueError('positive internal index')
    return i&-i

class Fenwick:
    def __init__(self,values):
        self.values=list(values)
        if any(type(v)is not int for v in self.values):raise ValueError('integer leaves')
        self.n=len(self.values);self.bit=[0]*(self.n+1)
        for i,value in enumerate(self.values,1):
            self.bit[i]+=value;parent=i+lowbit(i)
            if parent<=self.n:self.bit[parent]+=self.bit[i]
    def _index(self,index):
        if type(index)is not int or not 0<=index<self.n:raise ValueError('invalid point')
    def add(self,index,delta):
        self._index(index)
        if type(delta)is not int:raise ValueError('integer delta')
        self.values[index]+=delta;i=index+1
        while i<=self.n:self.bit[i]+=delta;i+=lowbit(i)
    def set(self,index,value):
        self._index(index)
        if type(value)is not int:raise ValueError('integer leaf')
        self.add(index,value-self.values[index])
    def prefix(self,end):
        if type(end)is not int or not 0<=end<=self.n:raise ValueError('invalid prefix endpoint')
        result=0;i=end
        while i:result+=self.bit[i];i-=lowbit(i)
        return result
    def range_sum(self,left,right):
        if type(left)is not int or type(right)is not int or not 0<=left<=right<=self.n:raise ValueError('invalid half-open range')
        return self.prefix(right)-self.prefix(left)
    def validate(self):
        for i in range(1,self.n+1):assert self.bit[i]==sum(self.values[i-lowbit(i):i])

class Frequencies:
    def __init__(self,counts):
        counts=list(counts)
        if any(type(c)is not int or c<0 for c in counts):raise ValueError('nonnegative integer frequencies')
        self.tree=Fenwick(counts)
    def set(self,index,count):
        if type(count)is not int or count<0:raise ValueError('nonnegative frequency')
        self.tree.set(index,count)
    def add(self,index,delta):
        self.tree._index(index)
        if type(delta)is not int:raise ValueError('integer delta')
        self.set(index,self.tree.values[index]+delta)
    def select(self,rank):
        if type(rank)is not int or not 1<=rank<=self.tree.prefix(self.tree.n):raise ValueError('one-based rank outside total frequency')
        index=0;step=1<<(self.tree.n.bit_length()-1)
        while step:
            candidate=index+step
            if candidate<=self.tree.n and self.tree.bit[candidate]<rank:
                rank-=self.tree.bit[candidate];index=candidate
            step//=2
        return index

class RangeAddPoint:
    def __init__(self,size):
        if type(size)is not int or size<0:raise ValueError('nonnegative size')
        self.tree=Fenwick([0]*size)
    def add(self,left,right,delta):
        if type(left)is not int or type(right)is not int or not 0<=left<=right<=self.tree.n:raise ValueError('invalid range')
        if type(delta)is not int:raise ValueError('integer delta')
        if left==right:return
        self.tree.add(left,delta)
        if right<self.tree.n:self.tree.add(right,-delta)
    def get(self,index):self.tree._index(index);return self.tree.prefix(index+1)

class RangeAddSum:
    def __init__(self,values):
        values=list(values)
        if any(type(v)is not int for v in values):raise ValueError('integer leaves')
        self.n=len(values);difference=[value-(values[i-1]if i else 0)for i,value in enumerate(values)]
        self.first=Fenwick(difference);self.moment=Fenwick([i*v for i,v in enumerate(difference)])
    def _range(self,left,right):
        if type(left)is not int or type(right)is not int or not 0<=left<=right<=self.n:raise ValueError('invalid half-open range')
    def add(self,left,right,delta):
        self._range(left,right)
        if type(delta)is not int:raise ValueError('integer delta')
        if left==right:return
        self.first.add(left,delta);self.moment.add(left,left*delta)
        if right<self.n:self.first.add(right,-delta);self.moment.add(right,-right*delta)
    def prefix(self,end):
        self._range(0,end);return end*self.first.prefix(end)-self.moment.prefix(end)
    def range_sum(self,left,right):self._range(left,right);return self.prefix(right)-self.prefix(left)

class PrefixMin:
    """Monotone decreases only; not an arbitrary range-min or assignment structure."""
    def __init__(self,values):
        self.values=list(values)
        if any(type(v)is not int for v in self.values):raise ValueError('integer leaves')
        self.n=len(self.values);self.bit=[math.inf]*(self.n+1)
        for index,value in enumerate(self.values):self._put(index,value)
    def _put(self,index,value):
        i=index+1
        while i<=self.n:self.bit[i]=min(self.bit[i],value);i+=lowbit(i)
    def decrease(self,index,value):
        if type(index)is not int or not 0<=index<self.n:raise ValueError('invalid point')
        if type(value)is not int or value>self.values[index]:raise ValueError('decrease only')
        self.values[index]=value;self._put(index,value)
    def prefix(self,end):
        if type(end)is not int or not 0<=end<=self.n:raise ValueError('invalid endpoint')
        result=math.inf;i=end
        while i:result=min(result,self.bit[i]);i-=lowbit(i)
        return result

class StaticFold:
    """Static associative blocks; O(n log n) construction in constant-op model."""
    def __init__(self,values,identity,combine):
        values=list(values);self.n=len(values);self.identity=identity;self.combine=combine;self.bit=[identity]*(self.n+1)
        for i in range(1,self.n+1):
            for value in values[i-lowbit(i):i]:self.bit[i]=combine(self.bit[i],value)
    def prefix(self,end):
        if type(end)is not int or not 0<=end<=self.n:raise ValueError('invalid endpoint')
        result=self.identity
        while end:result=self.combine(self.bit[end],result);end-=lowbit(end)
        return result

class Fenwick2D:
    def __init__(self,rows,columns):
        if type(rows)is not int or type(columns)is not int or rows<0 or columns<0:raise ValueError('nonnegative dimensions')
        self.rows=rows;self.columns=columns;self.bit=[[0]*(columns+1)for _ in range(rows+1)]
    def add(self,x,y,delta):
        if type(x)is not int or type(y)is not int or not 0<=x<self.rows or not 0<=y<self.columns or type(delta)is not int:raise ValueError('invalid cell or delta')
        i=x+1
        while i<=self.rows:
            j=y+1
            while j<=self.columns:self.bit[i][j]+=delta;j+=lowbit(j)
            i+=lowbit(i)
    def prefix(self,x,y):
        if type(x)is not int or type(y)is not int or not 0<=x<=self.rows or not 0<=y<=self.columns:raise ValueError('invalid prefix rectangle')
        total=0;i=x
        while i:
            j=y
            while j:total+=self.bit[i][j];j-=lowbit(j)
            i-=lowbit(i)
        return total
    def rectangle(self,x1,y1,x2,y2):
        if not 0<=x1<=x2<=self.rows or not 0<=y1<=y2<=self.columns:raise ValueError('invalid rectangle')
        return self.prefix(x2,y2)-self.prefix(x1,y2)-self.prefix(x2,y1)+self.prefix(x1,y1)

def inversion_count(values):
    values=list(values);ordered=sorted(set(values));tree=Fenwick([0]*len(ordered));total=0
    for value in reversed(values):
        rank=bisect.bisect_left(ordered,value);total+=tree.prefix(rank);tree.add(rank,1)
    return total

if __name__=='__main__':
    tree=Fenwick([3,2,-1,6,5,4])
    assert tree.prefix(4)==10
    assert tree.range_sum(1,5)==12
    tree.add(2,5)
    assert tree.range_sum(1,5)==17
    ranges=RangeAddSum([1,2,3]);ranges.add(0,3,5)
    assert ranges.range_sum(1,3)==15
    assert Frequencies([0,2,0,3]).select(3)==3
    assert inversion_count([3,1,2])==2
    print('Six Fenwick main assertions passed.')
