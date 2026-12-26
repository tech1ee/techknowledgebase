import unittest,itertools,random
from dataclasses import replace,FrozenInstanceError
from flow_models import FlowNetwork,verify,bipartite_matching,project_selection

def cut_minimum(network,s,t):
    return min(sum(c for u,v,c in network.edges if(mask>>u&1)and not(mask>>v&1))for mask in range(1<<network.size)if mask>>s&1 and not(mask>>t&1))

def family():
    pairs=[(u,v)for u in range(3)for v in range(3)if u!=v]
    for capacities in itertools.product([None,0,1,2],repeat=6):yield FlowNetwork(3,[(u,v,c)for(u,v),c in zip(pairs,capacities)if c is not None])

class FlowTests(unittest.TestCase):
    def check_result(self,g,s,t,algorithm):
        result=g.solve(s,t,algorithm);self.assertTrue(verify(g,s,t,result));self.assertEqual(result.value,cut_minimum(g,s,t));return result
    def test_01_all4096_edmonds_karp_cut_oracle(self):
        for g in family():self.check_result(g,0,2,'edmonds_karp')
    def test_02_all4096_dinic_cut_oracle(self):
        for g in family():self.check_result(g,0,2,'dinic')
    def test_03_all4096_dfs_cut_oracle(self):
        for g in family():self.check_result(g,0,2,'dfs')
    def test_04_all64_binary_graphs_all_terminal_pairs(self):
        pairs=[(u,v)for u in range(3)for v in range(3)if u!=v]
        for mask in range(64):
            g=FlowNetwork(3,[(u,v,1)for i,(u,v)in enumerate(pairs)if mask>>i&1])
            for s,t in itertools.permutations(range(3),2):
                for algorithm in['dfs','edmonds_karp','dinic']:self.check_result(g,s,t,algorithm)
    def test_05_reverse_cancellation_actual_trace(self):
        g=FlowNetwork(4,[(0,1,1),(1,2,1),(2,3,1),(0,2,1),(1,3,1)]);r=self.check_result(g,0,3,'dfs');self.assertGreater(r.cancellation_arcs,0);self.assertEqual(r.flows,(1,0,1,1,1))
    def test_06_sink_capacity_bound_thirteen(self):
        g=FlowNetwork(4,[(0,1,10),(0,2,10),(1,3,5),(2,3,8),(1,2,2),(2,1,5)])
        for a in['dfs','edmonds_karp','dinic']:self.assertEqual(self.check_result(g,0,3,a).value,13)
    def test_07_parallel_edges_never_overwritten(self):
        g=FlowNetwork(2,[(0,1,3),(0,1,4)])
        for a in['dfs','edmonds_karp','dinic']:self.assertEqual(self.check_result(g,0,1,a).flows,(3,4))
    def test_08_antiparallel_original_edges_keep_identity(self):
        g=FlowNetwork(3,[(0,1,3),(1,0,7),(1,2,3),(2,1,5)])
        for a in['dfs','edmonds_karp','dinic']:self.assertEqual(self.check_result(g,0,2,a).flows,(3,0,3,0))
    def test_09_self_loops_zero_edges(self):
        g=FlowNetwork(3,[(0,0,99),(0,1,0),(0,1,2),(1,1,7),(1,2,2),(2,2,9)])
        for a in['dfs','edmonds_karp','dinic']:
            r=self.check_result(g,0,2,a);self.assertEqual(r.flows,(0,0,2,0,2,0))
    def test_10_disconnected_sink_and_empty_edges(self):
        for g in[FlowNetwork(2),FlowNetwork(4,[(0,1,9),(2,3,8)])]:self.assertEqual(self.check_result(g,0,g.size-1,'dinic').value,0)
    def test_11_invalid_sizes_capacities_endpoints(self):
        for n in[-1,True,1.5]:
            with self.assertRaises(ValueError):FlowNetwork(n)
        for edge in[(0,1,-1),(0,1,True),(0,1,1.5),(0,2,1),(True,1,1),(0,)]:
            with self.assertRaises(ValueError):FlowNetwork(2,[edge])
    def test_12_equal_source_sink_invalid_terminals_algorithm(self):
        g=FlowNetwork(2)
        for args in[(0,0),(0,2),(-1,1),(True,1)]:
            with self.assertRaises(ValueError):g.solve(*args)
        with self.assertRaises(ValueError):FlowNetwork(0).solve(0,0)
        with self.assertRaises(ValueError):g.solve(0,1,'unknown')
    def test_13_exact_total_above_long(self):
        h=2**100;g=FlowNetwork(4,[(0,1,h),(0,2,h),(1,3,h),(2,3,h)])
        for a in['dfs','edmonds_karp','dinic']:self.assertEqual(self.check_result(g,0,3,a).value,2**101)
    def test_14_snapshot_and_repeat_query(self):
        edges=[[0,1,5]];g=FlowNetwork(2,edges);edges[0][2]=0
        self.assertEqual(g.solve(0,1),g.solve(0,1));self.assertEqual(g.solve(1,0).value,0)
        with self.assertRaises(FrozenInstanceError):g.size=4
    def test_15_cut_lists_original_edges_only(self):
        g=FlowNetwork(3,[(0,1,2),(2,1,7),(0,2,0)]);r=g.solve(0,2)
        self.assertEqual(r.value,0);self.assertEqual(r.cut_edges,(2,));self.assertTrue(verify(g,0,2,r))
    def test_16_validator_rejects_capacity_conservation_cut_and_side_errors(self):
        g=FlowNetwork(3,[(0,1,3),(1,2,3)]);r=g.solve(0,2)
        for bad in[replace(r,flows=(4,4)),replace(r,flows=(3,2)),replace(r,value=2),replace(r,cut_edges=()),replace(r,source_side=frozenset({0,2})),replace(r,flows=(True,True))]:
            with self.assertRaises(ValueError):verify(g,0,2,bad)
    def test_17_dinic_phase_distances_increase(self):
        g=FlowNetwork(4,[(0,3,1),(0,1,2),(1,3,1),(1,2,1),(2,3,1)]);r=self.check_result(g,0,3,'dinic')
        self.assertEqual(r.phase_levels,(1,2,3));self.assertEqual(r.value,3)
    def test_18_deep_iterative_chain_all_algorithms(self):
        g=FlowNetwork(10000,[(i,i+1,1)for i in range(9999)])
        for a in['dfs','edmonds_karp','dinic']:
            r=g.solve(0,9999,a);self.assertEqual(r.value,1);self.assertTrue(verify(g,0,9999,r))
    def test_19_random_multigraphs_against_all_cuts(self):
        rng=random.Random(47)
        for _ in range(200):
            g=FlowNetwork(5,[(rng.randrange(5),rng.randrange(5),rng.randrange(5))for _ in range(rng.randrange(14))])
            for a in['dfs','edmonds_karp','dinic']:self.check_result(g,0,4,a)
    def test_20_terminal_incoming_and_outgoing_arcs(self):
        g=FlowNetwork(4,[(1,0,8),(0,1,3),(1,3,3),(3,2,7),(2,0,5)])
        for a in['dfs','edmonds_karp','dinic']:self.check_result(g,0,3,a)
    def test_21_all512_bipartite_graphs_matching_and_cover(self):
        pairs=list(itertools.product(range(3),repeat=2))
        for mask in range(512):
            edges=[e for i,e in enumerate(pairs)if mask>>i&1];best=0
            for count in range(4):
                for subset in itertools.combinations(edges,count):
                    if len({u for u,_ in subset})==count==len({v for _,v in subset}):best=max(best,count)
            for a in['edmonds_karp','dinic']:
                r=bipartite_matching(3,3,edges,a);self.assertEqual(r.size,best);self.assertEqual(len(r.left_cover)+len(r.right_cover),best);self.assertTrue(all(u in r.left_cover or v in r.right_cover for u,v in edges));self.assertEqual(len({u for u,_ in r.pairs}),r.size);self.assertEqual(len({v for _,v in r.pairs}),r.size)
    def test_22_matching_zero_based_duplicates_empty_partitions(self):
        r=bipartite_matching(2,2,[(0,0),(0,0),(0,1),(1,0)]);self.assertEqual(r.size,2);self.assertEqual(set(r.pairs),{(0,1),(1,0)})
        self.assertEqual(bipartite_matching(0,3,[]).size,0);self.assertEqual(bipartite_matching(3,0,[]).size,0)
    def test_23_matching_invalid_domain(self):
        for left,right,edges in[(-1,2,[]),(True,2,[]),(2,2,[(2,0)]),(2,2,[(0,2)]),(2,2,[(False,0)])]:
            with self.assertRaises(ValueError):bipartite_matching(left,right,edges)
    def test_24_project_selection_exhaustive_closed_subsets(self):
        pairs=list(itertools.product(range(3),repeat=2))
        for profits in itertools.product([-2,0,3],repeat=3):
            for depmask in range(1<<len(pairs)):
                deps=[p for i,p in enumerate(pairs)if depmask>>i&1];best=max(sum(profits[v]for v in range(3)if mask>>v&1)for mask in range(8)if all(not(mask>>u&1)or(mask>>v&1)for u,v in deps));r=project_selection(profits,deps)
                self.assertEqual(r.profit,best);self.assertEqual(sum(profits[v]for v in r.chosen),best);self.assertTrue(all(u not in r.chosen or v in r.chosen for u,v in deps))
    def test_25_project_dependency_direction_and_finite_penalty(self):
        r=project_selection([10,-7,2],[(0,1)]);self.assertEqual((r.profit,r.chosen,r.cut_value),(5,frozenset({0,1,2}),7))
        self.assertEqual(project_selection([10,-100],[(0,1)]).profit,0)
    def test_26_project_empty_negative_huge_cycle_and_self_dependency(self):
        self.assertEqual(project_selection([],[]).profit,0);self.assertEqual(project_selection([-1,-2],[]).profit,0)
        self.assertEqual(project_selection([2**100,-1],[(0,1),(1,0),(0,0)]).profit,2**100-1)
    def test_27_project_invalid_inputs(self):
        for profits,deps in[([True],[]),([1],[(0,1)]),([1],[(0,)]),([1],[(False,0)])]:
            with self.assertRaises(ValueError):project_selection(profits,deps)
    def test_28_augmentation_statistics_are_not_flow_units(self):
        r=FlowNetwork(2,[(0,1,2**100)]).solve(0,1,'dfs');self.assertEqual(r.augmentations,1);self.assertEqual(r.value,2**100)
    def test_29_zero_cut_includes_zero_original_arc(self):
        g=FlowNetwork(2,[(0,1,0)]);r=g.solve(0,1);self.assertEqual(r.cut_edges,(0,));self.assertEqual(r.flows,(0,));self.assertTrue(verify(g,0,1,r))
    def test_30_general_circulation_certificate_is_feasible(self):
        g=FlowNetwork(3,[(0,1,2),(1,2,2),(1,1,5)]);r=g.solve(0,2);self.assertTrue(verify(g,0,2,replace(r,flows=(2,2,3))))

if __name__=='__main__':unittest.main()
