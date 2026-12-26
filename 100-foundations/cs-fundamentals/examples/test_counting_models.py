"""Enumeration of objects, not just equivalent recurrence implementations."""
import itertools,math,unittest
from collections import Counter
from counting_models import choose,permutations,pascal_row,multiset,distributions,multinomial,catalan,catalan_table,derangements,fixed_points,stirling_row,bell,inclusion_exclusion,union_count,count_divisible,rotation_necklaces,choose_prime_small_k
from number_models import PrimeBinomial

def partitions(n):
    result=[()]
    for _ in range(n):result=[p+(label,)for p in result for label in range(max(p,default=-1)+2)]
    return result

def cycles(p):
    seen=set();count=0
    for start in range(len(p)):
        if start not in seen:
            count+=1;u=start
            while u not in seen:seen.add(u);u=p[u]
    return count

def brackets(n):
    good=[]
    for word in itertools.product('()',repeat=2*n):
        balance=0
        for token in word:
            balance+=1 if token=='('else -1
            if balance<0:break
        else:
            if balance==0:good.append(''.join(word))
    return good

class CountingChecks(unittest.TestCase):
    def test_exact_choose_all_small_reference_and_outside_selection(self):
        for n in range(80):
            for k in range(-1,n+2):self.assertEqual(choose(n,k),math.comb(n,k)if 0<=k<=n else 0)
    def test_choose_enumerated_unordered_combinations_and_ordered_permutations(self):
        for n in range(7):
            for k in range(n+1):self.assertEqual(choose(n,k),len(list(itertools.combinations(range(n),k))));self.assertEqual(permutations(n,k),len(list(itertools.permutations(range(n),k))))
    def test_huge_n_small_k_exact_and_large_prime_small_k(self):
        n=2**100+7;self.assertEqual(choose(n,3),math.comb(n,3));p=1_000_000_007;self.assertEqual(choose_prime_small_k(10**9,3,p),math.comb(10**9,3)%p)
    def test_prime_small_k_all_small_and_invalid_domains(self):
        for p in [2,3,5,7,11,17,31]:
            for n in range(p):
                for k in range(-1,n+2):self.assertEqual(choose_prime_small_k(n,k,p),choose(n,k)%p)
        for args in [(7,1,7),(2,1,4),(-1,0,7)]:
            with self.assertRaises(ValueError):choose_prime_small_k(*args)
    def test_pascal_rows_exact_composite_moduli_and_growth(self):
        for n in range(40):
            want=tuple(math.comb(n,k)for k in range(n+1));self.assertEqual(pascal_row(n),want)
            for m in [1,2,4,8,10]:self.assertEqual(pascal_row(n,m),tuple(x%m for x in want))
        self.assertGreater(pascal_row(67)[33],2**63-1)
    def test_exact_counts_optional_composite_reduction(self):
        for n in range(20):
            for k in range(n+1):
                for m in [1,4,7,10]:self.assertEqual(choose(n,k,m),math.comb(n,k)%m);self.assertEqual(permutations(n,k,m),math.perm(n,k)%m)
    def test_multisets_by_combinations_with_replacement(self):
        for types in range(6):
            for items in range(7):self.assertEqual(multiset(types,items),len(list(itertools.combinations_with_replacement(range(types),items))))
    def test_stars_bars_all_small_vectors_and_positive_shift(self):
        for boxes in range(5):
            for items in range(7):
                vectors=list(itertools.product(range(items+1),repeat=boxes));self.assertEqual(distributions(items,boxes),sum(sum(v)==items for v in vectors));self.assertEqual(distributions(items,boxes,positive=True),sum(sum(v)==items and all(x>0 for x in v)for v in vectors))
    def test_multinomial_all_words_three_categories(self):
        for n in range(7):
            groups=Counter(tuple(word.count(c)for c in 'abc')for word in map(''.join,itertools.product('abc',repeat=n)))
            for counts,want in groups.items():self.assertEqual(multinomial(counts),want);self.assertEqual(multinomial(counts,8),want%8)
        self.assertEqual(multinomial([4,4,2,1]),34650);self.assertEqual(multinomial([]),1)
    def test_catalan_all_bracket_words_through6(self):
        for n in range(7):self.assertEqual(catalan(n),len(brackets(n)))
        self.assertEqual(set(brackets(3)),{'((()))','(()())','(())()','()(())','()()()'})
    def test_catalan_formula_recurrence_composite_and_nonunit_division(self):
        values=catalan_table(25)
        for n,value in enumerate(values):self.assertEqual(value,catalan(n))
        for m in [1,2,4,8,10]:self.assertEqual(catalan_table(25,m),tuple(c%m for c in values))
        self.assertEqual(catalan(3,4),1);self.assertEqual(choose(6,3)%4,0)
    def test_grid_paths_unrestricted_are_not_catalan(self):
        self.assertEqual(choose(6,3),20);self.assertEqual(catalan(3),5)
        self.assertEqual(choose(7,4),35)
    def test_derangements_and_fixed_points_all_permutations_through8(self):
        values=derangements(8)
        for n in range(9):
            counts=Counter(sum(i==v for i,v in enumerate(p))for p in itertools.permutations(range(n)));self.assertEqual(values[n],counts[0])
            for k in range(-1,n+2):self.assertEqual(fixed_points(n,k),counts[k])
    def test_derangement_exact_pie_and_composite_reduction(self):
        values=derangements(30)
        for n,want in enumerate(values):self.assertEqual(want,sum((-1)**k*(math.factorial(n)//math.factorial(k))for k in range(n+1)))
        for m in [1,4,8,10]:self.assertEqual(derangements(30,m),tuple(v%m for v in values))
    def test_fixed_point_partition_sums_to_factorial(self):
        for n in range(25):self.assertEqual(sum(fixed_points(n,k)for k in range(n+1)),math.factorial(n))
        self.assertEqual(fixed_points(4,1),8);self.assertEqual(fixed_points(3,4),0);self.assertEqual(fixed_points(3,-1),0)
    def test_stirling_second_all_restricted_growth_partitions(self):
        for n in range(8):
            counts=Counter(max(p,default=-1)+1 for p in partitions(n));self.assertEqual(stirling_row(n),tuple(counts[k]for k in range(n+1)))
    def test_stirling_first_all_permutation_cycle_counts(self):
        for n in range(8):
            counts=Counter(cycles(p)for p in itertools.permutations(range(n)));self.assertEqual(stirling_row(n,1),tuple(counts[k]for k in range(n+1)))
    def test_stirling_bell_labelled_surjections_and_composite_rows(self):
        for n in range(7):
            row=stirling_row(n);self.assertEqual(bell(n),len(partitions(n)));self.assertEqual(sum(stirling_row(n,1)),math.factorial(n))
            for k in range(1,4):self.assertEqual(math.factorial(k)*(row[k]if k<=n else 0),sum(len(set(v))==k for v in itertools.product(range(k),repeat=n)))
            for kind in [1,2]:self.assertEqual(stirling_row(n,kind,8),tuple(v%8 for v in stirling_row(n,kind)))
    def test_union_all_triples_of_subsets_of_four_elements(self):
        pool=[{i for i in range(4)if mask>>i&1}for mask in range(16)]
        for sets in itertools.product(pool,repeat=3):self.assertEqual(union_count(sets),len(set().union(*sets)))
    def test_generic_pie_masks_above31_and_zero_superset_pruning(self):
        masks=[];self.assertEqual(inclusion_exclusion(35,lambda mask:(masks.append(mask)or 0)),0);self.assertEqual(max(masks).bit_length(),35);self.assertEqual(len(masks),35)
        with self.assertRaises(ValueError):inclusion_exclusion(1,lambda m:-1)
    def test_union_empty_duplicates_and_shared_members(self):
        self.assertEqual(union_count([]),0);self.assertEqual(union_count([{1,2}]*35),2);self.assertEqual(union_count([{1,2},{2,3},{1,3}]),3)
    def test_divisibility_all_pairs_composite_duplicates_and_limit(self):
        for n in range(101):
            for a,b in itertools.product(range(1,11),repeat=2):self.assertEqual(count_divisible(n,[a,b]),sum(x%a==0 or x%b==0 for x in range(1,n+1)))
    def test_divisibility_lcm_not_product_and_large_exact_limits(self):
        self.assertEqual(count_divisible(20,[4,6]),7);self.assertEqual(count_divisible(100,[2,3,5]),74);self.assertEqual(count_divisible(100,[2,4,2,8]),50);self.assertEqual(count_divisible(100,[1,5]),100)
        n=2**120;self.assertEqual(count_divisible(n,[2**80,3**30]),n//2**80+n//3**30-n//math.lcm(2**80,3**30));self.assertEqual(count_divisible(10,list(range(11,50))),0)
    def test_rotational_necklaces_all_small_colorings(self):
        for n in range(7):
            for colors in range(4):
                words=list(itertools.product(range(colors),repeat=n));orbits={min(w[r:]+w[:r]for r in range(n))if n else()for w in words};self.assertEqual(rotation_necklaces(n,colors),len(orbits))
    def test_burnside_nonuniform_orbits_and_modular_nonunit(self):
        self.assertEqual(rotation_necklaces(4,2),6);self.assertNotEqual(2**4//4,6);self.assertEqual(rotation_necklaces(4,2,4),2);self.assertEqual(rotation_necklaces(0,0),1);self.assertEqual(rotation_necklaces(4,0),0)
    def test_pigeonhole_bound_by_exhaustive_small_assignments(self):
        for boxes in range(1,5):
            for items in range(7):
                best=min(max(Counter(a).values(),default=0)for a in itertools.product(range(boxes),repeat=items));self.assertEqual(best,(items+boxes-1)//boxes)
    def test_reused_prime_tables_and_lucas_guarded_not_recounted(self):
        table=PrimeBinomial(6,7);self.assertEqual(table.lucas(10,3),1)
        with self.assertRaises(ValueError):PrimeBinomial(7,7)
        for n in range(7):
            for k in range(n+1):self.assertEqual(table.choose(n,k),choose(n,k,7))
    def test_invalid_domains_and_zero_objects(self):
        for fn,args in [(choose,(-1,0)),(permutations,(-1,0)),(pascal_row,(-1,)),(multiset,(0,-1)),(distributions,(1,-1)),(catalan,(-1,)),(derangements,(-1,)),(fixed_points,(-1,0)),(stirling_row,(2,3)),(count_divisible,(1,[0])),(rotation_necklaces,(-1,2)),(choose,(True,0))]:
            with self.assertRaises(ValueError):fn(*args)
        self.assertEqual(distributions(0,0),1);self.assertEqual(distributions(1,0),0);self.assertEqual(multiset(0,0),1);self.assertEqual(multiset(0,1),0)
        with self.assertRaises(ValueError):choose(1,0,0)

if __name__=='__main__':unittest.main()
