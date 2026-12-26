"""Missing walkthrough engines; exact discrete arithmetic and explicit numeric transforms.
Python strings use code points. Inputs are snapshotted before algorithm state is built.
"""
from collections import deque
from cmath import exp
from math import isfinite, pi


def integer(x):
    if type(x) is not int:
        raise ValueError('integer required')
    return x


def matrix_chain(dimensions):
    p = tuple(integer(x) for x in dimensions)
    if any(x <= 0 for x in p):
        raise ValueError('positive dimensions required')
    n = max(0, len(p) - 1)
    if n == 0:
        return 0
    dp = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            dp[i][j] = min(dp[i][k] + dp[k+1][j] + p[i]*p[k+1]*p[j+1] for k in range(i, j))
    return dp[0][-1]


def min_cuts(text):
    if not isinstance(text, str):
        raise ValueError('string required')
    n = len(text)
    if not n:
        return 0
    palindrome = [[False] * n for _ in range(n)]
    for length in range(1, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            palindrome[i][j] = text[i] == text[j] and (length <= 2 or palindrome[i+1][j-1])
    dp = [-1] + list(range(n))
    for end in range(1, n + 1):
        dp[end] = min(dp[start] + 1 for start in range(end) if palindrome[start][end-1])
    return dp[n]


def tsp(distances, *, max_cells=1_000_000):
    rows = tuple(tuple(integer(x) for x in row) for row in distances)
    n = len(rows)
    if any(len(row) != n for row in rows):
        raise ValueError('square complete cost matrix required')
    integer(max_cells)
    if max_cells < 0:
        raise ValueError('nonnegative allocation budget required')
    if n >= 31 or n * (1 << n) > max_cells:
        raise ValueError('state table exceeds the declared allocation budget or mask domain')
    if n < 2:
        return 0
    dp = [[None] * n for _ in range(1 << n)]
    dp[1][0] = 0
    for mask in range(1, 1 << n):
        for last in range(n):
            if dp[mask][last] is None:
                continue
            for nxt in range(n):
                if not mask & (1 << nxt):
                    new_mask = mask | (1 << nxt)
                    cost = dp[mask][last] + rows[last][nxt]
                    if dp[new_mask][nxt] is None or cost < dp[new_mask][nxt]:
                        dp[new_mask][nxt] = cost
    return min(dp[-1][last] + rows[last][0] for last in range(1, n))


def tree_snapshot(size, edges):
    integer(size)
    if size < 0:
        raise ValueError('nonnegative tree size required')
    saved = tuple(tuple(edge) for edge in edges)
    if len(saved) != max(0, size - 1):
        raise ValueError('a tree has n-1 edges')
    adjacency = [[] for _ in range(size)]
    for edge in saved:
        if len(edge) != 2 or any(type(v) is not int or not 0 <= v < size for v in edge):
            raise ValueError('valid endpoint pair required')
        u, v = edge
        adjacency[u].append(v)
        adjacency[v].append(u)
    if size:
        parent = [-2] * size
        parent[0] = -1
        stack = [0]
        while stack:
            v = stack.pop()
            for u in adjacency[v]:
                if u == parent[v]:
                    continue
                if parent[u] != -2:
                    raise ValueError('cycle or duplicate edge')
                parent[u] = v
                stack.append(u)
        if -2 in parent:
            raise ValueError('connected tree required')
    return tuple(map(tuple, adjacency))


def _order(adj, root=0):
    parent = [-1] * len(adj)
    order = [root]
    for v in order:
        for u in adj[v]:
            if u != parent[v]:
                parent[u] = v
                order.append(u)
    return parent, order


def independent_tree_sum(weights, edges):
    weights = tuple(integer(x) for x in weights)
    adj = tree_snapshot(len(weights), edges)
    if not weights:
        return 0
    parent, order = _order(adj)
    skip, take = [0] * len(weights), list(weights)
    for v in reversed(order):
        if parent[v] >= 0:
            p = parent[v]
            skip[p] += max(skip[v], take[v])
            take[p] += skip[v]
    return max(skip[0], take[0])


def tree_diameter(size, edges):
    adj = tree_snapshot(size, edges)
    if not size:
        return 0
    parent, order = _order(adj)
    depth, best = [0] * size, 0
    for v in reversed(order):
        first = second = 0
        for u in adj[v]:
            if u == parent[v]: continue
            candidate = depth[u] + 1
            if candidate > first: first, second = candidate, first
            elif candidate > second: second = candidate
        depth[v] = first
        best = max(best, first + second)
    return best


def _complex(x):
    if isinstance(x, bool) or not isinstance(x, (int, float, complex)):
        raise ValueError('finite numeric coefficient required')
    try:
        z = complex(x)
    except OverflowError as e:
        raise ValueError('finite numeric coefficient required') from e
    if not isfinite(z.real) or not isfinite(z.imag):
        raise ValueError('finite numeric coefficient required')
    return z


def fft(values, *, inverse=False):
    if type(inverse) is not bool:
        raise ValueError('Boolean inverse policy required')
    a = [_complex(x) for x in values]
    n = len(a)
    if not n:
        return ()
    if n & (n-1):
        raise ValueError('radix-two length required')
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        root = exp(((-1 if inverse else 1) * 2j * pi) / length)
        for start in range(0, n, length):
            power = 1+0j
            for offset in range(length // 2):
                u = a[start+offset]
                v = a[start+offset+length//2] * power
                a[start+offset], a[start+offset+length//2] = u+v, u-v
                power *= root
        length *= 2
    if inverse:
        a = [x/n for x in a]
    if any(not isfinite(z.real) or not isfinite(z.imag) for z in a):
        raise ArithmeticError('floating transform overflow')
    return tuple(a)


def convolution_real(left, right):
    a, b = tuple(_complex(x) for x in left), tuple(_complex(x) for x in right)
    if any(z.imag for z in a+b):
        raise ValueError('real coefficients required')
    if not a or not b:
        return ()
    size = len(a)+len(b)-1
    width = 1 << (size-1).bit_length()
    fa, fb = fft(a+(0j,)*(width-len(a))), fft(b+(0j,)*(width-len(b)))
    return tuple(z.real for z in fft(tuple(x*y for x,y in zip(fa,fb)), inverse=True)[:size])


NTT_MOD, NTT_ROOT, NTT_MAX = 998244353, 3, 1 << 23


def ntt(values, *, inverse=False):
    if type(inverse) is not bool:
        raise ValueError('Boolean inverse policy required')
    a = [integer(x) % NTT_MOD for x in values]
    n = len(a)
    if not n:
        return ()
    if n > NTT_MAX or n & (n-1):
        raise ValueError('supported radix-two field transform length required')
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        root = pow(NTT_ROOT, (NTT_MOD-1)//length, NTT_MOD)
        if inverse:
            root = pow(root, NTT_MOD-2, NTT_MOD)
        for start in range(0, n, length):
            power = 1
            for offset in range(length//2):
                u, v = a[start+offset], a[start+offset+length//2]*power % NTT_MOD
                a[start+offset], a[start+offset+length//2] = (u+v) % NTT_MOD, (u-v) % NTT_MOD
                power = power*root % NTT_MOD
        length *= 2
    if inverse:
        scale = pow(n, NTT_MOD-2, NTT_MOD)
        a = [x*scale % NTT_MOD for x in a]
    return tuple(a)


def convolution_mod(left, right):
    a, b = tuple(integer(x) for x in left), tuple(integer(x) for x in right)
    if not a or not b:
        return ()
    size = len(a)+len(b)-1
    width = 1 << (size-1).bit_length()
    if width > NTT_MAX:
        raise ValueError('convolution exceeds field root capacity')
    fa, fb = ntt(a+(0,)*(width-len(a))), ntt(b+(0,)*(width-len(b)))
    return ntt(tuple(x*y % NTT_MOD for x,y in zip(fa,fb)), inverse=True)[:size]


class _SumTree:
    def __init__(self, values):
        self.width = 1 << (len(values)-1).bit_length()
        self.tree = [0] * (2*self.width)
        self.tree[self.width:self.width+len(values)] = values
        for i in range(self.width-1, 0, -1):
            self.tree[i] = self.tree[2*i]+self.tree[2*i+1]
    def set(self, index, value):
        i = self.width+index
        self.tree[i] = value
        while i > 1:
            i //= 2
            self.tree[i] = self.tree[2*i]+self.tree[2*i+1]
    def sum(self, left, right):
        left += self.width; right += self.width; result = 0
        while left < right:
            if left & 1: result += self.tree[left]; left += 1
            if right & 1: right -= 1; result += self.tree[right]
            left //= 2; right //= 2
        return result


class HeavyLight:
    """Validated static tree, vertex assignment updates and inclusive vertex-path sums."""
    def __init__(self, values, edges):
        values = tuple(integer(x) for x in values)
        n = len(values)
        if not n:
            raise ValueError('nonempty tree required')
        adj = tree_snapshot(n, edges)
        parent, order = _order(adj)
        size, heavy, depth = [1]*n, [-1]*n, [0]*n
        for v in order[1:]: depth[v] = depth[parent[v]]+1
        for v in reversed(order[1:]):
            p = parent[v]; size[p] += size[v]
            if heavy[p] == -1 or size[v] > size[heavy[p]]: heavy[p] = v
        head, position, stack, current = [0]*n, [0]*n, [(0,0)], 0
        while stack:
            v, h = stack.pop()
            while v != -1:
                head[v], position[v], current = h, current, current+1
                stack.extend((u,u) for u in adj[v] if u != parent[v] and u != heavy[v])
                v = heavy[v]
        ordered = [0]*n
        for v in range(n): ordered[position[v]] = values[v]
        self.parent, self.depth = tuple(parent), tuple(depth)
        self.head, self.position = tuple(head), tuple(position)
        self.heavy = tuple(heavy)
        self._tree = _SumTree(ordered)
    def _vertex(self, v):
        if type(v) is not int or not 0 <= v < len(self.parent):
            raise ValueError('valid vertex required')
    def set(self, vertex, value):
        self._vertex(vertex); integer(value)
        self._tree.set(self.position[vertex], value)
    def path_sum(self, a, b):
        self._vertex(a); self._vertex(b)
        result = 0
        while self.head[a] != self.head[b]:
            if self.depth[self.head[a]] < self.depth[self.head[b]]: a,b = b,a
            h = self.head[a]
            result += self._tree.sum(self.position[h], self.position[a]+1)
            a = self.parent[h]
        left, right = sorted((self.position[a], self.position[b]))
        return result+self._tree.sum(left, right+1)


class CentroidIndex:
    """Static tree; activation-only nearest queries and unordered distinct fixed-distance pair counts."""
    def __init__(self, size, edges):
        if size == 0:
            raise ValueError('nonempty tree required')
        adj = tree_snapshot(size, edges)
        removed, paths, groups = [False]*size, [[] for _ in range(size)], [()]*size
        parent, component_size, largest = [-1]*size, [0]*size, [0]*size
        tasks = [(0,-1)]
        while tasks:
            seed, previous = tasks.pop()
            order, par = [seed], {seed:-1}
            for v in order:
                for u in adj[v]:
                    if not removed[u] and u != par[v]: par[u] = v; order.append(u)
            sizes = {v:1 for v in order}
            for v in reversed(order[1:]): sizes[par[v]] += sizes[v]
            def largest_part(v):
                return max([len(order)-sizes[v]]+[sizes[u] for u in adj[v] if not removed[u] and par.get(u)==v])
            centre = min(order, key=lambda v:(largest_part(v),v))
            parent[centre], component_size[centre], largest[centre] = previous, len(order), largest_part(centre)
            paths[centre].append((centre,0))
            branches = []
            for child in adj[centre]:
                if removed[child]: continue
                distances, stack = [], [(child,centre,1)]
                while stack:
                    v,p,d = stack.pop()
                    paths[v].append((centre,d)); distances.append(d)
                    stack.extend((u,v,d+1) for u in adj[v] if u != p and not removed[u])
                branches.append(tuple(distances))
            groups[centre] = tuple(branches)
            removed[centre] = True
            tasks.extend((u,centre) for u in adj[centre] if not removed[u])
        self.paths, self.groups = tuple(map(tuple,paths)), tuple(groups)
        self.parent, self.component_size, self.largest_part = tuple(parent), tuple(component_size), tuple(largest)
        self._best = [None]*size
    def _vertex(self, v):
        if type(v) is not int or not 0 <= v < len(self.paths): raise ValueError('valid vertex required')
    def activate(self, v):
        self._vertex(v)
        for c,d in self.paths[v]:
            if self._best[c] is None or d < self._best[c]: self._best[c] = d
    def nearest(self, v):
        self._vertex(v)
        return min((d+self._best[c] for c,d in self.paths[v] if self._best[c] is not None), default=None)
    def count_pairs(self, distance):
        integer(distance)
        if distance < 0: raise ValueError('nonnegative distance required')
        result = 0
        for branches in self.groups:
            seen = {0:1}
            for branch in branches:
                result += sum(seen.get(distance-d,0) for d in branch)
                for d in branch: seen[d] = seen.get(d,0)+1
        return result


if __name__ == '__main__':
    assert matrix_chain([2000,2000,2000,1]) == 8_000_000
    assert min_cuts('aab') == 1 and min_cuts('') == 0
    assert tsp([[0,600_000_000],[600_000_000,0]]) == 1_200_000_000
    assert independent_tree_sum([10,5,6,3],[(0,1),(0,2),(1,3)]) == 13
    assert tree_diameter(4,[(0,1),(0,2),(1,3)]) == 3
    assert tuple(round(x) for x in convolution_real([1,2,3],[4,5])) == (4,13,22,15)
    assert convolution_mod([-2],[1]) == (NTT_MOD-2,)
    h = HeavyLight([10,20,30,40,50,60],[(0,1),(0,2),(1,3),(1,4),(2,5)])
    assert h.path_sum(3,5) == 160
    h.set(1,-20)
    assert h.path_sum(3,5) == 120
    c = CentroidIndex(4,[(0,1),(1,2),(2,3)])
    assert c.nearest(0) is None
    c.activate(3)
    assert c.nearest(0) == 3
    assert c.count_pairs(2) == 2
    print('12 advanced-walkthrough model assertions passed')
