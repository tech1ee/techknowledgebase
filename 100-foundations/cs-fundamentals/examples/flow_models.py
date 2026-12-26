"""Fresh exact-integer residual solves with original-edge and min-cut witnesses."""
from collections import deque
from dataclasses import dataclass

@dataclass(frozen=True)
class FlowResult:
    value:int
    flows:tuple
    source_side:frozenset
    cut_edges:tuple
    algorithm:str
    augmentations:int
    phase_levels:tuple
    cancellation_arcs:int

@dataclass(frozen=True,init=False)
class FlowNetwork:
    size:int
    edges:tuple
    def __init__(self,size,edges=()):
        if type(size)is not int or size<0:raise ValueError('nonnegative integer vertex count required')
        saved=[]
        for edge in edges:
            if len(edge)!=3:raise ValueError('edge needs from, to, capacity')
            u,v,capacity=edge
            if any(type(x)is not int or not 0<=x<size for x in(u,v)):raise ValueError('invalid vertex')
            if type(capacity)is not int or capacity<0:raise ValueError('nonnegative integer capacity required')
            saved.append((u,v,capacity))
        object.__setattr__(self,'size',size);object.__setattr__(self,'edges',tuple(saved))
    def terminals(self,source,sink):
        if any(type(x)is not int or not 0<=x<self.size for x in(source,sink)):raise ValueError('invalid terminal')
        if source==sink:raise ValueError('source and sink must differ')
    def solve(self,source,sink,algorithm='dinic'):
        self.terminals(source,sink)
        if algorithm not in ('dfs','edmonds_karp','dinic'):raise ValueError('unknown flow algorithm')
        adjacency=[[]for _ in range(self.size)];to=[];remaining=[]
        for u,v,capacity in self.edges:
            i=len(to);to.extend((v,u));remaining.extend((capacity,0));adjacency[u].append(i);adjacency[v].append(i+1)
        value=0;augmentations=0;cancellations=0;phase_levels=[]
        def restore(parent):
            result=[];v=sink
            while v!=source:
                u,i=parent[v];result.append(i);v=u
            return result[::-1]
        def bfs_path():
            parent={source:None};queue=deque([source])
            while queue:
                u=queue.popleft()
                for i in adjacency[u]:
                    v=to[i]
                    if remaining[i]>0 and v not in parent:
                        parent[v]=(u,i)
                        if v==sink:return restore(parent)
                        queue.append(v)
            return None
        def dfs_path():
            parent={source:None};stack=[(source,iter(adjacency[source]))]
            while stack:
                u,arcs=stack[-1];i=next(arcs,None)
                if i is None:stack.pop();continue
                v=to[i]
                if remaining[i]>0 and v not in parent:
                    parent[v]=(u,i)
                    if v==sink:return restore(parent)
                    stack.append((v,iter(adjacency[v])))
            return None
        def augment(path):
            nonlocal value,augmentations,cancellations
            amount=min(remaining[i]for i in path)
            for i in path:
                remaining[i]-=amount;remaining[i^1]+=amount
                if i&1:cancellations+=1
            value+=amount;augmentations+=1
        if algorithm!='dinic':
            find=dfs_path if algorithm=='dfs'else bfs_path
            while (path:=find())is not None:augment(path)
        else:
            while True:
                level=[-1]*self.size;level[source]=0;queue=deque([source])
                while queue:
                    u=queue.popleft()
                    for i in adjacency[u]:
                        if remaining[i]>0 and level[to[i]]<0:level[to[i]]=level[u]+1;queue.append(to[i])
                if level[sink]<0:break
                phase_levels.append(level[sink]);cursor=[0]*self.size
                def level_path():
                    vertices=[source];path=[]
                    while vertices:
                        u=vertices[-1]
                        if u==sink:return path
                        while cursor[u]<len(adjacency[u]):
                            i=adjacency[u][cursor[u]]
                            if remaining[i]>0 and level[to[i]]==level[u]+1:
                                path.append(i);vertices.append(to[i]);break
                            cursor[u]+=1
                        else:
                            vertices.pop()
                            if path:path.pop();cursor[vertices[-1]]+=1
                    return None
                while (path:=level_path())is not None:augment(path)
        side={source};queue=deque([source])
        while queue:
            for i in adjacency[queue.popleft()]:
                if remaining[i]>0 and to[i]not in side:side.add(to[i]);queue.append(to[i])
        cut=tuple(i for i,(u,v,_)in enumerate(self.edges)if u in side and v not in side)
        flows=tuple(capacity-remaining[2*i]for i,(_,_,capacity)in enumerate(self.edges))
        return FlowResult(value,flows,frozenset(side),cut,algorithm,augmentations,tuple(phase_levels),cancellations)


def verify(network,source,sink,result):
    """Independent feasible-flow + equal-capacity-cut certificate validation."""
    network.terminals(source,sink)
    if type(result.value)is not int or result.value<0 or len(result.flows)!=len(network.edges):raise ValueError('invalid value or flow vector')
    balance=[0]*network.size;residual=[[]for _ in range(network.size)]
    for (u,v,capacity),flow in zip(network.edges,result.flows):
        if type(flow)is not int or not 0<=flow<=capacity:raise ValueError('flow exceeds capacity')
        balance[u]+=flow;balance[v]-=flow
        if capacity-flow>0:residual[u].append(v)
        if flow>0:residual[v].append(u)
    for v in range(network.size):
        expected=result.value if v==source else -result.value if v==sink else 0
        if balance[v]!=expected:raise ValueError('flow conservation or terminal value mismatch')
    side={source};queue=[source]
    while queue:
        for v in residual[queue.pop()]:
            if v not in side:side.add(v);queue.append(v)
    if sink in side or frozenset(side)!=result.source_side:raise ValueError('incorrect residual source side')
    cut=tuple(i for i,(u,v,_)in enumerate(network.edges)if u in side and v not in side)
    if cut!=result.cut_edges or sum(network.edges[i][2]for i in cut)!=result.value:raise ValueError('cut certificate mismatch')
    return True

@dataclass(frozen=True)
class Matching:
    pairs:tuple
    left_cover:frozenset
    right_cover:frozenset
    @property
    def size(self):return len(self.pairs)

def bipartite_matching(left,right,edges,algorithm='dinic'):
    if any(type(n)is not int or n<0 for n in(left,right)):raise ValueError('nonnegative partition sizes required')
    saved=tuple(tuple(e)for e in edges)
    for pair in saved:
        if len(pair)!=2 or any(type(x)is not int for x in pair)or not(0<=pair[0]<left and 0<=pair[1]<right):raise ValueError('invalid zero-based partition endpoint')
    source=left+right;sink=source+1
    arcs=[(source,u,1)for u in range(left)]+[(left+v,sink,1)for v in range(right)]
    offset=len(arcs);arcs +=[(u,left+v,1)for u,v in saved]
    network=FlowNetwork(sink+1,arcs);result=network.solve(source,sink,algorithm);verify(network,source,sink,result)
    pairs=tuple(sorted(saved[i]for i in range(len(saved))if result.flows[offset+i]==1))
    return Matching(pairs,frozenset(u for u in range(left)if u not in result.source_side),frozenset(v for v in range(right)if left+v in result.source_side))

@dataclass(frozen=True)
class Selection:
    profit:int
    chosen:frozenset
    cut_value:int

def project_selection(profits,dependencies):
    saved=tuple(profits)
    if any(type(p)is not int for p in saved):raise ValueError('integer profits required')
    n=len(saved);source=n;sink=n+1;positive=sum(p for p in saved if p>0);penalty=positive+1
    arcs=[(source,v,p)if p>=0 else(v,sink,-p)for v,p in enumerate(saved)]
    for dependency in dependencies:
        if len(dependency)!=2 or any(type(x)is not int or not 0<=x<n for x in dependency):raise ValueError('invalid project dependency')
        u,v=dependency;arcs.append((u,v,penalty))
    network=FlowNetwork(n+2,arcs);result=network.solve(source,sink);verify(network,source,sink,result)
    return Selection(positive-result.value,frozenset(v for v in range(n)if v in result.source_side),result.value)

if __name__=='__main__':
    network=FlowNetwork(4,[(0,1,1),(1,2,1),(2,3,1),(0,2,1),(1,3,1)])
    result=network.solve(0,3,'dfs')
    assert result.value==2
    assert result.cancellation_arcs>0
    assert verify(network,0,3,result)
    assert network.solve(0,3).value==network.solve(0,3).value==2
    assert bipartite_matching(2,2,[(0,0),(0,1),(1,0)]).size==2
    assert project_selection([10,-7,2],[(0,1)]).profit==5
    print('6 flow-model assertions passed')
