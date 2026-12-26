"""Immutable finite integer-vertex multigraphs; exact integer weights."""
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush

@dataclass(frozen=True)
class Arc:
    to: int
    weight: int
    edge_id: int

@dataclass(frozen=True, init=False)
class Graph:
    size: int
    directed: bool
    edges: tuple
    adj: tuple
    def __init__(self, size, edges=(), *, directed=False):
        if type(size) is not int or size < 0:
            raise ValueError('nonnegative integer vertex count required')
        if type(directed) is not bool:
            raise ValueError('directed must be Boolean')
        object.__setattr__(self, 'size', size)
        object.__setattr__(self, 'directed', directed)
        rows = [[] for _ in range(size)]
        saved = []
        for edge_id, edge in enumerate(edges):
            if len(edge) == 2:
                u, v = edge; weight = 1
            elif len(edge) == 3:
                u, v, weight = edge
            else:
                raise ValueError('edge needs two endpoints and optional weight')
            self.vertex(u); self.vertex(v)
            if type(weight) is not int:
                raise ValueError('integer weight required')
            saved.append((u, v, weight))
            rows[u].append(Arc(v, weight, edge_id))
            if not directed:
                rows[v].append(Arc(u, weight, edge_id))
        object.__setattr__(self, 'edges', tuple(saved))
        object.__setattr__(self, 'adj', tuple(tuple(row) for row in rows))

    def vertex(self, value):
        if type(value) is not int or not 0 <= value < self.size:
            raise ValueError('vertex outside graph')

    def bfs(self, start):
        self.vertex(start)
        distance = [None] * self.size; parent = [None] * self.size
        order = []; queue = deque([start]); distance[start] = 0
        while queue:
            u = queue.popleft(); order.append(u)
            for arc in self.adj[u]:
                if distance[arc.to] is None:
                    distance[arc.to] = distance[u] + 1
                    parent[arc.to] = u
                    queue.append(arc.to)
        return order, distance, parent

    def shortest_path(self, start, end):
        self.vertex(start); self.vertex(end)
        _, distance, parent = self.bfs(start)
        if distance[end] is None:
            return None
        result = []; current = end
        while current is not None:
            result.append(current); current = parent[current]
        return result[::-1]

    def dfs(self, start):
        """Explicit iterator frames reproduce recursive discovery/finish order."""
        self.vertex(start)
        seen = {start}; preorder = [start]; postorder = []
        frames = [(start, iter(self.adj[start]))]
        while frames:
            u, edges = frames[-1]
            arc = next(edges, None)
            if arc is None:
                postorder.append(u); frames.pop()
            elif arc.to not in seen:
                seen.add(arc.to); preorder.append(arc.to)
                frames.append((arc.to, iter(self.adj[arc.to])))
        return preorder, postorder

    def components(self):
        if self.directed:
            raise ValueError('undirected connected components required')
        labels = [-1] * self.size; count = 0
        for start in range(self.size):
            if labels[start] != -1:
                continue
            labels[start] = count; stack = [start]
            while stack:
                u = stack.pop()
                for arc in self.adj[u]:
                    if labels[arc.to] == -1:
                        labels[arc.to] = count; stack.append(arc.to)
            count += 1
        return count, labels

    def undirected_cycle(self):
        if self.directed:
            raise ValueError('undirected graph required')
        seen = set()
        for start in range(self.size):
            if start in seen:
                continue
            seen.add(start); stack = [(start, -1, iter(self.adj[start]))]
            while stack:
                u, parent_edge, edges = stack[-1]
                arc = next(edges, None)
                if arc is None:
                    stack.pop()
                elif arc.edge_id != parent_edge:
                    if arc.to in seen:
                        return True
                    seen.add(arc.to)
                    stack.append((arc.to, arc.edge_id, iter(self.adj[arc.to])))
        return False

    def dfs_topological(self):
        if not self.directed:
            raise ValueError('directed graph required')
        color = [0] * self.size; finish = []
        for start in range(self.size):
            if color[start]:
                continue
            color[start] = 1; stack = [(start, iter(self.adj[start]))]
            while stack:
                u, edges = stack[-1]; arc = next(edges, None)
                if arc is None:
                    color[u] = 2; finish.append(u); stack.pop()
                elif color[arc.to] == 1:
                    return None
                elif color[arc.to] == 0:
                    color[arc.to] = 1
                    stack.append((arc.to, iter(self.adj[arc.to])))
        return finish[::-1]

    def topological(self):
        if not self.directed:
            raise ValueError('directed graph required')
        indegree = [0] * self.size
        for row in self.adj:
            for arc in row:
                indegree[arc.to] += 1
        ready = deque(i for i, degree in enumerate(indegree) if degree == 0)
        result = []
        while ready:
            u = ready.popleft(); result.append(u)
            for arc in self.adj[u]:
                indegree[arc.to] -= 1
                if indegree[arc.to] == 0:
                    ready.append(arc.to)
        return result if len(result) == self.size else None

    def dijkstra(self, start):
        self.vertex(start)
        if any(weight < 0 for _, _, weight in self.edges):
            raise ValueError('Dijkstra requires all weights nonnegative')
        distances = [None] * self.size; distances[start] = 0
        queue = [(0, start)]
        while queue:
            distance, u = heappop(queue)
            if distance != distances[u]:
                continue
            for arc in self.adj[u]:
                candidate = distance + arc.weight
                old = distances[arc.to]
                if old is None or candidate < old:
                    distances[arc.to] = candidate
                    heappush(queue, (candidate, arc.to))
        return distances

    def matrix(self):
        """Minimum parallel weight per ordered pair; None denotes no edge."""
        result = [[None] * self.size for _ in range(self.size)]
        for u, row in enumerate(self.adj):
            for arc in row:
                old = result[u][arc.to]
                if old is None or arc.weight < old:
                    result[u][arc.to] = arc.weight
        return result

if __name__ == '__main__':
    g = Graph(5, [(0, 1), (0, 2), (1, 3), (2, 3)])
    assert g.shortest_path(0, 3) == [0, 1, 3]
    assert g.shortest_path(0, 4) is None
    assert g.components()[0] == 2
    assert g.undirected_cycle()
    assert Graph(3, [(0, 1), (1, 2)], directed=True).topological() == [0, 1, 2]
    assert Graph(3, [(0, 1, 2**63), (1, 2, 2**63)], directed=True).dijkstra(0)[2] == 2**64
    print('6 graph-model assertions passed')
