"""Ordered monoid folds and exact/modular affine lazy sums on half-open ranges."""
class SegmentTree:
    def __init__(self,values,identity,combine):
        values=list(values);self.n=len(values);self.identity=identity;self.combine=combine
        self.base=1
        while self.base<self.n:self.base*=2
        self.tree=[identity]*(2*self.base)
        self.tree[self.base:self.base+self.n]=values
        for i in range(self.base-1,0,-1):self.tree[i]=combine(self.tree[2*i],self.tree[2*i+1])
    def _range(self,left,right):
        if type(left)is not int or type(right)is not int or not 0<=left<=right<=self.n:raise ValueError('invalid half-open range')
    def set(self,index,value):
        if type(index)is not int or not 0<=index<self.n:raise ValueError('invalid point index')
        i=self.base+index;self.tree[i]=value;i//=2
        while i:self.tree[i]=self.combine(self.tree[2*i],self.tree[2*i+1]);i//=2
    def prod(self,left,right):
        self._range(left,right);left+=self.base;right+=self.base
        a=b=self.identity
        while left<right:
            if left%2:a=self.combine(a,self.tree[left]);left+=1
            if right%2:right-=1;b=self.combine(self.tree[right],b)
            left//=2;right//=2
        return self.combine(a,b)
    def all(self):return self.tree[1]
    def validate(self):
        for i in range(self.base-1,0,-1):assert self.tree[i]==self.combine(self.tree[2*i],self.tree[2*i+1])
        assert all(value==self.identity for value in self.tree[self.base+self.n:])

class AffineSum:
    """Node sums include own tag; children may not. Exact Python ints or modulus.
    Summary (sum,length); tag (a,b) maps each element x to a*x+b.
    Query may push tags and mutate representation without changing logical values.
    """
    def __init__(self,values,modulus=None):
        values=list(values)
        if any(type(v)is not int for v in values):raise ValueError('integer values')
        if modulus is not None and(type(modulus)is not int or modulus<2):raise ValueError('modulus at least two')
        self.n=len(values);self.modulus=modulus;capacity=4*max(1,self.n)
        self.sums=[0]*capacity;self.tags=[(1,0)]*capacity;self.visits=0
        def build(node,start,end):
            if end-start==1:self.sums[node]=self._norm(values[start]);return
            mid=start+(end-start)//2;build(2*node,start,mid);build(2*node+1,mid,end);self._pull(node)
        if self.n:build(1,0,self.n)
    def _norm(self,value):return value if self.modulus is None else value%self.modulus
    def _pull(self,node):self.sums[node]=self._norm(self.sums[2*node]+self.sums[2*node+1])
    def _apply(self,node,length,a,b):
        self.sums[node]=self._norm(a*self.sums[node]+b*length)
        old_a,old_b=self.tags[node]
        self.tags[node]=(self._norm(a*old_a),self._norm(a*old_b+b))
    def _push(self,node,start,end):
        a,b=self.tags[node]
        if end-start>1 and(a,b)!=(1,0):
            mid=start+(end-start)//2
            self._apply(2*node,mid-start,a,b);self._apply(2*node+1,end-mid,a,b);self.tags[node]=(1,0)
    def _range(self,left,right):
        if type(left)is not int or type(right)is not int or not 0<=left<=right<=self.n:raise ValueError('invalid half-open range')
    def apply(self,left,right,a,b):
        self._range(left,right)
        if type(a)is not int or type(b)is not int:raise ValueError('integer affine parameters')
        self.visits=0
        if left==right:return
        a,b=self._norm(a),self._norm(b)
        def update(node,start,end):
            self.visits+=1
            if right<=start or end<=left:return
            if left<=start and end<=right:self._apply(node,end-start,a,b);return
            self._push(node,start,end);mid=start+(end-start)//2
            update(2*node,start,mid);update(2*node+1,mid,end);self._pull(node)
        update(1,0,self.n)
    def query(self,left,right):
        self._range(left,right);self.visits=0
        if left==right:return 0
        def visit(node,start,end):
            self.visits+=1
            if right<=start or end<=left:return 0
            if left<=start and end<=right:return self.sums[node]
            self._push(node,start,end);mid=start+(end-start)//2
            return self._norm(visit(2*node,start,mid)+visit(2*node+1,mid,end))
        return visit(1,0,self.n)
    def materialize(self):return [self.query(i,i+1)for i in range(self.n)]
    def validate(self):
        def visit(node,start,end):
            if end-start==1:return self.sums[node]
            mid=start+(end-start)//2;a,b=self.tags[node]
            child_sum=self._norm(visit(2*node,start,mid)+visit(2*node+1,mid,end))
            expected=self._norm(a*child_sum+b*(end-start));assert self.sums[node]==expected
            return self.sums[node]
        if self.n:visit(1,0,self.n)

if __name__=='__main__':
    tree=SegmentTree([1,3,5,7],0,lambda a,b:a+b)
    assert tree.prod(1,3)==8
    tree.set(1,10)
    assert tree.prod(0,4)==23
    ordered=SegmentTree(list('abcde'),'',lambda a,b:a+b)
    assert ordered.prod(1,5)=='bcde'
    lazy=AffineSum([1,2,3,4]);lazy.apply(0,4,0,0);lazy.apply(0,4,1,5)
    assert lazy.query(0,4)==20
    assert lazy.query(1,2)==5
    lazy.validate()
    print('Five segment-model main assertions passed.')
