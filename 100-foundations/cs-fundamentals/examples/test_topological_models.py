import unittest
from itertools import permutations, product
from graphlib import TopologicalSorter
from topological_models import *

def paths(graph, start):
    result = []
    stack = [((start,), (), 0)]
    while stack:
        vertices, edges, cost = stack.pop()
        result.append((vertices, edges, cost))
        for arc in graph.adj[vertices[-1]]:
            if arc.to not in vertices:
                stack.append((vertices + (arc.to,), edges + (arc.edge_id,), cost + arc.weight))
    return result

class TopologicalChecks(unittest.TestCase):

    def test_01_original_fifo_trace_and_lexical_policy(self):
        graph = Graph(5, [(0, 1), (0, 2), (1, 2), (1, 3), (1, 4), (2, 3)], directed=True)
        self.assertEqual(kahn(graph).order, (0, 1, 2, 4, 3))
        self.assertEqual(kahn(graph, lexical=True).order, (0, 1, 2, 3, 4))
        self.assertFalse(kahn(graph).unique)

    def test_02_all_small_graphs_against_every_permutation(self):
        candidates = [(a, b) for a in range(3) for b in range(3)]
        for mask in range(512):
            edges = [e for i, e in enumerate(candidates) if mask >> i & 1]
            graph = Graph(3, edges, directed=True)
            valid = []
            for order in permutations(range(3)):
                rank = {v: i for i, v in enumerate(order)}
                if all((rank[a] < rank[b] for a, b in edges)):
                    valid.append(order)
            result = kahn(graph)
            self.assertEqual(result.order is not None, bool(valid))
            self.assertEqual(set(all_orders(graph)), set(valid))
            if valid:
                self.assertIn(result.order, valid)
                self.assertEqual(result.unique, len(valid) == 1)
                self.assertEqual(kahn(graph, lexical=True).order, min(valid))
            else:
                self.assertIsNone(result.unique)

    def test_03_blocked_descendant_is_not_a_cycle_vertex(self):
        result = kahn(Graph(3, [(0, 1), (1, 0), (1, 2)], directed=True))
        self.assertIsNone(result.order)
        self.assertEqual(result.blocked, (0, 1, 2))
        self.assertEqual(result.prefix, ())

    def test_04_independent_prefix_survives_a_blocked_component(self):
        result = kahn(Graph(5, [(0, 1), (1, 0), (1, 2), (3, 4)], directed=True))
        self.assertEqual(result.prefix, (3, 4))
        self.assertEqual(result.blocked, (0, 1, 2))

    def test_05_parallel_dependency_counts_balance(self):
        graph = Graph(2, [(0, 1), (0, 1)], directed=True)
        self.assertEqual(kahn(graph), Topology((0, 1), (0, 1), (), True))
        self.assertEqual(all_orders(graph), ((0, 1),))

    def test_06_empty_and_self_loop_are_distinct(self):
        self.assertEqual(kahn(Graph(0, directed=True)), Topology((), (), (), True))
        self.assertEqual(all_orders(Graph(0, directed=True)), ((),))
        self.assertIsNone(kahn(Graph(1, [(0, 0)], directed=True)).order)
        self.assertTrue(can_finish(0, []))

    def test_07_graph_and_frontier_policy_domains(self):
        with self.assertRaises(ValueError):
            kahn(Graph(2, [(0, 1)]))
        with self.assertRaises(ValueError):
            kahn(Graph(0, directed=True), lexical=1)

    def test_08_course_orientation_and_dfs_reference(self):
        pairs = [(1, 0), (2, 1)]
        self.assertEqual(find_order(3, pairs), (0, 1, 2))
        self.assertEqual(find_order_dfs(3, pairs), (0, 1, 2))
        self.assertIsNone(find_order_dfs(2, [(0, 1), (1, 0)]))
        with self.assertRaises(ValueError):
            find_order(2, [(2, 0)])

    def test_09_deep_dfs_uses_reviewed_explicit_frames(self):
        self.assertEqual(find_order_dfs(5000, [(i + 1, i) for i in range(4999)]), tuple(range(5000)))

    def test_10_generations_are_not_shortest_hop_layers(self):
        graph = Graph(4, [(0, 1), (1, 2), (2, 3), (0, 3)], directed=True)
        self.assertEqual(generations(graph), ((0,), (1,), (2,), (3,)))
        self.assertEqual(graph.bfs(0)[1][3], 1)

    def test_11_generation_indices_match_longest_source_path_lengths(self):
        candidates = [(a, b) for a in range(4) for b in range(a + 1, 4)]
        for mask in range(64):
            graph = Graph(4, [e for i, e in enumerate(candidates) if mask >> i & 1], directed=True)
            incoming = [sum(1 for _, target, _ in graph.edges if target == v) for v in range(graph.size)]
            reference = [0] * 4
            for start in range(4):
                if incoming[start]:
                    continue
                for vertices, edges, cost in paths(graph, start):
                    reference[vertices[-1]] = max(reference[vertices[-1]], len(vertices) - 1)
            actual = generations(graph)
            rank = {v: i for i, row in enumerate(actual) for v in row}
            self.assertEqual([rank[v] for v in range(4)], reference)

    def test_12_generations_cycle_and_empty(self):
        self.assertEqual(generations(Graph(0, directed=True)), ())
        self.assertIsNone(generations(Graph(2, [(0, 1), (1, 0)], directed=True)))

    def test_13_declared_build_projects_and_direction(self):
        self.assertEqual(find_build_order(['generate', 'compile', 'test'], [('generate', 'compile'), ('compile', 'test')]), ('generate', 'compile', 'test'))
        for pairs in [[('missing', 'compile')], [('generate', 'missing')]]:
            with self.assertRaises(ValueError):
                find_build_order(['generate', 'compile'], pairs)

    def test_14_build_identifiers_and_edge_multiplicity(self):
        for labels in [['a', 'a'], [''], [1]]:
            with self.assertRaises(ValueError):
                find_build_order(labels, [])
        self.assertEqual(find_build_order(['a', 'b'], [('a', 'b'), ('a', 'b')]), ('a', 'b'))

    def test_15_build_cycle_diagnostics_and_empty_build(self):
        with self.assertRaises(BuildCycle) as caught:
            find_build_order(['a', 'b', 'leaf', 'x', 'y'], [('a', 'b'), ('b', 'a'), ('b', 'leaf'), ('x', 'y')])
        self.assertEqual(caught.exception.prefix, ('x', 'y'))
        self.assertEqual(caught.exception.blocked, ('a', 'b', 'leaf'))
        self.assertEqual(find_build_order([], []), ())

    def test_16_project_lexical_order_uses_labels_not_declaration_rank(self):
        projects = ['z', 'b', 'a']
        before = projects.copy()
        dependencies = [('a', 'b')]
        self.assertEqual(find_build_order(projects, dependencies), ('z', 'a', 'b'))
        self.assertEqual(find_build_order(projects, dependencies, lexical=True), ('a', 'b', 'z'))
        self.assertEqual(projects, before)

    def test_17_alien_dictionary_original_example(self):
        self.assertEqual(alien_order(['wrt', 'wrf', 'er', 'ett', 'rftt']), Alien('wertf', True, None))

    def test_18_alien_prefix_cycle_and_empty_success(self):
        self.assertEqual(alien_order(['abc', 'ab']).error, 'prefix')
        self.assertEqual(alien_order(['z', 'x', 'z']).error, 'cycle')
        self.assertEqual(alien_order([]), Alien('', True, None))
        self.assertEqual(alien_order(['', '']), Alien('', True, None))

    def test_19_only_first_word_difference_constrains_symbols(self):
        self.assertEqual(alien_order(['az', 'ba', 'zb']), Alien('abz', True, None))

    def test_20_repeated_alien_edge_is_counted_once(self):
        self.assertEqual(alien_order(['za', 'zb', 'ca', 'cb']), Alien('abzc', False, None))

    def test_21_word_internal_order_and_isolated_symbols(self):
        self.assertEqual(alien_order(['cba']), Alien('abc', False, None))
        self.assertEqual(alien_order(['aaaa']), Alien('a', True, None))

    def test_22_unicode_codepoints_and_canonical_ties(self):
        self.assertEqual(alien_order(['\ue000', '😀']), Alien('\ue000😀', True, None))
        self.assertEqual(alien_order(['😀\ue000']), Alien('\ue000😀', False, None))

    def test_23_alien_against_every_observed_alphabet_permutation(self):
        words = ['', 'a', 'b', 'aa', 'ab', 'ba', 'bb']
        for dictionary in product(words, repeat=3):
            alphabet = sorted(set(''.join(dictionary)))
            valid = []
            for candidate in permutations(alphabet):
                rank = {c: i for i, c in enumerate(candidate)}
                keys = [tuple((rank[c] for c in word)) for word in dictionary]
                if all((a <= b for a, b in zip(keys, keys[1:]))):
                    valid.append(''.join(candidate))
            actual = alien_order(dictionary)
            if valid:
                self.assertEqual(actual.order, min(valid))
                self.assertEqual(actual.unique, len(valid) == 1)
            else:
                self.assertIsNone(actual.order)

    def test_24_alien_input_type(self):
        with self.assertRaises(ValueError):
            alien_order(['a', None])

    def test_25_signed_longest_routes_against_path_enumeration(self):
        candidates = [(a, b) for a in range(4) for b in range(a + 1, 4)]
        for mask in range(64):
            graph = Graph(4, [(a, b, (-3, 0, 2, 5, -1, 4)[i]) for i, (a, b) in enumerate(candidates) if mask >> i & 1], directed=True)
            for start, target in product(range(4), repeat=2):
                reference = [item for item in paths(graph, start) if item[0][-1] == target]
                actual = longest_route(graph, start, target)
                self.assertEqual(actual is None, not reference)
                if actual:
                    self.assertEqual(actual.cost, max((item[2] for item in reference)))
                    self.assertEqual(actual.vertices[0], start)
                    self.assertEqual(actual.vertices[-1], target)
                    self.assertEqual(sum((graph.edges[i][2] for i in actual.edge_ids)), actual.cost)
                    self.assertTrue(all((graph.edges[e][:2] == (a, b) for a, b, e in zip(actual.vertices, actual.vertices[1:], actual.edge_ids))))

    def test_26_parallel_negative_unreachable_and_empty_routes(self):
        graph = Graph(3, [(0, 1, -5), (0, 1, -2)], directed=True)
        self.assertEqual(longest_route(graph, 0, 1), Route(-2, (0, 1), (1,)))
        self.assertIsNone(longest_route(graph, 0, 2))
        self.assertEqual(longest_route(graph, 0, 0), Route(0, (0,), ()))

    def test_27_longest_route_domain(self):
        for graph in [Graph(2, [(0, 1)]), Graph(2, [(0, 1), (1, 0)], directed=True)]:
            with self.assertRaises(ValueError):
                longest_route(graph, 0, 1)
        with self.assertRaises(ValueError):
            longest_route(Graph(0, directed=True), 0, 0)

    def test_28_critical_times_and_path_against_all_source_paths(self):
        candidates = [(a, b) for a in range(4) for b in range(a + 1, 4)]
        for mask in range(64):
            graph = Graph(4, [e for i, e in enumerate(candidates) if mask >> i & 1], directed=True)
            incoming = [sum(1 for _, target, _ in graph.edges if target == v) for v in range(graph.size)]
            source_paths = [item[0] for start in range(4) if not incoming[start] for item in paths(graph, start)]
            for duration in [(0, 0, 0, 0), (1, 1, 1, 1), (3, 2, 5, 4), (0, 2, 0, 1)]:
                expected = [max((sum((duration[v] for v in path)) for path in source_paths if path[-1] == target)) for target in range(4)]
                actual = critical_path(graph, duration)
                self.assertEqual(actual.finishes, tuple(expected))
                self.assertEqual(actual.starts, tuple((expected[v] - duration[v] for v in range(4))))
                self.assertEqual(actual.makespan, max(expected))
                self.assertEqual(sum((duration[v] for v in actual.path)), actual.makespan)
                self.assertFalse(incoming[actual.path[0]])
                self.assertFalse(graph.adj[actual.path[-1]])
                self.assertTrue(all((any((arc.to == b for arc in graph.adj[a])) for a, b in zip(actual.path, actual.path[1:]))))

    def test_29_duration_contract_exactness_and_empty(self):
        self.assertEqual(critical_path(Graph(0, directed=True), []), Critical((), (), 0, ()))
        graph = Graph(2, [(0, 1)], directed=True)
        self.assertEqual(critical_path(graph, [10 ** 100, 10 ** 100]).makespan, 2 * 10 ** 100)
        for graph, values in [(graph, [-1, 1]), (graph, [1]), (graph, [True, 1]), (Graph(1, [(0, 0)], directed=True), [1])]:
            with self.assertRaises(ValueError):
                critical_path(graph, values)

    def test_30_graphlib_releases_successors_only_after_done(self):
        sorter = TopologicalSorter({'compile': {'generate'}, 'tests': {'compile'}, 'docs': set()})
        sorter.prepare()
        self.assertEqual(set(sorter.get_ready()), {'generate', 'docs'})
        self.assertEqual(sorter.get_ready(), ())
        sorter.done('generate')
        self.assertEqual(sorter.get_ready(), ('compile',))
        sorter.done('docs', 'compile')
        self.assertEqual(sorter.get_ready(), ('tests',))
        sorter.done('tests')
        self.assertFalse(sorter.is_active())
if __name__ == '__main__':
    unittest.main()
