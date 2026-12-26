"""Exact pattern contracts; foundations are imported, not reimplemented."""
from bisect import bisect_left,bisect_right
from dataclasses import dataclass
from dp_models import nonnegative


def nonnegative_values(values):
    values=tuple(values)
    if any(type(x)is not int or x<0 for x in values):
        raise ValueError('nonnegative indexed integers required')
    return values


def partition_equal(values):
    values=nonnegative_values(values)
    total=sum(values)
    if total%2:return False
    target=total//2
    possible=[False]*(target+1);possible[0]=True
    for value in values:
        for s in range(target,value-1,-1):
            possible[s]=possible[s]or possible[s-value]
    return possible[target]


def target_sum(values,target):
    values=nonnegative_values(values)
    if type(target)is not int:raise ValueError('integer target required')
    total=sum(values)
    if abs(target)>total or (target+total)%2:return 0
    selected=min((target+total)//2,(total-target)//2)
    ways=[0]*(selected+1);ways[0]=1
    for value in values:
        for s in range(selected,value-1,-1):ways[s]+=ways[s-value]
    return ways[selected]


def lcs_length(a,b):
    if len(a)<len(b):a,b=b,a
    old=[0]*(len(b)+1)
    for x in a:
        row=[0]*(len(b)+1)
        for j,y in enumerate(b,1):
            row[j]=old[j-1]+1 if x==y else max(old[j],row[j-1])
        old=row
    return old[-1]


def edit_distance(a,b):
    """Unit insert/delete/substitute distance, no transposition operation."""
    if len(a)<len(b):a,b=b,a
    old=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]+[0]*len(b)
        for j,y in enumerate(b,1):
            row[j]=old[j-1]if x==y else 1+min(old[j],row[j-1],old[j-1])
        old=row
    return old[-1]


@dataclass(frozen=True)
class Subsequence:
    indices: tuple
    values: tuple


def integer_values(values):
    values=tuple(values)
    if any(type(x)is not int for x in values):raise ValueError('integer sequence required')
    return values


def lis_quadratic(values,*,nondecreasing=False):
    values=integer_values(values)
    lengths=[1]*len(values)
    for i,x in enumerate(values):
        for j in range(i):
            if values[j]<x or (nondecreasing and values[j]==x):lengths[i]=max(lengths[i],lengths[j]+1)
    return max(lengths,default=0)


def lis(values,*,nondecreasing=False):
    values=integer_values(values)
    tails,ends=[],[]
    previous=[-1]*len(values)
    search=bisect_right if nondecreasing else bisect_left
    for i,x in enumerate(values):
        position=search(tails,x)
        previous[i]=ends[position-1]if position else -1
        if position==len(tails):tails.append(x);ends.append(i)
        else:tails[position]=x;ends[position]=i
    indices=[]
    cursor=ends[-1]if ends else -1
    while cursor!=-1:indices.append(cursor);cursor=previous[cursor]
    indices.reverse()
    return Subsequence(tuple(indices),tuple(values[i]for i in indices))


def grid_snapshot(grid):
    rows=tuple(tuple(row)for row in grid)
    if rows and any(len(row)!=len(rows[0])for row in rows):raise ValueError('rectangular grid required')
    return rows


def grid_paths(blocked):
    """True cells are blocked; right/down moves only; empty grid has no path."""
    rows=grid_snapshot(blocked)
    if any(type(x)is not bool for row in rows for x in row):raise ValueError('Boolean obstacle cells required')
    if not rows or not rows[0]:return 0
    ways=[0]*len(rows[0]);ways[0]=1
    for row in rows:
        for j,wall in enumerate(row):
            ways[j]=0 if wall else ways[j]+(ways[j-1]if j else 0)
    return ways[-1]


def unique_paths(height,width):
    nonnegative(height);nonnegative(width)
    if not height or not width:return 0
    # Choose the smaller dimension for live storage, without materializing a grid.
    height,width=max(height,width),min(height,width)
    ways=[1]*width
    for _ in range(1,height):
        for j in range(1,width):ways[j]+=ways[j-1]
    return ways[-1]


@dataclass(frozen=True)
class GridPath:
    cost:int
    cells:tuple


def min_grid_path(grid):
    rows=grid_snapshot(grid)
    if any(type(x)is not int for row in rows for x in row):raise ValueError('integer costs required')
    if not rows or not rows[0]:return None
    h,w=len(rows),len(rows[0])
    costs=[[0]*w for _ in range(h)];previous={}
    for i in range(h):
        for j in range(w):
            if not i and not j:costs[i][j]=rows[i][j];continue
            sources=[]
            if i:sources.append((costs[i-1][j],(i-1,j)))
            if j:sources.append((costs[i][j-1],(i,j-1)))
            value,source=min(sources)
            costs[i][j]=value+rows[i][j];previous[i,j]=source
    cells=[];cursor=(h-1,w-1)
    while True:
        cells.append(cursor)
        if cursor==(0,0):break
        cursor=previous[cursor]
    return GridPath(costs[-1][-1],tuple(reversed(cells)))


@dataclass(frozen=True)
class Subarray:
    total:int
    start:int
    stop:int


def max_subarray(values):
    values=tuple(values)
    if any(type(x)is not int for x in values):raise ValueError('integer values required')
    if not values:return None
    best=Subarray(values[0],0,1);ending=values[0];start=0
    for i,x in enumerate(values[1:],1):
        if x>ending+x:ending=x;start=i
        else:ending+=x
        candidate=Subarray(ending,start,i+1)
        if (-candidate.total,candidate.start,candidate.stop)<(-best.total,best.start,best.stop):best=candidate
    return best


def longest_palindrome(text):
    n=len(text)
    table=[[False]*n for _ in range(n)]
    start,length=0,0
    for size in range(1,n+1):
        for i in range(n-size+1):
            j=i+size-1
            table[i][j]=text[i]==text[j]and(size<=2 or table[i+1][j-1])
            if table[i][j]and size>length:start,length=i,size
    return text[start:start+length]


def word_break(text,dictionary):
    """Return one tuple of nonempty words, or None. Trie edges are code points."""
    words=tuple(dictionary)
    if any(not isinstance(word,str)or not word for word in words):raise ValueError('nonempty string dictionary entries required')
    trie={};terminal=object()
    for word in set(words):
        node=trie
        for char in word:node=node.setdefault(char,{})
        node[terminal]=True
    parent=[None]*(len(text)+1);parent[0]=0
    for i in range(len(text)):
        if parent[i]is None:continue
        node=trie
        for j in range(i,len(text)):
            node=node.get(text[j])
            if node is None:break
            if terminal in node and parent[j+1]is None:parent[j+1]=i
    if parent[-1]is None:return None
    parts=[];end=len(text)
    while end:
        start=parent[end];parts.append(text[start:end]);end=start
    return tuple(reversed(parts))


if __name__=='__main__':
    assert target_sum([1]*5,3)==5
    assert target_sum([0,0,1],1)==4
    assert partition_equal([1,5,11,5])
    assert lis([3,4,5,1,2]).values==(3,4,5)
    assert edit_distance('horse','ros')==3
    assert unique_paths(3,3)==6
    assert max_subarray([-4,-2,-7]).total==-2
    assert word_break('leetcode',['leet','code'])==('leet','code')
    print('Eight DP-pattern main assertions passed')
