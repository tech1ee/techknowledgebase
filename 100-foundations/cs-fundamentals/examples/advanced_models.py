"""Exact A* reopening, directed layer search and iterative graph decompositions."""
from dataclasses import dataclass
from heapq import heappop,heappush
from graph_models import Graph

@dataclass(frozen=True)
class Route:
    cost:int
    vertices:tuple
    edge_ids:tuple
    expansions:int=0
    reopens:int=0

def _route(source,target,parent,cost,expansions=0,reopens=0):
    vertices=[target];ids=[];v=target
    while v!=source:
        u,i=parent[v];ids.append(i);vertices.append(u);v=u
    return Route(cost,tuple(reversed(vertices)),tuple(reversed(ids)),expansions,reopens)

def astar(g,source,target,heuristic=None,*,require_consistent=False):
    """Admissible static nonnegative integer h, with h[target]=0, is a precondition.
    Numeric validity is checked; arbitrary admissibility is not inferred.
    Strictly better g reopens a previously expanded vertex.
    """
    g.vertex(source);g.vertex(target)
    if type(require_consistent)is not bool:raise ValueError('Boolean consistency policy required')
    if any(w<0 for _,_,w in g.edges):raise ValueError('nonnegative edge costs required')
    h=tuple(0 if heuristic is None else heuristic(v,target)for v in range(g.size))
    if any(type(x)is not int or x<0 for x in h)or h[target]!=0:raise ValueError('nonnegative integer h and zero goal required')
    if require_consistent and any(h[u]>a.weight+h[a.to]for u,row in enumerate(g.adj)for a in row):raise ValueError('inconsistent heuristic')
    best=[None]*g.size;best[source]=0;parent={};queue=[(h[source],0,source)]
    expanded=set();expansions=0;reopens=0
    while queue:
        _,cost,u=heappop(queue)
        if cost!=best[u]:continue
        if u==target:return _route(source,target,parent,cost,expansions,reopens)
        if u in expanded:reopens+=1
        expanded.add(u);expansions+=1
        for a in g.adj[u]:
            candidate=cost+a.weight
            if best[a.to]is None or candidate<best[a.to]:
                best[a.to]=candidate;parent[a.to]=(u,a.edge_id)
                heappush(queue,(candidate+h[a.to],candidate,a.to))
    return None

def bidirectional_bfs(g,source,target):
    """Unit-weight directed/undirected paths; expand one complete smaller layer."""
    g.vertex(source);g.vertex(target)
    if any(w!=1 for _,_,w in g.edges):raise ValueError('unit-weight edges required')
    if source==target:return Route(0,(source,),())
    reverse=[[]for _ in range(g.size)]
    for u,row in enumerate(g.adj):
        for a in row:reverse[a.to].append((u,a.edge_id))
    forward=[source];backward=[target];df={source:0};db={target:0};pf={};pb={};expansions=0
    while forward and backward:
        use_forward=len(forward)<=len(backward)
        layer=forward if use_forward else backward;dist=df if use_forward else db;other=db if use_forward else df
        following=[];candidates=[]
        for u in layer:
            expansions+=1
            neighbors=((a.to,a.edge_id)for a in g.adj[u])if use_forward else iter(reverse[u])
            for v,i in neighbors:
                if v not in dist:
                    dist[v]=dist[u]+1;following.append(v)
                    (pf if use_forward else pb)[v]=(u,i)
                if v in other:candidates.append((dist[v]+other[v],v))
        if candidates:
            cost,meeting=min(candidates);first=_route(source,meeting,pf,df[meeting]);vertices=list(first.vertices);ids=list(first.edge_ids);v=meeting
            while v!=target:
                v,i=pb[v];vertices.append(v);ids.append(i)
            return Route(cost,tuple(vertices),tuple(ids),expansions)
        if use_forward:forward=following
        else:backward=following
    return None

@dataclass(frozen=True)
class Components:
    groups:tuple
    labels:tuple
    condensation_edges:tuple

def strongly_connected(g):
    """Kosaraju: true DFS exit order in G, then traversal in G transpose."""
    if not g.directed:raise ValueError('directed graph required')
    seen=set();finish=[]
    for start in range(g.size):
        if start in seen:continue
        seen.add(start);stack=[(start,iter(g.adj[start]))]
        while stack:
            u,arcs=stack[-1];a=next(arcs,None)
            if a is None:finish.append(u);stack.pop()
            elif a.to not in seen:seen.add(a.to);stack.append((a.to,iter(g.adj[a.to])))
    reverse=[[]for _ in range(g.size)]
    for u,row in enumerate(g.adj):
        for a in row:reverse[a.to].append(u)
    labels=[-1]*g.size;groups=[]
    for start in reversed(finish):
        if labels[start]>=0:continue
        index=len(groups);labels[start]=index;stack=[start];group=[]
        while stack:
            u=stack.pop();group.append(u)
            for v in reverse[u]:
                if labels[v]<0:labels[v]=index;stack.append(v)
        groups.append(frozenset(group))
    # This pass orientation assigns IDs in condensation topological order.
    condensation=tuple(sorted({(labels[u],labels[v])for u,v,_ in g.edges if labels[u]!=labels[v]}))
    return Components(tuple(groups),tuple(labels),condensation)

@dataclass(frozen=True)
class Separators:
    bridges:tuple
    articulation:frozenset

def separators(g):
    """Undirected iterative DFS, skipping parent edge identity, not parent vertex."""
    if g.directed:raise ValueError('undirected graph required')
    tin=[-1]*g.size;low=[0]*g.size;parent=[-1]*g.size;parent_edge=[-1]*g.size;children=[0]*g.size
    clock=0;bridges=[];cut=set()
    for root in range(g.size):
        if tin[root]>=0:continue
        tin[root]=low[root]=clock;clock+=1;stack=[(root,iter(g.adj[root]))]
        while stack:
            u,arcs=stack[-1];a=next(arcs,None)
            if a is None:
                stack.pop();p=parent[u]
                if p<0:
                    if children[u]>1:cut.add(u)
                else:
                    low[p]=min(low[p],low[u])
                    if low[u]>tin[p]:bridges.append(parent_edge[u])
                    if parent[p]>=0 and low[u]>=tin[p]:cut.add(p)
            elif a.edge_id!=parent_edge[u]:
                v=a.to
                if tin[v]<0:
                    parent[v]=u;parent_edge[v]=a.edge_id;children[u]+=1;tin[v]=low[v]=clock;clock+=1
                    stack.append((v,iter(g.adj[v])))
                else:low[u]=min(low[u],tin[v])
    return Separators(tuple(sorted(bridges)),frozenset(cut))

def two_sat(variables,clauses):
    """Literals are signed 1-based variable IDs. Return Boolean tuple or None."""
    if type(variables)is not int or variables<0:raise ValueError('nonnegative variable count required')
    def node(literal):
        if type(literal)is not int or literal==0 or abs(literal)>variables:raise ValueError('invalid signed literal')
        return 2*(abs(literal)-1)+(literal<0)
    edges=[]
    for clause in clauses:
        if len(clause)!=2:raise ValueError('two literals required')
        a,b=map(node,clause);edges.extend(((a^1,b),(b^1,a)))
    result=strongly_connected(Graph(2*variables,edges,directed=True));labels=result.labels
    if any(labels[2*v]==labels[2*v+1]for v in range(variables)):return None
    return tuple(labels[2*v]>labels[2*v+1]for v in range(variables))

if __name__=='__main__':
    g=Graph(4,[(0,1,3),(0,2,1),(2,1,1),(1,3,2)],directed=True)
    r=astar(g,0,3,lambda v,t:(4,0,3,0)[v])
    assert r.cost==4 and r.reopens==1
    assert astar(g,0,3).cost==4
    assert bidirectional_bfs(Graph(3,[(0,1),(1,2)],directed=True),0,2).vertices==(0,1,2)
    assert strongly_connected(Graph(3,[(0,1),(1,0),(1,2)],directed=True)).groups==(frozenset({0,1}),frozenset({2}))
    assert separators(Graph(3,[(0,1),(0,1),(1,2)])).bridges==(2,)
    assert two_sat(1,[(1,1),(-1,-1)])is None
    print('6 advanced graph assertions passed')
