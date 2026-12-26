import unittest,heapq,itertools
from fractions import Fraction
from heap_models import *
class HeapContracts(unittest.TestCase):
 def test_empty(self):
  h=MinHeap();h.validate()
  for f in [h.peek,h.pop]:
   with self.assertRaises(IndexError):f()
 def test_singleton(self):
  h=MinHeap([7]);self.assertEqual(h.peek(),7);self.assertEqual(h.pop(),7);self.assertEqual(h.data,[])
 def test_build_copy_ownership(self):
  source=[4,10,3,5,1];h=MinHeap(source);source[0]=-999;self.assertEqual(h.peek(),1)
 def test_duplicates_and_extremes(self):
  values=[-(2**63),2**63-1,0,0];h=MinHeap(values);self.assertEqual([h.pop()for _ in values],sorted(values))
 def test_forced_smaller_right_child(self):
  h=MinHeap([1,5,2,8,9,6,3]);self.assertEqual(h.pop(),1);self.assertEqual(h.peek(),2);h.validate()
 def test_only_left_child(self):
  h=MinHeap([1,3,2]);self.assertEqual([h.pop()for _ in range(3)],[1,2,3])
 def test_heap_is_not_sorted(self):
  h=MinHeap([1,3,2,7,4,5]);h.validate();self.assertNotEqual(h.data,sorted(h.data))
 def test_bounded_heap_operation_oracle(self):
  for code0 in range(4**6):
   code=code0;h=MinHeap();oracle=[]
   for _ in range(6):
    op=code%4;code//=4
    if op<3:h.push(op-1);oracle.append(op-1)
    elif oracle:
     expected=min(oracle);oracle.remove(expected);self.assertEqual(h.pop(),expected)
    else:
     with self.assertRaises(IndexError):h.pop()
    h.validate();self.assertEqual(sorted(h.data),sorted(oracle))
 def test_all_small_heapify_inputs(self):
  for size in range(7):
   for values in itertools.product(range(-1,2),repeat=size):
    h=MinHeap(values);h.validate();self.assertEqual([h.pop()for _ in values],sorted(values))
 def test_build_comparison_linear_budget(self):
  for n in range(1025):
   h=MinHeap(range(n,0,-1));self.assertLessEqual(h.comparisons,2*height_budget(n));h.validate()
 def test_height_budget_bitcount_identity(self):
  for n in range(1000):self.assertEqual(height_budget(n),n-n.bit_count())
 def test_invalid_integer_model(self):
  for values in [[True],[float('nan')],['a']]:
   with self.assertRaises(ValueError):MinHeap(values)
  with self.assertRaises(ValueError):MinHeap().push(None)
 def test_topk_boundaries(self):
  self.assertEqual(top_k([2,1,2],0),[]);self.assertEqual(top_k([2,1,2],9),[2,2,1]);self.assertEqual(top_k([],3),[])
 def test_topk_direct_sort_oracle(self):
  for size in range(6):
   for values in itertools.product(range(-1,2),repeat=size):
    for k in range(size+2):self.assertEqual(top_k(values,k),sorted(values,reverse=True)[:k])
 def test_invalid_topk_and_rank(self):
  for k in [-1,True,1.2]:
   with self.assertRaises(ValueError):top_k([1],k)
  for k in [0,2,True]:
   with self.assertRaises(ValueError):kth_largest([1],k)
 def test_kth_is_not_distinct_rank(self):self.assertEqual(kth_largest([9,9,7],2),9)
 def test_median_empty(self):
  with self.assertRaises(IndexError):Median().median()
 def test_median_all_prefixes(self):
  for values in itertools.product(range(-2,3),repeat=5):
   m=Median();prefix=[]
   for value in values:
    m.add(value);prefix.append(value);s=sorted(prefix);n=len(s);m.validate()
    expected=Fraction(s[n//2])if n%2 else Fraction(s[n//2-1]+s[n//2],2)
    self.assertEqual(m.median(),expected)
 def test_median_extremes_and_exact_half(self):
  m=Median();m.add(2**63-1);m.add(2**63-2);self.assertEqual(m.median(),Fraction(2**64-3,2))
 def test_merge_empty_duplicates_and_ownership(self):
  lists=[[1,4],[],[1,3]];before=[a[:]for a in lists];self.assertEqual(merge_sorted(lists),[1,1,3,4]);self.assertEqual(lists,before)
 def test_merge_reject_unsorted(self):
  with self.assertRaises(ValueError):merge_sorted([[2,1]])
 def test_heapq_merge_iterators(self):self.assertEqual(list(heapq.merge(iter([1,4]),iter([1,3]))),[1,1,3,4])
 def test_waiting_objective_by_permutation(self):
  values=[4,1,3,2]
  def wait(order):return sum(sum(order[:i])for i in range(len(order)))
  self.assertEqual(total_waiting_shortest_first(values),min(map(wait,itertools.permutations(values))))
 def test_total_and_max_wait_are_distinct(self):
  # Total duration 11: maximum wait is 2 when the longest job is last.
  def waits(order):return [sum(order[:i])for i in range(len(order))]
  self.assertEqual(max(waits([1,2,9])),3);self.assertEqual(max(waits([2,1,9])),3)
  self.assertEqual(sum(waits([1,2,9])),4);self.assertEqual(sum(waits([2,1,9])),5)
 def test_waiting_invalid_and_zero(self):
  self.assertEqual(total_waiting_shortest_first([0,0]),0)
  with self.assertRaises(ValueError):total_waiting_shortest_first([-1])
 def test_indexed_decrease_and_positions(self):
  q=IndexedMinQueue();q.insert(1,8);q.insert(2,3);q.insert(3,9);q.decrease(3,1);q.validate();self.assertEqual([q.pop()for _ in range(3)],[(1,3),(3,2),(8,1)]);q.validate()
 def test_indexed_rejects_wrong_operations(self):
  q=IndexedMinQueue();q.insert(1,2)
  with self.assertRaises(ValueError):q.insert(1,1)
  with self.assertRaises(ValueError):q.decrease(1,3)
  with self.assertRaises(KeyError):q.decrease(9,1)
 def test_indexed_bounded_update_oracle(self):
  for seed in range(30):
   q=IndexedMinQueue();expected={}
   for i in range(12):q.insert(i,(i*7+seed)%31);expected[i]=(i*7+seed)%31;q.validate()
   for i in range(12):q.decrease(i,-i);expected[i]=-i;q.validate()
   while expected:
    p,k=min((v,k)for k,v in expected.items());self.assertEqual(q.pop(),(p,k));del expected[k];q.validate()
 def test_lazy_stale_entry_skipped(self):
  q=LazyQueue();q.put(1,1);q.put(1,5);q.put(2,3);self.assertEqual(q.pop(),(2,3));self.assertEqual(q.pop(),(1,5))
 def test_lazy_equal_priority_is_fifo_for_live_versions(self):
  q=LazyQueue();q.put(2,1);q.put(1,1);self.assertEqual(q.pop(),(2,1));self.assertEqual(q.pop(),(1,1))
 def test_lazy_cancel_reinsert_old_version_does_not_resurrect(self):
  q=LazyQueue();q.put(1,1);self.assertTrue(q.cancel(1));q.put(1,9);self.assertEqual(q.pop(),(1,9))
  with self.assertRaises(IndexError):q.pop()
 def test_lazy_physical_space_can_exceed_live(self):
  q=LazyQueue()
  for i in range(100):q.put(1,i)
  self.assertEqual(len(q.current),1);self.assertEqual(len(q.heap),100)
 def test_unorderable_payload_needs_sequence(self):
  with self.assertRaises(TypeError):heapq.heapify([(1,object()),(1,object())])
  a,b=object(),object();q=[(1,0,a),(1,1,b)];heapq.heapify(q);self.assertIs(heapq.heappop(q)[2],a)
 def test_heapreplace_vs_pushpop(self):
  a=[3,5];self.assertEqual(heapq.heappushpop(a,1),1);self.assertEqual(a,[3,5])
  self.assertEqual(heapq.heapreplace(a,1),3);self.assertEqual(a,[1,5])
 def test_current_public_max_heap_api(self):
  a=[1,5,2];heapq.heapify_max(a);self.assertEqual(heapq.heappop_max(a),5);heapq.heappush_max(a,7);self.assertEqual(heapq.heappop_max(a),7)
 def test_heapq_nlargest_returns_sorted(self):self.assertEqual(heapq.nlargest(3,[2,9,9,1,7]),[9,9,7])

 def test_heapsort_all_small_inputs(self):
  for n in range(7):
   for a in itertools.product(range(-1,2),repeat=n):
    values=list(a);identity=id(values);heap_sort_in_place(values);self.assertEqual(values,sorted(a));self.assertEqual(id(values),identity)
 def test_heapsort_is_not_stable(self):
  values=[(1,'first'),(1,'second')];heap_sort_in_place(values,key=lambda p:p[0]);self.assertEqual(values,[(1,'second'),(1,'first')])

if __name__=='__main__':unittest.main()
