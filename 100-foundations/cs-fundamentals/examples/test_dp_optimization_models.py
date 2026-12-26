import unittest
from itertools import combinations,permutations,product
from functools import reduce
from operator import xor
from dp_optimization_models import *


def merge_orders(weights):
    if len(weights)<2:return 0
    return min(weights[i]+weights[i+1]+merge_orders(weights[:i]+(weights[i]+weights[i+1],)+weights[i+2:])for i in range(len(weights)-1))


def grouping_cost(values,g):
    if not values:return 0 if not g else None
    if not 1<=g<=len(values):return None
    return min(sum(sum(values[a:b])**2 for a,b in zip((0,)+cuts,cuts+(len(values),)))for cuts in combinations(range(1,len(values)),g-1))


class OptimizationChecks(unittest.TestCase):
    def test_01_hull_against_direct_minima(self):
        for intercepts in product(range(-2,3),repeat=4):
            lines=list(zip((3,1,-1,-3),intercepts));h=MonotoneHull()
            for m,b in lines:h.add(m,b)
            for x in range(-5,6):self.assertEqual(h.query(x),min(m*x+b for m,b in lines))
    def test_02_parallel_lines_and_interleaved_queries(self):
        h=MonotoneHull();lines=[]
        for m,b,x in [(3,4,-3),(3,5,-2),(3,-1,-1),(1,9,0),(1,0,2),(-2,4,4)]:
            h.add(m,b);lines.append((m,b));self.assertEqual(h.query(x),min(m*x+b for m,b in lines))
    def test_03_hull_rejects_increasing_slopes(self):
        h=MonotoneHull();h.add(1,0)
        with self.assertRaises(ValueError):h.add(2,0)
    def test_04_query_order_and_empty_result(self):
        h=MonotoneHull();self.assertIsNone(h.query(0));h.add(1,0)
        with self.assertRaises(ValueError):h.query(-1)
        with self.assertRaises(ValueError):h.add(True,0)
    def test_05_exact_huge_products(self):
        big=10**80;h=MonotoneHull();lines=[(big,big),(-big,big)]
        for m,b in lines:h.add(m,b)
        self.assertEqual(h.query(big),-big*big+big)
    def test_06_li_chao_arbitrary_orders(self):
        lines=[(2,3),(-1,4),(0,-2),(2,-3)]
        for order in permutations(lines):
            tree=LiChao([3,-5,0,9,3]);seen=[]
            for m,b in order:
                tree.add(m,b);seen.append((m,b))
                for x in (9,-5,3,0):self.assertEqual(tree.query(x),min(m*x+b for m,b in seen))
    def test_07_li_chao_domains_and_empty(self):
        with self.assertRaises(ValueError):LiChao([])
        tree=LiChao([10**100]);self.assertIsNone(tree.query(10**100))
        tree.add(2,3);self.assertEqual(tree.query(10**100),2*10**100+3)
        with self.assertRaises(ValueError):tree.query(0)
    def test_08_affine_dp_against_full_predecessors(self):
        for a in product((-2,1,3),repeat=4):
            for b in product((-3,0,2),repeat=4):
                reference=[0]
                for i in range(1,4):reference.append(min(reference[j]+b[j]*a[i]for j in range(i)))
                self.assertEqual(affine_dp(a,b),tuple(reference))
    def test_09_causal_eligibility(self):
        self.assertEqual(affine_dp([0,1],[5,-100]),(0,5))
        self.assertEqual(affine_dp([],[]),())
        with self.assertRaises(ValueError):affine_dp([1],[])
    def test_10_squared_recurrence_and_duplicate_coordinates(self):
        for xs in combinations(range(-3,5),5):
            for penalty in (-4,0,3):
                reference=[0]
                for i in range(1,len(xs)):reference.append(min(reference[j]+(xs[i]-xs[j])**2+penalty for j in range(i)))
                self.assertEqual(quadratic_dp(xs,penalty),tuple(reference))
        self.assertEqual(quadratic_dp([1,1,1],-2),(0,-2,-4))
        with self.assertRaises(ValueError):quadratic_dp([2,1],0)
    def test_11_partition_against_all_cut_combinations(self):
        for values in product(range(3),repeat=5):
            for g in range(7):
                expected=grouping_cost(values,g);fast=partition_squared(values,g);slow=partition_squared(values,g,fast=False)
                self.assertEqual(None if fast is None else fast.cost,expected)
                self.assertEqual(None if slow is None else slow.cost,expected)
                if fast:self.assertEqual(fast.cuts,slow.cuts)
    def test_12_partition_empty_and_impossible(self):
        self.assertEqual(partition_squared([],0).cuts,(0,));self.assertIsNone(partition_squared([],1))
        self.assertIsNone(partition_squared([1],0));self.assertIsNone(partition_squared([1],2))
        with self.assertRaises(ValueError):partition_squared([-1],1)
    def test_13_partition_witness_nonempty_and_exact(self):
        values=[0,1,4,0,2,3];p=partition_squared(values,3)
        self.assertEqual(p.cuts[0],0);self.assertEqual(p.cuts[-1],len(values))
        self.assertTrue(all(a<b for a,b in zip(p.cuts,p.cuts[1:])))
        self.assertEqual(sum(sum(values[a:b])**2 for a,b in zip(p.cuts,p.cuts[1:])),p.cost)
    def test_14_unproved_monotonicity_counterexample(self):
        table=[[0,6,5,6,5,1],[0,0,5,9,4,7],[0,0,0,8,9,2],[0,0,0,0,7,7],[0,0,0,0,0,8]]
        cost=lambda l,r:table[l][r]
        self.assertEqual(partition(5,2,cost).cost,7)
        self.assertEqual(partition(5,2,cost,monotone=True).cost,13)
    def test_15_monge_algebra_for_nonnegative_sums(self):
        for values in product(range(3),repeat=4):
            c=lambda a,b:sum(values[a:b])**2
            for a in range(5):
                for b in range(a,5):
                    for cend in range(b,5):
                        for d in range(cend,5):self.assertLessEqual(c(a,cend)+c(b,d),c(a,d)+c(b,cend))
    def test_16_adjacent_merge_against_all_merge_orders(self):
        for weights in product(range(3),repeat=5):
            expected=merge_orders(weights);fast=adjacent_merge(weights);slow=adjacent_merge(weights,fast=False)
            self.assertEqual(fast.cost,expected);self.assertEqual(slow.cost,expected);self.assertEqual(fast.splits,slow.splits)
    def test_17_merge_witness_and_degeneracies(self):
        weights=[1,3,2,4];p=adjacent_merge(weights)
        self.assertEqual(len(p.splits),len(weights)-1)
        self.assertEqual(sum(sum(weights[i:j])for i,k,j in p.splits),p.cost)
        completed={(i,i+1)for i in range(len(weights))}
        for i,k,j in p.splits:
            self.assertIn((i,k),completed);self.assertIn((k,j),completed);completed.add((i,j))
        self.assertEqual(adjacent_merge([]),Merge(0,(),0));self.assertEqual(adjacent_merge([8]).cost,0)
        with self.assertRaises(ValueError):adjacent_merge([-1,2])
    def test_18_actual_candidate_counts_are_not_timings(self):
        values=list(range(1,65))
        a=partition_squared(values,8);b=partition_squared(values,8,fast=False)
        self.assertEqual(a.cost,b.cost);self.assertLess(a.evaluations,b.evaluations)
        a=adjacent_merge(values);b=adjacent_merge(values,fast=False)
        self.assertEqual(a.cost,b.cost);self.assertLess(a.evaluations,b.evaluations)
    def test_19_subset_sums_against_enumeration(self):
        for values in product((-1,0,2),repeat=4):
            expected=tuple(sum(values[sub]for sub in range(4)if sub&mask==sub)for mask in range(4))
            self.assertEqual(zeta(values),expected)
        self.assertEqual(zeta([0,5,3,8,2,7,5,10])[-1],40)
    def test_20_superset_sums_and_inverses(self):
        for values in product((-1,0,2),repeat=4):
            expected=tuple(sum(values[other]for other in range(4)if other&mask==mask)for mask in range(4))
            self.assertEqual(zeta(values,supersets=True),expected)
            self.assertEqual(zeta(expected,supersets=True,inverse=True),values)
            self.assertEqual(zeta(zeta(values),inverse=True),values)
    def test_21_composite_modular_transforms(self):
        values=(-17,2,19,4,8,12,16,20)
        for m in (1,6,8,15):
            for supersets in (False,True):
                self.assertEqual(zeta(zeta(values,supersets=supersets,modulus=m),supersets=supersets,inverse=True,modulus=m),tuple(x%m for x in values))
    def test_22_forward_monoids_and_lost_information(self):
        values=(3,1,7,2)
        for op in (min,max,xor):
            expected=tuple(reduce(op,(values[sub]for sub in range(4)if sub&mask==sub))for mask in range(4))
            self.assertEqual(subset_fold(values,op),expected)
        self.assertEqual(subset_fold([2,1],max),subset_fold([2,2],max))
    def test_23_transform_shape_and_zero_bits(self):
        self.assertEqual(zeta([7]),(7,));self.assertEqual(zeta([7],modulus=1),(0,))
        for values in ([],[1,2,3]):
            with self.assertRaises(ValueError):zeta(values)
        with self.assertRaises(ValueError):zeta([1],modulus=0)
    def test_24_matrix_power_against_repeated_products(self):
        for cells in product((-1,0,1),repeat=4):
            a=(cells[:2],cells[2:]);expected=((1,0),(0,1))
            for e in range(7):
                self.assertEqual(matrix_power(a,e).matrix,expected);expected=matrix_multiply(expected,a)
    def test_25_power_identity_modulus_one_and_negative_entries(self):
        a=((-1,2),(3,-4))
        self.assertEqual(matrix_power(a,0,1).matrix,((0,0),(0,0)))
        self.assertEqual(matrix_power(a,1,6).matrix,((5,2),(3,2)))
        self.assertEqual(matrix_power((),5).matrix,())
    def test_26_matrix_domains(self):
        with self.assertRaises(ValueError):matrix_power([[1,2]],2)
        with self.assertRaises(ValueError):matrix_power([[1]],-1)
        with self.assertRaises(ValueError):matrix_power([[1]],2,0)
        with self.assertRaises(ValueError):matrix_multiply([[1]],[[1,0],[0,1]])
    def test_27_exact_binary_operation_counts(self):
        for e in (0,1,2,3,13,10**9):
            p=matrix_power([[1]],e)
            self.assertEqual(p.squarings,max(0,e.bit_length()-1));self.assertEqual(p.accumulator_products,e.bit_count())
        p=matrix_power([[1]],10**9);self.assertEqual(p.squarings+p.accumulator_products,42)
    def test_28_linear_recurrences_against_iteration(self):
        for coefficients in product((-1,0,2),repeat=3):
            sequence=[0,1,2]
            for _ in range(15):sequence.append(sum(c*sequence[-i-1]for i,c in enumerate(coefficients)))
            for n,value in enumerate(sequence):self.assertEqual(linear_recurrence(coefficients,[0,1,2],n),value)
        self.assertEqual(linear_recurrence([1,1],[0,1],100),354224848179261915075)
    def test_29_large_modular_products_and_nonprime_modulus(self):
        m=10**30+6;a=((m-1,m-2),(m-3,m-4))
        exact=matrix_multiply(a,a)
        self.assertEqual(matrix_multiply(a,a,m),tuple(tuple(x%m for x in row)for row in exact))
        for n in range(20):self.assertEqual(linear_recurrence([2,-1],[0,1],n,6),n%6)
    def test_30_walks_against_edge_sequence_enumeration(self):
        edges=[(0,0),(0,1),(0,1),(1,0)]
        adjacency=((1,2),(1,0))
        for length in range(6):
            expected=[[0]*2 for _ in range(2)]
            if length==0:expected=[[1,0],[0,1]]
            else:
                for walk in product(edges,repeat=length):
                    if all(a[1]==b[0]for a,b in zip(walk,walk[1:])):expected[walk[0][0]][walk[-1][1]]+=1
            self.assertEqual(count_walks(adjacency,length),tuple(map(tuple,expected)))
    def test_31_invalid_walks_and_recurrence_vectors(self):
        with self.assertRaises(ValueError):count_walks([[-1]],2)
        with self.assertRaises(ValueError):linear_recurrence([],[],0)
        with self.assertRaises(ValueError):linear_recurrence([1],[0,1],2)
        self.assertEqual(linear_recurrence([5],[7],0,1),0)
    def test_32_input_ownership(self):
        a=[[1,2],[3,4]];before=[row.copy()for row in a]
        matrix_power(a,5,13);self.assertEqual(a,before)
        values=[1,2,3,4];zeta(values);self.assertEqual(values,[1,2,3,4])

if __name__=='__main__':unittest.main()
