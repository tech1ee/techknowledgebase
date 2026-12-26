"""Exact weighted distances with explicit unreachable and unbounded outcomes."""
from dataclasses import dataclass
from collections import deque
from graph_models import Graph

@dataclass(frozen=True)
class Distance:
    kind: str
    value: int | None = None
    def __post_init__(self):
        if self.kind not in ('finite','unreachable','unbounded'):
            raise ValueError('invalid distance kind')
        if (self.kind == 'finite') != (type(self.value) is int):
            raise ValueError('only finite distances carry an integer')
        if self.kind != 'finite' and self.value is not None:
            raise ValueError('nonfinite distance has no value')

UNREACHABLE = Distance('unreachable')
UNBOUNDED = Distance('unbounded')
def finite(value): return Distance('finite',value)

def _arcs(g):
    return [(u,a.to,a.weight) for u,row in enumerate(g.adj) for a in row]

def bellman_ford(g,source):
    g.vertex(source)
    distance=[None]*g.size;distance[source]=0
    edges=_arcs(g)
    for _ in range(g.size-1):
        changed=False
        for u,v,w in edges:
            if distance[u] is not None:
                candidate=distance[u]+w
                if distance[v] is None or candidate<distance[v]:
                    distance[v]=candidate;changed=True
        if not changed: break
    affected=set()
    for u,v,w in edges:
        if distance[u] is not None and (distance[v] is None or distance[u]+w<distance[v]):
            affected.add(v)
    queue=deque(affected)
    while queue:
        u=queue.popleft()
        for a in g.adj[u]:
            if a.to not in affected:
                affected.add(a.to);queue.append(a.to)
    return tuple(UNBOUNDED if v in affected else UNREACHABLE if d is None else finite(d)
                 for v,d in enumerate(distance))

def edge_budget(g,source,limit,*,exact=False):
    g.vertex(source)
    if type(limit) is not int or limit<0 or type(exact) is not bool:
        raise ValueError('nonnegative integer budget and Boolean exact required')
    previous=[None]*g.size;previous[source]=0
    edges=_arcs(g)
    for _ in range(limit):
        current=[None]*g.size if exact else previous.copy()
        for u,v,w in edges:
            if previous[u] is not None:
                candidate=previous[u]+w
                if current[v] is None or candidate<current[v]:current[v]=candidate
        previous=current
    return tuple(UNREACHABLE if d is None else finite(d) for d in previous)

def floyd_warshall(g):
    n=g.size;distance=[[None]*n for _ in range(n)]
    for v in range(n):distance[v][v]=0
    for u,v,w in _arcs(g):
        if distance[u][v] is None or w<distance[u][v]:distance[u][v]=w
    for k in range(n):
        for i in range(n):
            if distance[i][k] is None:continue
            for j in range(n):
                if distance[k][j] is None:continue
                candidate=distance[i][k]+distance[k][j]
                if distance[i][j] is None or candidate<distance[i][j]:distance[i][j]=candidate
    negative=[k for k in range(n)if distance[k][k] is not None and distance[k][k]<0]
    return tuple(tuple(UNBOUNDED if any(distance[i][k]is not None and distance[k][j]is not None for k in negative)
                       else UNREACHABLE if distance[i][j]is None else finite(distance[i][j])
                       for j in range(n))for i in range(n))

def dag_distances(g,source):
    g.vertex(source)
    if not g.directed:raise ValueError('directed acyclic graph required')
    order=g.topological()
    if order is None:raise ValueError('directed acyclic graph required')
    distance=[None]*g.size;distance[source]=0
    for u in order:
        if distance[u]is None:continue
        for a in g.adj[u]:
            candidate=distance[u]+a.weight
            if distance[a.to]is None or candidate<distance[a.to]:distance[a.to]=candidate
    return tuple(UNREACHABLE if d is None else finite(d)for d in distance)

def johnson(g):
    n=g.size;edges=_arcs(g);potential=[0]*n
    # All-zero initialization represents a virtual source with zero edges to every vertex.
    for phase in range(n):
        changed=False
        for u,v,w in edges:
            candidate=potential[u]+w
            if candidate<potential[v]:potential[v]=candidate;changed=True
        if not changed:break
        if phase==n-1:raise ValueError('Johnson requires no negative cycle anywhere')
    reweighted=[]
    for u,v,w in edges:
        value=w+potential[u]-potential[v]
        assert value>=0
        reweighted.append((u,v,value))
    snapshot=Graph(n,reweighted,directed=True)
    result=[]
    for source in range(n):
        row=snapshot.dijkstra(source)
        result.append(tuple(UNREACHABLE if d is None else finite(d-potential[source]+potential[v])for v,d in enumerate(row)))
    return tuple(result)

if __name__=='__main__':
    g=Graph(4,[(0,1,2),(1,2,-3)],directed=True)
    assert bellman_ford(g,0)==(finite(0),finite(2),finite(-1),UNREACHABLE)
    assert edge_budget(g,0,1)[2]==UNREACHABLE
    assert edge_budget(g,0,2)[2]==finite(-1)
    assert floyd_warshall(g)==johnson(g)
    assert dag_distances(g,0)==bellman_ford(g,0)
    assert bellman_ford(Graph(3,[(0,1,1),(1,1,-1),(1,2,2)],directed=True),0)==(finite(0),UNBOUNDED,UNBOUNDED)
    print('6 shortest-path assertions passed')
