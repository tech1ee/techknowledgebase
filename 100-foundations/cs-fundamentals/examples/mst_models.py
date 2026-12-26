"""Exact undirected minimum spanning forests and complete replacement queries."""
from dataclasses import dataclass
from heapq import heappop,heappush
from graph_models import Graph

class DisjointSet:
    def __init__(self,n):
        if type(n)is not int or n<0:raise ValueError('nonnegative integer size required')
        self.parent=list(range(n));self.size=[1]*n;self.components=n
    def find(self,x):
        if type(x)is not int or not 0<=x<len(self.parent):raise ValueError('invalid vertex')
        root=x
        while self.parent[root]!=root:root=self.parent[root]
        while self.parent[x]!=x:
            nxt=self.parent[x];self.parent[x]=root;x=nxt
        return root
    def union(self,u,v):
        u=self.find(u);v=self.find(v)
        if u==v:return False
        if self.size[u]<self.size[v]:u,v=v,u
        self.parent[v]=u;self.size[u]+=self.size[v];self.components-=1
        return True

@dataclass(frozen=True)
class Forest:
    vertices:int
    weight:int
    edge_ids:tuple
    components:int
    @property
    def is_tree(self):return self.vertices>0 and self.components==1

@dataclass(frozen=True)
class Replacement:
    weight:int
    add_id:int
    remove_id:int

@dataclass(frozen=True)
class Alternatives:
    tree:Forest
    different:Replacement|None
    strict:Replacement|None


def _undirected(g):
    if g.directed:raise ValueError('undirected graph required')
def _forest(g,ids,components):
    return Forest(g.size,sum(g.edges[i][2]for i in ids),tuple(ids),components)
def kruskal(g):
    _undirected(g);dsu=DisjointSet(g.size);chosen=[]
    for i in sorted(range(len(g.edges)),key=lambda i:(g.edges[i][2],i)):
        u,v,_=g.edges[i]
        if dsu.union(u,v):chosen.append(i)
    return _forest(g,chosen,dsu.components)

def minimum_tree(g):
    result=kruskal(g)
    return result if result.is_tree else None

def prim_lazy(g):
    _undirected(g);seen=[False]*g.size;chosen=[];components=0
    for start in range(g.size):
        if seen[start]:continue
        components+=1;seen[start]=True;queue=[]
        for a in g.adj[start]:
            if not seen[a.to]:heappush(queue,(a.weight,a.edge_id,a.to))
        while queue:
            _,edge_id,u=heappop(queue)
            if seen[u]:continue
            seen[u]=True;chosen.append(edge_id)
            for a in g.adj[u]:
                if not seen[a.to]:heappush(queue,(a.weight,a.edge_id,a.to))
    return _forest(g,chosen,components)

def prim_dense(g):
    _undirected(g);n=g.size;matrix=[[None]*n for _ in range(n)]
    for i,(u,v,w)in enumerate(g.edges):
        if u==v:continue
        candidate=(w,i)
        if matrix[u][v]is None or candidate<matrix[u][v]:matrix[u][v]=matrix[v][u]=candidate
    seen=[False]*n;best=[None]*n;chosen=[];components=0
    for _ in range(n):
        candidates=[v for v in range(n)if not seen[v]and best[v]is not None]
        if candidates:
            u=min(candidates,key=lambda v:(best[v],v));chosen.append(best[u][1])
        else:
            u=next(v for v in range(n)if not seen[v]);components+=1
        seen[u]=True
        for v in range(n):
            candidate=matrix[u][v]
            if not seen[v]and candidate is not None and(best[v]is None or candidate<best[v]):best[v]=candidate
    return _forest(g,chosen,components)

def boruvka(g):
    _undirected(g);dsu=DisjointSet(g.size);chosen=[]
    while True:
        cheapest={}
        for i,(u,v,w)in enumerate(g.edges):
            a=dsu.find(u);b=dsu.find(v)
            if a==b:continue
            for root in (a,b):
                old=cheapest.get(root)
                if old is None or (w,i)<(g.edges[old][2],old):cheapest[root]=i
        merged=0
        for i in cheapest.values():
            u,v,_=g.edges[i]
            if dsu.union(u,v):chosen.append(i);merged+=1
        if merged==0:break
    return _forest(g,chosen,dsu.components)


def top_two(values):
    by_weight={}
    for weight,edge_id in values:
        by_weight[weight]=min(edge_id,by_weight.get(weight,edge_id))
    return tuple((w,by_weight[w])for w in sorted(by_weight,reverse=True)[:2])

class PathTopTwo:
    """Binary lifting with two largest DISTINCT weights; absence is an empty tuple."""
    def __init__(self,g,tree):
        _undirected(g)
        if not tree.is_tree or tree.vertices!=g.size:raise ValueError('connected nonempty tree required')
        ids=tree.edge_ids
        if len(ids)!=g.size-1 or len(set(ids))!=len(ids):raise ValueError('invalid tree edge IDs')
        dsu=DisjointSet(g.size);rows=[[]for _ in range(g.size)]
        for i in ids:
            if type(i)is not int or not 0<=i<len(g.edges):raise ValueError('invalid edge ID')
            u,v,w=g.edges[i]
            if not dsu.union(u,v):raise ValueError('tree contains a cycle')
            rows[u].append((v,w,i));rows[v].append((u,w,i))
        if dsu.components!=1:raise ValueError('tree disconnected')
        self.n=g.size;self.levels=max(1,g.size.bit_length());self.depth=[-1]*g.size
        self.up=[[0]*g.size for _ in range(self.levels)]
        self.best=[[()for _ in range(g.size)]for _ in range(self.levels)]
        self.depth[0]=0;stack=[0]
        while stack:
            u=stack.pop()
            for v,w,i in rows[u]:
                if self.depth[v]!=-1:continue
                self.depth[v]=self.depth[u]+1;self.up[0][v]=u;self.best[0][v]=((w,i),);stack.append(v)
        for k in range(1,self.levels):
            for v in range(g.size):
                p=self.up[k-1][v];self.up[k][v]=self.up[k-1][p]
                self.best[k][v]=top_two(self.best[k-1][v]+self.best[k-1][p])
    def query(self,u,v):
        if any(type(x)is not int or not 0<=x<self.n for x in(u,v)):raise ValueError('invalid vertex')
        result=()
        if self.depth[u]<self.depth[v]:u,v=v,u
        difference=self.depth[u]-self.depth[v]
        for k in range(self.levels):
            if difference>>k&1:result=top_two(result+self.best[k][u]);u=self.up[k][u]
        if u==v:return result
        for k in range(self.levels-1,-1,-1):
            if self.up[k][u]!=self.up[k][v]:
                result=top_two(result+self.best[k][u]+self.best[k][v]);u=self.up[k][u];v=self.up[k][v]
        return top_two(result+self.best[0][u]+self.best[0][v])


def alternatives(g):
    tree=kruskal(g)
    if not tree.is_tree:raise ValueError('connected nonempty graph required')
    index=PathTopTwo(g,tree);selected=set(tree.edge_ids);different=None;strict=None
    def better(old,new):return new if old is None or(new.weight,new.add_id,new.remove_id)<(old.weight,old.add_id,old.remove_id)else old
    for i,(u,v,w)in enumerate(g.edges):
        if i in selected or u==v:continue
        path=index.query(u,v)
        maximum,remove=path[0]
        assert w>=maximum
        candidate=Replacement(tree.weight+w-maximum,i,remove);different=better(different,candidate)
        lower=next(((weight,j)for weight,j in path if weight<w),None)
        if lower is not None:strict=better(strict,Replacement(tree.weight+w-lower[0],i,lower[1]))
    return Alternatives(tree,different,strict)

if __name__=='__main__':
    g=Graph(3,[(0,1,1),(1,2,2),(0,2,2)])
    assert kruskal(g).weight==3
    assert prim_lazy(g).weight==prim_dense(g).weight==boruvka(g).weight==3
    assert alternatives(g).different.weight==3
    assert alternatives(g).strict.weight==4
    assert minimum_tree(Graph(3,[(1,2)]))is None
    assert kruskal(Graph(0)).components==0
    print('6 MST-model assertions passed')
