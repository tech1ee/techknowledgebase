import unittest
from collections import deque
from itertools import product, permutations
from dfs_bfs_models import *

def floyd(n, edges):
    distance = [[0 if i == j else 10 ** 6 for j in range(n)] for i in range(n)]
    for a, b in edges:
        distance[a][b] = min(distance[a][b], 1)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                distance[i][j] = min(distance[i][j], distance[i][k] + distance[k][j])
    return distance

def synchronous_rot(grid):
    fresh = {(r, c) for r, row in enumerate(grid) for c, v in enumerate(row) if v == 1}
    rotten = {(r, c) for r, row in enumerate(grid) for c, v in enumerate(row) if v == 2}
    minutes = 0
    while fresh:
        newly = {p for p in fresh if any((abs(p[0] - q[0]) + abs(p[1] - q[1]) == 1 for q in rotten))}
        if not newly:
            return -1
        fresh -= newly
        rotten |= newly
        minutes += 1
    return minutes

class DFSBFSPatternChecks(unittest.TestCase):

    def test_01_three_recursive_events(self):
        root = Node(1, Node(2, Node(4), Node(5)), Node(3, None, Node(6)))
        order = recursive_orders(root)
        self.assertEqual(order, Orders((1, 2, 4, 5, 3, 6), (4, 2, 5, 1, 3, 6), (4, 5, 2, 6, 3, 1)))
        self.assertEqual(preorder_iterative(root), order.preorder)
        self.assertEqual(recursive_orders(None), Orders((), (), ()))

    def test_02_inorder_is_not_automatically_sorted(self):
        self.assertEqual(recursive_orders(Node(1, Node(5), Node(-2))).inorder, (5, 1, -2))
        self.assertEqual(recursive_orders(Node(2, Node(1), Node(3))).inorder, (1, 2, 3))

    def test_03_explicit_stack_on_deep_tree(self):
        root = None
        for i in reversed(range(5000)):
            root = Node(i, root)
        self.assertEqual(preorder_iterative(root), tuple(range(5000)))
        self.assertTrue(has_path_sum(root, sum(range(5000))))

    def test_04_level_boundary_and_equal_payloads(self):
        root = Node(1, Node(1, Node(4)), Node(1, None, Node(5)))
        self.assertEqual(level_order(root), ((1,), (1, 1), (4, 5)))
        self.assertEqual(level_order(None), ())

    def test_05_optional_tree_identity_validation(self):
        child = Node(1)
        with self.assertRaises(ValueError):
            require_tree(Node(1, child, child))
        cycle = Node(0)
        cycle.left = cycle
        with self.assertRaises(ValueError):
            require_tree(cycle)
        self.assertEqual(require_tree(Node(1, Node(1), Node(1))), 3)

    def test_06_sum_requires_a_leaf_and_allows_negative_values(self):
        self.assertFalse(has_path_sum(Node(5, Node(1)), 5))
        self.assertTrue(has_path_sum(Node(10, Node(-8)), 2))
        self.assertFalse(has_path_sum(None, 0))

    def test_07_exact_path_sum(self):
        self.assertTrue(has_path_sum(Node(10 ** 100, Node(10 ** 100)), 2 * 10 ** 100))
        with self.assertRaises(ValueError):
            has_path_sum(Node(1), True)

    def test_08_graph_bfs_against_all_pairs_relaxation(self):
        candidates = [(i, j) for i in range(3) for j in range(3)]
        for bits in product((0, 1), repeat=9):
            edges = [e for e, take in zip(candidates, bits) if take]
            graph = Graph(3, edges, directed=True)
            expected = floyd(3, edges)
            for start in range(3):
                order, distance, parent = graph.bfs(start)
                self.assertEqual(len(order), len(set(order)))
                self.assertEqual(distance, [None if x == 10 ** 6 else x for x in expected[start]])
                for v, p in enumerate(parent):
                    if p is not None:
                        self.assertIn((p, v), edges)
                        self.assertEqual(distance[v], distance[p] + 1)

    def test_09_frame_dfs_matches_recursive_discovery_finish(self):
        for mask in range(512):
            graph = Graph(3, [(i, j) for i in range(3) for j in range(3) if mask >> i * 3 + j & 1], directed=True)
            seen = set()
            pre = []
            post = []

            def visit(v):
                seen.add(v)
                pre.append(v)
                for arc in graph.adj[v]:
                    if arc.to not in seen:
                        visit(arc.to)
                post.append(v)
            visit(0)
            self.assertEqual(graph.dfs(0), (pre, post))

    def test_10_diamond_enqueues_once(self):
        graph = Graph(4, [(0, 1), (0, 2), (1, 3), (2, 3), (2, 3)], directed=True)
        order, distance, parent = graph.bfs(0)
        self.assertEqual(order, [0, 1, 2, 3])
        self.assertEqual(distance, [0, 1, 1, 2])
        self.assertEqual(parent[3], 1)

    def test_11_whole_graph_components(self):
        graph = Graph(6, [(0, 1), (2, 3)])
        count, label = graph.components()
        self.assertEqual(count, 4)
        self.assertEqual(label[0], label[1])
        self.assertNotEqual(label[1], label[2])
        with self.assertRaises(ValueError):
            Graph(2, [(0, 1)], directed=True).components()

    def test_12_course_cycles_against_all_vertex_orders(self):
        candidates = [(i, j) for i in range(3) for j in range(3)]
        for mask in range(512):
            edges = [e for index, e in enumerate(candidates) if mask >> index & 1]
            valid = []
            for order in permutations(range(3)):
                position = {v: i for i, v in enumerate(order)}
                if all((position[a] < position[b] for a, b in edges)):
                    valid.append(order)
            prerequisites = [(b, a) for a, b in edges]
            actual = course_order(3, prerequisites)
            self.assertEqual(actual is not None, bool(valid))
            self.assertEqual(can_finish(3, prerequisites), bool(valid))
            if actual is not None:
                self.assertIn(actual, valid)

    def test_13_course_domain_and_duplicate_edges(self):
        self.assertEqual(course_order(0, []), ())
        self.assertEqual(course_order(2, [(1, 0), (1, 0)]), (0, 1))
        for n, pairs in [(-1, []), (2, [(2, 0)]), (2, [(0, -1)]), (2, [(1, 0, 1)])]:
            with self.assertRaises(ValueError):
                course_order(n, pairs)

    def test_14_undirected_parent_edge_identity(self):
        self.assertFalse(Graph(2, [(0, 1)]).undirected_cycle())
        self.assertTrue(Graph(2, [(0, 1), (0, 1)]).undirected_cycle())
        self.assertTrue(Graph(1, [(0, 0)]).undirected_cycle())

    def test_15_multiple_sources_against_minimum_single_source_cost(self):
        graph = Graph(5, [(0, 1), (1, 2), (2, 3)], directed=False)
        matrix = floyd(5, [(a, b) for u, v, w in graph.edges for a, b in ((u, v), (v, u))])
        for mask in range(32):
            sources = [i for i in range(5) if mask >> i & 1]
            distance, owner = multi_source(graph, sources + sources)
            for v in range(5):
                expected = min((matrix[s][v] for s in sources), default=10 ** 6)
                self.assertEqual(distance[v], None if expected == 10 ** 6 else expected)
                if distance[v] is not None:
                    self.assertIn(owner[v], sources)
                    self.assertEqual(matrix[owner[v]][v], expected)

    def test_16_binary_grid_against_floyd_with_route_witness(self):
        for bits in product((0, 1), repeat=6):
            grid = [list(bits[:3]), list(bits[3:])]
            edges = []
            for a in range(6):
                for b in range(6):
                    if a != b and (not bits[a]) and (not bits[b]) and (max(abs(a // 3 - b // 3), abs(a % 3 - b % 3)) == 1):
                        edges.append((a, b))
            expected = floyd(6, edges)[0][5] if not bits[0] and (not bits[5]) else 10 ** 6
            answer = shortest_binary_path(grid)
            self.assertEqual(answer is None, expected == 10 ** 6)
            if answer:
                self.assertEqual(answer.edge_distance, expected)
                self.assertEqual(answer.cells[0], (0, 0))
                self.assertEqual(answer.cells[-1], (1, 2))
                self.assertTrue(all((grid[r][c] == 0 for r, c in answer.cells)))
                self.assertTrue(all((max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1 for a, b in zip(answer.cells, answer.cells[1:]))))

    def test_17_grid_domains_empty_and_diagonal_unit(self):
        self.assertIsNone(shortest_binary_path([]))
        self.assertIsNone(shortest_binary_path([[]]))
        self.assertEqual(shortest_binary_path([[0]]).edge_distance, 0)
        self.assertEqual(len(shortest_binary_path([[0, 1], [1, 0]]).cells), 2)
        for grid in ([[0], [0, 0]], [[2]], [[True]]):
            with self.assertRaises(ValueError):
                shortest_binary_path(grid)

    def test_18_rotting_against_synchronous_rounds(self):
        for cells in product((0, 1, 2), repeat=6):
            grid = [list(cells[:3]), list(cells[3:])]
            self.assertEqual(oranges_rotting(grid), synchronous_rot(grid))

    def test_19_rotting_empty_no_source_and_blocked(self):
        self.assertEqual(oranges_rotting([]), 0)
        self.assertEqual(oranges_rotting([[0, 2]]), 0)
        self.assertEqual(oranges_rotting([[1]]), -1)
        self.assertEqual(oranges_rotting([[2, 0, 1]]), -1)
        self.assertEqual(oranges_rotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]), 4)

    def test_20_gates_against_independent_all_pairs_distances(self):
        for values in product((-1, 0, None), repeat=4):
            grid = [list(values[:2]), list(values[2:])]
            edges = [(a, b) for a in range(4) for b in range(4) if values[a] != -1 and values[b] != -1 and (abs(a // 2 - b // 2) + abs(a % 2 - b % 2) == 1)]
            distance = floyd(4, edges)
            gates = [i for i, v in enumerate(values) if v == 0]
            actual = walls_and_gates(grid)
            for i, value in enumerate(values):
                expected = min((distance[g][i] for g in gates), default=10 ** 6)
                self.assertEqual(actual[i // 2][i % 2], -1 if value == -1 else None if expected == 10 ** 6 else expected)

    def test_21_gates_explicit_empty_domain_and_ownership(self):
        source = [[0, None, -1], [None, None, None]]
        before = [row.copy() for row in source]
        self.assertEqual(walls_and_gates(source), ((0, 1, -1), (1, 2, 3)))
        self.assertEqual(source, before)
        for grid in ([[2147483647]], [[True]], [[None], [None, None]]):
            with self.assertRaises(ValueError):
                walls_and_gates(grid)

    def test_22_word_ladder_against_pairwise_hamming_graph(self):
        words = ['aa', 'ab', 'ba', 'bb']
        for mask in range(16):
            dictionary = [w for i, w in enumerate(words) if mask >> i & 1]
            for begin, end in product(words, repeat=2):
                vertices = list(dict.fromkeys([begin] + dictionary))
                queue = deque([(begin, 1)])
                seen = {begin}
                expected = 0
                while queue:
                    word, length = queue.popleft()
                    if word == end:
                        expected = length
                        break
                    for candidate in dictionary:
                        if candidate not in seen and sum((a != b for a, b in zip(word, candidate))) == 1:
                            seen.add(candidate)
                            queue.append((candidate, length + 1))
                answer = word_ladder(begin, end, dictionary)
                self.assertEqual(0 if answer is None else len(answer), expected)
                if answer:
                    self.assertEqual(answer[0], begin)
                    self.assertEqual(answer[-1], end)
                    self.assertTrue(all((w in dictionary for w in answer[1:])))

    def test_23_word_ladder_domain(self):
        for args in [('', '', []), ('a', 'bb', []), ('A', 'b', []), ('a', 'b', ['cc']), ('a', 'b', ['é'])]:
            with self.assertRaises(ValueError):
                word_ladder(*args)

    def test_24_word_identity_duplicate_sources_and_edge_count(self):
        self.assertEqual(word_ladder('hit', 'hit', []), ('hit',))
        self.assertEqual(word_ladder('aa', 'ab', (word for word in ['aa', 'ab', 'ab'])), ('aa', 'ab'))
        words = ['hit', 'hot', 'dot', 'dog', 'cog', 'hot']
        before = words.copy()
        route = word_ladder('hit', 'cog', words)
        self.assertEqual(len(route), 5)
        self.assertEqual(len(route) - 1, 4)
        self.assertEqual(len(route), len(set(route)))
        self.assertEqual(words, before)

    def test_25_clone_preserves_identity_aliases_and_absent_slots(self):
        a, b, c = (Link(7), Link(7), Link(7))
        a.neighbors = [a, b, b, c, None]
        b.neighbors = [a]
        copy = clone_graph(a)
        self.assertIsNot(copy, a)
        self.assertIs(copy.neighbors[0], copy)
        self.assertIs(copy.neighbors[1], copy.neighbors[2])
        self.assertIsNot(copy.neighbors[1], copy.neighbors[3])
        self.assertIs(copy.neighbors[1].neighbors[0], copy)
        self.assertIsNone(copy.neighbors[4])

    def test_26_clone_has_independent_mutable_objects(self):
        a, b = (Link(1), Link(2))
        a.neighbors = [b]
        copy = clone_graph(a)
        b.value = 99
        a.neighbors.clear()
        self.assertEqual(copy.neighbors[0].value, 2)
        copy.value = 88
        self.assertEqual(a.value, 1)

    def test_27_clone_deep_chain_without_recursion(self):
        root = Link(0)
        tail = root
        for i in range(1, 5000):
            tail.neighbors = [Link(i)]
            tail = tail.neighbors[0]
        copy = clone_graph(root)
        original = root
        for i in range(5000):
            self.assertIsNot(copy, original)
            self.assertEqual(copy.value, i)
            if i < 4999:
                copy = copy.neighbors[0]
                original = original.neighbors[0]

    def test_28_clone_empty_and_invalid(self):
        self.assertIsNone(clone_graph(None))
        bad = Link(1)
        bad.neighbors = [42]
        with self.assertRaises(ValueError):
            clone_graph(bad)
        with self.assertRaises(ValueError):
            clone_graph(Link(True))

    def test_29_reused_word_search_has_path_local_state(self):
        rows = ['#AB']
        self.assertFalse(word_exists(rows, '#A#'))
        self.assertTrue(word_exists(['#A#'], '#A#'))
        self.assertTrue(word_exists(['😀#'], '😀#'))
        self.assertTrue(word_exists([], ''))
        self.assertEqual(rows, ['#AB'])

    def test_30_grid_input_ownership_and_island_connectivity(self):
        grid = [[0, 0], [0, 0]]
        before = [row.copy() for row in grid]
        shortest_binary_path(grid)
        self.assertEqual(grid, before)
        oranges = [[2, 1], [0, 1]]
        before = [row.copy() for row in oranges]
        oranges_rotting(oranges)
        self.assertEqual(oranges, before)
        self.assertEqual(number_islands(['10', '01']), 2)
        self.assertEqual(number_islands(['110', '100', '001']), 2)

    def test_31_bfs_minimizes_edges_rather_than_weight(self):
        graph = Graph(3, [(0, 2, 10), (0, 1, 1), (1, 2, 1)], directed=True)
        self.assertEqual(graph.shortest_path(0, 2), [0, 2])
        self.assertEqual(graph.dijkstra(0)[2], 2)
        branch = Graph(4, [(0, 1), (1, 2), (2, 3), (0, 3)], directed=True)
        self.assertEqual(branch.dfs(0)[0], [0, 1, 2, 3])
        self.assertEqual(branch.shortest_path(0, 3), [0, 3])

    def test_32_eager_gray_siblings_are_not_active_ancestors(self):
        edges = [(0, 1), (0, 2), (2, 1)]
        graph = Graph(3, edges, directed=True)
        gray = {0}
        pending = [0]
        false_cycle = False
        while pending:
            vertex = pending.pop()
            for arc in graph.adj[vertex]:
                if arc.to in gray:
                    false_cycle = True
                    break
                gray.add(arc.to)
                pending.append(arc.to)
            if false_cycle:
                break
        self.assertTrue(false_cycle)
        self.assertIsNotNone(graph.dfs_topological())
if __name__ == '__main__':
    unittest.main()
