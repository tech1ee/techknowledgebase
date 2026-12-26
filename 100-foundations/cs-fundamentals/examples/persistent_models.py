"""Immutable path-copied balanced array trees; explicit retained roots."""
from dataclasses import dataclass
from bisect import bisect_left
@dataclass(frozen=True,eq=False)
class Node:
    aggregate:object
    left:object=None
    right:object=None
class PersistentTree:
    def __init__(self,values,identity,combine):
        values=tuple(values);self.n=len(values);self.identity=identity;self.combine=combine
        def build(l,r):
            if l==r:return None
            if r-l==1:return Node(values[l])
            m=l+(r-l)//2;a=build(l,m);b=build(m,r);return Node(combine(a.aggregate,b.aggregate),a,b)
        self._roots=[build(0,self.n)];self._alive=[True]
    def root(self,version):
        if type(version)is not int or not 0<=version<len(self._roots) or not self._alive[version]:raise ValueError('unavailable version')
        return self._roots[version]
    def release(self,version):
        self.root(version);self._alive[version]=False;self._roots[version]=None
    def _point(self,index):
        if type(index)is not int or not 0<=index<self.n:raise ValueError('invalid point')
    def get(self,version,index):
        node=self.root(version);self._point(index);l,r=0,self.n
        while r-l>1:
            m=l+(r-l)//2
            if index<m:node=node.left;r=m
            else:node=node.right;l=m
        return node.aggregate
    def set(self,version,index,value):
        root=self.root(version);self._point(index)
        def change(node,l,r):
            if r-l==1:return Node(value)
            m=l+(r-l)//2
            a,b=(change(node.left,l,m),node.right)if index<m else(node.left,change(node.right,m,r))
            return Node(self.combine(a.aggregate,b.aggregate),a,b)
        self._roots.append(change(root,0,self.n));self._alive.append(True);return len(self._roots)-1
    def fold(self,version,left,right):
        root=self.root(version)
        if type(left)is not int or type(right)is not int or not 0<=left<=right<=self.n:raise ValueError('invalid range')
        def query(node,l,r):
            if left>=r or right<=l:return self.identity
            if left<=l and r<=right:return node.aggregate
            m=l+(r-l)//2;return self.combine(query(node.left,l,m),query(node.right,m,r))
        return self.identity if left==right else query(root,0,self.n)
    def to_list(self,version):
        root=self.root(version);result=[];stack=[]if root is None else[root]
        while stack:
            node=stack.pop()
            if node.left is None:result.append(node.aggregate)
            else:stack.extend([node.right,node.left])
        return result
class UndoArray:
    def __init__(self,values):
        self._tree=PersistentTree(values,None,lambda a,b:a if a is not None else b);self.history=[0];self.cursor=0
    def values(self):return self._tree.to_list(self.history[self.cursor])
    def set(self,index,value):
        version=self._tree.set(self.history[self.cursor],index,value)
        for old in self.history[self.cursor+1:]:self._tree.release(old)
        del self.history[self.cursor+1:];self.history.append(version);self.cursor+=1
    def undo(self):
        if self.cursor==0:return False
        self.cursor-=1;return True
    def redo(self):
        if self.cursor+1==len(self.history):return False
        self.cursor+=1;return True
class KthSmallest:
    def __init__(self,values):
        self.n=len(values);self.sorted=sorted(set(values));self.tree=PersistentTree([0]*len(self.sorted),0,lambda a,b:a+b);self.versions=[0]
        for value in values:
            index=bisect_left(self.sorted,value);v=self.versions[-1];self.versions.append(self.tree.set(v,index,self.tree.get(v,index)+1))
    def query(self,left,right,rank):
        if any(type(x)is not int for x in (left,right,rank)) or not 0<=left<right<=self.n or not 1<=rank<=right-left:raise ValueError('invalid query/rank')
        a=self.tree.root(self.versions[left]);b=self.tree.root(self.versions[right]);l,r=0,len(self.sorted)
        while r-l>1:
            m=l+(r-l)//2;count=b.left.aggregate-a.left.aggregate
            if rank<=count:a=a.left;b=b.left;r=m
            else:rank-=count;a=a.right;b=b.right;l=m
        return self.sorted[l]
class Persistent2DSum:
    def __init__(self,matrix):
        self.n=len(matrix);self.m=len(matrix[0])if self.n else 0
        if any(len(row)!=self.m for row in matrix):raise ValueError('ragged matrix')
        self.tree=PersistentTree([0]*self.n,0,lambda a,b:a+b);self.columns=[0]
        for j in range(self.m):
            version=self.columns[-1]
            for i in range(self.n):version=self.tree.set(version,i,self.tree.get(version,i)+matrix[i][j])
            self.columns.append(version)
    def query(self,top,left,bottom,right):
        if any(type(x)is not int for x in (top,left,bottom,right))or not 0<=top<=bottom<=self.n or not 0<=left<=right<=self.m:raise ValueError('invalid rectangle')
        return self.tree.fold(self.columns[right],top,bottom)-self.tree.fold(self.columns[left],top,bottom)
if __name__=='__main__':
    t=PersistentTree([1,2,3,4],0,lambda a,b:a+b);v=t.set(0,1,9);b=t.set(0,3,-4)
    assert t.fold(0,0,4)==10
    assert t.fold(v,0,4)==17
    assert t.fold(b,0,4)==2
    assert KthSmallest([3,1,4,1,5]).query(1,4,2)==1
    assert Persistent2DSum([[1,2,3],[4,5,6],[7,8,9]]).query(0,1,3,3)==33
    u=UndoArray([0]);u.set(0,1);u.set(0,2);u.undo();u.set(0,9)
    assert u.values()==[9] and not u.redo()
    print('6 persistent-model assertions passed')
