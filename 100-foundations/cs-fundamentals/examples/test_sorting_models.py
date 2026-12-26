import unittest,itertools,random,math,collections,heapq,functools
from sorting_models import *
class SortingChecks(unittest.TestCase):
 def test_all_small_algorithms_against_sorted_and_multiset(self):
  functions=[insertion_sort,bubble_sort,selection_sort,heap_sort,counting_sort,radix_int32,natural_merge_sort,lambda a:intro_sort(a)[0]]
  for n in range(6):
   for a in itertools.product((-2,0,3),repeat=n):
    for fn in functions:
     result=fn(a);self.assertEqual(result,sorted(a));self.assertEqual(collections.Counter(result),collections.Counter(a))
 def test_source_not_mutated_and_singleton_detached(self):
  for fn in (insertion_sort,bubble_sort,selection_sort,heap_sort,counting_sort,radix_int32,natural_merge_sort):
   a=[1];result=fn(a);self.assertIsNot(a,result);result.append(9);self.assertEqual(a,[1])
 def test_stable_algorithms_tagged_records(self):
  a=[(2,'a'),(1,'b'),(2,'c'),(1,'d')];expected=[(1,'b'),(1,'d'),(2,'a'),(2,'c')]
  for fn in (insertion_sort,bubble_sort,counting_sort,radix_int32,natural_merge_sort):self.assertEqual(fn(a,key=lambda r:r[0]),expected)
 def test_selection_stability_counterexample(self):
  a=[(2,'a'),(2,'b'),(1,'c')];self.assertEqual(selection_sort(a,key=lambda r:r[0]),[(1,'c'),(2,'b'),(2,'a')])
 def test_heap_stability_counterexample(self):
  a=[(1,'a'),(1,'b'),(1,'c')];self.assertNotEqual(heap_sort(a,key=lambda r:r[0]),a)
 def test_heap_range_preserves_outside(self):
  a=[99,5,1,4,2,-99];heap_range(a,1,5);self.assertEqual(a,[99,1,2,4,5,-99])
 def test_heap_empty_singleton_and_invalid_range(self):
  a=[];heap_range(a,0,0)
  with self.assertRaises(ValueError):heap_range([1],1,0)
 def test_heap_larger_random_and_extreme_values(self):
  rng=random.Random(12);a=[rng.randrange(-(1<<31),1<<31)for _ in range(3000)];a +=[-(1<<31),(1<<31)-1];self.assertEqual(heap_sort(a),sorted(a))
 def test_counting_signed_keys_and_stability(self):
  a=[(-2,'a'),(1,'b'),(-2,'c')];self.assertEqual(counting_sort(a,key=lambda r:r[0]),[(-2,'a'),(-2,'c'),(1,'b')])
 def test_counting_span_budget_precedes_allocation(self):
  for a in ([-(1<<31),(1<<31)-1],[-10**100,10**100]):
   with self.assertRaises(ValueError):counting_sort(a,max_span=100)
 def test_counting_budget_and_key_domain(self):
  for budget in (0,-1,True):
   with self.assertRaises(ValueError):counting_sort([],max_span=budget)
  with self.assertRaises(ValueError):counting_sort([True])
  self.assertEqual(counting_sort([10**100,10**100+1],max_span=2),[10**100,10**100+1])
 def test_radix_full_signed_domain(self):
  a=[-(1<<31),(1<<31)-1,0,-1,1,-256,255,256,-65536,65535];self.assertEqual(radix_int32(a),sorted(a))
 def test_radix_tag_stability_each_pass(self):
  a=[(-1,'a'),(256,'b'),(-1,'c'),(256,'d'),(-(1<<31),'e')];self.assertEqual(radix_int32(a,key=lambda r:r[0]),sorted(a,key=lambda r:r[0]))
 def test_radix_rejects_out_of_domain(self):
  for a in ([1<<31],[-(1<<31)-1],[True],[1.5]):
   with self.assertRaises(ValueError):radix_int32(a)
 def test_radix_random_wide_key_reference(self):
  rng=random.Random(42);a=[rng.randrange(-(1<<31),1<<31)for _ in range(5000)];self.assertEqual(radix_int32(a),sorted(a))
 def test_radix_requires_stable_digit_pass_counterexample(self):
  # Correct ones-order is11,12; an unstable tens pass reverses the shared tens bin.
  a=[12,11];ones=sorted(a,key=lambda x:x%10);bad=list(reversed(ones));self.assertEqual(ones,[11,12]);self.assertEqual(bad,[12,11])
 def test_bucket_matches_reference_under_contract(self):
  rng=random.Random(51);a=[rng.random()for _ in range(300)]+[0.0,math.nextafter(1.0,0.0)];self.assertEqual(bucket_unit(a),sorted(a));self.assertEqual(bucket_unit([0.4]*100),[0.4]*100)
 def test_bucket_invalid_boundaries_nan_and_infinity(self):
  for x in (1.0,-0.1,float('nan'),float('inf'),True):
   with self.assertRaises(ValueError):bucket_unit([x])
  with self.assertRaises(ValueError):bucket_unit([],0)
 def test_natural_descending_runs_do_not_reverse_equals(self):
  a=[(3,'a'),(2,'b'),(2,'c'),(1,'d')];self.assertEqual(natural_merge_sort(a,key=lambda r:r[0]),sorted(a,key=lambda r:r[0]))
 def test_natural_sorted_reverse_and_odd_run_counts(self):
  for a in (list(range(10000)),list(range(10000,0,-1)),[1,4,2,5,3,6,0,7]):self.assertEqual(natural_merge_sort(a),sorted(a))
 def test_natural_linear_comparisons_on_one_run(self):
  class Key:
   calls=0
   def __init__(self,x):self.x=x
   def __lt__(self,other):Key.calls+=1;return self.x<other.x
   def __ge__(self,other):Key.calls+=1;return self.x>=other.x
  a=list(range(1000));self.assertEqual(natural_merge_sort(a,key=Key),a);self.assertLessEqual(Key.calls,1001)
 def test_intro_forced_fallback_is_executed(self):
  result,stats=intro_sort(list(range(1000,0,-1)),depth_limit=0);self.assertEqual(result,list(range(1,1001)));self.assertEqual(stats,{'heap_fallbacks':1,'partitions':0})
 def test_intro_partial_budget_and_adversarial_orders(self):
  for a in (list(range(5000)),list(range(5000,0,-1)),[7]*5000,[i%13 for i in range(5000)]):
   self.assertEqual(intro_sort(a)[0],sorted(a));self.assertEqual(intro_sort(a,depth_limit=1)[0],sorted(a))
 def test_intro_empty_and_invalid_controls(self):
  self.assertEqual(intro_sort([])[0],[])
  for kwargs in ({'depth_limit':-1},{'cutoff':0},{'depth_limit':True}):
   with self.assertRaises(ValueError):intro_sort([1],**kwargs)
 def test_safe_comparator_against_subtraction_overflow(self):
  low,high=-(1<<31),(1<<31)-1;wrapped=((low-high+(1<<31))%(1<<32))-(1<<31);self.assertGreater(wrapped,0);self.assertLess(low,high)
 def test_mixed_direction_full_names(self):
  rows=[(20,'Amy'),(20,'Ann'),(19,'Zoe'),(20,'Bob')];actual=sorted(sorted(rows,key=lambda r:r[1],reverse=True),key=lambda r:r[0]);self.assertEqual(actual,[(19,'Zoe'),(20,'Bob'),(20,'Ann'),(20,'Amy')]);self.assertNotEqual(sorted(rows,key=lambda r:(r[0],-ord(r[1][0]))),actual)
 def test_reverse_stability_is_not_list_reversal(self):
  a=[(1,'a'),(1,'b'),(2,'c')];stable=sorted(a,key=lambda r:r[0],reverse=True);self.assertEqual(stable,[(2,'c'),(1,'a'),(1,'b')]);self.assertNotEqual(stable,list(reversed(sorted(a,key=lambda r:r[0]))))
 def test_python_key_evaluated_once_and_copy_contract(self):
  a=[3,1,2];calls=[];b=sorted(a,key=lambda x:calls.append(x)or x);self.assertEqual(calls,a);self.assertEqual(a,[3,1,2]);self.assertEqual(b,[1,2,3]);self.assertIsNone(a.sort())
 def test_nan_explicit_last_policy(self):
  a=[float('nan'),3.0,-1.0,float('nan')];result=sorted(a,key=lambda x:(math.isnan(x),0 if math.isnan(x)else x));self.assertEqual(result[:2],[-1.0,3.0]);self.assertTrue(all(math.isnan(x)for x in result[2:]))
 def test_external_merge_stream_reference(self):
  a=[(1,0,'a'),(3,2,'c')];b=[(1,1,'b'),(2,3,'d')];self.assertEqual(list(heapq.merge(a,b)),[(1,0,'a'),(1,1,'b'),(2,3,'d'),(3,2,'c')])
 def test_comparison_tree_leaf_bound_exact_small(self):
  for n in range(1,20):
   f=math.factorial(n);height=(f-1).bit_length();self.assertGreaterEqual(1<<height,f)
   if height:self.assertLess(1<<(height-1),f)
 def test_sortedness_alone_does_not_preserve_multiset(self):
  original=[1,2,3];wrong=[1,1,1];self.assertEqual(wrong,sorted(wrong));self.assertNotEqual(collections.Counter(original),collections.Counter(wrong))
if __name__=='__main__':unittest.main()
