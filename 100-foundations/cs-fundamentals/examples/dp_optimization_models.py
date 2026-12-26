"""Exact DP acceleration; optimization hypotheses remain part of each contract."""
from bisect import bisect_left
from collections import deque
from dataclasses import dataclass


def integer(x):
    if type(x)is not int:raise ValueError('integer required')
    return x


def nonnegative(x):
    integer(x)
    if x<0:raise ValueError('nonnegative integer required')
    return x


def modulus_value(modulus):
    if modulus is not None and (type(modulus)is not int or modulus<=0):raise ValueError('positive modulus required')
    return modulus


@dataclass(frozen=True)
class Line:
    slope:int
    intercept:int
    def __post_init__(self):integer(self.slope);integer(self.intercept)
    def at(self,x):return self.slope*x+self.intercept


class MonotoneHull:
    """Minimum values: nonincreasing input slopes and nondecreasing queries."""
    def __init__(self):self.lines=deque();self.last_slope=None;self.last_x=None
    def add(self,slope,intercept):
        line=Line(slope,intercept)
        if self.last_slope is not None and slope>self.last_slope:raise ValueError('slopes must not increase')
        self.last_slope=slope
        q=self.lines
        if q and q[-1].slope==slope:
            if q[-1].intercept<=intercept:return
            q.pop()
        while len(q)>=2:
            a,b=q[-2],q[-1]
            if (b.intercept-a.intercept)*(b.slope-line.slope)<(line.intercept-b.intercept)*(a.slope-b.slope):break
            q.pop()
        q.append(line)
    def query(self,x):
        integer(x)
        if self.last_x is not None and x<self.last_x:raise ValueError('queries must not decrease')
        self.last_x=x
        q=self.lines
        while len(q)>=2 and q[0].at(x)>=q[1].at(x):q.popleft()
        return q[0].at(x)if q else None


class LiChao:
    """Arbitrary line/query order on a fixed nonempty discrete integer domain."""
    class Node:
        def __init__(self,line):self.line=line;self.left=None;self.right=None
    def __init__(self,coordinates):
        coordinates=tuple(integer(x)for x in coordinates)
        self.x=tuple(sorted(set(coordinates)))
        if not self.x:raise ValueError('nonempty query domain required')
        self.root=None
    def add(self,slope,intercept):
        line=Line(slope,intercept)
        def insert(node,line,l,r):
            if node is None:return self.Node(line)
            mid=(l+r)//2
            left=line.at(self.x[l])<node.line.at(self.x[l])
            middle=line.at(self.x[mid])<node.line.at(self.x[mid])
            if middle:node.line,line=line,node.line
            if l==r:return node
            if left!=middle:node.left=insert(node.left,line,l,mid)
            else:node.right=insert(node.right,line,mid+1,r)
            return node
        self.root=insert(self.root,line,0,len(self.x)-1)
    def query(self,x):
        integer(x);index=bisect_left(self.x,x)
        if index==len(self.x)or self.x[index]!=x:raise ValueError('query is outside registered coordinates')
        node=self.root;l,r=0,len(self.x)-1;best=None
        while node is not None:
            value=node.line.at(x);best=value if best is None else min(best,value)
            mid=(l+r)//2
            if l==r:break
            if index<=mid:node=node.left;r=mid
            else:node=node.right;l=mid+1
        return best


def affine_dp(a,b):
    a=tuple(integer(x)for x in a);b=tuple(integer(x)for x in b)
    if len(a)!=len(b):raise ValueError('equal state arrays required')
    if len(a)<2:return (0,)*len(a)
    tree=LiChao(a[1:]);tree.add(b[0],0);answer=[0]
    for i in range(1,len(a)):
        value=tree.query(a[i]);answer.append(value);tree.add(b[i],value)
    return tuple(answer)


def quadratic_dp(xs,penalty):
    xs=tuple(integer(x)for x in xs);integer(penalty)
    if any(a>b for a,b in zip(xs,xs[1:])):raise ValueError('nondecreasing positions required')
    if not xs:return ()
    hull=MonotoneHull();hull.add(-2*xs[0],xs[0]**2);answer=[0]
    for x in xs[1:]:
        value=x*x+penalty+hull.query(x)
        answer.append(value);hull.add(-2*x,value+x*x)
    return tuple(answer)


@dataclass(frozen=True)
class Partition:
    cost:int
    cuts:tuple
    evaluations:int


def partition(n,groups,cost,*,monotone=False):
    """Exactly groups nonempty [left,right) pieces.

    monotone=True requires a proved nondecreasing LEFTMOST argmin in each row;
    the function does not infer or certify that hypothesis from samples.
    """
    nonnegative(n);nonnegative(groups)
    if groups>n or (groups==0 and n):return None
    if not n:return Partition(0,(0,),0)
    previous=[None]*(n+1);previous[0]=0;parents=[];evaluations=0
    for g in range(1,groups+1):
        current=[None]*(n+1);opt=[None]*(n+1)
        def solve(l,r,lo,hi):
            nonlocal evaluations
            if l>r:return
            mid=(l+r)//2;best=None;chosen=None
            for k in range(max(g-1,lo),min(mid-1,hi)+1):
                if previous[k]is None:continue
                value=previous[k]+integer(cost(k,mid));evaluations+=1
                if best is None or value<best:best,chosen=value,k
            if chosen is None:raise ValueError('no legal finite predecessor')
            current[mid]=best;opt[mid]=chosen
            solve(l,mid-1,lo,chosen);solve(mid+1,r,chosen,hi)
        if monotone:solve(g,n,g-1,n-1)
        else:
            for r in range(g,n+1):
                for k in range(g-1,r):
                    if previous[k]is None:continue
                    value=previous[k]+integer(cost(k,r));evaluations+=1
                    if current[r]is None or value<current[r]:current[r],opt[r]=value,k
        previous=current;parents.append(opt)
    cuts=[n];end=n
    for g in range(groups-1,-1,-1):end=parents[g][end];cuts.append(end)
    return Partition(previous[n],tuple(reversed(cuts)),evaluations)


def partition_squared(values,groups,*,fast=True):
    values=tuple(nonnegative(x)for x in values);prefix=[0]
    for x in values:prefix.append(prefix[-1]+x)
    return partition(len(values),groups,lambda l,r:(prefix[r]-prefix[l])**2,monotone=fast)


@dataclass(frozen=True)
class Merge:
    cost:int
    splits:tuple
    evaluations:int


def adjacent_merge(weights,*,fast=True):
    weights=tuple(nonnegative(x)for x in weights);n=len(weights)
    if not n:return Merge(0,(),0)
    prefix=[0]
    for x in weights:prefix.append(prefix[-1]+x)
    dp=[[0]*(n+1)for _ in range(n)];opt=[[0]*(n+1)for _ in range(n)];evaluations=0
    for i in range(n):opt[i][i+1]=i+1
    for size in range(2,n+1):
        for i in range(n-size+1):
            j=i+size;lo=max(i+1,opt[i][j-1])if fast else i+1
            hi=min(j-1,opt[i+1][j])if fast else j-1
            best=None
            for k in range(lo,hi+1):
                candidate=dp[i][k]+dp[k][j]+prefix[j]-prefix[i];evaluations+=1
                if best is None or candidate<best:best=candidate;opt[i][j]=k
            assert best is not None
            dp[i][j]=best
    splits=[];stack=[(0,n,False)]
    while stack:
        i,j,finish=stack.pop()
        if j-i<2:continue
        k=opt[i][j]
        if finish:splits.append((i,k,j))
        else:stack.extend(((i,j,True),(k,j,False),(i,k,False)))
    return Merge(dp[0][n],tuple(splits),evaluations)


def mask_array(values):
    values=tuple(integer(x)for x in values);size=len(values)
    if not size or size&(size-1):raise ValueError('nonzero power-of-two length required')
    return values


def zeta(values,*,supersets=False,inverse=False,modulus=None):
    values=mask_array(values);modulus_value(modulus)
    out=[x%modulus if modulus is not None else x for x in values]
    for bit in range(len(values).bit_length()-1):
        flag=1<<bit
        for mask in range(len(values)):
            if bool(mask&flag)!=supersets:
                source=mask|flag if supersets else mask^flag
                out[mask]+=(-1 if inverse else 1)*out[source]
                if modulus is not None:out[mask]%=modulus
    return tuple(out)


def subset_fold(values,operation):
    out=list(mask_array(values))
    for bit in range(len(out).bit_length()-1):
        for mask in range(len(out)):
            if mask&(1<<bit):out[mask]=operation(out[mask],out[mask^(1<<bit)])
    return tuple(out)


def square(matrix):
    matrix=tuple(tuple(integer(x)for x in row)for row in matrix)
    if any(len(row)!=len(matrix)for row in matrix):raise ValueError('square matrix required')
    return matrix


def matrix_multiply(a,b,modulus=None):
    a=square(a);b=square(b);modulus_value(modulus)
    if len(a)!=len(b):raise ValueError('equal matrix dimensions required')
    out=[[0]*len(a)for _ in a]
    for i in range(len(a)):
        for k in range(len(a)):
            for j in range(len(a)):
                out[i][j]+=a[i][k]*b[k][j]
                if modulus is not None:out[i][j]%=modulus
    return tuple(tuple(row)for row in out)



@dataclass(frozen=True)
class Power:
    matrix:tuple
    squarings:int
    accumulator_products:int


def matrix_power(matrix,exponent,modulus=None):
    matrix=square(matrix);nonnegative(exponent);modulus_value(modulus);size=len(matrix)
    one=1 if modulus is None else 1%modulus
    result=tuple(tuple(one if i==j else 0 for j in range(size))for i in range(size))
    base=tuple(tuple(x%modulus if modulus is not None else x for x in row)for row in matrix)
    squarings=products=0
    while exponent:
        if exponent&1:result=matrix_multiply(result,base,modulus);products+=1
        exponent//=2
        if exponent:base=matrix_multiply(base,base,modulus);squarings+=1
    return Power(result,squarings,products)


def linear_recurrence(coefficients,initial,index,modulus=None):
    coefficients=tuple(integer(x)for x in coefficients);initial=tuple(integer(x)for x in initial)
    nonnegative(index);modulus_value(modulus);k=len(coefficients)
    if not k or len(initial)!=k:raise ValueError('matching nonempty recurrence vectors required')
    if index<k:return initial[index]%modulus if modulus is not None else initial[index]
    matrix=(coefficients,)+tuple(tuple(int(j==i-1)for j in range(k))for i in range(1,k))
    power=matrix_power(matrix,index-k+1,modulus).matrix
    value=sum(power[0][i]*initial[k-1-i]for i in range(k))
    return value%modulus if modulus is not None else value


def count_walks(adjacency,length,modulus=None):
    adjacency=square(adjacency)
    if any(x<0 for row in adjacency for x in row):raise ValueError('nonnegative edge multiplicities required')
    return matrix_power(adjacency,length,modulus).matrix


if __name__=='__main__':
    hull=MonotoneHull()
    for m,b in [(10,50),(5,100),(2,200)]:hull.add(m,b)
    assert [hull.query(x)for x in (0,10,20,40)]==[50,150,200,280]
    assert quadratic_dp([0,1,3],2)==(0,3,9)
    assert partition_squared([1,2,3],2).cost==18
    assert adjacent_merge([1,2,3]).cost==9
    assert zeta([1,2,3,4])==(1,3,4,10)
    assert zeta(zeta([1,2,3,4]),inverse=True)==(1,2,3,4)
    assert linear_recurrence([1,1],[0,1],100)==354224848179261915075
    assert count_walks([[0,2],[1,0]],2)==((2,0),(0,2))
    print('Eight optimization-main assertions passed')
