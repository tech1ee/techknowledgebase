"""Static range folds with explicit query algebra and half-open endpoints."""
from math import gcd

def bounds(n,left,right):
    if type(left) is not int or type(right) is not int or not 0 <= left < right <= n:
        raise ValueError('require a nonempty half-open range inside the snapshot')

class SparseTable:
    def __init__(self,values,combine):
        self.values=tuple(values);self.combine=combine;self.rows=[]
        if self.values:self.rows.append(list(self.values))
        width=2
        while width<=len(self.values):
            previous=self.rows[-1];half=width//2
            self.rows.append([combine(previous[i],previous[i+half])for i in range(len(self.values)-width+1)])
            width*=2
    def overlap(self,left,right):
        """Requires associative, idempotent combine on all reachable summaries."""
        bounds(len(self.values),left,right);k=(right-left).bit_length()-1
        return self.combine(self.rows[k][left],self.rows[k][right-(1<<k)])
    def ordered(self,left,right):
        """Associative combine; preserve left-to-right order without identity."""
        bounds(len(self.values),left,right);k=(right-left).bit_length()-1
        result=self.rows[k][left];left+=1<<k
        while left<right:
            k=(right-left).bit_length()-1
            result=self.combine(result,self.rows[k][left]);left+=1<<k
        return result

class DisjointSparseTable:
    def __init__(self,values,combine):
        self.values=tuple(values);self.combine=combine;self.rows=[];n=len(self.values)
        for k in range((n-1).bit_length() if n else 0):
            row=list(self.values);half=1<<k
            for start in range(0,n,2*half):
                middle=min(start+half,n);end=min(start+2*half,n)
                for i in range(middle-2,start-1,-1):row[i]=combine(self.values[i],row[i+1])
                for i in range(middle+1,end):row[i]=combine(row[i-1],self.values[i])
            self.rows.append(row)
    def query(self,left,right):
        bounds(len(self.values),left,right)
        if right-left==1:return self.values[left]
        k=(left^(right-1)).bit_length()-1
        return self.combine(self.rows[k][left],self.rows[k][right-1])

class Min2D:
    def __init__(self,matrix):
        self.matrix=tuple(tuple(row)for row in matrix);self.n=len(matrix)
        self.m=len(matrix[0])if self.n else 0
        if any(len(row)!=self.m for row in matrix):raise ValueError('ragged matrix')
        self.rows={}
        for x in range(self.n.bit_length()):
            for y in range(self.m.bit_length()):
                h,w=1<<x,1<<y
                if x==y==0:grid=[list(row)for row in self.matrix]
                elif y:
                    old=self.rows[x,y-1];grid=[[min(old[i][j],old[i][j+w//2])for j in range(self.m-w+1)]for i in range(self.n-h+1)]
                else:
                    old=self.rows[x-1,0];grid=[[min(old[i][j],old[i+h//2][j])for j in range(self.m)]for i in range(self.n-h+1)]
                self.rows[x,y]=grid
    def query(self,top,left,bottom,right):
        bounds(self.n,top,bottom);bounds(self.m,left,right)
        x=(bottom-top).bit_length()-1;y=(right-left).bit_length()-1;grid=self.rows[x,y]
        return min(grid[top][left],grid[bottom-(1<<x)][left],grid[top][right-(1<<y)],grid[bottom-(1<<x)][right-(1<<y)])

class LCA:
    def __init__(self,parents):
        self.parents=tuple(parents);n=len(parents)
        if any(type(p)is not int for p in parents):raise ValueError("integer parent indices required")
        roots=[i for i,p in enumerate(parents)if p==-1]
        if not n or len(roots)!=1:raise ValueError('exactly one root required')
        children=[[]for _ in parents]
        for i,p in enumerate(parents):
            if p!=-1:
                if type(p)is not int or not 0<=p<n or p==i:raise ValueError('invalid parent')
                children[p].append(i)
        self.first=[-1]*n;self.euler=[];self.depth=[];stack=[(roots[0],0,0)]
        def emit(v,d):
            if self.first[v]<0:self.first[v]=len(self.euler)
            self.euler.append(v);self.depth.append(d)
        emit(roots[0],0)
        while stack:
            v,d,i=stack[-1]
            if i<len(children[v]):
                u=children[v][i];stack[-1]=(v,d,i+1);emit(u,d+1);stack.append((u,d+1,0))
            else:
                stack.pop()
                if stack:emit(stack[-1][0],stack[-1][1])
        if any(i<0 for i in self.first):raise ValueError('disconnected or cyclic parent relation')
        self.rmq=SparseTable(range(len(self.euler)),lambda a,b:a if (self.depth[a],a)<=(self.depth[b],b)else b)
    def query(self,u,v):
        if type(u)is not int or type(v)is not int or not 0<=u<len(self.first) or not 0<=v<len(self.first):raise ValueError('invalid vertex')
        a,b=sorted((self.first[u],self.first[v]));return self.euler[self.rmq.overlap(a,b+1)]

def sliding_max(values,width):
    if type(width)is not int or not 1<=width<=len(values):raise ValueError('invalid window width')
    table=SparseTable(values,max);return [table.overlap(i,i+width)for i in range(len(values)-width+1)]

if __name__=='__main__':
    assert SparseTable([3,1,4,1,5],min).overlap(2,5)==1
    assert SparseTable([1,2,3],lambda a,b:a+b).ordered(0,3)==6
    assert DisjointSparseTable(list('abcdef'),lambda a,b:a+b).query(1,5)=='bcde'
    assert Min2D([[3,1],[4,2]]).query(0,0,2,2)==1
    assert LCA([-1,0,0,1]).query(3,2)==0
    assert sliding_max([1,3,-1,-3,5,3,6,7],3)==[3,3,5,5,6,7]
    print('6 sparse-model assertions passed')
