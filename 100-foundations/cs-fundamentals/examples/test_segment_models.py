import itertools,math,unittest
from segment_models import *
class SegmentContracts(unittest.TestCase):
 def test_empty_monoid_and_bounds(self):
  t=SegmentTree([],0,lambda a,b:a+b);self.assertEqual(t.prod(0,0),0);self.assertEqual(t.all(),0)
  with self.assertRaises(ValueError):t.set(0,1)
 def test_singleton_and_empty_interval(self):
  t=SegmentTree([7],0,lambda a,b:a+b);self.assertEqual(t.prod(0,1),7);self.assertEqual(t.prod(1,1),0)
 def test_all_small_sum_ranges_and_sets(self):
  for n in range(10):
   a=list(range(-3,n-3));t=SegmentTree(a,0,lambda a,b:a+b)
   for step in range(max(1,n)):
    if n:a[step]=-step;t.set(step,-step)
    t.validate()
    for l in range(n+1):
     for r in range(l,n+1):self.assertEqual(t.prod(l,r),sum(a[l:r]))
 def test_noncommutative_string_ranges(self):
  for n in range(1,18):
   text=''.join(chr(65+i)for i in range(n));t=SegmentTree(text,'',lambda a,b:a+b)
   for l in range(n+1):
    for r in range(l,n+1):self.assertEqual(t.prod(l,r),text[l:r])
 def test_noncommutative_update(self):
  t=SegmentTree(list('abcde'),'',lambda a,b:a+b);t.set(2,'X');self.assertEqual(t.prod(1,5),'bXde');self.assertEqual(t.all(),'abXde')
 def test_minimum_identity_with_positive_input(self):
  t=SegmentTree([5,8,6],math.inf,min);self.assertEqual(t.prod(1,3),6);self.assertEqual(t.prod(0,0),math.inf)
 def test_gcd_identity(self):
  t=SegmentTree([6,10,15],0,math.gcd);self.assertEqual(t.prod(0,3),1);self.assertEqual(t.prod(0,2),2)
 def test_average_requires_sum_and_count(self):
  t=SegmentTree([(0,1),(0,1),(9,1)],(0,0),lambda a,b:(a[0]+b[0],a[1]+b[1]));s,n=t.prod(0,3);self.assertEqual(s/n,3);self.assertNotEqual((0+9)/2,s/n)
 def test_input_outer_list_not_retained(self):
  a=[1,2];t=SegmentTree(a,0,lambda a,b:a+b);a[0]=99;self.assertEqual(t.all(),3)
 def test_invalid_ranges_before_mutation(self):
  t=SegmentTree([1,2],0,lambda a,b:a+b)
  for l,r in [(-1,1),(1,3),(2,1),(True,1)]:
   with self.assertRaises(ValueError):t.prod(l,r)
  self.assertEqual(t.all(),3)
 def test_associativity_is_precondition(self):
  # Scalar arithmetic mean is not an associative merge.
  avg=lambda a,b:(a+b)/2
  self.assertNotEqual(avg(avg(0,0),9),avg(0,avg(0,9)))
 def test_empty_lazy_update_and_query(self):
  t=AffineSum([]);t.apply(0,0,0,5);self.assertEqual(t.query(0,0),0);t.validate()
 def test_assignment_zero_is_not_identity(self):
  t=AffineSum([1,2,3,4]);t.apply(0,4,0,0);self.assertEqual(t.query(0,4),0);self.assertEqual(t.materialize(),[0]*4);t.validate()
 def test_noncommuting_assignment_then_add(self):
  t=AffineSum([1,2]);t.apply(0,2,0,4);t.apply(0,2,1,3);self.assertEqual(t.materialize(),[7,7])
 def test_noncommuting_add_then_assignment(self):
  t=AffineSum([1,2]);t.apply(0,2,1,3);t.apply(0,2,0,4);self.assertEqual(t.materialize(),[4,4])
 def test_partial_query_after_pending_root(self):
  t=AffineSum([1,2,3,4]);t.apply(0,4,1,5);self.assertEqual(t.query(1,3),15);self.assertEqual(t.query(0,4),30);t.validate()
 def test_update_under_pending_root(self):
  t=AffineSum([1,2,3,4]);t.apply(0,4,0,5);t.apply(1,3,2,1);self.assertEqual(t.materialize(),[5,11,11,5]);t.validate()
 def test_negative_and_scaling_updates(self):
  t=AffineSum([1,-2,3]);t.apply(0,3,-2,-1);self.assertEqual(t.materialize(),[-3,3,-7]);t.validate()
 def test_exact_python_integer_scope(self):
  t=AffineSum([10**100,10**100]);t.apply(0,2,10**100,1);self.assertEqual(t.query(0,2),2*10**200+2);t.validate()
 def test_modular_affine_reference(self):
  mod=1000000007;a=[-(2**63),2**63-1,0,4,9];t=AffineSum(a,mod);a=[x%mod for x in a]
  for l,r,f,b in [(0,5,0,0),(1,4,1,-9),(0,3,-2,5),(2,5,2**63-1,-(2**63))]:
   t.apply(l,r,f,b)
   for i in range(l,r):a[i]=(f*a[i]+b)%mod
   t.validate()
   for q in range(6):
    for s in range(q,6):self.assertEqual(t.query(q,s),sum(a[q:s])%mod)
 def test_bounded_affine_operation_oracle(self):
  operations=[(l,r,a,b)for l,r in [(0,3),(0,1),(1,3)]for a,b in [(1,2),(0,0),(0,4),(2,1)]]
  for sequence in itertools.product(operations,repeat=3):
   a=[1,2,3];t=AffineSum(a)
   for l,r,f,b in sequence:
    t.apply(l,r,f,b)
    for i in range(l,r):a[i]=f*a[i]+b
    t.validate()
    for q in range(4):
     for s in range(q,4):self.assertEqual(t.query(q,s),sum(a[q:s]))
 def test_invalid_lazy_range_preserves_data(self):
  t=AffineSum([1,2])
  for l,r in [(-1,1),(0,3),(2,1)]:
   with self.assertRaises(ValueError):t.apply(l,r,0,99)
  self.assertEqual(t.materialize(),[1,2])
 def test_all_intervals_visit_logarithmic_frontier(self):
  for n in range(1,33):
   t=AffineSum(range(n))
   for l in range(n+1):
    for r in range(l,n+1):
     t.query(l,r);self.assertLessEqual(t.visits,4*(n.bit_length()+1)+1)
 def test_mapping_distributes_with_lengths(self):
  for a,b in [(0,0),(0,5),(1,3),(2,-1)]:
   x,n=7,2;y,m=9,3;self.assertEqual(a*(x+y)+b*(n+m),(a*x+b*n)+(a*y+b*m))
 def test_gcd_summary_insufficient_for_range_add(self):
  self.assertEqual(math.gcd(2,4),math.gcd(2,2));self.assertNotEqual(math.gcd(3,5),math.gcd(3,3))
 def test_fenwick_two_moments_identity(self):
  a=[3,1,4,1,5];d=[a[0]]+[a[i]-a[i-1]for i in range(1,len(a))]
  for x in range(len(a)+1):self.assertEqual(sum(a[:x]),x*sum(d[:x])-sum(i*d[i]for i in range(x)))
 def test_sparse_overlap_sum_counterexample(self):
  a=[1,2,3];self.assertNotEqual(sum(a[:2])+sum(a[1:]),sum(a));self.assertEqual(min(min(a[:2]),min(a[1:])),min(a))

if __name__=='__main__':unittest.main()
