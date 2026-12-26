import unittest,itertools,functools,math,operator
from sparse_models import SparseTable,DisjointSparseTable,Min2D,LCA,sliding_max
class SparseChecks(unittest.TestCase):
    def test_minimum_every_range(self):
        for a in itertools.product((-1,0,2),repeat=5):
            t=SparseTable(a,min)
            for l in range(5):
                for r in range(l+1,6):self.assertEqual(t.overlap(l,r),min(a[l:r]))
    def test_maximum_every_range(self):
        a=[3,-2,9,0,5,9,-8];t=SparseTable(a,max)
        for l in range(len(a)):
            for r in range(l+1,len(a)+1):self.assertEqual(t.overlap(l,r),max(a[l:r]))
    def test_block_invariant_and_trimmed_storage(self):
        a=list(range(19));t=SparseTable(a,operator.add)
        for k,row in enumerate(t.rows):
            self.assertEqual(len(row),len(a)-(1<<k)+1)
            for i,v in enumerate(row):self.assertEqual(v,sum(a[i:i+(1<<k)]))
    def test_ordered_sum_all_ranges(self):
        a=[3,-1,7,0,-9,2,5];t=SparseTable(a,operator.add)
        for l in range(len(a)):
            for r in range(l+1,len(a)+1):self.assertEqual(t.ordered(l,r),sum(a[l:r]))
    def test_overlap_sum_counterexample(self):
        self.assertEqual(SparseTable([1,2,3],operator.add).overlap(0,3),8)
        self.assertNotEqual(8,6)
    def test_xor_disjoint_not_overlap(self):
        t=SparseTable([1,2,3],operator.xor);self.assertEqual(t.ordered(0,3),0);self.assertEqual(t.overlap(0,3),2)
    def test_idempotence_without_associativity_insufficient(self):
        average=lambda a,b:(a+b)/2;t=SparseTable([0,0,8],average)
        self.assertEqual(average(8,8),8);self.assertNotEqual(t.overlap(0,3),average(average(0,0),8))
    def test_noncommutative_idempotent_band(self):
        a=['first','middle','last'];self.assertEqual(SparseTable(a,lambda a,b:a).overlap(0,3),'first');self.assertEqual(SparseTable(a,lambda a,b:b).overlap(0,3),'last')
    def test_nullable_summaries(self):
        self.assertIsNone(SparseTable([None,None],lambda a,b:a).overlap(0,2))
        self.assertIsNone(DisjointSparseTable([None,None],lambda a,b:a).query(0,2))
    def test_snapshot_source_is_copied(self):
        a=[3,1,4];s=SparseTable(a,min);d=DisjointSparseTable(a,min);a[1]=10;self.assertEqual(s.overlap(0,3),1);self.assertEqual(d.query(0,3),1)
    def test_empty_and_bounds(self):
        for cls in (SparseTable,DisjointSparseTable):
            for a in ([],[1,2]):
                t=cls(a,min);q=t.overlap if cls is SparseTable else t.query
                for l,r in ((0,0),(-1,1),(1,0),(0,len(a)+1),(True,1)):
                    with self.assertRaises(ValueError):q(l,r)
    def test_bit_length_boundaries(self):
        for n in range(1,10000):self.assertTrue(1<<(n.bit_length()-1)<=n<1<<n.bit_length())
    def test_exact_large_sum(self):
        a=[10**100,-3,10**100];self.assertEqual(SparseTable(a,operator.add).ordered(0,3),2*10**100-3)
    def test_signed_gcd_magnitude(self):
        a=[abs(x)for x in [-(1<<31),0,-12]];t=SparseTable(a,math.gcd);self.assertEqual(t.overlap(0,1),1<<31);self.assertEqual(t.overlap(0,3),4)
    def test_disjoint_ordered_strings(self):
        for n in range(1,34):
            a=[str(i)+','for i in range(n)];t=DisjointSparseTable(a,operator.add)
            for l in range(n):
                for r in range(l+1,n+1):self.assertEqual(t.query(l,r),''.join(a[l:r]))
    def test_disjoint_exact_sum(self):
        for n in range(1,40):
            a=[i*i-7 for i in range(n)];t=DisjointSparseTable(a,operator.add)
            for l in range(n):
                for r in range(l+1,n+1):self.assertEqual(t.query(l,r),sum(a[l:r]))
    def test_disjoint_singleton_and_power_boundaries(self):
        for n in (1,2,3,4,7,8,9,16,17,31,32,33):
            t=DisjointSparseTable(list(range(n)),max)
            self.assertEqual(t.query(n-1,n),n-1);self.assertEqual(t.query(0,n),n-1)
    def test_reversed_suffix_recurrence_counterexample(self):
        values=list('abcdefgh');bad=values.copy();good=values.copy()
        for j in range(2,0,-1):
            bad[j]=bad[j+1]+values[j]
            good[j]=values[j]+good[j+1]
        self.assertEqual(bad[1]+'efg','dcbefg')
        self.assertEqual(good[1]+'efg','bcdefg')
    def test_disjoint_build_order(self):
        t=DisjointSparseTable(list('abcdefgh'),operator.add);self.assertEqual(t.rows[2][1],'bcd');self.assertEqual(t.rows[2][6],'efg')
    def test_2d_every_rectangle(self):
        a=[[8,3,-1,7],[2,9,6,0],[4,5,-2,1]];t=Min2D(a)
        for top in range(3):
            for bottom in range(top+1,4):
                for left in range(4):
                    for right in range(left+1,5):self.assertEqual(t.query(top,left,bottom,right),min(a[i][j]for i in range(top,bottom)for j in range(left,right)))
    def test_2d_snapshot_empty_ragged(self):
        a=[[1,2]];t=Min2D(a);a[0][0]=9;self.assertEqual(t.query(0,0,1,2),1)
        for a in ([],[[]]):
            with self.assertRaises(ValueError):Min2D(a).query(0,0,1,1)
        with self.assertRaises(ValueError):Min2D([[1],[]])
    def test_lca_all_small_rooted_trees(self):
        def ref(par,u,v):
            seen=set()
            while u!=-1:seen.add(u);u=par[u]
            while v not in seen:v=par[v]
            return v
        for tail in itertools.product(*[range(i)for i in range(1,6)]):
            par=[-1,*tail];t=LCA(par);self.assertEqual(len(t.euler),11)
            for u in range(6):
                for v in range(6):self.assertEqual(t.query(u,v),ref(par,u,v))
    def test_lca_deep_iterative(self):
        par=[-1,*range(9999)];t=LCA(par);self.assertEqual(t.query(9999,1234),1234);self.assertEqual(len(t.euler),19999)
    def test_lca_root_singleton_and_invalid(self):
        self.assertEqual(LCA([1,-1,1]).query(0,2),1);self.assertEqual(LCA([-1]).query(0,0),0)
        for p in ([],[-1,-1],[-1,2,1],[-1,1],[-1,9],[-1.0]):
            with self.assertRaises(ValueError):LCA(p)
        with self.assertRaises(ValueError):LCA([-1]).query(-1,0)
    def test_sliding_windows_and_invalid(self):
        a=[1,3,-1,-3,5,3,6,7]
        for k in range(1,len(a)+1):self.assertEqual(sliding_max(a,k),[max(a[i:i+k])for i in range(len(a)-k+1)])
        for k in (0,-1,9):
            with self.assertRaises(ValueError):sliding_max(a,k)
    def test_sparse_update_affected_cells_linear_bound(self):
        for n in range(1,100):
            for p in range(n):
                affected=sum(sum(i<=p<i+(1<<k)for i in range(n-(1<<k)+1))for k in range(n.bit_length()))
                self.assertLess(affected,2*n)
if __name__=='__main__':unittest.main()
