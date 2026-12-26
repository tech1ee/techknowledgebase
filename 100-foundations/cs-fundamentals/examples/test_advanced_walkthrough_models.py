import cmath,itertools,math,random,unittest
from collections import deque
from functools import cache
from advanced_walkthrough_models import (matrix_chain,min_cuts,tsp,tree_snapshot,independent_tree_sum,tree_diameter,
    fft,convolution_real,ntt,convolution_mod,NTT_MOD,HeavyLight,CentroidIndex)


def trees(n):
    if n<=1:
        yield []
        return
    for parents in itertools.product(*(range(v)for v in range(1,n))):
        yield [(v,p)for v,p in enumerate(parents,1)]


def distances(n,edges):
    a=[[]for _ in range(n)]
    for u,v in edges:a[u].append(v);a[v].append(u)
    result=[]
    for source in range(n):
        d=[-1]*n;d[source]=0;q=deque([source])
        while q:
            v=q.popleft()
            for u in a[v]:
                if d[u]<0:d[u]=d[v]+1;q.append(u)
        result.append(d)
    return result


def direct_dft(a,inverse=False):
    n=len(a)
    return tuple(sum(x*cmath.exp(((-1 if inverse else 1)*2j*math.pi*k*j)/n)for j,x in enumerate(a))/(n if inverse else 1)for k in range(n))


def naive_convolution(a,b):
    if not a or not b:return ()
    result=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):result[i+j]+=x*y
    return tuple(result)


class WalkthroughChecks(unittest.TestCase):
    def close(self,a,b):
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b):self.assertAlmostEqual(abs(x-y),0,delta=1e-7)
    def test_01_matrix_representable_optimum_regression(self):
        self.assertEqual(matrix_chain([2000,2000,2000,1]),8_000_000)
        self.assertEqual(matrix_chain([2**31-1]*3),(2**31-1)**3)
    def test_02_matrix_all_small_parenthesizations(self):
        for count in range(1,6):
            for p in itertools.product((1,3),repeat=count+1):
                def cost(i,j):return 0 if i==j else min(cost(i,k)+cost(k+1,j)+p[i]*p[k+1]*p[j+1]for k in range(i,j))
                self.assertEqual(matrix_chain(p),cost(0,count-1))
    def test_03_matrix_empty_domain_and_owned_inputs(self):
        for x in ([],[5]):self.assertEqual(matrix_chain(x),0)
        a=[10,20,30];matrix_chain(a);self.assertEqual(a,[10,20,30])
        for x in ([0,2],[-1,2],[True,2]):
            with self.assertRaises(ValueError):matrix_chain(x)
    def test_04_cuts_all_boundary_subsets(self):
        for n in range(8):
            for letters in itertools.product('ab',repeat=n):
                s=''.join(letters);best=max(0,n-1)
                for mask in range(1<<max(0,n-1)):
                    cuts=[0]+[i+1 for i in range(n-1)if mask>>i&1]+[n]
                    if all(s[a:b]==s[a:b][::-1]for a,b in zip(cuts,cuts[1:])):best=min(best,max(0,len(cuts)-2))
                self.assertEqual(min_cuts(s),best)
    def test_05_cut_empty_and_token_contract(self):
        self.assertEqual(min_cuts(''),0);self.assertEqual(min_cuts('😀a😀'),0)
        with self.assertRaises(ValueError):min_cuts(None)
    def test_06_tsp_finite_sentinel_regression(self):
        self.assertEqual(tsp([[0,600_000_000],[600_000_000,0]]),1_200_000_000)
    def test_07_tsp_permutation_oracle(self):
        rng=random.Random(77)
        for n in range(2,7):
            for _ in range(20):
                a=[[rng.randrange(-7,20)for _ in range(n)]for _ in range(n)]
                expected=min(sum(a[u][v]for u,v in zip((0,)+p,p+(0,)))for p in itertools.permutations(range(1,n)))
                self.assertEqual(tsp(a),expected)
    def test_08_tsp_shape_budget_and_empty(self):
        self.assertEqual(tsp([]),0);self.assertEqual(tsp([[17]]),0)
        for a,budget in [([[0,1]],10),([[0,1],[1,0]],7),([[0]],-1)]:
            with self.assertRaises(ValueError):tsp(a,max_cells=budget)
        with self.assertRaises(ValueError):tsp([[0]*31 for _ in range(31)])
    def test_09_tree_validation_and_snapshot(self):
        e=[[0,1]];a=tree_snapshot(2,e);e[0][0]=1;self.assertEqual(a,((1,),(0,)))
        for n,e in [(3,[(0,1)]),(3,[(0,1),(0,1)]),(4,[(0,1),(1,2),(2,0)]),(2,[(0,0)]),(2,[(0,2)])]:
            with self.assertRaises(ValueError):tree_snapshot(n,e)
    def test_10_independent_set_exhaustive_feasible_masks(self):
        for n in range(1,6):
            for edges in trees(n):
                for w in itertools.product((-2,3),repeat=n):
                    expected=max(sum(w[i]for i in range(n)if mask>>i&1)for mask in range(1<<n)if all(not(mask>>u&1 and mask>>v&1)for u,v in edges))
                    self.assertEqual(independent_tree_sum(w,edges),expected)
    def test_11_tree_wide_and_empty_weights(self):
        self.assertEqual(independent_tree_sum([2**63-1,-1,2**63-1],[(0,1),(1,2)]),2*(2**63-1))
        self.assertEqual(independent_tree_sum([],[]),0)
        self.assertEqual(independent_tree_sum([-3,-2],[(0,1)]),0)
    def test_12_diameter_bfs_oracle(self):
        self.assertEqual(tree_diameter(0,[]),0)
        for n in range(1,7):
            for e in trees(n):self.assertEqual(tree_diameter(n,e),max(map(max,distances(n,e))))
    def test_13_fft_independent_complex_dft(self):
        for n in (1,2,4,8,16):
            a=[complex((i*7)%11-5,(i*3)%5-2)for i in range(n)]
            self.close(fft(a),direct_dft(a));self.close(fft(a,inverse=True),direct_dft(a,True))
    def test_14_fft_normalization_roundtrip(self):
        for n in (1,2,4,8,32):
            a=list(range(n));self.close(fft(fft(a),inverse=True),a)
    def test_15_fft_canonical_and_signed_convolution(self):
        self.close(convolution_real([1,2,3],[4,5]),(4,13,22,15))
        self.close(convolution_real([-2],[1]),(-2,))
    def test_16_fft_convolution_naive_integer_products(self):
        rng=random.Random(6)
        for _ in range(80):
            a=[rng.randint(-5,5)for _ in range(rng.randrange(9))];b=[rng.randint(-5,5)for _ in range(rng.randrange(9))]
            self.close(convolution_real(a,b),naive_convolution(a,b))
    def test_17_fft_domain_and_ownership(self):
        a=[1,2,3,4];self.assertEqual(a,list(a));fft(a);self.assertEqual(a,[1,2,3,4]);self.assertEqual(fft([]),())
        for a in ([1,2,3],[float('nan')],[complex(0,float('inf'))],['1']):
            with self.assertRaises(ValueError):fft(a)
        with self.assertRaises(ValueError):convolution_real([1j],[1])
    def test_18_ntt_independent_field_dft(self):
        for n in (1,2,4,8):
            a=[i*7-12 for i in range(n)];root=pow(3,(NTT_MOD-1)//n,NTT_MOD)
            expected=tuple(sum(x*pow(root,k*j,NTT_MOD)for j,x in enumerate(a))%NTT_MOD for k in range(n))
            self.assertEqual(ntt(a),expected)
    def test_19_ntt_roundtrip_and_canonical_residues(self):
        for n in (1,2,4,8,32):
            a=[(-1)**i*(2**63+i)for i in range(n)]
            self.assertEqual(ntt(ntt(a),inverse=True),tuple(x%NTT_MOD for x in a))
    def test_20_ntt_convolution_direct_modular_reference(self):
        rng=random.Random(7)
        for _ in range(100):
            a=[rng.randint(-10000000000,10000000000)for _ in range(rng.randrange(10))];b=[rng.randint(-100,100)for _ in range(rng.randrange(10))]
            self.assertEqual(convolution_mod(a,b),tuple(x%NTT_MOD for x in naive_convolution(a,b)))
    def test_21_ntt_is_not_unbounded_integer_convolution(self):
        self.assertEqual(convolution_mod([NTT_MOD-1],[2]),(NTT_MOD-2,))
        self.assertNotEqual(convolution_mod([NTT_MOD-1],[2]),naive_convolution([NTT_MOD-1],[2]))
    def test_22_ntt_domain_and_ownership(self):
        a=[-1,2];ntt(a);self.assertEqual(a,[-1,2]);self.assertEqual(ntt([]),())
        with self.assertRaises(ValueError):ntt([1,2,3])
        with self.assertRaises(ValueError):ntt([True])
    def test_23_hld_all_pairs_bfs_membership_sum(self):
        for n in range(1,7):
            for e in trees(n):
                values=[i*7-3 for i in range(n)];h=HeavyLight(values,e);d=distances(n,e)
                for a in range(n):
                    for b in range(n):self.assertEqual(h.path_sum(a,b),sum(values[v]for v in range(n)if d[a][v]+d[v][b]==d[a][b]))
    def test_24_hld_updates_and_inclusive_vertex_policy(self):
        h=HeavyLight([10,20,30],[(0,1),(1,2)]);self.assertEqual(h.path_sum(1,1),20)
        h.set(1,-50);self.assertEqual(h.path_sum(0,2),-10);self.assertEqual(h.path_sum(2,0),-10)
    def test_25_hld_position_and_largest_child_certificates(self):
        h=HeavyLight([1]*8,[(0,1),(0,2),(0,3),(1,4),(1,5),(4,7),(3,6)])
        self.assertEqual(sorted(h.position),list(range(8)))
        self.assertEqual(h.head[4],h.head[7]);self.assertEqual(h.head[3],h.head[6])
        for v,u in enumerate(h.heavy):
            if u>=0:self.assertEqual(h.position[u],h.position[v]+1)
    def test_26_hld_guards_preserve_existing_values(self):
        h=HeavyLight([1,2],[(0,1)])
        for v,x in [(-1,8),(1,True)]:
            with self.assertRaises(ValueError):h.set(v,x)
        self.assertEqual(h.path_sum(0,1),3)
        with self.assertRaises(ValueError):h.path_sum(0,2)
    def test_27_centroid_component_balance(self):
        for n in range(1,8):
            for e in trees(n):
                c=CentroidIndex(n,e)
                self.assertTrue(all(2*p<=s for p,s in zip(c.largest_part,c.component_size)))
                self.assertTrue(all(len(path)<=n.bit_length()for path in c.paths))
    def test_28_centroid_nearest_all_activation_prefixes(self):
        for n in range(1,7):
            for e in trees(n):
                c=CentroidIndex(n,e);d=distances(n,e);active=[]
                self.assertIsNone(c.nearest(0))
                for v in reversed(range(n)):
                    active.append(v);c.activate(v);c.activate(v)
                    for u in range(n):self.assertEqual(c.nearest(u),min(d[u][a]for a in active))
    def test_29_centroid_pair_count_independent_bfs(self):
        for n in range(1,7):
            for e in trees(n):
                c=CentroidIndex(n,e);d=distances(n,e)
                for k in range(n+1):self.assertEqual(c.count_pairs(k),sum(d[u][v]==k for u in range(n)for v in range(u+1,n)))
    def test_30_centroid_guards_and_repeat_query(self):
        c=CentroidIndex(3,[(0,1),(1,2)])
        self.assertEqual(c.count_pairs(1),2);c.activate(1);self.assertEqual(c.count_pairs(1),2)
        for f,x in [(c.activate,3),(c.nearest,-1),(c.count_pairs,-1)]:
            with self.assertRaises(ValueError):f(x)
    def test_31_iterative_long_chain(self):
        n=6000;e=[(i-1,i)for i in range(1,n)]
        h=HeavyLight([1]*n,e);self.assertEqual(h.path_sum(0,n-1),n)
        c=CentroidIndex(n,e);c.activate(n-1);self.assertEqual(c.nearest(0),n-1);self.assertEqual(c.count_pairs(1),n-1)
        self.assertEqual(tree_diameter(n,e),n-1)
    def test_32_original_inputs_owned_across_indexes(self):
        values=[1,2,3];edges=[[0,1],[1,2]];h=HeavyLight(values,edges);c=CentroidIndex(3,edges)
        values[:]=[100]*3;edges[0][0]=2
        self.assertEqual(h.path_sum(0,2),6);c.activate(2);self.assertEqual(c.nearest(0),2)


if __name__=='__main__':unittest.main()
