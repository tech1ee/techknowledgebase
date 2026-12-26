"""Independent path/subset/deletion references for advanced graph contracts."""
import itertools,random,unittest
from graph_models import Graph
from advanced_models import astar,bidirectional_bfs,strongly_connected,separators,two_sat
from shortest_models import bellman_ford,floyd_warshall,johnson,edge_budget,finite,UNBOUNDED,UNREACHABLE

def reach(g,start,removed_vertex=None,removed_edge=None):
    if start==removed_vertex:return set()
    seen={start};stack=[start]
    while stack:
        for a in g.adj[stack.pop()]:
            if a.edge_id!=removed_edge and a.to!=removed_vertex and a.to not in seen:seen.add(a.to);stack.append(a.to)
    return seen

def reference(g,s,t):
    best=None;stack=[(s,0,frozenset({s}))]
    while stack:
        u,cost,seen=stack.pop()
        if u==t:best=cost if best is None else min(best,cost);continue
        for a in g.adj[u]:
            if a.to not in seen:stack.append((a.to,cost+a.weight,seen|{a.to}))
    return best

def components(g,rv=None,re=None):
    left=set(range(g.size))-{rv};count=0
    while left:
        count+=1;left-=reach(g,next(iter(left)),rv,re)
    return count

def witness(test,g,s,t,r,cost):
    test.assertEqual(None if r is None else r.cost,cost)
    if r is None:return
    test.assertEqual((r.vertices[0],r.vertices[-1]),(s,t));test.assertEqual(len(r.vertices)-1,len(r.edge_ids));total=0
    for u,v,i in zip(r.vertices,r.vertices[1:],r.edge_ids):
        candidates=[a for a in g.adj[u]if a.edge_id==i and a.to==v];test.assertEqual(len(candidates),1);total+=candidates[0].weight
    test.assertEqual(total,r.cost)

class AdvancedChecks(unittest.TestCase):
    def test_astar_all729_weighted_digraphs_zero_heuristic(self):
        pairs=[(u,v)for u in range(3)for v in range(3)if u!=v]
        for values in itertools.product(range(3),repeat=6):
            g=Graph(3,[(u,v,w-1)for(u,v),w in zip(pairs,values)if w],directed=True)
            for s in range(3):
                for t in range(3):witness(self,g,s,t,astar(g,s,t),reference(g,s,t))
    def test_astar_seeded_admissible_inconsistent_heuristics(self):
        rng=random.Random(271)
        for _ in range(200):
            g=Graph(5,[(rng.randrange(5),rng.randrange(5),rng.randrange(8))for _ in range(12)],directed=True)
            for t in range(5):
                d=[reference(g,u,t)for u in range(5)];h=[rng.randrange(x+1)if x is not None else rng.randrange(10)for x in d]
                for s in range(5):witness(self,g,s,t,astar(g,s,t,lambda u,t:h[u]),d[s])
    def test_astar_requires_actual_reopening(self):
        g=Graph(4,[(0,1,3),(0,2,1),(2,1,1),(1,3,2)],directed=True);h=(4,0,3,0)
        r=astar(g,0,3,lambda u,t:h[u]);witness(self,g,0,3,r,4);self.assertEqual(r.reopens,1)
        with self.assertRaises(ValueError):astar(g,0,3,lambda u,t:h[u],require_consistent=True)
    def test_astar_overestimate_counterexample(self):
        g=Graph(3,[(0,2,5),(0,1,1),(1,2,1)],directed=True)
        self.assertEqual(astar(g,0,2,lambda u,t:(0,100,0)[u]).cost,5);self.assertEqual(reference(g,0,2),2)
    def test_astar_consistency_and_zero_cost_cycles(self):
        g=Graph(4,[(0,1,0),(1,0,0),(1,2,1),(2,3,1),(0,3,9)],directed=True)
        r=astar(g,0,3,lambda u,t:(2,2,1,0)[u],require_consistent=True);witness(self,g,0,3,r,2);self.assertEqual(r.reopens,0)
    def test_astar_rejects_invalid_numeric_and_terminal_domains(self):
        g=Graph(2,[(0,1,1)],directed=True)
        for h in [(-1,0),(1,1),(True,0),(1.5,0),(float('nan'),0)]:
            with self.assertRaises(ValueError):astar(g,0,1,lambda u,t:h[u])
        for s,t in [(-1,1),(0,2),(True,1)]:
            with self.assertRaises(ValueError):astar(g,s,t)
        with self.assertRaises(ValueError):astar(Graph(2,[(1,1,-1)]),0,1)
        with self.assertRaises(ValueError):astar(g,0,1,require_consistent=1)
    def test_astar_exact_huge_parallel_original_edge_witness(self):
        g=Graph(3,[(0,1,2**100),(0,1,2**99),(1,2,3)],directed=True);r=astar(g,0,2)
        witness(self,g,0,2,r,2**99+3);self.assertEqual(r.edge_ids,(1,2))
    def test_astar_heuristic_cached_once_and_fresh_queries(self):
        g=Graph(3,[(0,1),(1,2)],directed=True);calls=[]
        r=astar(g,0,2,lambda u,t:(calls.append((u,t))or 0));self.assertEqual(calls,[(0,2),(1,2),(2,2)]);self.assertEqual(r,astar(g,0,2));self.assertIsNone(astar(g,2,0))
    def test_bidirectional_all4096_directed_graphs_every_pair(self):
        pairs=[(u,v)for u in range(4)for v in range(4)if u!=v]
        for mask in range(1<<12):
            g=Graph(4,[p for i,p in enumerate(pairs)if mask>>i&1],directed=True)
            for s in range(4):
                for t in range(4):witness(self,g,s,t,bidirectional_bfs(g,s,t),reference(g,s,t))
    def test_bidirectional_all64_undirected_graphs(self):
        pairs=list(itertools.combinations(range(4),2))
        for mask in range(64):
            g=Graph(4,[p for i,p in enumerate(pairs)if mask>>i&1])
            for s in range(4):
                for t in range(4):witness(self,g,s,t,bidirectional_bfs(g,s,t),reference(g,s,t))
    def test_bidirectional_loops_parallel_and_asymmetric_reverse(self):
        g=Graph(5,[(0,0),(0,1),(0,1),(1,2),(2,4),(3,4)],directed=True);witness(self,g,0,4,bidirectional_bfs(g,0,4),3);self.assertIsNone(bidirectional_bfs(g,4,0))
    def test_bidirectional_rejects_nonunit_even_outside_route(self):
        for w in [0,2,-1]:
            with self.assertRaises(ValueError):bidirectional_bfs(Graph(3,[(0,1),(2,2,w)]),0,1)
        with self.assertRaises(ValueError):bidirectional_bfs(Graph(0),0,0)
    def test_deep10000_iterative_astar_and_bidirectional(self):
        g=Graph(10000,[(v,v+1)for v in range(9999)],directed=True)
        self.assertEqual(astar(g,0,9999).cost,9999);self.assertEqual(bidirectional_bfs(g,0,9999).cost,9999)
    def test_scc_all4096_against_mutual_reachability(self):
        pairs=[(u,v)for u in range(4)for v in range(4)if u!=v]
        for mask in range(4096):
            g=Graph(4,[p for i,p in enumerate(pairs)if mask>>i&1],directed=True);r=strongly_connected(g);reachable=[reach(g,u)for u in range(4)]
            for u in range(4):
                for v in range(4):self.assertEqual(r.labels[u]==r.labels[v],v in reachable[u]and u in reachable[v])
            self.assertTrue(all(u<v for u,v in r.condensation_edges))
    def test_scc_empty_isolates_self_and_parallel(self):
        self.assertEqual(strongly_connected(Graph(0,directed=True)).groups,())
        g=Graph(4,[(0,0),(0,1),(0,1),(1,0),(1,2)],directed=True);r=strongly_connected(g)
        self.assertEqual(set(r.groups),{frozenset({0,1}),frozenset({2}),frozenset({3})});self.assertEqual(len(r.condensation_edges),1)
        with self.assertRaises(ValueError):strongly_connected(Graph(1))
    def test_scc_deep_chain_and_cycle_use_exit_frames(self):
        edges=[(v,v+1)for v in range(9999)];self.assertEqual(len(strongly_connected(Graph(10000,edges,directed=True)).groups),10000)
        self.assertEqual(len(strongly_connected(Graph(10000,edges+[(9999,0)],directed=True)).groups),1)
    def test_separators_all64_simple_graphs_deletion_reference(self):
        pairs=list(itertools.combinations(range(4),2))
        for mask in range(64):
            g=Graph(4,[p for i,p in enumerate(pairs)if mask>>i&1]);r=separators(g);base=components(g)
            self.assertEqual(r.bridges,tuple(i for i in range(len(g.edges))if components(g,re=i)>base))
            self.assertEqual(r.articulation,frozenset(v for v in range(4)if components(g,rv=v)>base))
    def test_separators_seeded200_multigraph_deletion_reference(self):
        rng=random.Random(314)
        for _ in range(200):
            g=Graph(5,[(rng.randrange(5),rng.randrange(5))for _ in range(12)]);r=separators(g);base=components(g)
            self.assertEqual(r.bridges,tuple(i for i in range(len(g.edges))if components(g,re=i)>base));self.assertEqual(r.articulation,frozenset(v for v in range(5)if components(g,rv=v)>base))
    def test_separators_parallel_parent_and_root_exceptions(self):
        r=separators(Graph(4,[(0,1),(0,1),(1,2),(1,1)]));self.assertEqual(r.bridges,(2,));self.assertEqual(r.articulation,frozenset({1}))
        self.assertEqual(separators(Graph(3,[(0,1),(0,2)])).articulation,frozenset({0}))
        self.assertEqual(separators(Graph(2,[(0,1)])).articulation,frozenset())
    def test_separators_empty_directed_refusal_and_deep_chain(self):
        self.assertEqual(separators(Graph(0)).bridges,())
        with self.assertRaises(ValueError):separators(Graph(1,directed=True))
        r=separators(Graph(10000,[(v,v+1)for v in range(9999)]));self.assertEqual(len(r.bridges),9999);self.assertEqual(len(r.articulation),9998)
    def test_two_sat_all1024_clause_subsets_two_variables(self):
        clauses=list(itertools.combinations_with_replacement([1,-1,2,-2],2))
        for mask in range(1<<len(clauses)):
            saved=[c for i,c in enumerate(clauses)if mask>>i&1];valid=[bits for bits in itertools.product([False,True],repeat=2)if all(any(bits[abs(x)-1]==(x>0)for x in c)for c in saved)];r=two_sat(2,saved)
            self.assertEqual(r is None,not valid)
            if r is not None:self.assertIn(r,valid)
    def test_two_sat_empty_units_tautology_contradiction(self):
        self.assertEqual(two_sat(0,[]),());self.assertEqual(two_sat(1,[(1,1)]),(True,));self.assertEqual(two_sat(1,[(-1,-1)]),(False,));self.assertIsNone(two_sat(1,[(1,1),(-1,-1)]));self.assertIsNotNone(two_sat(1,[(1,-1)]))
    def test_two_sat_invalid_signed_literal_domain(self):
        for n,c in [(-1,[]),(True,[]),(1,[(0,1)]),(1,[(2,1)]),(1,[(True,1)]),(1,[(1,)])]:
            with self.assertRaises(ValueError):two_sat(n,c)
    def test_shortest_companions_retain_negative_pair_states(self):
        g=Graph(5,[(0,1,2),(1,2,-3),(2,1,1),(3,4,-1)],directed=True)
        self.assertEqual(bellman_ford(g,0),(finite(0),UNBOUNDED,UNBOUNDED,UNREACHABLE,UNREACHABLE));self.assertEqual(floyd_warshall(g)[3][4],finite(-1))
        with self.assertRaises(ValueError):johnson(g)
    def test_shortest_johnson_corrected_potentials_and_matrix(self):
        g=Graph(4,[(0,1,3),(0,2,-2),(1,3,1),(3,2,2)],directed=True)
        self.assertEqual(johnson(g),floyd_warshall(g));self.assertEqual(johnson(g)[0],(finite(0),finite(3),finite(-2),finite(4)))
    def test_shortest_snapshot_budget_and_large_finite_values(self):
        g=Graph(3,[(0,1,2**100),(1,2,-2**99)],directed=True)
        self.assertEqual(edge_budget(g,0,1)[2],UNREACHABLE);self.assertEqual(edge_budget(g,0,2)[2],finite(2**99));self.assertEqual(floyd_warshall(g),johnson(g))
    def test_source_equal_target_and_no_route(self):
        g=Graph(2,directed=True)
        for fn in [astar,bidirectional_bfs]:self.assertEqual(fn(g,1,1).vertices,(1,));self.assertIsNone(fn(g,0,1))
    def test_strict_improvement_prevents_zero_cycle_parent_loop(self):
        g=Graph(3,[(0,1,0),(1,0,0),(1,2,0),(2,1,0)],directed=True);r=astar(g,0,2);self.assertEqual(r.vertices,(0,1,2));self.assertEqual(r.cost,0)

if __name__=='__main__':unittest.main()
