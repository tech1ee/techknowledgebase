import unittest,itertools,random
from graph_models import Graph
from mst_models import DisjointSet,Forest,PathTopTwo,kruskal,minimum_tree,prim_lazy,prim_dense,boruvka,alternatives

def labels(n,edges):
    rows=[[]for _ in range(n)]
    for u,v,*_ in edges:rows[u].append(v);rows[v].append(u)
    label=[-1]*n;count=0
    for start in range(n):
        if label[start]!=-1:continue
        label[start]=count;stack=[start]
        while stack:
            for v in rows[stack.pop()]:
                if label[v]==-1:label[v]=count;stack.append(v)
        count+=1
    return tuple(label),count

def all_forests(g):
    target,count=labels(g.size,g.edges);result=[]
    for ids in itertools.combinations(range(len(g.edges)),g.size-count):
        partition,_=labels(g.size,[g.edges[i]for i in ids])
        if all((partition[u]==partition[v])==(target[u]==target[v])for u in range(g.size)for v in range(g.size)):
            result.append((sum(g.edges[i][2]for i in ids),frozenset(ids)))
    return sorted(result,key=lambda r:(r[0],sorted(r[1])))

def family():
    pairs=list(itertools.combinations(range(4),2))
    for weights in itertools.product([None,-1,0,2],repeat=6):
        yield Graph(4,[(u,v,w)for(u,v),w in zip(pairs,weights)if w is not None])

class MstTests(unittest.TestCase):
    def witness(self,g,result):
        self.assertEqual(result.vertices,g.size);self.assertEqual(len(result.edge_ids),g.size-result.components);self.assertEqual(len(set(result.edge_ids)),len(result.edge_ids));self.assertIn((result.weight,frozenset(result.edge_ids)),all_forests(g))
    def test_01_empty_and_singleton(self):
        for fn in[kruskal,prim_lazy,prim_dense,boruvka]:
            self.assertEqual(fn(Graph(0)),Forest(0,0,(),0));self.assertTrue(fn(Graph(1)).is_tree)
        self.assertIsNone(minimum_tree(Graph(0)))
    def test_02_all4096_kruskal_oracle(self):
        for g in family():self.witness(g,kruskal(g));self.assertEqual(kruskal(g).weight,all_forests(g)[0][0])
    def test_03_all4096_lazy_prim_oracle(self):
        for g in family():self.witness(g,prim_lazy(g));self.assertEqual(prim_lazy(g).weight,all_forests(g)[0][0])
    def test_04_all4096_dense_prim_oracle(self):
        for g in family():self.witness(g,prim_dense(g));self.assertEqual(prim_dense(g).weight,all_forests(g)[0][0])
    def test_05_all4096_boruvka_oracle(self):
        for g in family():self.witness(g,boruvka(g));self.assertEqual(boruvka(g).weight,all_forests(g)[0][0])
    def test_06_all4096_alternative_and_strict_oracle(self):
        for g in family():
            ref=all_forests(g);base=kruskal(g)
            if not base.is_tree:continue
            result=alternatives(g);others=[cost for cost,ids in ref if ids!=frozenset(base.edge_ids)];higher=[cost for cost,_ in ref if cost>base.weight]
            self.assertEqual(result.different.weight if result.different else None,min(others)if others else None);self.assertEqual(result.strict.weight if result.strict else None,min(higher)if higher else None)
            for replacement in[result.different,result.strict]:
                if replacement:
                    chosen=set(base.edge_ids);chosen.remove(replacement.remove_id);chosen.add(replacement.add_id);self.assertIn((replacement.weight,frozenset(chosen)),ref)
    def test_07_disconnected_and_isolated_start(self):
        g=Graph(5,[(1,2,3),(3,4,-1)])
        for fn in[kruskal,prim_lazy,prim_dense,boruvka]:
            result=fn(g);self.assertEqual((result.weight,result.components),(2,3));self.witness(g,result)
        self.assertIsNone(minimum_tree(g))
    def test_08_loops_never_selected(self):
        g=Graph(2,[(0,0,-999),(0,1,4),(1,1,-1000)])
        for fn in[kruskal,prim_lazy,prim_dense,boruvka]:self.assertEqual(fn(g).edge_ids,(1,))
    def test_09_parallel_edge_identity(self):
        g=Graph(2,[(0,1,5),(0,1,2),(1,0,2)])
        result=alternatives(g);self.assertEqual(result.tree.edge_ids,(1,));self.assertEqual(result.different.weight,2);self.assertEqual(result.strict.weight,5)
    def test_10_zero_and_negative_weights(self):
        g=Graph(3,[(0,1,-8),(1,2,-4),(0,2,-2)])
        for fn in[kruskal,prim_lazy,prim_dense,boruvka]:self.assertEqual(fn(g).weight,-12)
        self.assertEqual(alternatives(g).strict.weight,-10)
        negative_cycle=Graph(3,[(0,1,-1),(1,2,-1),(2,0,-1)]);self.assertEqual(kruskal(negative_cycle).weight,-2);self.assertEqual(sum(w for _,_,w in negative_cycle.edges),-3)
    def test_11_sums_beyond_long(self):
        h=2**100;g=Graph(3,[(0,1,h),(1,2,h),(0,2,h+1)])
        for fn in[kruskal,prim_lazy,prim_dense,boruvka]:self.assertEqual(fn(g).weight,2*h)
        self.assertEqual(alternatives(g).strict.weight,2*h+1)
    def test_12_ties_different_equal_and_strict_missing(self):
        r=alternatives(Graph(3,[(0,1,1),(1,2,1),(0,2,1)]));self.assertEqual(r.different.weight,2);self.assertIsNone(r.strict)
    def test_13_top_two_distinct_needed_for_strict(self):
        g=Graph(3,[(0,1,1),(1,2,2),(0,2,2)]);r=alternatives(g)
        self.assertEqual(r.different.weight,3);self.assertEqual(r.strict.weight,4);self.assertEqual([w for w,_ in PathTopTwo(g,r.tree).query(0,2)],[2,1])
    def test_14_equal_weights_can_have_unique_tree(self):
        r=alternatives(Graph(3,[(0,1,1),(1,2,1)]));self.assertIsNone(r.different);self.assertIsNone(r.strict)
    def test_15_directed_contract_rejected(self):
        g=Graph(2,[(0,1)],directed=True)
        for fn in[kruskal,prim_lazy,prim_dense,boruvka,alternatives]:
            with self.assertRaises(ValueError):fn(g)
    def test_16_alternatives_need_nonempty_connected(self):
        for g in[Graph(0),Graph(3,[(0,1)])]:
            with self.assertRaises(ValueError):alternatives(g)
        self.assertIsNone(alternatives(Graph(1,[(0,0,-1)])).different)
    def test_17_dsu_against_connectivity_histories(self):
        pairs=list(itertools.combinations(range(4),2))
        for history in itertools.product(pairs,repeat=3):
            d=DisjointSet(4);seen=[]
            for u,v in history:
                before=labels(4,seen)[0];self.assertEqual(d.union(u,v),before[u]!=before[v]);seen.append((u,v));lab,count=labels(4,seen);self.assertEqual(d.components,count)
                for a in range(4):
                    for b in range(4):self.assertEqual(d.find(a)==d.find(b),lab[a]==lab[b])
    def test_18_dsu_domain_and_idempotence(self):
        for n in[-1,True,1.5]:
            with self.assertRaises(ValueError):DisjointSet(n)
        d=DisjointSet(2);self.assertTrue(d.union(0,1));self.assertFalse(d.union(1,0))
        for v in[-1,2,True]:
            with self.assertRaises(ValueError):d.find(v)
    def test_19_dsu_large_iterative_sequence(self):
        d=DisjointSet(30000)
        for v in range(1,30000):d.union(v-1,v)
        self.assertEqual(d.components,1);self.assertEqual(d.size[d.find(29999)],30000)
    def test_20_lifting_empty_path_negative_max(self):
        g=Graph(3,[(0,1,-9),(1,2,-4)]);index=PathTopTwo(g,kruskal(g));self.assertEqual(index.query(1,1),());self.assertEqual([w for w,_ in index.query(0,2)],[-4,-9])
    def test_21_lifting_against_explicit_tree_paths(self):
        g=Graph(10,[(v,(v-1)//2,(v%5)-4)for v in range(1,10)]);tree=kruskal(g);index=PathTopTwo(g,tree);rows=[[]for _ in range(10)]
        for i in tree.edge_ids:
            u,v,w=g.edges[i];rows[u].append((v,w));rows[v].append((u,w))
        for s in range(10):
            for t in range(10):
                todo=[(s,-1,[])];expected=None
                while todo:
                    u,parent,path=todo.pop()
                    if u==t:expected=sorted(set(path),reverse=True)[:2];break
                    todo +=[(v,u,path+[w])for v,w in rows[u]if v!=parent]
                self.assertEqual([w for w,_ in index.query(s,t)],expected)
    def test_22_deep_lifting_dynamic_levels(self):
        g=Graph(10000,[(v-1,v,-v)for v in range(1,10000)]);index=PathTopTwo(g,kruskal(g));self.assertEqual([w for w,_ in index.query(0,9999)],[-1,-2]);self.assertEqual(index.levels,10000 .bit_length())
    def test_23_invalid_lifting_inputs(self):
        g=Graph(3,[(0,1),(1,2)])
        for f in[Forest(3,2,(0,0),1),Forest(3,2,(0,5),1),Forest(3,1,(0,),2)]:
            with self.assertRaises(ValueError):PathTopTwo(g,f)
        with self.assertRaises(ValueError):PathTopTwo(g,kruskal(g)).query(0,3)
    def test_24_prim_rejects_internal_lazy_candidate(self):
        g=Graph(4,[(0,1,1),(0,2,4),(1,2,2),(2,3,3),(0,3,9)]);self.assertEqual(prim_lazy(g).weight,6);self.assertEqual(len(prim_lazy(g).edge_ids),3)
    def test_25_boruvka_tied_candidate_cycle_filtered(self):
        g=Graph(3,[(0,1,1),(1,2,1),(2,0,1)]);self.assertEqual(boruvka(g).weight,2);self.assertEqual(len(boruvka(g).edge_ids),2)
    def test_26_random_multigraph_forest_and_replacements(self):
        rng=random.Random(41)
        for _ in range(150):
            g=Graph(4,[(rng.randrange(4),rng.randrange(4),rng.randrange(-4,5))for _ in range(rng.randrange(9))]);ref=all_forests(g)
            for fn in[kruskal,prim_lazy,prim_dense,boruvka]:self.assertEqual(fn(g).weight,ref[0][0]);self.witness(g,fn(g))
            if kruskal(g).is_tree:
                r=alternatives(g);higher=[w for w,_ in ref if w>r.tree.weight];self.assertEqual(r.strict.weight if r.strict else None,min(higher)if higher else None)
    def test_27_input_snapshot_and_repeated_runs(self):
        edges=[[0,1,2],[1,2,3]];g=Graph(3,edges);edges[0][2]=999;self.assertEqual(kruskal(g),kruskal(g));self.assertEqual(kruskal(g).weight,5)
    def test_28_route_cost_is_not_tree_total(self):
        g=Graph(3,[(0,1,2),(0,2,2),(1,2,1)]);r=kruskal(g);self.assertEqual(r.weight,3);self.assertEqual(g.dijkstra(0)[2],2)
        self.assertEqual(sum(g.edges[i][2]for i in r.edge_ids),3)

if __name__=='__main__':unittest.main()
