import itertools
import unittest
from collections import Counter
import sliding_window_models as w


def arrays(alphabet, limit):
    return (a for n in range(limit+1) for a in itertools.product(alphabet, repeat=n))

def spans(n): return [(i,j)for i in range(n)for j in range(i+1,n+1)]


class Windows(unittest.TestCase):
    def test_fixed_sum_oracle(self):
        for a in arrays((-2,0,3),6):
            for k in range(1,len(a)+2):
                values=[sum(a[i:i+k])for i in range(len(a)-k+1)]
                self.assertEqual(w.max_sum_subarray(a,k),max(values)if values else None)

        self.assertEqual(w.max_sum_subarray([1,4,2,10,2,3,1,0,20],3),21)

    def test_width_validation(self):
        for fn in (w.max_sum_subarray,w.max_sliding_window):
            for k in (0,-1,True,1.5):
                with self.assertRaises(ValueError):fn([],k)

    def test_rolling_bounded_state(self):
        roll=w.RollingSum(3); a=[2,1,5,1,3,2]
        self.assertEqual([roll.add(v)for v in a],[None,None,8,7,9,6])
        self.assertLessEqual(len(roll.queue),3)
        before=(tuple(roll.queue),roll.total)
        with self.assertRaises(ValueError):roll.add(True)
        self.assertEqual((tuple(roll.queue),roll.total),before)

    def test_maximum_oracle(self):
        for a in arrays((-2,0,3),6):
            for k in range(1,len(a)+2):
                expected=[max(a[i:i+k])for i in range(len(a)-k+1)]
                self.assertEqual(w.max_sliding_window(a,k),expected)

    def test_deque_certificates(self):
        for a in arrays((-1,0,2),5):
            for k in range(1,len(a)+2):
                output,events=w.maximum_trace(a,k); removed=0
                for i,q,expired,dominated in events:
                    self.assertTrue(all(max(0,i-k+1)<=j<=i for j in q))
                    self.assertTrue(all(x<y for x,y in zip(q,q[1:])))
                    self.assertTrue(all(a[x]>a[y]for x,y in zip(q,q[1:])))
                    self.assertEqual(a[q[0]],max(a[max(0,i-k+1):i+1]))
                    removed+=expired+dominated
                self.assertLessEqual(removed,len(a))

    def test_value_deque_equal_occurrences(self):
        for a in arrays((1,2),6):
            for k in range(1,len(a)+2):self.assertEqual(w.value_deque_max(a,k),w.max_sliding_window(a,k))
        self.assertEqual(w.value_deque_max([5,5,1],2),[5,5])

    def test_unique_oracle(self):
        for a in arrays('abc',6):
            text=''.join(a); valid=[(j-i,i,j)for i,j in spans(len(text))if len(set(text[i:j]))==j-i]
            expected=min(valid,key=lambda t:(-t[0],t[1]))if valid else (0,0,0)
            r=w.longest_unique_span(text);self.assertEqual((r.length,r.start,r.end),expected)

    def test_unique_stale_and_unicode(self):
        self.assertEqual(w.length_of_longest_substring('abba'),2)
        self.assertEqual(w.length_of_longest_substring('😀a😀'),2)
        self.assertEqual(w.longest_unique_span('abcabcbb'),w.Span(0,3))

    def test_cover_oracle(self):
        words=[''.join(a)for a in arrays('ab',5)];targets=[''.join(a)for a in arrays('ab',3)]
        for text,target in itertools.product(words,targets):
            need=Counter(target);valid=[(j-i,i,j)for i,j in spans(len(text))if all(Counter(text[i:j])[c]>=n for c,n in need.items())]
            expected=w.Span(0,0)if not target else (w.Span(*min(valid)[1:])if valid else None)
            self.assertEqual(w.minimum_cover_span(text,target),expected)

    def test_cover_empty_multiplicity_ties(self):
        self.assertEqual(w.min_window('ADOBECODEBANC','ABC'),'BANC')
        self.assertEqual(w.minimum_cover_span('abxxab','ab'),w.Span(0,2))
        self.assertEqual(w.minimum_cover_span('a','aa'),None)
        self.assertEqual(w.minimum_cover_span('',''),w.Span(0,0))
        self.assertEqual(w.min_window('A'*128,'A'*128),'A'*128)

    def test_nonnegative_threshold_oracle(self):
        for a in arrays((0,1,3),5):
            for target in (1,3,5,9):
                expected=min((j-i for i,j in spans(len(a))if sum(a[i:j])>=target),default=0)
                self.assertEqual(w.min_sub_array_len(target,a),expected)

    def test_signed_threshold_oracle(self):
        for a in arrays((-2,0,3),6):
            for target in (1,3,5,9):
                choices=[(j-i,i,j)for i,j in spans(len(a))if sum(a[i:j])>=target]
                expected=w.Span(*min(choices)[1:])if choices else None
                self.assertEqual(w.shortest_signed_span(a,target),expected)

    def test_signed_counterexample_and_validation(self):
        self.assertEqual(w.shortest_signed_span([1,-1,3],3),w.Span(2,3))
        with self.assertRaises(ValueError):w.min_sub_array_len(3,[1,-1,3])
        with self.assertRaises(ValueError):w.min_sub_array_len(0,[1])
        with self.assertRaises(ValueError):w.shortest_signed_span([1],0)

    def test_exact_sum_count_oracle(self):
        for a in arrays((-1,0,2),5):
            for target in (-2,0,2,4):self.assertEqual(w.count_exact_sum(a,target),sum(sum(a[i:j])==target for i,j in spans(len(a))))
        self.assertEqual(w.count_exact_sum([0,0,0],0),6)

    def test_replacement_exact_lazy_oracle(self):
        for a in arrays('ABC',6):
            text=''.join(a)
            for k in range(3):
                expected=max((j-i for i,j in spans(len(text))if j-i-max(Counter(text[i:j]).values())<=k),default=0)
                self.assertEqual(w.character_replacement(text,k),expected)
                self.assertEqual(w.replacement_lazy_trace(text,k)[0],expected)

    def test_lazy_state_not_witness(self):
        best,trace=w.replacement_lazy_trace('AABABBA',1)
        self.assertEqual(best,4)
        self.assertTrue(any(end-start-actual>1 for start,end,high,actual in trace))

    def test_replacement_domain(self):
        for text,k in (('a',1),('ABC',-1),('é',1),('ABC',True)):
            with self.assertRaises(ValueError):w.character_replacement(text,k)

    def test_product_oracle(self):
        for a in arrays((1,2,4),5):
            for k in (0,1,2,5,17):
                expected=0
                for i,j in spans(len(a)):
                    product=1
                    for x in a[i:j]:product*=x
                    expected+=product<k
                self.assertEqual(w.num_subarray_product_less_than_k(a,k),expected)

    def test_product_domain_and_large(self):
        for a in ([0],[1,0],[-1],[True]):
            with self.assertRaises(ValueError):w.num_subarray_product_less_than_k(a,1)
        self.assertEqual(w.num_subarray_product_less_than_k([2**31-1]*3,2**63-1),5)
        self.assertEqual(w.num_subarray_product_less_than_k([1]*65536,2),2147516416)

    def test_anagrams_oracle(self):
        words=[''.join(a)for a in arrays('ab',5)];patterns=[''.join(a)for a in arrays('ab',3)]
        for text,pattern in itertools.product(words,patterns):
            expected=[i for i in range(len(text)-len(pattern)+1)if Counter(text[i:i+len(pattern)])==Counter(pattern)]
            self.assertEqual(w.find_anagrams(text,pattern),expected)

    def test_anagram_empty_and_unicode(self):
        self.assertEqual(w.find_anagrams('cbaebabacd','abc'),[0,6])
        self.assertEqual(w.find_anagrams('ab',''),[0,1,2])
        self.assertEqual(w.find_anagrams('😀a😀','😀a'),[0,1])

    def test_distinct_counts_oracle(self):
        for a in arrays('abc',5):
            text=''.join(a)
            for k in range(4):
                self.assertEqual(w.exactly_distinct(text,k),sum(len(set(text[i:j]))==k for i,j in spans(len(text))))

    def test_readonly_and_exact_arithmetic(self):
        a=[2**100,-1,2**100];before=a.copy()
        self.assertEqual(w.max_sum_subarray(a,3),2**101-1);w.max_sliding_window(a,2);self.assertEqual(a,before)
        with self.assertRaises(ValueError):w.max_sum_subarray([True],1)

    def test_reused_nonnegative_core_integration(self):
        self.assertEqual(w.min_sub_array_len(7,[2,3,1,2,4,3]),2)
        self.assertEqual(w.min_sub_array_len(1,[]),0)
        self.assertEqual(w.min_sub_array_len(1,[0,0]),0)


if __name__=='__main__':unittest.main()
