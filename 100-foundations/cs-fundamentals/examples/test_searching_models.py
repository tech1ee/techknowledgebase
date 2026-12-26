import unittest,itertools,bisect,math
from searching_models import *
class SearchChecks(unittest.TestCase):
 def test_boundaries_all_small_sorted_arrays(self):
  for n in range(7):
   for a in itertools.combinations_with_replacement((-2,0,3),n):
    for target in range(-3,5):
     l=lower_bound(a,target);r=upper_bound(a,target);self.assertEqual(l,bisect.bisect_left(a,target));self.assertEqual(r,bisect.bisect_right(a,target));self.assertEqual(r-l,a.count(target));self.assertTrue(all(x<target for x in a[:l]));self.assertTrue(all(x>=target for x in a[l:]))
 def test_exact_any_recursive_and_first_last_references(self):
  for a in itertools.combinations_with_replacement((-1,0,2),5):
   for target in range(-2,4):
    matches=[i for i,v in enumerate(a)if v==target]
    for fn in (binary_any,recursive_any):
     p=fn(a,target);self.assertTrue(p in matches if matches else p==-1)
    self.assertEqual(first_match(a,target),matches[0]if matches else -1);self.assertEqual(last_match(a,target),matches[-1]if matches else -1)
 def test_linear_unsorted_and_sorted_early_exit(self):
  a=[4,1,4,2];self.assertEqual(linear_first(a,4),0);self.assertEqual(linear_first(a,3),-1);self.assertEqual(sorted_linear_first(sorted(a),2),1);self.assertEqual(sorted_linear_first(sorted(a),3),-1)
 def test_empty_singleton_and_sentinel_not_a_match(self):
  self.assertEqual(lower_bound([],3),0);self.assertEqual(upper_bound([],3),0);self.assertEqual(first_match([],3),-1);self.assertEqual(binary_any([],3),-1);self.assertEqual(recursive_any([],3),-1);self.assertEqual(first_match([4],3),-1);self.assertEqual(last_match([4],5),-1)
 def test_lower_bound_subranges_and_bad_bounds(self):
  a=[1,2,2,4]
  for l in range(5):
   for r in range(l,5):self.assertEqual(lower_bound(a,2,l,r),bisect.bisect_left(a,2,l,r))
  for l,r in ((-1,1),(2,1),(0,5),(True,2)):
   with self.assertRaises(ValueError):lower_bound(a,2,l,r)
 def test_virtual_first_true_all_transitions(self):
  for n in range(100):
   for answer in range(n+1):
    seen=[];result=first_true_index(n,lambda i:seen.append(i)or i>=answer);self.assertEqual(result,answer);self.assertTrue(all(0<=i<n for i in seen));self.assertLessEqual(len(seen),n.bit_length())
 def test_virtual_empty_never_evaluates(self):self.assertEqual(first_true_index(0,lambda _:self.fail('empty domain evaluated')),0)
 def test_virtual_large_index_without_allocation(self):
  n=10**30;answer=n-9;self.assertEqual(first_true_index(n,lambda i:i>=answer),answer)
 def test_closed_first_last_every_small_transition(self):
  for low in range(-5,4):
   for high in range(low,6):
    for boundary in range(low-1,high+2):
     self.assertEqual(first_true(low,high,lambda x:x>=boundary),next((x for x in range(low,high+1)if x>=boundary),None));self.assertEqual(last_true(low,high,lambda x:x<=boundary),next((x for x in range(high,low-1,-1)if x<=boundary),None))
 def test_full_signed_and_arbitrary_precision_domains(self):
  for answer in (-(1<<63),-1,0,1,(1<<63)-1):
   self.assertEqual(first_true(-(1<<63),(1<<63)-1,lambda x:x>=answer),answer);self.assertEqual(last_true(-(1<<63),(1<<63)-1,lambda x:x<=answer),answer)
  self.assertEqual(first_true(-10**100,10**100,lambda x:x>=37),37)
 def test_infeasible_singleton_and_invalid_domains(self):
  self.assertIsNone(first_true(5,5,lambda _:False));self.assertIsNone(last_true(5,5,lambda _:False));self.assertEqual(first_true(5,5,lambda _:True),5)
  for fn in (first_true,last_true):
   with self.assertRaises(ValueError):fn(2,1,lambda _:True)
 def test_nonmonotone_counterexample(self):
  good=[True,False,False,True];self.assertEqual(first_true_index(4,lambda i:good[i]),3);self.assertEqual(next(i for i,v in enumerate(good)if v),0)
 def test_banana_rates_small_enumerated_reference(self):
  for piles in itertools.product(range(1,5),repeat=3):
   for h in range(0,13):self.assertEqual(min_rate(piles,h),next((k for k in range(1,max(piles)+1)if sum((p+k-1)//k for p in piles)<=h),None))
 def test_banana_int_extremes_and_empty(self):
  p=(1<<31)-1;self.assertEqual(min_rate([p,p],2),p);self.assertEqual(min_rate([],0),0);self.assertIsNone(min_rate([3,4],1))
 def test_shipping_capacity_reference_and_correct_upper_bound(self):
  for a in itertools.product(range(1,4),repeat=4):
   for days in range(1,5):
    def brute(cap):
     used=1;load=0
     for x in a:
      if load+x>cap:used+=1;load=0
      load+=x
     return used<=days
    self.assertEqual(min_capacity(a,days),next(c for c in range(max(a),sum(a)+1)if brute(c)))
  self.assertEqual(min_capacity([3,4],1),7)
 def test_business_predicate_invalid_empty_and_infeasible(self):
  self.assertEqual(min_capacity([],0),0);self.assertIsNone(min_capacity([1],0))
  for fn in (min_rate,min_capacity):
   for a,h in (([0],1),([-1],2),([True],1),([1],-1)):
    with self.assertRaises(ValueError):fn(a,h)
 def test_exponential_matches_lower_bound_all_sorted(self):
  for a in itertools.combinations_with_replacement((-1,0,2),6):
   for target in range(-2,4):self.assertEqual(exponential_lower_bound(a,target),bisect.bisect_left(a,target))
 def test_exponential_empty_large_and_powers_of_two(self):
  self.assertEqual(exponential_lower_bound([],3),0)
  for n in (1,2,3,7,8,9,31,32,33,10000):
   a=range(n)
   for x in (-1,0,n//2,n-1,n,n+1):self.assertEqual(exponential_lower_bound(a,x),bisect.bisect_left(a,x))
 def test_interpolation_exact_hits_and_misses(self):
  for a in itertools.combinations_with_replacement((-2,0,3),6):
   for x in range(-3,5):
    p=interpolation_any(a,x);self.assertTrue(0<=p<len(a)and a[p]==x if x in a else p==-1)
 def test_interpolation_extremes_constant_empty(self):
  a=[-(1<<31),0,(1<<31)-1]
  for x in a:self.assertEqual(a[interpolation_any(a,x)],x)
  self.assertEqual(interpolation_any([7]*100,7),0);self.assertEqual(interpolation_any([7]*100,8),-1);self.assertEqual(interpolation_any([],0),-1)
 def test_all_distinct_rotations_and_targets(self):
  for n in range(1,15):
   a=list(range(n))
   for cut in range(n):
    rotated=a[cut:]+a[:cut]
    for x in range(-1,n+1):
     p=rotated_any(rotated,x);self.assertTrue(rotated[p]==x if x in a else p==-1)
    self.assertEqual(rotated_min(rotated),0)
 def test_duplicate_rotations_reference(self):
  for a in itertools.combinations_with_replacement((-1,0,2),5):
   for cut in range(5):
    rotated=a[cut:]+a[:cut]
    for x in (-2,-1,0,1,2,3):
     p=rotated_any(rotated,x,True);self.assertTrue(p>=0 and rotated[p]==x if x in a else p==-1)
    self.assertEqual(rotated_min(rotated),min(a))
 def test_rotated_duplicate_counterexample_and_empty(self):
  a=[1,0,1,1,1];self.assertEqual(rotated_any(a,0),-1);self.assertEqual(rotated_any(a,0,True),1);self.assertIsNone(rotated_min([]));self.assertEqual(rotated_any([],3),-1)
 def test_weak_peak_every_small_array(self):
  for a in itertools.product((-1,0,2),repeat=6):
   p=weak_peak(a);self.assertTrue(p==0 or a[p]>=a[p-1]);self.assertTrue(p==len(a)-1 or a[p]>=a[p+1])
 def test_strict_peak_under_adjacent_inequality(self):
  for a in itertools.product((0,1,2),repeat=5):
   if all(a[i]!=a[i+1]for i in range(4)):
    p=weak_peak(a);self.assertTrue(p==0 or a[p]>a[p-1]);self.assertTrue(p==4 or a[p]>a[p+1])
 def test_peak_empty_singleton_plateau(self):self.assertIsNone(weak_peak([]));self.assertEqual(weak_peak([7]),0);self.assertEqual(weak_peak([1,1]),0)
 def test_matrix_global_order_membership_and_snapshot(self):
  for rows,cols in ((1,7),(3,4),(7,1)):
   a=[[2*(i*cols+j)for j in range(cols)]for i in range(rows)];t=MatrixIndex(a);flat=sum(a,[])
   for x in range(-1,2*rows*cols+1):self.assertEqual(t.contains(x),x in flat)
   a[0][0]=99;self.assertTrue(t.contains(0))
 def test_matrix_empty_ragged_and_rowcol_not_flat_order(self):
  self.assertFalse(MatrixIndex([]).contains(1));self.assertFalse(MatrixIndex([[],[]]).contains(1))
  for a in ([[1],[]],[[1,4],[2,5]]):
   with self.assertRaises(ValueError):MatrixIndex(a)
 def test_python_bisect_key_and_insertion_contract(self):
  rows=[(1,'a'),(2,'b'),(2,'c')];self.assertEqual(bisect.bisect_left(rows,2,key=lambda r:r[0]),1);bisect.insort_right(rows,(2,'d'),key=lambda r:r[0]);self.assertEqual(rows[-1],(2,'d'))
 def test_predicate_calls_not_total_work(self):
  calls=[];answer=first_true_index(1000,lambda i:calls.append(i)or i>=723);self.assertEqual(answer,723);self.assertLessEqual(len(calls),10)
if __name__=='__main__':unittest.main()
