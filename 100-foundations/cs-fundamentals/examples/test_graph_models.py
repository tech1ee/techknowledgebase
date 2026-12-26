import unittest,itertools
from dataclasses import FrozenInstanceError
from graph_models import Graph


def reference_distances(g):
    n=g.size; d=[[None]*n for _ in range(n)]
    for i in range(n):d[i][i]=0
    for u,row in enumerate(g.adj):
        for arc in row:
            if d[u][arc.to] is None or arc.weight<d[u][arc.to]:d[u][arc.to]=arc.weight
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] is not None and d[k][j] is not None:
                    v=d[i][k]+d[k][j]
                    if d[i][j] is None or v<d[i][j]:d[i][j]=v
    return d


def graphs(n,directed=False):
    edges=list(itertools.product(range(n),repeat=2)) if directed else list(itertools.combinations(range(n),2))
    for mask in range(1<<len(edges)):
        yield Graph(n,[edge for i,edge in enumerate(edges)if mask>>i&1],directed=directed)


def valid_topo(g,order):
    return order is not None and len(order)==g.size and set(order)==set(range(g.size)) and all(order.index(u)<order.index(v)for u,v,_ in g.edges)

class GraphTests(unittest.TestCase):
    def test_01_empty_registry(self):
        g=Graph(0);self.assertEqual(g.components(),(0,[]));self.assertFalse(g.undirected_cycle());self.assertEqual(Graph(0,directed=True).topological(),[])
    def test_02_isolated_vertices_preserved(self):
        g=Graph(4,[(0,1)]);self.assertEqual(g.components()[0],3);self.assertEqual(g.bfs(2)[0],[2])
    def test_03_bad_vertex_counts(self):
        for n in [-1,True,1.5]:
            with self.assertRaises(ValueError):Graph(n)
    def test_04_invalid_endpoints_and_self_query(self):
        for u in [-1,3,True]:
            with self.assertRaises(ValueError):Graph(3,[(u,1)])
            with self.assertRaises(ValueError):Graph(3).shortest_path(u,u)
    def test_05_edge_shape_and_weight(self):
        for edge in [(0,), (0,1,2,3),(0,1,1.5),(0,1,True)]:
            with self.assertRaises(ValueError):Graph(2,[edge])
    def test_06_copied_edges(self):
        edges=[[0,1,2]];g=Graph(2,edges);edges[0][2]=90;edges.append([1,1,2]);self.assertEqual(g.edges,((0,1,2),));self.assertEqual(g.adj[0][0].weight,2)
        with self.assertRaises(FrozenInstanceError):g.size=99
        with self.assertRaises(TypeError):g.adj[0][0]=None
    def test_07_direction(self):
        g=Graph(2,[(0,1)],directed=True);self.assertEqual(g.bfs(1)[0],[1]);self.assertIsNone(g.shortest_path(1,0))
    def test_08_self_loop_incidence(self):
        g=Graph(1,[(0,0)]);self.assertEqual(len(g.adj[0]),2);self.assertTrue(g.undirected_cycle());self.assertEqual(g.bfs(0)[0],[0])
    def test_09_parallel_parent_edges_form_cycle(self):
        self.assertTrue(Graph(2,[(0,1),(0,1)]).undirected_cycle());self.assertFalse(Graph(2,[(0,1)]).undirected_cycle())
    def test_10_exhaustive_undirected_components_cycle(self):
        for g in graphs(4):
            d=reference_distances(g);count,labels=g.components()
            for u in range(4):
                for v in range(4):self.assertEqual(labels[u]==labels[v],d[u][v]is not None)
            self.assertEqual(g.undirected_cycle(),len(g.edges)>g.size-count)
    def test_11_exhaustive_directed_bfs(self):
        for g in graphs(3,True):
            d=reference_distances(g)
            for u in range(3):self.assertEqual(g.bfs(u)[1],d[u]);self.assertEqual(len(g.bfs(u)[0]),len(set(g.bfs(u)[0])))
    def test_12_paths_are_shortest_real_edges(self):
        for g in graphs(4):
            for u in range(4):
                distance=g.bfs(u)[1]
                for v in range(4):
                    p=g.shortest_path(u,v)
                    if distance[v]is None:self.assertIsNone(p)
                    else:
                        self.assertEqual((p[0],p[-1],len(p)-1),(u,v,distance[v]));self.assertTrue(all(any(a.to==y for a in g.adj[x])for x,y in zip(p,p[1:])))
    def test_13_bfs_diamond_discovered_once(self):
        self.assertEqual(Graph(4,[(0,1),(0,2),(1,3),(2,3)],directed=True).bfs(0),([0,1,2,3],[0,1,1,2],[None,0,0,1]))
    def test_14_dfs_matches_recursive_reference(self):
        for g in graphs(3,True):
            seen=set();pre=[];post=[]
            def visit(u):
                seen.add(u);pre.append(u)
                for a in g.adj[u]:
                    if a.to not in seen:visit(a.to)
                post.append(u)
            visit(0);self.assertEqual(g.dfs(0),(pre,post))
    def test_15_frame_dfs_deep_chain(self):
        g=Graph(20000,((i,i+1)for i in range(19999)),directed=True);pre,post=g.dfs(0);self.assertEqual(pre,list(range(20000)));self.assertEqual(post,pre[::-1])
    def test_16_cross_edge_is_not_directed_cycle(self):
        g=Graph(3,[(0,1),(0,2),(1,2)],directed=True);self.assertTrue(valid_topo(g,g.dfs_topological()))
    def test_17_topological_exhaustive_permutation_reference(self):
        for g in graphs(3,True):
            exists=any(valid_topo(g,list(p))for p in itertools.permutations(range(3)))
            for f in [g.topological,g.dfs_topological]:
                order=f();self.assertEqual(order is not None,exists)
                if exists:self.assertTrue(valid_topo(g,order))
    def test_18_topological_parallel_indegree(self):
        g=Graph(3,[(0,1),(0,1),(1,2)],directed=True);self.assertEqual(g.topological(),[0,1,2])
    def test_19_topological_cycle_with_blocked_descendant(self):
        g=Graph(4,[(0,1),(1,0),(1,2)],directed=True);self.assertIsNone(g.topological());self.assertIsNone(g.dfs_topological())
    def test_20_direction_specific_methods(self):
        for f in [Graph(2).topological,Graph(2).dfs_topological,Graph(2,directed=True).components,Graph(2,directed=True).undirected_cycle]:
            with self.assertRaises(ValueError):f()
    def test_21_dijkstra_all_small_weighted_pairs(self):
        edges=[(0,1),(0,2),(1,0),(1,2),(2,0),(2,1)]
        for weights in itertools.product([None,0,2],repeat=6):
            g=Graph(3,[(u,v,w)for (u,v),w in zip(edges,weights)if w is not None],directed=True);ref=reference_distances(g)
            for u in range(3):self.assertEqual(g.dijkstra(u),ref[u])
    def test_22_dijkstra_zero_cycles_and_parallel(self):
        g=Graph(3,[(0,1,9),(0,1,0),(1,0,0),(1,2,2)],directed=True);self.assertEqual(g.dijkstra(0),[0,0,2])
    def test_23_dijkstra_stale_entries(self):
        g=Graph(4,[(0,1,50),(0,2,1),(2,1,1),(1,3,1)],directed=True);self.assertEqual(g.dijkstra(0),[0,2,1,3])
    def test_24_negative_unreachable_edge_rejected(self):
        with self.assertRaises(ValueError):Graph(3,[(1,2,-1)],directed=True).dijkstra(0)
    def test_25_exact_distances_beyond_long(self):
        self.assertEqual(Graph(3,[(0,1,2**100),(1,2,2**100)],directed=True).dijkstra(0),[0,2**100,2**101])
    def test_26_matrix_absence_zero_and_parallel(self):
        g=Graph(3,[(0,1,9),(0,1,0),(2,2,-1)],directed=True);self.assertEqual(g.matrix(),[[None,0,None],[None,None,None],[None,None,-1]])
    def test_27_undirected_degree_sum(self):
        g=Graph(3,[(0,0),(0,1),(0,1),(1,2)]);self.assertEqual(sum(map(len,g.adj)),2*len(g.edges))
    def test_28_disconnected_source_self_and_empty_errors(self):
        self.assertEqual(Graph(3).shortest_path(1,1),[1]);self.assertIsNone(Graph(3).shortest_path(1,2))
        with self.assertRaises(ValueError):Graph(0).bfs(0)

if __name__=='__main__':unittest.main()
