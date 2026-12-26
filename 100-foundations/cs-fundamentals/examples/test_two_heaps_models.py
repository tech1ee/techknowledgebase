"""Independent sorting, feasible-sequence and interval-scan references."""
import itertools as it
import unittest
from functools import lru_cache
from fractions import Fraction
from two_heaps_models import *


def median_reference(values):
    ordered=sorted(values);n=len(ordered)
    return Fraction(ordered[n//2])if n%2 else Fraction(ordered[n//2-1]+ordered[n//2],2)

def arrays(maximum=6):
    return (values for n in range(maximum+1)for values in it.product((-1,0,2),repeat=n))

def project_reference(k,w,profits,requirements):
    @lru_cache(None)
    def best(mask,current,left):
        result=current
        if left:
            for i,(profit,required)in enumerate(zip(profits,requirements)):
                if not mask>>i&1 and required<=current:
                    result=max(result,best(mask|1<<i,current+profit,left-1))
        return result
    return best(0,w,k)


class TwoHeapTests(unittest.TestCase):
    def test_01_empty_and_single_median(self):
        state=MedianFinder()
        with self.assertRaises(ValueError):state.findMedian()
        state.addNum(0);self.assertEqual(state.median_exact(),0)

    def test_02_every_small_prefix_matches_sort(self):
        for values in arrays():
            state=MedianFinder()
            for i,value in enumerate(values,1):
                state.addNum(value);self.assertEqual(state.median_exact(),median_reference(values[:i]))

    def test_03_bad_stream_value_preserves_state(self):
        state=MedianFinder();state.addNum(2)
        for value in (True,1.5,float('nan'),None):
            with self.assertRaises(TypeError):state.addNum(value)
            self.assertEqual((state.lower,state.upper),([-2],[]))

    def test_04_stream_partition_and_size_certificates(self):
        for values in arrays():
            state=MedianFinder()
            for value in values:
                state.addNum(value)
                self.assertIn(len(state.lower)-len(state.upper),(0,1))
                self.assertEqual(sorted([-x for x in state.lower]+state.upper),sorted(values[:len(state.lower)+len(state.upper)]))
                if state.upper:self.assertLessEqual(-state.lower[0],state.upper[0])

    def test_05_original_odd_even_and_grade_examples(self):
        state=MedianFinder()
        for value in (1,3,5,7,9):state.addNum(value)
        self.assertEqual(state.findMedian(),5);state.addNum(4);self.assertEqual(state.findMedian(),4.5)
        state=MedianFinder()
        for value in (85,72,91,65,78,88,70,95,82,76,80):state.addNum(value)
        self.assertEqual(state.findMedian(),80)

    def test_06_signed_native_extremes_and_halves(self):
        for values in ((2**31-1,2**31-1),(-2**31,-2**31),(-2**31,2**31-1)):
            state=MedianFinder()
            for value in values:state.addNum(value)
            self.assertEqual(state.median_exact(),median_reference(values))

    def test_07_exact_integer_api_and_float_conversion_boundary(self):
        state=MedianFinder();state.addNum(2**100);state.addNum(2**100+1)
        self.assertEqual(state.median_exact(),Fraction(2**101+1,2))
        self.assertNotEqual(Fraction(state.findMedian()),state.median_exact())
        state=MedianFinder();state.addNum(10**1000)
        self.assertEqual(state.median_exact(),10**1000)
        with self.assertRaises(OverflowError):state.findMedian()

    def test_08_duplicate_occurrences_and_lower_bias(self):
        state=MedianFinder()
        for _ in range(200):
            state.addNum(3);self.assertEqual(state.median_exact(),3)
            self.assertIn(len(state.lower)-len(state.upper),(0,1))

    def test_09_strict_boundary_routing_is_also_valid(self):
        for values in arrays():
            low=[];high=[]
            for i,value in enumerate(values,1):
                if not low or value < -low[0]:heapq.heappush(low,-value)
                else:heapq.heappush(high,value)
                if len(low)>len(high)+1:heapq.heappush(high,-heapq.heappop(low))
                elif len(high)>len(low):heapq.heappush(low,-heapq.heappop(high))
                answer=Fraction(-low[0])if len(low)>len(high)else Fraction(-low[0]+high[0],2)
                self.assertEqual(answer,median_reference(values[:i]))

    def test_10_insert_transfer_then_balance_is_valid(self):
        for values in arrays():
            low=[];high=[]
            for i,value in enumerate(values,1):
                heapq.heappush(low,-value);heapq.heappush(high,-heapq.heappop(low))
                if len(high)>len(low):heapq.heappush(low,-heapq.heappop(high))
                answer=Fraction(-low[0])if len(low)>len(high)else Fraction(-low[0]+high[0],2)
                self.assertEqual(answer,median_reference(values[:i]))

    def test_11_window_original_regressions(self):
        self.assertEqual(medianSlidingWindow([1,3,-1,-3,5,3,6,7],3),[1,-1,-1,3,5,6])
        self.assertEqual(medianSlidingWindow([1,2,3,4],3),[2,3])

    def test_12_all_small_windows_match_sorted_fractions(self):
        for values in arrays(7):
            for width in range(1,len(values)+1):
                expected=[median_reference(values[i:i+width])for i in range(len(values)-width+1)]
                self.assertEqual(median_sliding_exact(values,width),expected)

    def test_13_window_logical_side_and_physical_certificates(self):
        for width in range(1,8):
            state=SlidingMedian(width)
            values=[((i*37)%31)-15 for i in range(200)]
            for i,value in enumerate(values):
                answer=state.push(value);self.assertEqual(answer,median_reference(values[max(0,i-width+1):i+1]))
                self.assertEqual(len(state.side),len(state.live))
                self.assertEqual(state.lower_size+state.upper_size,len(state.live))
                self.assertIn(state.lower_size-state.upper_size,(0,1))
                active=[(-v,-j)for v,j in state.lower if -j in state.live]+[(v,j)for v,j in state.upper if j in state.live]
                self.assertEqual(sorted(active),sorted((v,j)for j,v in state.live.items()))
                lower=[(-v,-j)for v,j in state.lower if -j in state.live]
                upper=[(v,j)for v,j in state.upper if j in state.live]
                if lower and upper:self.assertLessEqual(max(lower),min(upper))
                self.assertLessEqual(state.physical,2*width)
                self.assertLessEqual(state.peak_physical,2*width+1)

    def test_14_increasing_and_decreasing_window_stress(self):
        for values in (list(range(4000)),list(range(4000,0,-1))):
            state=SlidingMedian(7)
            for i,value in enumerate(values):
                self.assertEqual(state.push(value),median_reference(values[max(0,i-6):i+1]))
                self.assertLessEqual(state.physical,14)

    def test_15_unbounded_lazy_variant_grows_with_history(self):
        state=SlidingMedian(7,compact=False)
        for i in range(1000):self.assertEqual(state.push(i),median_reference(list(range(max(0,i-6),i+1))))
        self.assertGreater(state.physical,700);self.assertEqual(len(state.live),7)

    def test_16_rebuild_trigger_and_memory_bound(self):
        state=SlidingMedian(7)
        for i in range(1000):state.push(i)
        self.assertGreater(state.rebuilds,0);self.assertLessEqual(state.physical,14);self.assertLessEqual(state.peak_physical,15)

    def test_17_duplicate_expiration_by_identity(self):
        values=[2]*40+[0,2,2,0]*30
        self.assertEqual(median_sliding_exact(values,4),[median_reference(values[i:i+4])for i in range(len(values)-3)])

    def test_18_bad_value_does_not_expire_oldest(self):
        state=SlidingMedian(2);state.push(1);state.push(2)
        before=(list(state.live.items()),dict(state.side),state.lower[:],state.upper[:],state.next_id)
        with self.assertRaises(TypeError):state.push(float('nan'))
        self.assertEqual((list(state.live.items()),state.side,state.lower,state.upper,state.next_id),before)

    def test_19_warmup_uses_actual_live_count(self):
        state=SlidingMedian(4)
        self.assertEqual([state.push(x)for x in (1,3,5)],list(map(Fraction,(1,2,3))))
        with self.assertRaises(ValueError):SlidingMedian(2).median_exact()

    def test_20_window_domain_guards(self):
        for values,width in (([],1),([1],0),([1],2)):
            with self.assertRaises(ValueError):medianSlidingWindow(values,width)
        with self.assertRaises(TypeError):medianSlidingWindow([1],True)
        with self.assertRaises(ValueError):SlidingMedian(0)
        state=SlidingMedian(2**31-1);self.assertEqual(state.push(3),3)

    def test_21_window_output_and_input_ownership(self):
        values=[-2**31,2**31-1,-2**31,2**31-1];before=values[:]
        self.assertEqual(medianSlidingWindow(values,2),[-0.5]*3);self.assertEqual(values,before)
        self.assertEqual(median_sliding_exact([2**100,2**100+1],2),[Fraction(2**101+1,2)])

    def test_22_ipo_exhaustive_feasible_sequences(self):
        choices=((0,-1),(0,0),(0,2),(1,1),(2,2),(3,4))
        for n in range(5):
            for projects in it.product(choices,repeat=n):
                requirements=tuple(c for c,p in projects);profits=tuple(p for c,p in projects)
                for w in (0,1,3):
                    for k in range(5):self.assertEqual(findMaximizedCapital(k,w,profits,requirements),project_reference(k,w,profits,requirements))

    def test_23_at_most_k_skips_nonpositive_projects(self):
        self.assertEqual(findMaximizedCapital(5,0,[-1,0],[0,0]),0)
        self.assertEqual(findMaximizedCapital(2,0,[1,-3],[0,0]),1)

    def test_24_project_requirement_is_not_spent(self):
        self.assertEqual(findMaximizedCapital(2,0,[1,2,3],[0,1,1]),4)
        self.assertEqual(findMaximizedCapital(2,3,[2,4],[3,4]),9)

    def test_25_affordability_and_one_use(self):
        self.assertEqual(findMaximizedCapital(10,0,[100,1],[10,0]),1)
        self.assertEqual(findMaximizedCapital(10,0,[1],[0]),1)
        self.assertEqual(findMaximizedCapital(0,3,[1],[0]),3)

    def test_26_large_capital_is_exact(self):
        self.assertEqual(findMaximizedCapital(2,0,[2**31-1]*2,[0,0]),2**32-2)
        self.assertEqual(findMaximizedCapital(1,2**100,[2**100],[0]),2**101)

    def test_27_project_domains_and_caller_preservation(self):
        for args in ((-1,0,[1],[0]),(1,-1,[1],[0]),(1,0,[1],[]),(1,0,[1],[-1])):
            with self.assertRaises(ValueError):findMaximizedCapital(*args)
        with self.assertRaises(TypeError):findMaximizedCapital(1,0,[True],[0])
        profits,capital=[1,2],[0,1];findMaximizedCapital(2,0,profits,capital)
        self.assertEqual((profits,capital),([1,2],[0,1]))

    def test_28_right_interval_independent_scan(self):
        choices=tuple((a,b)for a in (-1,0,1)for b in (-1,0,1)if a<=b)
        for n in range(5):
            for rows in it.product(choices,repeat=n):
                expected=[]
                for _,end in rows:
                    eligible=[(start,j)for j,(start,_)in enumerate(rows)if start>=end]
                    expected.append(min(eligible)[1]if eligible else -1)
                self.assertEqual(findRightInterval(rows),expected)

    def test_29_right_threshold_must_not_decrease(self):
        self.assertEqual(findRightInterval([[1,2],[2,3],[3,4]]),[1,2,-1])
        self.assertEqual(findRightInterval([[3,4],[1,2],[2,3]]),[-1,2,0])

    def test_30_right_interval_ties_extremes_and_shape(self):
        self.assertEqual(findRightInterval([[1,1],[1,2],[1,1]]),[0,-1,0])
        self.assertEqual(findRightInterval([[-2**31,2**31-1],[2**31-1,2**31-1]]),[1,1])
        self.assertEqual(findRightInterval([]),[])
        for rows in ([[2,1]],[[1]],[[0,1,2]]):
            with self.assertRaises(ValueError):findRightInterval(rows)

    def test_31_actual_public_max_heap_helpers(self):
        values=[1,5,2];heapq.heapify_max(values);self.assertEqual(heapq.heappop_max(values),5)
        heapq.heappush_max(values,8);self.assertEqual(heapq.heappop_max(values),8)

    def test_32_local_medians_do_not_merge_into_global_median(self):
        a,b=[0,1,100],[2,3,4]
        self.assertEqual(median_reference([median_reference(a),median_reference(b)]),2)
        self.assertEqual(median_reference(a+b),Fraction(5,2))


if __name__=='__main__':unittest.main()
