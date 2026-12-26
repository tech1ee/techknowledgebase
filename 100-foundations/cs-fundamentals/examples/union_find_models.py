"""Partition invariants, incremental connectivity, rollback and exact ratios."""
from dataclasses import dataclass
from fractions import Fraction
from graph_models import Graph
from mst_models import Forest


def size_arg(n):
    if type(n) is not int or n < 0:
        raise ValueError('nonnegative integer size required')
    return n


class UnionFind:
    """Rank linking and iterative full compression; no graph edges are retained."""
    def __init__(self, n):
        self._parent = list(range(size_arg(n)))
        self._rank = [0] * n
        self._size = [1] * n
        self.count = n

    def _vertex(self, x):
        if type(x) is not int or not 0 <= x < len(self._parent):
            raise ValueError('invalid vertex')

    def find(self, x):
        self._vertex(x)
        root = x
        while self._parent[root] != root:
            root = self._parent[root]
        while x != root:
            nxt = self._parent[x]
            self._parent[x] = root
            x = nxt
        return root

    def union(self, x, y):
        self._vertex(x)
        self._vertex(y)
        a, b = self.find(x), self.find(y)
        if a == b:
            return False
        if self._rank[a] < self._rank[b]:
            a, b = b, a
        equal = self._rank[a] == self._rank[b]
        self._parent[b] = a
        self._size[a] += self._size[b]
        if equal:
            self._rank[a] += 1
        self.count -= 1
        return True

    def connected(self, x, y):
        self._vertex(x)
        self._vertex(y)
        return self.find(x) == self.find(y)

    def component_size(self, x):
        return self._size[self.find(x)]

    def snapshot(self):
        """Immutable diagnostics; taking it does not compress any paths."""
        return tuple(self._parent), tuple(self._rank), tuple(self._size), self.count


def pairs(n, edges):
    size_arg(n)
    result = tuple(tuple(edge) for edge in edges)
    if any(len(edge) != 2 or any(type(v) is not int or not 0 <= v < n for v in edge) for edge in result):
        raise ValueError('pairs of declared zero-based vertices required')
    return result


def first_redundant(n, edges):
    edges = pairs(n, edges)
    uf = UnionFind(n)
    for i, (u, v) in enumerate(edges):
        if not uf.union(u, v):
            return i
    return None


def binary_grid(grid):
    rows = tuple(tuple(row) for row in grid)
    cols = len(rows[0]) if rows else 0
    if any(len(row) != cols or any(type(v) is not str or v not in ('0', '1') for v in row) for row in rows):
        raise ValueError('rectangular binary grid required')
    return rows, cols


def num_islands(grid):
    rows, cols = binary_grid(grid)
    uf = UnionFind(len(rows) * cols)
    water = 0
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if value == '0':
                water += 1
                continue
            for nr, nc in ((r + 1, c), (r, c + 1)):
                if nr < len(rows) and nc < cols and rows[nr][nc] == '1':
                    uf.union(r * cols + c, nr * cols + nc)
    return uf.count - water


def island_counts(rows, cols, positions):
    size_arg(rows)
    size_arg(cols)
    positions = tuple(tuple(p) for p in positions)
    if any(len(p) != 2 or any(type(v) is not int for v in p) or not 0 <= p[0] < rows or not 0 <= p[1] < cols for p in positions):
        raise ValueError('in-bounds activation coordinates required')
    uf = UnionFind(rows * cols)
    active = set()
    count = 0
    result = []
    for r, c in positions:
        if (r, c) not in active:
            active.add((r, c))
            count += 1
            for nr, nc in ((r-1,c), (r+1,c), (r,c-1), (r,c+1)):
                if (nr, nc) in active and uf.union(r*cols+c, nr*cols+nc):
                    count -= 1
        result.append(count)
    return tuple(result)


def accounts_merge(accounts):
    rows = tuple(tuple(row) for row in accounts)
    if any(not row or any(type(token) is not str or not token for token in row) for row in rows):
        raise ValueError('nonempty name and opaque nonempty email tokens required')
    uf = UnionFind(len(rows))
    owner = {}
    for i, row in enumerate(rows):
        for email in row[1:]:
            if email in owner:
                uf.union(i, owner[email])
            else:
                owner[email] = i
    groups = {}
    ordered = []
    for i, row in enumerate(rows):
        root = uf.find(i)
        if root not in groups:
            groups[root] = []
            ordered.append(groups[root])
        groups[root].append(i)
    result = []
    for members in ordered:
        names = {rows[i][0] for i in members}
        if len(names) != 1:
            raise ValueError('conflicting names in shared-email component')
        emails = sorted({email for i in members for email in rows[i][1:]})
        result.append((rows[members[0]][0], *emails))
    return tuple(result)


def kruskal_forest(graph):
    if not isinstance(graph, Graph) or graph.directed:
        raise ValueError('undirected Graph required')
    uf = UnionFind(graph.size)
    selected = []
    for i in sorted(range(len(graph.edges)), key=lambda i: (graph.edges[i][2], i)):
        u, v, _ = graph.edges[i]
        if uf.union(u, v):
            selected.append(i)
    return Forest(graph.size, sum(graph.edges[i][2] for i in selected), tuple(selected), uf.count)


@dataclass(frozen=True)
class Mark:
    owner: object
    depth: int
    stamp: int


class RollbackUnionFind:
    """Size linking without compression. Marks name current history prefixes."""
    def __init__(self, n):
        self._parent = list(range(size_arg(n)))
        self._size = [1] * n
        self.count = n
        self._history = []
        self._owner = object()
        self._serial = 0

    def find(self, x):
        if type(x) is not int or not 0 <= x < len(self._parent):
            raise ValueError('invalid vertex')
        while x != self._parent[x]:
            x = self._parent[x]
        return x

    def union(self, x, y):
        a, b = self.find(x), self.find(y)
        if a == b:
            return False
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._serial += 1
        self._history.append((b, a, self._size[a], self._serial))
        self._parent[b] = a
        self._size[a] += self._size[b]
        self.count -= 1
        return True

    def mark(self):
        return Mark(self._owner, len(self._history), self._history[-1][3] if self._history else 0)

    def rollback(self, mark):
        if not isinstance(mark, Mark) or mark.owner is not self._owner or type(mark.depth) is not int or not 0 <= mark.depth <= len(self._history):
            raise ValueError('mark must name a current prefix of this instance')
        stamp = self._history[mark.depth-1][3] if mark.depth else 0
        if mark.stamp != stamp:
            raise ValueError('discarded history branch')
        while len(self._history) > mark.depth:
            child, root, old_size, _ = self._history.pop()
            self._parent[child] = child
            self._size[root] = old_size
            self.count += 1


class RatioUnionFind:
    """Nonzero rational constraints value(x)/value(y); no measured-data tolerance."""
    def __init__(self, n):
        self._parent = list(range(size_arg(n)))
        self._size = [1] * n
        self._weight = [Fraction(1)] * n

    def find(self, x):
        if type(x) is not int or not 0 <= x < len(self._parent):
            raise ValueError('invalid vertex')
        path = []
        current = x
        while current != self._parent[current]:
            path.append(current)
            current = self._parent[current]
        ratio = Fraction(1)
        for node in reversed(path):
            ratio = self._weight[node] * ratio
            self._parent[node] = current
            self._weight[node] = ratio
        return current, self._weight[x]

    def union(self, x, y, q):
        if (type(q) is not int and not isinstance(q, Fraction)) or not q:
            raise ValueError('nonzero exact rational required')
        rx, wx = self.find(x)
        ry, wy = self.find(y)
        q = Fraction(q)
        if rx == ry:
            if wx / wy != q:
                raise ValueError('inconsistent ratio constraint')
            return False
        factor = q * wy / wx
        if self._size[rx] < self._size[ry]:
            self._parent[rx] = ry
            self._weight[rx] = factor
            self._size[ry] += self._size[rx]
        else:
            self._parent[ry] = rx
            self._weight[ry] = 1 / factor
            self._size[rx] += self._size[ry]
        return True

    def ratio(self, x, y):
        rx, wx = self.find(x)
        ry, wy = self.find(y)
        return wx / wy if rx == ry else None


if __name__ == '__main__':
    uf = UnionFind(5)
    assert uf.union(0, 1) and uf.union(2, 3) and uf.union(1, 3)
    assert not uf.union(0, 3) and uf.count == 2
    assert uf.component_size(3) == 4
    assert num_islands(['110', '010', '001']) == 2
    assert first_redundant(3, [(0, 1), (0, 2), (1, 2)]) == 2
    assert accounts_merge([['John','a','b'],['John','c'],['John','b','d']]) == (('John','a','b','d'),('John','c'))
    ratios = RatioUnionFind(3)
    ratios.union(0, 1, 2)
    ratios.union(1, 2, 3)
    assert ratios.ratio(0, 2) == 6
    back = RollbackUnionFind(2)
    mark = back.mark()
    back.union(0, 1)
    back.rollback(mark)
    assert back.count == 2
    print('Eight main assertions passed')
