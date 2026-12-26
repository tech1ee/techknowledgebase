import unittest,itertools
from collections import Counter
from graph_models import Graph
from graph_algorithm_models import multi_source,zero_one,shortest_route,two_color,islands,euler_trail


def floyd(g,unit=False):
    d=[[None]*g.size for _ in range(g.size)]
    for u in range(g.size):d[u][u]=0
    for u,row in enumerate(g.adj):
        for a in row:
            w=1 if unit else a.weight
            if d[u][a.to]is None or w<d[u][a.to]:d[u][a.to]=w
    for k in range(g.size):
        for i in range(g.size):
            for j in range(g.size):
                if d[i][k]is not None and d[k][j]is not None:
                    v=d[i][k]+d[k][j]
                    if d[i][j]is None or v<d[i][j]:d[i][j]=v
    return d


def all_digraphs(n):
    edges=list(itertools.product(range(n),repeat=2))
    for mask in range(1<<len(edges)):
        yield Graph(n,[e for i,e in enumerate(edges)if mask>>i&1],directed=True)

class Applications(unittest.TestCase):
    def test_01_multisource_all_digraphs_and_subsets(self):
        for g in all_digraphs(3):
            ref=floyd(g,True)
            for mask in range(8):
                sources=[i for i in range(3)if mask>>i&1];dist,owner=multi_source(g,sources)
                for v in range(3):
                    values=[ref[s][v]for s in sources if ref[s][v]is not None]
                    self.assertEqual(dist[v],min(values)if values else None)
                    if values:self.assertIn(owner[v],sources);self.assertEqual(ref[owner[v]][v],dist[v])
    def test_02_duplicate_sources_and_ties(self):
        g=Graph(3,[(0,2),(1,2)],directed=True)
        self.assertEqual(multi_source(g,[1,1,0]),([0,0,1],[0,1,1]))
    def test_03_empty_sources_graph_and_invalid_source(self):
        self.assertEqual(multi_source(Graph(0),[]),([],[]));self.assertEqual(multi_source(Graph(2),[]),([None,None],[None,None]))
        with self.assertRaises(ValueError):multi_source(Graph(2),[0,2])
    def test_04_zero_one_all729_digraphs(self):
        pairs=[(u,v)for u in range(3)for v in range(3)if u!=v]
        for weights in itertools.product([None,0,1],repeat=6):
            g=Graph(3,[(u,v,w)for (u,v),w in zip(pairs,weights)if w is not None],directed=True);ref=floyd(g)
            for u in range(3):self.assertEqual(zero_one(g,u),ref[u])
    def test_05_first_discovery_not_final_for_zero_one(self):
        g=Graph(3,[(0,1,1),(0,2,0),(2,1,0)],directed=True)
        self.assertEqual(zero_one(g,0),[0,0,0]);self.assertEqual(multi_source(g,[0])[0],[0,1,1])
    def test_06_zero_one_zero_cycles_parallel(self):
        self.assertEqual(zero_one(Graph(3,[(0,1,1),(0,1,0),(1,0,0),(1,2,1)],directed=True),0),[0,0,1])
    def test_07_weight_and_source_guards(self):
        for w in [-1,2]:
            with self.assertRaises(ValueError):zero_one(Graph(3,[(1,2,w)],directed=True),0)
        with self.assertRaises(ValueError):zero_one(Graph(0),0)
    def test_08_routes_exhaustive_weighted_oracle(self):
        pairs=[(u,v)for u in range(3)for v in range(3)if u!=v]
        for weights in itertools.product([None,0,2],repeat=6):
            g=Graph(3,[(u,v,w)for (u,v),w in zip(pairs,weights)if w is not None],directed=True);ref=floyd(g)
            for u in range(3):
                for v in range(3):
                    route=shortest_route(g,u,v)
                    if ref[u][v]is None:self.assertIsNone(route);continue
                    self.assertEqual(route.cost,ref[u][v]);self.assertEqual((route.vertices[0],route.vertices[-1]),(u,v));self.assertEqual(len(route.edge_ids),len(route.vertices)-1)
                    self.assertEqual(sum(g.edges[i][2]for i in route.edge_ids),route.cost)
                    for (a,b),i in zip(zip(route.vertices,route.vertices[1:]),route.edge_ids):self.assertEqual(g.edges[i][:2],(a,b))
    def test_09_target_discovery_is_not_settlement(self):
        g=Graph(3,[(0,1,10),(0,2,1),(2,1,1)],directed=True);self.assertEqual(shortest_route(g,0,1).cost,2)
    def test_10_route_parallel_identity_undirected(self):
        route=shortest_route(Graph(2,[(0,1,9),(0,1,2)]),1,0);self.assertEqual((route.cost,route.vertices,route.edge_ids),(2,(1,0),(1,)))
    def test_11_route_exact_integer_unreachable_self(self):
        g=Graph(4,[(0,1,2**100),(1,2,2**100)],directed=True);self.assertEqual(shortest_route(g,0,2).cost,2**101);self.assertIsNone(shortest_route(g,0,3));self.assertEqual(shortest_route(g,0,0).edge_ids,())
    def test_12_negative_counterexample_and_input_rejection(self):
        g=Graph(3,[(0,1,1),(0,2,2),(2,1,-4)],directed=True);self.assertEqual(floyd(g)[0][1],-2)
        with self.assertRaises(ValueError):shortest_route(g,0,1)
        with self.assertRaises(ValueError):shortest_route(Graph(3,[(1,2,-1)],directed=True),0,0)
        with self.assertRaises(ValueError):shortest_route(Graph(0),0,0)
    def test_13_bipartite_all_undirected_graphs_with_loops(self):
        edges=list(itertools.combinations_with_replacement(range(4),2))
        for mask in range(1<<len(edges)):
            g=Graph(4,[e for i,e in enumerate(edges)if mask>>i&1]);possible=any(all(c[u]!=c[v]for u,v,_ in g.edges)for c in itertools.product([0,1],repeat=4));result=two_color(g)
            self.assertEqual(result is not None,possible)
            if possible:self.assertTrue(all(result[u]!=result[v]for u,v,_ in g.edges))
    def test_14_bipartite_components_parallel_empty_direction(self):
        self.assertEqual(two_color(Graph(0)),[]);self.assertEqual(two_color(Graph(3,[(0,1),(0,1)])),[0,1,0])
        with self.assertRaises(ValueError):two_color(Graph(2,directed=True))
    def test_15_odd_cycle_in_disconnected_component(self):
        self.assertIsNone(two_color(Graph(5,[(0,1),(2,3),(3,4),(4,2)])))
    def test_16_all512_three_by_three_grids(self):
        for mask in range(512):
            rows=[''.join('1'if mask>>(r*3+c)&1 else'0'for c in range(3))for r in range(3)]
            land=[(r,c)for r in range(3)for c in range(3)if rows[r][c]=='1'];index={x:i for i,x in enumerate(land)}
            for diagonal in [False,True]:
                edges=[(index[a],index[b])for a,b in itertools.combinations(land,2)if max(abs(a[0]-b[0]),abs(a[1]-b[1]))==1 and(diagonal or abs(a[0]-b[0])+abs(a[1]-b[1])==1)]
                self.assertEqual(islands(rows,diagonal=diagonal),Graph(len(land),edges).components()[0])
    def test_17_grid_diagonal_and_no_mutation(self):
        grid=[list('10'),list('01')];before=[row[:]for row in grid];self.assertEqual(islands(grid),2);self.assertEqual(islands(grid,diagonal=True),1);self.assertEqual(grid,before)
    def test_18_grid_empty_shape_domain(self):
        for grid in [[],[''],['','']]:self.assertEqual(islands(grid),0)
        for grid in [['1',''],['12'],[[1]]]:
            with self.assertRaises(ValueError):islands(grid)
        with self.assertRaises(ValueError):islands(['1'],diagonal=1)
    def test_19_grid_deep_chain(self):
        self.assertEqual(islands(['1']*20000),1)
    def test_20_euler_all_small_simple_edge_use(self):
        edges=list(itertools.combinations(range(4),2))
        for mask in range(64):
            g=Graph(4,[e for i,e in enumerate(edges)if mask>>i&1]);result=euler_trail(g)
            possible=not g.edges or(len({g.components()[1][v]for v in range(4)if g.adj[v]})==1 and sum(len(row)%2 for row in g.adj)in(0,2))
            self.assertEqual(result is not None,possible)
            if result:
                self.assertEqual(Counter(tuple(sorted(e))for e in zip(result,result[1:])),Counter(tuple(sorted((u,v)))for u,v,_ in g.edges))
    def test_21_euler_parity_without_connectivity_fails(self):
        g=Graph(6,[(0,1),(1,2),(2,0),(3,4),(4,5),(5,3)]);self.assertTrue(all(len(r)%2==0 for r in g.adj));self.assertIsNone(euler_trail(g))
    def test_22_euler_loops_parallel_isolates_and_empty_policy(self):
        g=Graph(4,[(0,0),(0,1),(0,1)]);p=euler_trail(g);self.assertEqual(len(p),4);self.assertEqual(p[0],p[-1]);self.assertEqual(euler_trail(Graph(3)),[])
        with self.assertRaises(ValueError):euler_trail(Graph(2,directed=True))
    def test_23_four_odd_vertices_fail(self):
        self.assertIsNone(euler_trail(Graph(4,[(0,1),(0,2),(0,3)])))
    def test_24_source_unit_cost_vs_weighted_contract(self):
        g=Graph(3,[(0,1,100),(0,2,1),(2,1,1)],directed=True)
        self.assertEqual(multi_source(g,[0])[0],[0,1,1]);self.assertEqual(shortest_route(g,0,1).cost,2)

if __name__=='__main__':unittest.main()
