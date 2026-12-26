"""Partial orders, residual diagnostics and explicit scheduling models."""
from collections import deque
from dataclasses import dataclass
from heapq import heapify, heappop, heappush
from graph_models import Graph
from graph_algorithm_models import Route

def directed(graph):
    if not graph.directed:
        raise ValueError('directed graph required')

def degrees(graph):
    directed(graph)
    degree = [0] * graph.size
    for row in graph.adj:
        for arc in row:
            degree[arc.to] += 1
    return degree

@dataclass(frozen=True)
class Topology:
    order: tuple | None
    prefix: tuple
    blocked: tuple
    unique: bool | None

def kahn(graph, *, lexical=False):
    if type(lexical) is not bool:
        raise ValueError('Boolean lexical policy required')
    degree = degrees(graph)
    ready = [v for v in range(graph.size) if degree[v] == 0]
    if lexical:
        heapify(ready)
    else:
        ready = deque(ready)
    result = []
    unique = True
    while ready:
        unique = unique and len(ready) == 1
        vertex = heappop(ready) if lexical else ready.popleft()
        result.append(vertex)
        for arc in graph.adj[vertex]:
            degree[arc.to] -= 1
            if degree[arc.to] == 0:
                if lexical:
                    heappush(ready, arc.to)
                else:
                    ready.append(arc.to)
    prefix = tuple(result)
    if len(result) != graph.size:
        return Topology(None, prefix, tuple((v for v in range(graph.size) if degree[v] > 0)), None)
    return Topology(prefix, prefix, (), unique)

def course_graph(n, prerequisites):
    pairs = tuple((tuple(pair) for pair in prerequisites))
    if any((len(pair) != 2 for pair in pairs)):
        raise ValueError('each pair is (course, prerequisite)')
    return Graph(n, ((before, after) for after, before in pairs), directed=True)

def can_finish(n, prerequisites):
    return kahn(course_graph(n, prerequisites)).order is not None

def find_order(n, prerequisites):
    return kahn(course_graph(n, prerequisites)).order

def find_order_dfs(n, prerequisites):
    result = course_graph(n, prerequisites).dfs_topological()
    return None if result is None else tuple(result)

def generations(graph):
    degree = degrees(graph)
    ready = deque((v for v in range(graph.size) if not degree[v]))
    layers = []
    count = 0
    while ready:
        layer = []
        for _ in range(len(ready)):
            vertex = ready.popleft()
            layer.append(vertex)
            count += 1
            for arc in graph.adj[vertex]:
                degree[arc.to] -= 1
                if degree[arc.to] == 0:
                    ready.append(arc.to)
        layers.append(tuple(layer))
    return tuple(layers) if count == graph.size else None

def all_orders(graph):
    if kahn(graph).order is None:
        return ()
    degree = degrees(graph)
    used = [False] * graph.size
    path, answers = ([], [])

    def search():
        if len(path) == graph.size:
            answers.append(tuple(path))
            return
        for vertex in range(graph.size):
            if used[vertex] or degree[vertex] != 0:
                continue
            used[vertex] = True
            path.append(vertex)
            for arc in graph.adj[vertex]:
                degree[arc.to] -= 1
            try:
                search()
            finally:
                for arc in graph.adj[vertex]:
                    degree[arc.to] += 1
                path.pop()
                used[vertex] = False
    search()
    return tuple(answers)

class BuildCycle(ValueError):

    def __init__(self, prefix, blocked):
        super().__init__('cyclic precedence blocks a complete build order')
        self.prefix, self.blocked = (prefix, blocked)

def find_build_order(projects, dependencies, *, lexical=False):
    labels = tuple(projects)
    if any((not isinstance(label, str) or not label for label in labels)) or len(set(labels)) != len(labels):
        raise ValueError('distinct nonempty string project identifiers required')
    if lexical:
        labels = tuple(sorted(labels))
    index = {label: i for i, label in enumerate(labels)}
    edges = []
    for pair in dependencies:
        pair = tuple(pair)
        if len(pair) != 2 or any((not isinstance(label, str) or label not in index for label in pair)):
            raise ValueError('dependencies must join two declared projects')
        edges.append((index[pair[0]], index[pair[1]]))
    result = kahn(Graph(len(labels), edges, directed=True), lexical=lexical)
    if result.order is None:
        raise BuildCycle(tuple((labels[i] for i in result.prefix)), tuple((labels[i] for i in result.blocked)))
    return tuple((labels[i] for i in result.order))

@dataclass(frozen=True)
class Alien:
    order: str | None
    unique: bool | None
    error: str | None

def alien_order(words):
    alphabet, edges = (set(), set())
    previous = None
    for word in words:
        if not isinstance(word, str):
            raise ValueError('dictionary words must be strings')
        alphabet.update(word)
        if previous is not None:
            for left, right in zip(previous, word):
                if left != right:
                    edges.add((left, right))
                    break
            else:
                if len(previous) > len(word):
                    return Alien(None, None, 'prefix')
        previous = word
    labels = tuple(sorted(alphabet))
    index = {label: i for i, label in enumerate(labels)}
    graph = Graph(len(labels), ((index[a], index[b]) for a, b in edges), directed=True)
    result = kahn(graph, lexical=True)
    if result.order is None:
        return Alien(None, None, 'cycle')
    return Alien(''.join((labels[i] for i in result.order)), result.unique, None)

def longest_route(graph, start, target):
    directed(graph)
    graph.vertex(start)
    graph.vertex(target)
    order = graph.dfs_topological()
    if order is None:
        raise ValueError('DAG required for this longest-route algorithm')
    distance, parent = ([None] * graph.size, [None] * graph.size)
    distance[start] = 0
    for vertex in order:
        if distance[vertex] is None:
            continue
        for arc in graph.adj[vertex]:
            candidate = distance[vertex] + arc.weight
            if distance[arc.to] is None or candidate > distance[arc.to]:
                distance[arc.to] = candidate
                parent[arc.to] = (vertex, arc.edge_id)
    if distance[target] is None:
        return None
    vertices, edges, cursor = ([target], [], target)
    while cursor != start:
        cursor, edge = parent[cursor]
        vertices.append(cursor)
        edges.append(edge)
    return Route(distance[target], tuple(reversed(vertices)), tuple(reversed(edges)))

@dataclass(frozen=True)
class Critical:
    starts: tuple
    finishes: tuple
    makespan: int
    path: tuple

def critical_path(graph, durations):
    directed(graph)
    durations = tuple(durations)
    if len(durations) != graph.size or any((type(d) is not int or d < 0 for d in durations)):
        raise ValueError('one nonnegative integer duration per vertex required')
    order = kahn(graph).order
    if order is None:
        raise ValueError('DAG task dependencies required')
    if not graph.size:
        return Critical((), (), 0, ())
    starts, finishes, parent = ([0] * graph.size, [0] * graph.size, [None] * graph.size)
    for vertex in order:
        finishes[vertex] = starts[vertex] + durations[vertex]
        for arc in graph.adj[vertex]:
            if parent[arc.to] is None or finishes[vertex] > starts[arc.to]:
                starts[arc.to] = finishes[vertex]
                parent[arc.to] = vertex
    sink = max((v for v in range(graph.size) if not graph.adj[v]), key=lambda v: finishes[v])
    path = []
    cursor = sink
    while cursor is not None:
        path.append(cursor)
        cursor = parent[cursor]
    return Critical(tuple(starts), tuple(finishes), finishes[sink], tuple(reversed(path)))
if __name__ == '__main__':
    graph = Graph(5, [(0, 1), (0, 2), (1, 2), (1, 3), (1, 4), (2, 3)], directed=True)
    assert kahn(graph).order == (0, 1, 2, 4, 3)
    assert kahn(graph, lexical=True).order == (0, 1, 2, 3, 4)
    assert not kahn(graph).unique
    assert can_finish(0, []) and find_order_dfs(2, [(1, 0)]) == (0, 1)
    assert alien_order(['wrt', 'wrf', 'er', 'ett', 'rftt']).order == 'wertf'
    assert find_build_order(['a', 'b'], [('a', 'b')]) == ('a', 'b')
    assert longest_route(Graph(2, [(0, 1, -4)], directed=True), 0, 1).cost == -4
    assert critical_path(Graph(4, [(0, 1), (0, 2), (1, 3), (2, 3)], directed=True), [3, 2, 5, 4]).makespan == 12
    print('Eight topological-main assertions passed')
