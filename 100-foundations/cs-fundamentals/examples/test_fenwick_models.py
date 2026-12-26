import itertools,math,unittest
from fenwick_models import *
class FenwickContracts(unittest.TestCase):
 def test_lowbit_examples_and_invalid_zero(self):
  self.assertEqual([lowbit(i)for i in [1,6,8,11,12]],[1,2,8,1,4])
  for i in [0,-1,True]:
   with self.assertRaises(ValueError):lowbit(i)
 def test_internal_block_invariant(self):
  t=Fenwick([3,2,-1,6,5,4,-3,3]);t.validate();self.assertEqual(t.bit[6],9);self.assertEqual(t.bit[8],19)
 def test_empty_prefix_and_invalid_point(self):
  t=Fenwick([]);self.assertEqual(t.prefix(0),0);self.assertEqual(t.range_sum(0,0),0)
  with self.assertRaises(ValueError):t.add(0,1)
 def test_public_zero_point_maps_to_internal_one(self):
  t=Fenwick([0,0]);t.add(0,4);self.assertEqual(t.prefix(1),4);t.validate()
 def test_set_is_not_add(self):
  t=Fenwick([3,2]);t.set(0,5);self.assertEqual(t.prefix(2),7);t.add(0,5);self.assertEqual(t.prefix(2),12)
 def test_invalid_point_and_ranges_preserve_state(self):
  t=Fenwick([1,2])
  for i in [-1,2,True]:
   with self.assertRaises(ValueError):t.add(i,99)
  for l,r in [(-1,1),(0,3),(2,1)]:
   with self.assertRaises(ValueError):t.range_sum(l,r)
  self.assertEqual(t.prefix(2),3)
 def test_input_copy_and_fresh_construction(self):
  a=[1,2];t=Fenwick(a);a[0]=99;self.assertEqual(t.prefix(2),3);self.assertEqual(Fenwick([1,2]).prefix(2),3)
 def test_all_small_point_update_oracle(self):
  operations=[(i,v)for i in range(3)for v in [-2,0,3]]
  for sequence in itertools.product(operations,repeat=3):
   a=[1,2,3];t=Fenwick(a)
   for i,v in sequence:
    t.set(i,v);a[i]=v;t.validate()
    for l in range(4):
     for r in range(l,4):self.assertEqual(t.range_sum(l,r),sum(a[l:r]))
 def test_large_exact_python_values(self):
  t=Fenwick([10**100,-10**100]);t.add(1,7);self.assertEqual(t.prefix(2),7)
 def test_prefix_walk_count_is_popcount(self):
  for n in range(1,1000):
   i=n;count=0
   while i:count+=1;i-=lowbit(i)
   self.assertEqual(count,n.bit_count())
 def test_range_add_point_cancellation(self):
  t=RangeAddPoint(5);t.add(1,4,7);self.assertEqual([t.get(i)for i in range(5)],[0,7,7,7,0])
 def test_range_add_point_full_and_empty(self):
  t=RangeAddPoint(3);t.add(0,3,4);t.add(1,1,99);self.assertEqual([t.get(i)for i in range(3)],[4,4,4])
 def test_range_add_sum_initial_difference(self):
  t=RangeAddSum([3,1,4,1,5]);self.assertEqual([t.prefix(i)for i in range(6)],[0,3,4,8,9,14])
 def test_range_add_sum_bounded_oracle(self):
  operations=[(l,r,d)for l,r in [(0,3),(0,1),(1,3)]for d in [-2,0,4]]
  for sequence in itertools.product(operations,repeat=3):
   a=[1,2,3];t=RangeAddSum(a)
   for l,r,d in sequence:
    t.add(l,r,d)
    for i in range(l,r):a[i]+=d
    for q in range(4):
     for s in range(q,4):self.assertEqual(t.range_sum(q,s),sum(a[q:s]))
 def test_range_add_huge_weighted_moments(self):
  t=RangeAddSum([2**63-1,-2**63]);t.add(0,2,10**100);self.assertEqual(t.range_sum(0,2),2*10**100-1)
 def test_range_add_sum_empty_and_invalid(self):
  t=RangeAddSum([]);t.add(0,0,1);self.assertEqual(t.range_sum(0,0),0)
  with self.assertRaises(ValueError):t.add(0,1,1)
 def test_selection_zero_frequencies(self):
  f=Frequencies([0,2,0,3]);self.assertEqual([f.select(k)for k in range(1,6)],[1,1,3,3,3])
 def test_selection_independent_expanded_list(self):
  for counts in itertools.product(range(4),repeat=4):
   f=Frequencies(counts);expected=[i for i,c in enumerate(counts)for _ in range(c)]
   for k,v in enumerate(expected,1):self.assertEqual(f.select(k),v)
 def test_selection_after_frequency_changes(self):
  f=Frequencies([1,2,0]);f.add(0,-1);f.set(2,3);self.assertEqual([f.select(k)for k in range(1,6)],[1,1,2,2,2]);f.tree.validate()
 def test_selection_requires_nonnegative_counts(self):
  with self.assertRaises(ValueError):Frequencies([1,-1])
  f=Frequencies([1,0])
  with self.assertRaises(ValueError):f.add(0,-2)
  self.assertEqual(f.select(1),0)
 def test_selection_rank_bounds_and_empty(self):
  for f in [Frequencies([]),Frequencies([0,2])]:
   for rank in [0,-1,3,True]:
    with self.assertRaises(ValueError):f.select(rank)
 def test_inversions_strict_duplicates_and_negatives(self):
  self.assertEqual(inversion_count([3,1,2]),2);self.assertEqual(inversion_count([2,2,1]),2);self.assertEqual(inversion_count([-1,-2,-3]),3)
 def test_inversions_pair_oracle(self):
  for n in range(7):
   for values in itertools.product(range(-1,2),repeat=n):self.assertEqual(inversion_count(values),sum(values[i]>values[j]for i in range(n)for j in range(i+1,n)))
 def test_inversions_empty_and_ordered(self):self.assertEqual(inversion_count([]),0);self.assertEqual(inversion_count([1,2,3]),0)
 def test_monotone_prefix_min_needs_no_inverse(self):
  t=PrefixMin([5,7,3]);self.assertEqual(t.prefix(2),5);t.decrease(1,2);self.assertEqual(t.prefix(2),2);self.assertEqual(t.prefix(0),math.inf)
 def test_prefix_min_cannot_accept_arbitrary_increase(self):
  t=PrefixMin([1,4])
  with self.assertRaises(ValueError):t.decrease(0,7)
  self.assertEqual(t.prefix(2),1)
 def test_prefix_min_two_values_do_not_determine_range(self):
  a=PrefixMin([1,2,9]);b=PrefixMin([1,8,9]);self.assertEqual((a.prefix(1),a.prefix(3)),(b.prefix(1),b.prefix(3)));self.assertNotEqual(min(a.values[1:]),min(b.values[1:]))
 def test_static_noncommutative_fold(self):
  t=StaticFold(list('abcdefghijk'),'',lambda a,b:a+b)
  for end in range(12):self.assertEqual(t.prefix(end),'abcdefghijk'[:end])
 def test_2d_rectangle_and_empty(self):
  t=Fenwick2D(2,3);t.add(0,0,2);t.add(1,2,5);self.assertEqual(t.rectangle(0,0,2,3),7);self.assertEqual(t.rectangle(1,1,2,3),5);self.assertEqual(t.rectangle(0,1,0,3),0)
 def test_2d_all_small_rectangles_oracle(self):
  rows,cols=3,4;a=[[0]*cols for _ in range(rows)];t=Fenwick2D(rows,cols)
  for i in range(rows):
   for j in range(cols):a[i][j]=i*cols+j-5;t.add(i,j,a[i][j])
  for x1 in range(rows+1):
   for x2 in range(x1,rows+1):
    for y1 in range(cols+1):
     for y2 in range(y1,cols+1):self.assertEqual(t.rectangle(x1,y1,x2,y2),sum(a[i][j]for i in range(x1,x2)for j in range(y1,y2)))
 def test_2d_zero_dimensions_and_invalid_cell(self):
  t=Fenwick2D(0,3);self.assertEqual(t.prefix(0,3),0)
  with self.assertRaises(ValueError):t.add(0,0,1)

if __name__=='__main__':unittest.main()
