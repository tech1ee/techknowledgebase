"""Independent graph partitions, subset forests and multiplicative path oracles."""
import itertools as it
import unittest
from fractions import Fraction as F
from union_find_models import UnionFind, RollbackUnionFind, RatioUnionFind, first_redundant, num_islands, island_counts, accounts_merge, kruskal_forest
from graph_models import Graph


def components(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    unseen = set(range(n))
    groups = []
    while unseen:
        root = min(unseen)
        reached = {root}
        queue = [root]
        for u in queue:
            for v in adj[u]:
                if v not in reached:
                    reached.add(v)
                    queue.append(v)
        unseen -= reached
        groups.append(frozenset(reached))
    return frozenset(groups)


def flood(rows):
    land = {(r, c) for r, row in enumerate(rows) for c, value in enumerate(row) if value == '1'}
    count = 0
    while land:
        queue = [land.pop()]
        count += 1
        for r, c in queue:
            for cell in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if cell in land:
                    land.remove(cell)
                    queue.append(cell)
    return count


class UnionFindTests(unittest.TestCase):
    def check_partition(self, uf, n, edges):
        groups = components(n, edges)
        self.assertEqual(uf.count, len(groups))
        for x in range(n):
            group = next(g for g in groups if x in g)
            if isinstance(uf, UnionFind):
                self.assertEqual(uf.component_size(x), len(group))
            for y in range(n):
                self.assertEqual(uf.find(x) == uf.find(y), y in group)

    def test_empty_and_singleton(self):
        self.assertEqual(UnionFind(0).count, 0)
        uf = UnionFind(1)
        self.assertTrue(uf.connected(0, 0))
        self.assertFalse(uf.union(0, 0))
        self.assertEqual(uf.component_size(0), 1)

    def test_size_and_vertex_domain(self):
        for n in (-1, True, 1.0, None):
            with self.assertRaises(ValueError): UnionFind(n)
        for x in (-1, 3, True, 1.0):
            uf = UnionFind(3)
            with self.assertRaises(ValueError): uf.union(0, x)
            self.assertEqual(uf.snapshot(), UnionFind(3).snapshot())

    def test_partition_sequences_against_graphs(self):
        choices = tuple(it.combinations_with_replacement(range(3), 2))
        for length in range(5):
            for edges in it.product(choices, repeat=length):
                uf = UnionFind(3)
                for i, (u, v) in enumerate(edges):
                    old = components(3, edges[:i])
                    self.assertEqual(uf.union(u, v), not any(u in g and v in g for g in old))
                    self.check_partition(uf, 3, edges[:i+1])

    def test_rank_trace_and_idempotence(self):
        uf = UnionFind(5)
        for u,v in [(0,1),(2,3),(1,3)]:uf.union(u,v)
        self.assertEqual(uf.snapshot()[0], (0,0,0,2,4))
        self.assertEqual(uf.snapshot()[1], (2,0,1,0,0))
        uf.find(3)
        self.assertEqual(uf.snapshot()[0], (0,0,0,0,4))
        self.assertFalse(uf.union(1,3))
        self.assertEqual(uf.count,2)
        self.assertEqual(uf.snapshot()[1][0],2)

    def test_compression_changes_only_visited_branch(self):
        uf=UnionFind(8)
        for edge in [(0,1),(2,3),(4,5),(6,7),(0,2),(4,6),(0,4)]:uf.union(*edge)
        self.assertEqual(uf.snapshot()[0],(0,0,0,2,0,4,4,6))
        uf.find(7)
        self.assertEqual(uf.snapshot()[0],(0,0,0,2,0,4,0,0))
        self.assertEqual(uf.snapshot()[1][0],3)

    def test_rank_size_invariants(self):
        for permutation in it.permutations([(0,1),(2,3),(0,2),(3,4)]):
            uf=UnionFind(5)
            for edge in permutation:
                uf.union(*edge)
                parent,rank,sizes,count=uf.snapshot()
                for x in range(5):
                    if parent[x]!=x:self.assertLess(rank[x],rank[parent[x]])
                    else:self.assertLessEqual(2**rank[x],sizes[x])
                self.assertEqual(sum(parent[i]==i for i in range(5)),count)

    def test_parent_identity_is_not_connectivity(self):
        uf=UnionFind(4)
        for e in [(0,1),(2,3),(0,2)]:uf.union(*e)
        p=uf.snapshot()[0]
        self.assertNotEqual(p[1],p[3])
        self.assertTrue(uf.connected(1,3))

    def test_large_iterative_balanced_forest(self):
        uf=UnionFind(16384)
        for width in (2**i for i in range(14)):
            for start in range(0,16384,2*width):uf.union(start,start+width)
        self.assertEqual(uf.component_size(16383),16384)
        self.assertEqual(uf.count,1)

    def test_redundancy_against_prefix_reachability(self):
        choices=tuple(it.combinations_with_replacement(range(3),2))
        for edges in it.product(choices,repeat=4):
            expected=None
            for i,(u,v) in enumerate(edges):
                if any(u in g and v in g for g in components(3,edges[:i])):
                    expected=i;break
            self.assertEqual(first_redundant(3,edges),expected)

    def test_redundant_self_parallel_empty_and_declared_ids(self):
        self.assertEqual(first_redundant(6,[(4,5),(5,4)]),1)
        self.assertEqual(first_redundant(1,[(0,0)]),0)
        self.assertIsNone(first_redundant(0,[]))
        self.assertIsNone(first_redundant(5,[(1,4)]))
        for edges in [[(0,1),(0,3)],[(0,)],[(True,0)]]:
            with self.assertRaises(ValueError):first_redundant(3,edges)

    def test_static_islands_all_small_grids(self):
        for bits in it.product('01',repeat=9):
            grid=[''.join(bits[i:i+3])for i in range(0,9,3)]
            before=grid.copy();self.assertEqual(num_islands(grid),flood(grid));self.assertEqual(grid,before)

    def test_grid_shape_symbols_empty_and_diagonals(self):
        for grid in [[],[''],['','']]:self.assertEqual(num_islands(grid),0)
        self.assertEqual(num_islands(['10','01']),2)
        for grid in [['','1'],['10','1'],['1x'],[[1]]]:
            with self.assertRaises(ValueError):num_islands(grid)

    def test_activation_sequences_against_flood_each_prefix(self):
        cells=((0,0),(0,1),(1,0),(1,1))
        for length in range(5):
            for seq in it.product(cells,repeat=length):
                grid=[list('00'),list('00')];expected=[]
                for r,c in seq:grid[r][c]='1';expected.append(flood(grid))
                self.assertEqual(island_counts(2,2,seq),tuple(expected))

    def test_activation_validation_and_repeat(self):
        self.assertEqual(island_counts(1,3,[(0,0),(0,2),(0,1),(0,1)]),(1,2,1,1))
        self.assertEqual(island_counts(0,0,[]),())
        for positions in [[(0,0)],[(True,0)],[(0,)],[(0,-1)]]:
            with self.assertRaises(ValueError):island_counts(0,2,positions)

    def test_accounts_example_and_name_only_rows(self):
        self.assertEqual(accounts_merge([['John','a','b'],['John','c'],['John','b','d']]),(('John','a','b','d'),('John','c')))
        self.assertEqual(accounts_merge([['John'],['John']]),(('John',),('John',)))
        self.assertEqual(accounts_merge([['A','x','x'],['A','x']]),(('A','x'),))

    def test_accounts_all_small_incidence_graphs(self):
        subsets=[tuple(s for i,s in enumerate('abc')if mask>>i&1)for mask in range(8)]
        for emails in it.product(subsets,repeat=3):
            edges=[(i,j)for i in range(3)for j in range(i)if set(emails[i])&set(emails[j])]
            expected=[]
            for group in sorted(components(3,edges),key=min):
                expected.append(('N',*sorted({e for i in group for e in emails[i]})))
            self.assertEqual(accounts_merge([('N',*row)for row in emails]),tuple(expected))

    def test_accounts_conflicts_opaque_tokens_and_input_unchanged(self):
        rows=[['N','A','a','\ue000','😀']];before=[row.copy()for row in rows]
        self.assertEqual(accounts_merge(rows),(('N','A','a','\ue000','😀'),));self.assertEqual(rows,before)
        with self.assertRaises(ValueError):accounts_merge([['A','x'],['B','y'],['A','x','y']])
        for rows in [[[]],[['']],[['N','']],[['N',3]]]:
            with self.assertRaises(ValueError):accounts_merge(rows)
        self.assertEqual(accounts_merge([]),())

    def test_kruskal_all_small_forests_against_subsets(self):
        endpoints=list(it.combinations(range(3),2))
        for choices in it.product((None,-2,0,3),repeat=3):
            edges=[(u,v,w)for(u,v),w in zip(endpoints,choices)if w is not None]
            original=components(3,[(u,v)for u,v,w in edges]);k=3-len(original);weights=[]
            for ids in it.combinations(range(len(edges)),k):
                if components(3,[(edges[i][0],edges[i][1])for i in ids])==original:weights.append(sum(edges[i][2]for i in ids))
            g=Graph(3,edges);before=g.edges;result=kruskal_forest(g)
            self.assertEqual(result.weight,min(weights));self.assertEqual(result.components,len(original))
            self.assertEqual(len(set(result.edge_ids)),k);self.assertEqual(g.edges,before)
            self.assertEqual(components(3,[(edges[i][0],edges[i][1])for i in result.edge_ids]),original)

    def test_kruskal_signed_parallel_self_and_empty(self):
        g=Graph(4,[(0,0,-100),(0,1,7),(0,1,-2),(1,2,1),(0,2,4)])
        f=kruskal_forest(g);self.assertEqual((f.weight,f.edge_ids,f.components,f.is_tree),(-1,(2,3),2,False))
        self.assertFalse(kruskal_forest(Graph(0,[])).is_tree)
        self.assertTrue(kruskal_forest(Graph(1,[])).is_tree)
        with self.assertRaises(ValueError):kruskal_forest(Graph(2,[(0,1,1)],directed=True))

    def test_rollback_all_prefixes_against_graphs(self):
        choices=tuple(it.combinations_with_replacement(range(3),2))
        for edges in it.product(choices,repeat=3):
            uf=RollbackUnionFind(3);marks=[]
            for i,edge in enumerate(edges):marks.append(uf.mark());uf.union(*edge);self.check_partition(uf,3,edges[:i+1])
            for i in reversed(range(3)):uf.rollback(marks[i]);self.check_partition(uf,3,edges[:i])

    def test_rollback_noop_and_readonly_find(self):
        uf=RollbackUnionFind(4);m=uf.mark();uf.union(0,1);uf.union(2,3);uf.union(0,2)
        before=tuple(uf._parent);uf.find(3);self.assertEqual(tuple(uf._parent),before)
        same=uf.mark();self.assertFalse(uf.union(0,3));self.assertEqual(uf.mark(),same)
        uf.rollback(m);self.assertEqual(uf._parent,list(range(4)));self.assertEqual(uf._size,[1]*4)

    def test_rollback_rejects_foreign_and_discarded_marks(self):
        uf=RollbackUnionFind(3);base=uf.mark();uf.union(0,1);discarded=uf.mark();uf.rollback(base);uf.union(1,2)
        with self.assertRaises(ValueError):uf.rollback(discarded)
        with self.assertRaises(ValueError):uf.rollback(RollbackUnionFind(3).mark())
        with self.assertRaises(ValueError):uf.rollback(0)
        uf.rollback(base);self.assertEqual(uf.count,3)

    def test_ratio_transitive_inverse_and_missing(self):
        uf=RatioUnionFind(4);uf.union(0,1,2);uf.union(1,2,3)
        self.assertEqual(uf.ratio(0,2),6);self.assertEqual(uf.ratio(2,0),F(1,6))
        self.assertEqual(uf.ratio(3,3),1);self.assertIsNone(uf.ratio(0,3))

    def test_ratio_all_latent_assignments_and_link_orders(self):
        for values in it.product((-6,-2,1,3),repeat=4):
            for edges in it.permutations([(0,1),(1,2),(2,3)]):
                uf=RatioUnionFind(4)
                for u,v in edges:uf.union(u,v,F(values[u],values[v]))
                for u in range(4):
                    for v in range(4):self.assertEqual(uf.ratio(u,v),F(values[u],values[v]))

    def test_ratio_consistency_rejection_and_exact_large_fractions(self):
        uf=RatioUnionFind(3);q=F(10**100+1,10**99+3);uf.union(0,1,q);uf.union(1,2,F(-3,7))
        expected=q*F(-3,7);self.assertFalse(uf.union(0,2,expected))
        with self.assertRaises(ValueError):uf.union(0,2,expected+1)
        self.assertEqual(uf.ratio(0,2),expected)
        for q in [0,0.5,True,float('inf')]:
            with self.assertRaises(ValueError):uf.union(0,1,q)
        with self.assertRaises(ValueError):uf.ratio(0,3)


if __name__=='__main__':unittest.main()
