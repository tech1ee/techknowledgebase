import itertools
import unittest
from array_strings import is_palindrome, compact_sorted, min_length_at_least, anagram


class Representations(unittest.TestCase):
    def test_index_and_value_are_different(self):
        a=[10,20,30]; self.assertEqual(a[2],30)
        with self.assertRaises(IndexError): _=a[30]
    def test_python_negative_index_contract(self): self.assertEqual([10,20,30][-1],30)
    def test_upper_endpoint_is_not_index(self):
        with self.assertRaises(IndexError): _=[10,20,30][3]
    def test_shallow_copy_shares_nested_row(self):
        a=[[1]]; b=a.copy(); b[0][0]=9; self.assertEqual(a,[[9]])
    def test_row_comprehension_avoids_replication_alias(self):
        bad=[[0]*2]*3; bad[0][0]=9; self.assertEqual([row[0]for row in bad],[9,9,9])
        good=[[0]*2 for _ in range(3)]; good[0][0]=9; self.assertEqual([row[0]for row in good],[9,0,0])
    def test_slice_copy_does_not_change_original_slots(self):
        a=[1,2,3]; b=a[1:]; b[0]=9; self.assertEqual(a,[1,2,3])
    def test_string_rebinding_does_not_change_alias(self):
        a='cat'; b=a; a+='s'; self.assertEqual(b,'cat'); self.assertEqual(a,'cats')
    def test_string_item_assignment_refused(self):
        a='cat'
        with self.assertRaises(TypeError): a[0]='b'
    def test_codepoint_length_not_utf16_units(self):
        a='😀a😀'; self.assertEqual(len(a),3); self.assertEqual(len(a.encode('utf-16-le'))//2,5)


class Algorithms(unittest.TestCase):
    def test_palindrome_empty_and_case(self):
        self.assertTrue(is_palindrome('')); self.assertFalse(is_palindrome('Aa'))
    def test_palindrome_supplementary(self): self.assertTrue(is_palindrome('😀a😀'))
    def test_palindrome_bounded_reverse_oracle(self):
        for n in range(6):
            for seq in itertools.product('ab😀',repeat=n):
                text=''.join(seq); self.assertEqual(is_palindrome(text),text==text[::-1])
    def test_compaction_empty(self): self.assertEqual(compact_sorted([]),0)
    def test_compaction_prefix_and_physical_length(self):
        a=[1,1,2,3,3]; size=compact_sorted(a); self.assertEqual(a[:size],[1,2,3]); self.assertEqual(len(a),5)
    def test_compaction_sorted_distinct_oracle(self):
        for n in range(6):
            for values in itertools.product(range(3),repeat=n):
                a=sorted(values); expected=sorted(set(values)); size=compact_sorted(a); self.assertEqual(a[:size],expected)
    def test_compaction_invalid_unchanged(self):
        a=[2,1]
        with self.assertRaises(ValueError): compact_sorted(a)
        self.assertEqual(a,[2,1])
    def test_minimum_window_example(self): self.assertEqual(min_length_at_least([2,3,1,2,4,3],7),2)
    def test_minimum_window_zeros_and_empty(self):
        self.assertEqual(min_length_at_least([],1),0); self.assertEqual(min_length_at_least([0,0,5],5),1)
    def test_minimum_window_unbounded_integer(self): self.assertEqual(min_length_at_least([10**100,1],10**100+1),2)
    def test_minimum_window_contract_refusals(self):
        for a,t in [([1],0),([4,-3,2],3)]:
            with self.assertRaises(ValueError): min_length_at_least(a,t)
    def test_minimum_window_exhaustive_interval_oracle(self):
        for n in range(6):
            for a in itertools.product(range(3),repeat=n):
                for target in range(1,7):
                    lengths=[r-l for l in range(n)for r in range(l+1,n+1)if sum(a[l:r])>=target]
                    self.assertEqual(min_length_at_least(list(a),target),min(lengths,default=0))
    def test_anagram_exact_policy(self):
        self.assertTrue(anagram('😀a','a😀')); self.assertFalse(anagram('Aa','aa'))
    def test_anagram_canonical_normalization_policy(self):
        self.assertFalse(anagram('é','e\u0301')); self.assertTrue(anagram('é','e\u0301',normalize_nfc=True))
    def test_anagram_empty_and_counts(self):
        self.assertTrue(anagram('','')); self.assertFalse(anagram('aab','abb'))
    def test_anagram_bounded_sorted_oracle(self):
        samples=[''.join(x)for n in range(4)for x in itertools.product('ab😀',repeat=n)]
        for a in samples:
            for b in samples:self.assertEqual(anagram(a,b),sorted(a)==sorted(b))


if __name__=='__main__': unittest.main()
