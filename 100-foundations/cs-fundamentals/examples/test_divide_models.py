import unittest,itertools,random,math,bisect
from divide_models import *
class DivideChecks(unittest.TestCase):
 def test_merge_every_ternary_array_and_inversions(self):
  for n in range(7):
   for a in itertools.product((-1,0,2),repeat=n):
    b,count=merge_sort(a);self.assertEqual(b,sorted(a));self.assertEqual(count,sum(a[i]>a[j]for i in range(n)for j in range(i+1,n)))
 def test_merge_stability_and_source(self):
  a=[(2,'a'),(1,'b'),(2,'c'),(1,'d')];original=a.copy();b,_=merge_sort(a,key=lambda v:v[0]);self.assertEqual(b,[(1,'b'),(1,'d'),(2,'a'),(2,'c')]);self.assertEqual(a,original)
 def test_equal_values_not_inversions(self):self.assertEqual(merge_sort([2,2,1])[1],2)
 def test_inversion_count_exceeds_int(self):self.assertEqual(merge_sort(range(100000,0,-1))[1],4999950000)
 def test_lower_bound_duplicates_and_empty(self):
  a=[1,2,2,2,4]
  for x in range(6):self.assertEqual(lower_bound(a,x),bisect.bisect_left(a,x))
  self.assertEqual(lower_bound([],3),0)
 def test_lower_bound_subranges_and_invalid(self):
  for l in range(5):
   for r in range(l,5):self.assertEqual(lower_bound([1,2,2,4],2,l,r),bisect.bisect_left([1,2,2,4],2,l,r))
  with self.assertRaises(ValueError):lower_bound([1],1,1,0)
 def test_partition_every_pivot_and_multiset(self):
  for a in itertools.product((0,1,2),repeat=5):
   for p in set(a):
    b=list(a);l,r=partition3(b,0,5,p);self.assertTrue(all(v<p for v in b[:l]));self.assertTrue(all(v==p for v in b[l:r]));self.assertTrue(all(v>p for v in b[r:]));self.assertEqual(sorted(a),sorted(b))
 def test_partition_subrange_and_invalid(self):
  a=[99,2,1,2,0,-99];l,r=partition3(a,1,5,2);self.assertEqual((a[0],a[-1]),(99,-99));self.assertTrue(1<=l<r<=5)
  with self.assertRaises(ValueError):partition3(a,1,5,77)
 def test_quick_every_ternary_array(self):
  for a in itertools.product((-1,0,2),repeat=6):self.assertEqual(quick_sort(a)[0],sorted(a))
 def test_quick_equal_block_is_single_partition(self):
  a=[7]*10000;b,s=quick_sort(a);self.assertEqual(b,a);self.assertEqual(s['partitions'],1)
 def test_quick_stack_bound_and_source(self):
  for a in (list(range(5000)),list(range(5000,0,-1)),[i%7 for i in range(5000)]):
   source=a.copy();b,s=quick_sort(a);self.assertEqual(b,sorted(a));self.assertEqual(a,source);self.assertLessEqual(s['max_active'],len(a).bit_length()+1)
 def test_random_pivot_not_worst_case_proof(self):
  n=50;a=[7]*n;rng=random.Random(3);comparisons=0
  for left in range(n-1):
   chosen=rng.randrange(left,n);a[chosen],a[-1]=a[-1],a[chosen];pivot=a[-1];boundary=left
   for j in range(left,n-1):
    comparisons+=1
    if a[j]<pivot:a[boundary],a[j]=a[j],a[boundary];boundary+=1
   a[boundary],a[-1]=a[-1],a[boundary]
  self.assertEqual(comparisons,n*(n-1)//2);self.assertEqual(a,[7]*n)
 def test_karatsuba_signed_small_and_zero(self):
  for x in range(-30,31):
   for y in range(-30,31):self.assertEqual(karatsuba(x,y),x*y)
 def test_karatsuba_large_unequal_carry_boundaries(self):
  rng=random.Random(71)
  for bits in (33,63,64,65,127,128,129,511,1024):
   for _ in range(4):
    x=rng.getrandbits(bits);y=rng.getrandbits(bits+23);self.assertEqual(karatsuba(-x,y),-x*y)
  for k in range(33,150,7):self.assertEqual(karatsuba((1<<k)-1,(1<<k)+1),(1<<(2*k))-1)
 def test_karatsuba_rejects_noninteger(self):
  with self.assertRaises(ValueError):karatsuba(True,2)
 def test_closest_all_small_grid_subsets(self):
  grid=list(itertools.product(range(3),repeat=2))
  for n in range(2,6):
   for a in itertools.combinations(grid,n):self.assertEqual(closest_squared(a)[0],min((x-u)**2+(y-v)**2 for (x,y),(u,v)in itertools.combinations(a,2)))
 def test_closest_duplicates_tied_axes_and_extremes(self):
  for a in ([(0,0)]*10,[(0,i)for i in range(20)],[(i,0)for i in range(20)],[(-(1<<31),-(1<<31)),((1<<31)-1,(1<<31)-1)]):
   self.assertEqual(closest_squared(a)[0],min((x-u)**2+(y-v)**2 for (x,y),(u,v)in itertools.combinations(a,2)))
 def test_closest_random_reference_and_source(self):
  rng=random.Random(91)
  for n in range(2,50):
   a=[(rng.randrange(-50,51),rng.randrange(-50,51))for _ in range(n)];source=a.copy();self.assertEqual(closest_squared(a)[0],min((x-u)**2+(y-v)**2 for (x,y),(u,v)in itertools.combinations(a,2)));self.assertEqual(a,source)
 def test_closest_empty_singleton_invalid(self):
  self.assertIsNone(closest_squared([])[0]);self.assertIsNone(closest_squared([(1,2)])[0])
  for a in ([(0,float('nan'))],[(1,)], [7]):
   with self.assertRaises(ValueError):closest_squared(a)
 def test_closest_linear_merge_budget(self):
  for n in (8,16,32,64,128,256):
   _,s=closest_squared([(i,(i*i)%103)for i in range(n)]);self.assertLessEqual(s['merge_visits'],n*(n.bit_length()-1));self.assertLessEqual(s['strip_comparisons'],7*n*(n.bit_length()-1))
 def test_merge_sort_tree_all_ranges_strict_duplicates(self):
  for a in itertools.product((-1,0,2),repeat=5):
   t=MergeSortTree(a)
   for l in range(6):
    for r in range(l,6):
     for x in (-2,-1,0,1,2,3):self.assertEqual(t.count_less(l,r,x),sum(v<x for v in a[l:r]))
 def test_merge_sort_tree_snapshot_bounds_empty(self):
  a=[2,2,2,1];t=MergeSortTree(a);a[0]=0;self.assertEqual(t.count_less(0,4,2),1);self.assertEqual(MergeSortTree([]).count_less(0,0,3),0)
  with self.assertRaises(ValueError):t.count_less(-1,2,3)
 def test_master_binary_search_case_is_balanced(self):
  for k in range(1,16):
   work=1
   for _ in range(k):work=work+1
   self.assertEqual(work,k+1)
 def test_missing_cross_inversions_counterexample(self):
  a=[3,4,1,2];self.assertEqual(merge_sort(a)[1],4);self.assertEqual(merge_sort(a[:2])[1]+merge_sort(a[2:])[1],0)
if __name__=='__main__':unittest.main()
