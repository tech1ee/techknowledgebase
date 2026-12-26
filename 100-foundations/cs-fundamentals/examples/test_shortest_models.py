import unittest,itertools,random
from graph_models import Graph
from shortest_models import Distance,finite,UNREACHABLE,UNBOUNDED,bellman_ford,edge_budget,floyd_warshall,dag_distances,johnson

def independent(g,source):
    n=g.size
    reach=[]
    for start in range(n):
        seen={start};todo=[start]
        while todo:
            for a in g.adj[todo.pop()]:
                if a.to not in seen:seen.add(a.to);todo.append(a.to)
        reach.append(seen)
    bad=set()
    for start in range(n):
        def cycles(u,seen,cost):
            for a in g.adj[u]:
                if a.to==start and cost+a.weight<0:bad.add(start)
                elif a.to not in seen:cycles(a.to,seen|{a.to},cost+a.weight)
        cycles(start,{start},0)
    best=[None]*n;best[source]=0
    def paths(u,seen,cost):
        for a in g.adj[u]:
            if a.to in seen:continue
            value=cost+a.weight
            if best[a.to]is None or value<best[a.to]:best[a.to]=value
            paths(a.to,seen|{a.to},value)
    paths(source,{source},0)
    return tuple(UNBOUNDED if any(k in reach[source]and v in reach[k]for k in bad)else UNREACHABLE if best[v]is None else finite(best[v])for v in range(n))

def family():
    pairs=[(u,v)for u in range(3)for v in range(3)if u!=v]
    for weights in itertools.product([None,-1,2],repeat=6):
        yield Graph(3,[(u,v,w)for(u,v),w in zip(pairs,weights)if w is not None],directed=True)

class ShortestTests(unittest.TestCase):
    def test_01_distance_states(self):
        self.assertNotEqual(UNREACHABLE,UNBOUNDED);self.assertEqual(finite(0).value,0)
        for args in [('bad',),('finite',None),('finite',True),('unbounded',1),('unreachable','x')]:
            with self.assertRaises(ValueError):Distance(*args)
    def test_02_empty_graph_contract(self):
        self.assertEqual(floyd_warshall(Graph(0)),());self.assertEqual(johnson(Graph(0)),())
        for function in [bellman_ford,dag_distances]:
            with self.assertRaises(ValueError):function(Graph(0),0)
    def test_03_729_bellman_reference(self):
        for g in family():
            for s in range(3):self.assertEqual(bellman_ford(g,s),independent(g,s))
    def test_04_729_floyd_reference(self):
        for g in family():self.assertEqual(floyd_warshall(g),tuple(independent(g,s)for s in range(3)))
    def test_05_729_johnson_reference_or_rejection(self):
        for g in family():
            expected=tuple(independent(g,s)for s in range(3))
            if any(UNBOUNDED in row for row in expected):
                with self.assertRaises(ValueError):johnson(g)
            else:self.assertEqual(johnson(g),expected)
    def test_06_negative_cycle_affects_only_forward_targets(self):
        g=Graph(6,[(0,1,2),(1,2,-2),(2,1,1),(2,3,7),(0,4,8)],directed=True)
        self.assertEqual(bellman_ford(g,0),(finite(0),UNBOUNDED,UNBOUNDED,UNBOUNDED,finite(8),UNREACHABLE))
    def test_07_unreachable_negative_cycle_does_not_leak(self):
        g=Graph(4,[(0,1,5),(2,3,-2),(3,2,1)],directed=True)
        self.assertEqual(bellman_ford(g,0),(finite(0),finite(5),UNREACHABLE,UNREACHABLE))
        with self.assertRaises(ValueError):johnson(g)
    def test_08_cycle_reaches_source(self):
        self.assertEqual(bellman_ford(Graph(2,[(0,1,-2),(1,0,1)],directed=True),0),(UNBOUNDED,UNBOUNDED))
    def test_09_self_loops_and_zero_cycles(self):
        self.assertEqual(floyd_warshall(Graph(2,[(0,0,-1)],directed=True)),((UNBOUNDED,UNREACHABLE),(UNREACHABLE,finite(0))))
        self.assertEqual(bellman_ford(Graph(2,[(0,1,0),(1,0,0)],directed=True),0),(finite(0),finite(0)))
    def test_10_undirected_negative_edge_unbounded_walks(self):
        self.assertEqual(bellman_ford(Graph(3,[(0,1,-1)]),0),(UNBOUNDED,UNBOUNDED,UNREACHABLE))
    def test_11_parallel_edges_choose_minimum(self):
        g=Graph(3,[(0,1,9),(0,1,-3),(1,2,4)],directed=True)
        self.assertEqual(bellman_ford(g,0),(finite(0),finite(-3),finite(1)));self.assertEqual(johnson(g),floyd_warshall(g))
    def test_12_exact_arithmetic_beyond_long(self):
        huge=2**100;g=Graph(3,[(0,1,huge),(1,2,huge)],directed=True)
        self.assertEqual(bellman_ford(g,0)[2],finite(2**101));self.assertEqual(johnson(g),floyd_warshall(g))
    def test_13_negative_huge_weight_no_sentinel_reachability(self):
        g=Graph(3,[(1,2,-(2**200))],directed=True)
        self.assertEqual(bellman_ford(g,0),(finite(0),UNREACHABLE,UNREACHABLE));self.assertEqual(floyd_warshall(g)[0][2],UNREACHABLE)
    def test_14_budget_snapshot_blocks_within_pass_chain(self):
        g=Graph(3,[(0,1,1),(1,2,1)],directed=True)
        self.assertEqual(edge_budget(g,0,1),(finite(0),finite(1),UNREACHABLE));self.assertEqual(edge_budget(g,0,2)[2],finite(2))
    def test_15_at_most_and_exact_zero_budget(self):
        g=Graph(2,[(0,1,3)],directed=True)
        self.assertEqual(edge_budget(g,0,0),(finite(0),UNREACHABLE));self.assertEqual(edge_budget(g,0,2,exact=True),(UNREACHABLE,UNREACHABLE));self.assertEqual(edge_budget(g,0,2)[1],finite(3))
    def test_16_negative_cycle_finite_under_budget(self):
        g=Graph(1,[(0,0,-2)],directed=True)
        self.assertEqual(edge_budget(g,0,5),(finite(-10),));self.assertEqual(edge_budget(g,0,5,exact=True),(finite(-10),))
    def test_17_budget_against_walk_enumeration(self):
        for g in family():
            for limit in range(4):
                walks=[(0,0)];best=[None]*3;best[0]=0
                for _ in range(limit):
                    walks=[(a.to,cost+a.weight)for u,cost in walks for a in g.adj[u]]
                    for u,cost in walks:
                        if best[u]is None or cost<best[u]:best[u]=cost
                exact=[None]*3
                for u,cost in walks:
                    if exact[u]is None or cost<exact[u]:exact[u]=cost
                self.assertEqual(edge_budget(g,0,limit),tuple(UNREACHABLE if v is None else finite(v)for v in best));self.assertEqual(edge_budget(g,0,limit,exact=True),tuple(UNREACHABLE if v is None else finite(v)for v in exact))
    def test_18_budget_domain(self):
        for k in [-1,True,1.5]:
            with self.assertRaises(ValueError):edge_budget(Graph(1),0,k)
        with self.assertRaises(ValueError):edge_budget(Graph(1),0,1,exact=1)
    def test_19_dag_negative_edges_all_ordered_graphs(self):
        pairs=[(0,1),(0,2),(1,2)]
        for weights in itertools.product([None,-5,0,3],repeat=3):
            g=Graph(3,[(u,v,w)for(u,v),w in zip(pairs,weights)if w is not None],directed=True)
            for s in range(3):self.assertEqual(dag_distances(g,s),independent(g,s))
    def test_20_dag_wrong_direction_and_cycle_rejected(self):
        for g in [Graph(2),Graph(2,[(0,1),(1,0)],directed=True),Graph(1,[(0,0)],directed=True)]:
            with self.assertRaises(ValueError):dag_distances(g,0)
    def test_21_floyd_uses_real_edge_weights(self):
        g=Graph(4,[(0,1,2),(0,2,1),(1,3,3),(2,3,4)])
        self.assertEqual(floyd_warshall(g)[0][3],finite(5))
    def test_22_wrong_floyd_loop_order_counterexample(self):
        g=Graph(4,[(0,2,1),(2,3,1),(3,1,1)],directed=True)
        bad=[[None]*4 for _ in range(4)]
        for i in range(4):bad[i][i]=0
        for u,v,w in g.edges:bad[u][v]=w
        for i in range(4):
            for j in range(4):
                for k in range(4):
                    if bad[i][k]is not None and bad[k][j]is not None:
                        value=bad[i][k]+bad[k][j]
                        if bad[i][j]is None or value<bad[i][j]:bad[i][j]=value
        self.assertIsNone(bad[0][1]);self.assertEqual(floyd_warshall(g)[0][1],finite(3))
    def test_23_floyd_partial_unbounded_pairs(self):
        g=Graph(4,[(0,1,1),(1,1,-1),(1,2,3)],directed=True);r=floyd_warshall(g)
        self.assertEqual(r[0][0],finite(0));self.assertEqual(r[0][2],UNBOUNDED);self.assertEqual(r[2][1],UNREACHABLE);self.assertEqual(r[3][3],finite(0))
    def test_24_johnson_undo_potential_sign(self):
        g=Graph(3,[(0,1,-4),(1,2,6),(0,2,9)],directed=True)
        self.assertEqual(johnson(g)[0],(finite(0),finite(-4),finite(2)))
    def test_25_repeated_queries_do_not_mutate_graph(self):
        g=Graph(3,[(0,1,-2),(1,2,1)],directed=True);before=g.edges
        self.assertEqual(floyd_warshall(g),floyd_warshall(g));self.assertEqual(johnson(g),johnson(g));self.assertEqual(g.edges,before)
    def test_26_random_four_vertex_multigraph_oracles(self):
        rng=random.Random(37)
        for _ in range(150):
            g=Graph(4,[(rng.randrange(4),rng.randrange(4),rng.randrange(-3,5))for _ in range(rng.randrange(10))],directed=True)
            expected=tuple(independent(g,s)for s in range(4));self.assertEqual(floyd_warshall(g),expected)
            for s in range(4):self.assertEqual(bellman_ford(g,s),expected[s])
    def test_27_all_finite_diagonal_and_triangle(self):
        g=Graph(4,[(0,1,-1),(1,2,2),(0,2,5),(2,3,0)],directed=True);r=floyd_warshall(g)
        for i in range(4):
            self.assertEqual(r[i][i],finite(0))
            for j in range(4):
                for k in range(4):
                    if r[i][k].kind==r[k][j].kind=='finite':self.assertLessEqual(r[i][j].value,r[i][k].value+r[k][j].value)
    def test_28_invalid_sources_and_singletons(self):
        g=Graph(1)
        self.assertEqual(bellman_ford(g,0),(finite(0),));self.assertEqual(johnson(g),((finite(0),),))
        for source in [-1,1,True]:
            with self.assertRaises(ValueError):bellman_ford(g,source)

if __name__=='__main__':unittest.main()
