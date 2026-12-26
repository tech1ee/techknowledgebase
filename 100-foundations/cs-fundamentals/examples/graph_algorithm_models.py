"""Applications of the reviewed immutable graph model; exact integer costs."""
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from graph_models import Graph

@dataclass(frozen=True)
class Route:
    cost: int
    vertices: tuple
    edge_ids: tuple


def multi_source(g, sources):
    seeds = tuple(sources)
    for v in seeds:
        g.vertex(v)
    distance = [None] * g.size
    owner = [None] * g.size
    queue = deque()
    for v in seeds:
        if distance[v] is None:
            distance[v] = 0; owner[v] = v; queue.append(v)
    while queue:
        u = queue.popleft()
        for arc in g.adj[u]:
            if distance[arc.to] is None:
                distance[arc.to] = distance[u] + 1
                owner[arc.to] = owner[u]
                queue.append(arc.to)
    return distance, owner


def zero_one(g, start):
    g.vertex(start)
    if any(w not in (0, 1) for _, _, w in g.edges):
        raise ValueError('only zero and one edge weights allowed')
    distance = [None] * g.size; distance[start] = 0
    queue = deque([(0, start)])
    while queue:
        d, u = queue.popleft()
        if d != distance[u]:
            continue
        for arc in g.adj[u]:
            candidate = d + arc.weight
            if distance[arc.to] is None or candidate < distance[arc.to]:
                distance[arc.to] = candidate
                entry = (candidate, arc.to)
                if arc.weight == 0:
                    queue.appendleft(entry)
                else:
                    queue.append(entry)
    return distance


def shortest_route(g, start, target):
    g.vertex(start); g.vertex(target)
    if any(w < 0 for _, _, w in g.edges):
        raise ValueError('all weights must be nonnegative')
    distance = [None] * g.size; distance[start] = 0
    parent = [None] * g.size
    queue = [(0, start)]
    while queue:
        d, u = heappop(queue)
        if d != distance[u]:
            continue
        if u == target:
            vertices = [u]; edges = []
            while u != start:
                u, edge_id = parent[u]
                vertices.append(u); edges.append(edge_id)
            return Route(d, tuple(vertices[::-1]), tuple(edges[::-1]))
        for arc in g.adj[u]:
            candidate = d + arc.weight
            if distance[arc.to] is None or candidate < distance[arc.to]:
                distance[arc.to] = candidate
                parent[arc.to] = (u, arc.edge_id)
                heappush(queue, (candidate, arc.to))
    return None


def two_color(g):
    if g.directed:
        raise ValueError('undirected graph required')
    color = [None] * g.size
    for start in range(g.size):
        if color[start] is not None:
            continue
        color[start] = 0; queue = deque([start])
        while queue:
            u = queue.popleft()
            for arc in g.adj[u]:
                if color[arc.to] is None:
                    color[arc.to] = 1 - color[u]; queue.append(arc.to)
                elif color[arc.to] == color[u]:
                    return None
    return color


def islands(grid, *, diagonal=False):
    if type(diagonal) is not bool:
        raise ValueError('diagonal must be Boolean')
    rows = tuple(tuple(row) for row in grid)
    columns = len(rows[0]) if rows else 0
    if any(len(row) != columns for row in rows):
        raise ValueError('rectangular grid required')
    if any(value not in ('0', '1') for row in rows for value in row):
        raise ValueError('grid cells must be strings zero or one')
    moves = [(1,0),(-1,0),(0,1),(0,-1)]
    if diagonal:
        moves += [(1,1),(1,-1),(-1,1),(-1,-1)]
    seen = set(); count = 0
    for r in range(len(rows)):
        for c in range(columns):
            if rows[r][c] != '1' or (r,c) in seen:
                continue
            count += 1; seen.add((r,c)); stack = [(r,c)]
            while stack:
                x,y = stack.pop()
                for dx,dy in moves:
                    nx,ny = x+dx,y+dy
                    if (0 <= nx < len(rows) and 0 <= ny < columns
                            and rows[nx][ny] == '1' and (nx,ny) not in seen):
                        seen.add((nx,ny)); stack.append((nx,ny))
    return count


def euler_trail(g):
    """Undirected edge-ID trail; isolates allowed, empty-edge result is []."""
    if g.directed:
        raise ValueError('undirected graph required')
    if not g.edges:
        return []
    odd = [v for v in range(g.size) if len(g.adj[v]) % 2]
    if len(odd) not in (0, 2):
        return None
    start = odd[0] if odd else next(v for v in range(g.size) if g.adj[v])
    positions = [0] * g.size; used = set(); stack = [start]; result = []
    while stack:
        u = stack[-1]
        while positions[u] < len(g.adj[u]) and g.adj[u][positions[u]].edge_id in used:
            positions[u] += 1
        if positions[u] == len(g.adj[u]):
            result.append(stack.pop())
        else:
            arc = g.adj[u][positions[u]]; positions[u] += 1
            used.add(arc.edge_id); stack.append(arc.to)
    if len(used) != len(g.edges):
        return None
    return result[::-1]

if __name__ == '__main__':
    g = Graph(4, [(0,1,1),(0,2,0),(2,1,0)], directed=True)
    assert multi_source(g,[0,3])[0] == [0,1,1,0]
    assert zero_one(g,0) == [0,0,0,None]
    assert shortest_route(g,0,1) == Route(0,(0,2,1),(1,2))
    assert two_color(Graph(3,[(0,1),(1,2),(2,0)])) is None
    assert islands(['10','01']) == 2
    assert euler_trail(Graph(3,[(0,1),(1,2)])) == [0,1,2]
    print('6 graph-algorithm assertions passed')
