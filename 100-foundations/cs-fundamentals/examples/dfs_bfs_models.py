"""DFS/BFS pattern adapters; shared graph/tree/backtracking modules remain unchanged."""
from collections import deque
from dataclasses import dataclass, field
from binary_trees import Node, require_tree, levels as _levels
from graph_models import Graph
from graph_algorithm_models import islands as number_islands, multi_source
from backtracking_models import word_exists

@dataclass(frozen=True)
class Orders:
    preorder: tuple
    inorder: tuple
    postorder: tuple

def recursive_orders(root):
    """Proper finite binary tree precondition; intentionally recursive example."""
    pre, inside, post = ([], [], [])

    def visit(node):
        if node is None:
            return
        pre.append(node.value)
        visit(node.left)
        inside.append(node.value)
        visit(node.right)
        post.append(node.value)
    visit(root)
    return Orders(tuple(pre), tuple(inside), tuple(post))

def preorder_iterative(root):
    result, stack = ([], [root] if root is not None else [])
    while stack:
        node = stack.pop()
        result.append(node.value)
        if node.right is not None:
            stack.append(node.right)
        if node.left is not None:
            stack.append(node.left)
    return tuple(result)

def level_order(root):
    return tuple((tuple(row) for row in _levels(root)))

def has_path_sum(root, target):
    if type(target) is not int:
        raise ValueError('exact integer target required')
    stack = [(root, root.value)] if root is not None else []
    while stack:
        node, total = stack.pop()
        if node.left is None and node.right is None and (total == target):
            return True
        for child in (node.right, node.left):
            if child is not None:
                stack.append((child, total + child.value))
    return False

def grid_rows(grid, allowed):
    rows = tuple((tuple(row) for row in grid))
    width = len(rows[0]) if rows else 0
    if any((len(row) != width for row in rows)):
        raise ValueError('rectangular grid required')
    if any((type(value) is not int or value not in allowed for row in rows for value in row)):
        raise ValueError('cell outside the declared integer alphabet')
    return (rows, width)
ORTHOGONAL = ((1, 0), (-1, 0), (0, 1), (0, -1))
EIGHT = tuple(((r, c) for r in (-1, 0, 1) for c in (-1, 0, 1) if r or c))

def neighbors(r, c, height, width, moves):
    for dr, dc in moves:
        y, x = (r + dr, c + dc)
        if 0 <= y < height and 0 <= x < width:
            yield (y, x)

@dataclass(frozen=True)
class GridRoute:
    cells: tuple

    @property
    def edge_distance(self):
        return len(self.cells) - 1

def shortest_binary_path(grid):
    rows, width = grid_rows(grid, (0, 1))
    if not rows or not width or rows[0][0] or rows[-1][-1]:
        return None
    source, target = ((0, 0), (len(rows) - 1, width - 1))
    parent = {source: None}
    queue = deque([source])
    while queue:
        current = queue.popleft()
        if current == target:
            path = []
            while current is not None:
                path.append(current)
                current = parent[current]
            return GridRoute(tuple(reversed(path)))
        for cell in neighbors(*current, len(rows), width, EIGHT):
            if rows[cell[0]][cell[1]] == 0 and cell not in parent:
                parent[cell] = current
                queue.append(cell)
    return None

def oranges_rotting(grid):
    rows, width = grid_rows(grid, (0, 1, 2))
    fresh = {(r, c) for r, row in enumerate(rows) for c, value in enumerate(row) if value == 1}
    queue = deque(((r, c, 0) for r, row in enumerate(rows) for c, value in enumerate(row) if value == 2))
    elapsed = 0
    while queue:
        r, c, time = queue.popleft()
        elapsed = time
        for cell in neighbors(r, c, len(rows), width, ORTHOGONAL):
            if cell in fresh:
                fresh.remove(cell)
                queue.append((*cell, time + 1))
    return -1 if fresh else elapsed

def walls_and_gates(grid):
    rows = tuple((tuple(row) for row in grid))
    width = len(rows[0]) if rows else 0
    if any((len(row) != width for row in rows)):
        raise ValueError('rectangular grid required')
    if any((value is not None and (type(value) is not int or value not in (-1, 0)) for row in rows for value in row)):
        raise ValueError('use -1 for walls, 0 for gates, None for empty rooms')
    distance = [[-1 if value == -1 else None for value in row] for row in rows]
    queue = deque()
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if value == 0:
                distance[r][c] = 0
                queue.append((r, c))
    while queue:
        r, c = queue.popleft()
        for y, x in neighbors(r, c, len(rows), width, ORTHOGONAL):
            if distance[y][x] is None:
                distance[y][x] = distance[r][c] + 1
                queue.append((y, x))
    return tuple((tuple(row) for row in distance))

def course_order(n, prerequisites):
    pairs = tuple((tuple(pair) for pair in prerequisites))
    if any((len(pair) != 2 for pair in pairs)):
        raise ValueError('each pair is (course, prerequisite)')
    graph = Graph(n, ((prerequisite, course) for course, prerequisite in pairs), directed=True)
    order = graph.dfs_topological()
    return None if order is None else tuple(order)

def can_finish(n, prerequisites):
    return course_order(n, prerequisites) is not None

def word_ladder(begin, end, words):
    if not isinstance(begin, str) or not isinstance(end, str) or (not begin) or (len(begin) != len(end)):
        raise ValueError('nonempty equal-length endpoints required')

    def valid(word):
        return isinstance(word, str) and len(word) == len(begin) and all((c in 'abcdefghijklmnopqrstuvwxyz' for c in word))
    if not valid(begin) or not valid(end):
        raise ValueError('equal-length lowercase ASCII words required')
    unseen = set()
    for word in words:
        if not valid(word):
            raise ValueError('equal-length lowercase ASCII words required')
        unseen.add(word)
    if begin == end:
        return (begin,)
    if end not in unseen:
        return None
    unseen.discard(begin)
    queue = deque([begin])
    parent = {begin: None}
    while queue:
        word = queue.popleft()
        if word == end:
            path = []
            while word is not None:
                path.append(word)
                word = parent[word]
            return tuple(reversed(path))
        for index, original in enumerate(word):
            for letter in 'abcdefghijklmnopqrstuvwxyz':
                if letter == original:
                    continue
                candidate = word[:index] + letter + word[index + 1:]
                if candidate in unseen:
                    unseen.remove(candidate)
                    parent[candidate] = word
                    queue.append(candidate)
    return None

def ladder_length(begin, end, words):
    route = word_ladder(begin, end, words)
    return 0 if route is None else len(route)

@dataclass(eq=False)
class Link:
    value: int
    neighbors: list = field(default_factory=list)

def clone_graph(root):
    if root is None:
        return None
    if not isinstance(root, Link):
        raise ValueError('Link node required')
    copies = {root: Link(root.value)}
    queue = deque([root])
    while queue:
        original = queue.popleft()
        if type(original.value) is not int:
            raise ValueError('integer payload required')
        for neighbor in original.neighbors:
            if neighbor is None:
                copies[original].neighbors.append(None)
                continue
            if not isinstance(neighbor, Link):
                raise ValueError('neighbor must be a Link or an absent slot')
            if neighbor not in copies:
                copies[neighbor] = Link(neighbor.value)
                queue.append(neighbor)
            copies[original].neighbors.append(copies[neighbor])
    return copies[root]
if __name__ == '__main__':
    tree = Node(1, Node(2, Node(4), Node(5)), Node(3, None, Node(6)))
    assert recursive_orders(tree).postorder == (4, 5, 2, 6, 3, 1)
    assert preorder_iterative(tree) == recursive_orders(tree).preorder
    assert level_order(tree) == ((1,), (2, 3), (4, 5, 6))
    assert has_path_sum(Node(10, Node(-8)), 2)
    assert number_islands(['110', '100', '001']) == 2
    assert len(shortest_binary_path([[0, 1], [1, 0]]).cells) == 2
    assert oranges_rotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]) == 4
    assert ladder_length('hit', 'cog', ['hot', 'dot', 'dog', 'lot', 'log', 'cog']) == 5
    print('Eight DFS/BFS-main assertions passed')
