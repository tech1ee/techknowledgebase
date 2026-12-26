"""Arithmetic, frequency, combinations, IP prefix and permutation oracles."""
import itertools as it
import ipaddress
import unittest
from collections import Counter
from bit_pattern_models import *


def brute_tour(rows):
    n=len(rows)
    if n<=1:return 0
    possible=[]
    for order in it.permutations(range(1,n)):
        path=(0,*order,0)
        weights=[rows[a][b]for a,b in zip(path,path[1:])]
        if all(x is not None for x in weights):possible.append(sum(weights))
    return min(possible)if possible else None


class BitPatternTests(unittest.TestCase):
    def test_truth_tables(self):
        for a,b in it.product((0,1),repeat=2):
            self.assertEqual(a&b,int(a==b==1));self.assertEqual(a|b,int(a+b>0));self.assertEqual(a^b,int(a!=b))
        self.assertEqual((5&3,5|3,5^3),(1,7,6));self.assertEqual(10 and 6,6);self.assertEqual(10&6,2)

    def test_word_residues_and_signed_values(self):
        for w in range(1,9):
            for n in range(-(2**w),2**w):
                u=n%(2**w);expected=u if u<2**(w-1)else u-2**w
                self.assertEqual(word(n,w),u);self.assertEqual(signed(n,w),expected)
                self.assertEqual((~n)&full_mask(w),2**w-1-u)

    def test_word_and_position_domains(self):
        for w in (0,-1,True,1.5):
            with self.assertRaises(ValueError):word(1,w)
        for pos in (-1,8,True,1.5):
            for function in (get_bit,set_bit,clear_bit,toggle_bit):
                with self.assertRaises(ValueError):function(3,pos,8)
        with self.assertRaises(ValueError):word(True)

    def test_get_set_clear_toggle_against_arithmetic(self):
        for n in range(256):
            for p in range(8):
                old=(n//(2**p))%2;unit=2**p
                self.assertEqual(get_bit(n,p,8),old)
                self.assertEqual(set_bit(n,p,8),n+(1-old)*unit)
                self.assertEqual(clear_bit(n,p,8),n-old*unit)
                self.assertEqual(toggle_bit(n,p,8),n+(1-2*old)*unit)
                self.assertEqual(toggle_bit(toggle_bit(n,p,8),p,8),n)

    def test_lowest_and_clear_against_divisibility(self):
        for n in range(256):
            low=0 if n==0 else next(2**p for p in range(8)if (n//2**p)%2)
            self.assertEqual(lowest_set_bit(n,8),low);self.assertEqual(clear_lowest(n,8),n-low)
        self.assertEqual(lowest_set_bit(-(1<<31)),1<<31)

    def test_population_all_words_and_negative_semantics(self):
        for n in range(-256,256):self.assertEqual(popcount(n,8),format(n%256,'08b').count('1'))
        self.assertEqual((-1).bit_count(),1);self.assertEqual(popcount(-1),32)
        self.assertEqual(popcount(-(1<<31)),1)
        self.assertEqual(popcount(1<<128,129),1)

    def test_positive_power_of_two_domain(self):
        expected={2**p for p in range(12)}
        for n in range(-100,4096):self.assertEqual(is_power_of_two(n),n in expected)
        self.assertFalse(is_power_of_two(-(1<<31)))
        with self.assertRaises(ValueError):is_power_of_two(True)

    def test_logical_shift_arithmetic_and_boundaries(self):
        for n in (-129,-8,-1,0,1,127,256):
            for shift in range(9):self.assertEqual(logical_right(n,shift,8),(n%256)//2**shift)
        self.assertEqual(-3>>1,-2);self.assertEqual(-3//2,-2)
        for shift in (-1,9,True):
            with self.assertRaises(ValueError):logical_right(1,shift,8)
        with self.assertRaises(ValueError):_ = 1 << -1
        self.assertEqual(1<<32,4294967296)

    def test_singleton_all_small_frequency_permutations(self):
        domain=(-(1<<31),-2,-1,0,1,2,(1<<31)-1)
        for unique in domain:
            others=[x for x in domain if x!=unique]
            for a,b in it.combinations(others,2):
                for values in set(it.permutations((unique,a,a,b,b))):self.assertEqual(single_number(values),unique)

    def test_singleton_contract_not_validated_by_xor(self):
        self.assertEqual(single_number([1,2,3]),0)
        self.assertEqual(single_number([0]),0)
        for values in ([],[True],[1<<31],[-(1<<31)-1]):
            with self.assertRaises(ValueError):single_number(values)

    def test_modulo_three_trace_all_short_prefixes(self):
        for values in it.product((-2,-1,0,1,2,3),repeat=4):
            for end,(ones,twos)in enumerate(modulo_three_trace(values),1):
                counts=[sum((x%(1<<32))//2**p%2 for x in values[:end])%3 for p in range(32)]
                expected_one=sum(2**p for p,c in enumerate(counts)if c==1)
                expected_two=sum(2**p for p,c in enumerate(counts)if c==2)
                self.assertEqual((ones,twos),(expected_one,expected_two));self.assertEqual(ones&twos,0)
        self.assertEqual(list(modulo_three_trace([2,2,3,2])),[(2,0),(0,2),(1,0),(3,0)])

    def test_singleton_three_signed_permutations(self):
        domain=(-(1<<31),-2,-1,0,1,2,(1<<31)-1)
        for unique,repeated in it.permutations(domain,2):
            for values in set(it.permutations((unique,repeated,repeated,repeated))):self.assertEqual(single_number_three(values),unique)
        self.assertEqual(single_number_three([-(1<<31)]),-(1<<31))
        with self.assertRaises(ValueError):single_number_three([])

    def test_two_singletons_against_frequencies(self):
        domain=(-(1<<31),-2,-1,0,1,2,(1<<31)-1)
        for a,b in it.combinations(domain,2):
            for repeated in [x for x in domain if x not in(a,b)]:
                for values in set(it.permutations((a,b,repeated,repeated))):
                    expected=tuple(sorted(x for x,c in Counter(values).items()if c==1));self.assertEqual(two_singles(values),expected)
        self.assertEqual(two_singles([-(1<<31),0,7,7]),(-(1<<31),0))

    def test_two_singleton_invalid_distinguishing_mask(self):
        for values in ([],[0],[1,1],[True,0]):
            with self.assertRaises(ValueError):two_singles(values)

    def test_missing_number_all_short_permutations(self):
        for n in range(7):
            for missing in range(n+1):
                for values in it.permutations([x for x in range(n+1)if x!=missing]):self.assertEqual(missing_number(values),missing)
        self.assertEqual(missing_number([]),0)
        self.assertEqual(missing_number([0,0]),3)  # Shows the distinct-input promise matters.
        with self.assertRaises(ValueError):missing_number([2])

    def test_prefix_xor_cycles_against_reduction(self):
        value=0
        for n in range(2000):value^=n;self.assertEqual(xor_through(n),value)
        with self.assertRaises(ValueError):xor_through(-1)

    def test_subsets_against_combinations_and_output_size(self):
        for n in range(9):
            values=tuple(range(n));result=subsets(values,max_subsets=2**n)
            expected={c for k in range(n+1)for c in it.combinations(values,k)}
            self.assertEqual(set(result),expected);self.assertEqual(len(result),2**n)
            self.assertEqual(sum(map(len,result)),n*2**(n-1)if n else 0)
            for mask,group in enumerate(result):self.assertEqual(sum(2**i for i in group),mask)

    def test_subset_positions_duplicates_and_early_budget(self):
        self.assertEqual(subsets(('a','a'),max_subsets=4),((),('a',),('a',),('a','a')))
        self.assertEqual(subsets((),max_subsets=1),((),))
        class Huge:
            def __len__(self):return 1000000
            def __getitem__(self,key):raise AssertionError('must reject before probing data')
        with self.assertRaises(ValueError):subsets(Huge(),max_subsets=8)
        for budget in (0,-1,True,3):
            with self.assertRaises(ValueError):subsets((1,2),max_subsets=budget)

    def test_submasks_against_subset_arithmetic(self):
        for mask in range(256):
            positions=[p for p in range(8)if (mask//2**p)%2]
            expected={sum(2**p for p in c)for k in range(len(positions)+1)for c in it.combinations(positions,k)}
            self.assertEqual(list(submasks(mask)),sorted(expected,reverse=True))
        self.assertEqual(list(submasks(0)),[0])
        with self.assertRaises(ValueError):list(submasks(-1))

    def test_all_mask_submask_pair_count(self):
        for n in range(8):self.assertEqual(sum(len(list(submasks(mask)))for mask in range(2**n)),3**n)

    def test_counting_bits_dp_and_budget(self):
        result=count_bits(1000,max_entries=1001)
        self.assertEqual(result,[format(x,'b').count('1')for x in range(1001)])
        self.assertEqual(count_bits(0,max_entries=1),[0])
        for n,budget in ((-1,2),(0,0),(8,8),(True,2),(2,True)):
            with self.assertRaises(ValueError):count_bits(n,max_entries=budget)

    def test_reversal_string_oracle_involution_and_normalization(self):
        for width in range(1,9):
            for n in range(-2**width,2**width):
                u=n%2**width;expected=int(format(u,'0'+str(width)+'b')[::-1],2)
                self.assertEqual(reverse_bits(n,width),expected);self.assertEqual(reverse_bits(expected,width),u)
        self.assertEqual(reverse_bits(13,4),11);self.assertEqual(reverse_bits(1,32),1<<31)
        self.assertNotEqual(reverse_bits(1,32),int.from_bytes((1).to_bytes(4,'little'),'big'))

    def test_ipv4_prefixes_against_standard_library(self):
        for n,prefix in it.product((0,1,0xC0A8017B,0x80000000,0xFFFFFFFF),range(33)):
            expected=int(ipaddress.IPv4Network((n,prefix),strict=False).network_address)
            self.assertEqual(ipv4_network(n,prefix),expected)
        for n,p in ((-1,24),(1<<32,24),(0,-1),(0,33),(True,0)):
            with self.assertRaises(ValueError):ipv4_network(n,p)

    def certify(self,rows,result):
        expected=brute_tour(rows)
        self.assertEqual(None if result is None else result.cost,expected)
        if result is None:return
        n=len(rows)
        if n<=1:self.assertEqual(result.vertices,tuple(range(n)));return
        self.assertEqual((result.vertices[0],result.vertices[-1]),(0,0))
        self.assertEqual(set(result.vertices[:-1]),set(range(n)));self.assertEqual(len(result.vertices),n+1)
        self.assertEqual(sum(rows[a][b]for a,b in zip(result.vertices,result.vertices[1:])),result.cost)

    def test_tsp_all_small_directed_weight_matrices(self):
        arcs=list(it.permutations(range(3),2))
        for weights in it.product((None,-3,0,4),repeat=6):
            rows=[[0 if i==j else None for j in range(3)]for i in range(3)]
            for(u,v),w in zip(arcs,weights):rows[u][v]=w
            before=[row.copy()for row in rows];result=travelling_salesman(rows,max_states=24)
            self.certify(rows,result);self.assertEqual(rows,before)

    def test_tsp_four_city_signed_asymmetric_models(self):
        for seed in range(32):
            rows=[[0 if i==j else((i+2)*(j+seed+1))%11-5 for j in range(4)]for i in range(4)]
            self.certify(rows,travelling_salesman(rows,max_states=64))
        rows=[[0,10,15,20],[10,0,35,25],[15,35,0,30],[20,25,30,0]]
        self.assertEqual(travelling_salesman(rows,max_states=64).cost,80)

    def test_tsp_empty_singleton_missing_return_and_large_cost(self):
        self.assertEqual(travelling_salesman([],max_states=0),Tour(0,()))
        self.assertEqual(travelling_salesman([[None]],max_states=0),Tour(0,(0,)))
        self.assertIsNone(travelling_salesman([[0,1],[None,0]],max_states=8))
        huge=10**100;self.assertEqual(travelling_salesman([[0,huge],[huge,0]],max_states=8).cost,2*huge)

    def test_tsp_shape_values_and_preallocation_budget(self):
        for rows,budget in (([[0],[1,0]],8),([[0,True],[1,0]],8),([[0,1],[1,0]],7),([[0,1],[1,0]],-1),([[0,1],[1,0]],True)):
            with self.assertRaises(ValueError):travelling_salesman(rows,max_states=budget)
        with self.assertRaises(ValueError):travelling_salesman([[0]*40 for _ in range(40)],max_states=10)

    def test_xor_swap_alias_counterexample(self):
        values=[7]
        values[0]^=values[0];values[0]^=values[0];values[0]^=values[0]
        self.assertEqual(values,[0])


if __name__=='__main__':unittest.main()
