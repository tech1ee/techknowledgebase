"""Full subset/tuple/combinations oracles and unchanged directed-layer integration."""
import itertools as it
import unittest
from mitm_models import *
from graph_models import Graph


def all_subsets(values):
    return [(sum(values[i]for i in indices),indices)for k in range(len(values)+1)for indices in it.combinations(range(len(values)),k)]


class MITMTests(unittest.TestCase):
    def certify(self,values,result):
        self.assertEqual(tuple(sorted(set(result.indices))),result.indices)
        self.assertTrue(all(0<=i<len(values)for i in result.indices))
        self.assertEqual(result.total,sum(values[i]for i in result.indices))

    def partition(self,values,p):
        self.certify(values,p.left);self.certify(values,p.right)
        self.assertFalse(set(p.left.indices)&set(p.right.indices))
        self.assertEqual(set(p.left.indices)|set(p.right.indices),set(range(len(values))))

    def test_half_entries_positions_and_multiplicity(self):
        for n in range(7):
            values=(0,)*n;rows=half_entries(values)
            self.assertEqual(len(rows),2**n);self.assertEqual({r.mask for r in rows},set(range(2**n)))
            self.assertTrue(all(r.total==0 and r.count==r.mask.bit_count()for r in rows))
        rows=half_entries((5,8,3));self.assertEqual([r.total for r in rows],[0,5,8,13,3,8,11,16])

    def test_entry_budget_before_giant_shift(self):
        for n,budget in ((0,1),(4,7),(1000000,16),(2,True)):
            with self.assertRaises(ValueError):budget_size(n,budget)
        self.assertEqual(budget_size(5,12),2)
        with self.assertRaises(ValueError):closest_subset([1,2],True,max_entries=4)
        with self.assertRaises(ValueError):closest_subset([1,True],0,max_entries=4)

    def test_closest_all_small_signed_multisets_and_targets(self):
        for n in range(6):
            for values in it.product((-2,0,3),repeat=n):
                full=all_subsets(values);budget=2**(n//2)+2**(n-n//2)
                for target in range(-4,6):
                    result=closest_subset(values,target,max_entries=budget)
                    self.assertEqual(result.difference,min(abs(s-target)for s,ids in full));self.certify(values,result.subset)

    def test_closest_both_boundary_neighbors(self):
        self.assertEqual(closest_subset([4],3,max_entries=3).subset.total,4)
        self.assertEqual(closest_subset([4],1,max_entries=3).subset.total,0)
        result=closest_subset([5,8,3,1,7,2],15,max_entries=16)
        self.assertEqual(result,Closest(0,Subset(15,(0,3,4,5))))

    def test_closest_empty_and_exact_large_difference(self):
        huge=10**100
        self.assertEqual(closest_subset([],huge,max_entries=2),Closest(huge,Subset(0,())))
        self.assertEqual(closest_subset([-huge,huge+3],2,max_entries=4).difference,1)
        self.assertEqual(closest_subset([], -(1<<31),max_entries=2).difference,1<<31)

    def test_maximum_all_small_signed_domains(self):
        for n in range(6):
            for values in it.product((-2,0,3),repeat=n):
                full=all_subsets(values);budget=2**(n//2)+2**(n-n//2)
                for target in range(-4,6):
                    feasible=[s for s,ids in full if s<=target];result=max_subset_leq(values,target,max_entries=budget)
                    self.assertEqual(None if result is None else result.total,max(feasible)if feasible else None)
                    if result is not None:self.certify(values,result)

    def test_negative_compensation_and_infeasible_zero(self):
        self.assertEqual(max_subset_leq([8,-5],4,max_entries=4).total,3)
        self.assertEqual(max_subset_leq([-5,-2],-3,max_entries=4).total,-5)
        self.assertIsNone(max_subset_leq([1,2],-1,max_entries=4))
        self.assertIsNone(max_subset_leq([],-1,max_entries=2))
        self.assertEqual(max_subset_leq([],0,max_entries=2),Subset(0,()))

    def test_exact_complement_hash_against_subsets(self):
        for n in range(6):
            for values in it.product((-2,0,3),repeat=n):
                sums={s for s,ids in all_subsets(values)};budget=2**(n//2)+2**(n-n//2)
                for target in range(-4,6):
                    result=exact_subset(values,target,max_entries=budget);self.assertEqual(result is not None,target in sums)
                    if result is not None:self.certify(values,result);self.assertEqual(result.total,target)

    def test_equal_partition_signed_zero_and_empty(self):
        for n in range(6):
            for values in it.product((-2,0,3),repeat=n):
                total=sum(values);expected=any(2*s==total for s,ids in all_subsets(values));p=equal_partition(values,max_entries=2**(n//2)+2**(n-n//2))
                self.assertEqual(p is not None,expected)
                if p is not None:self.partition(values,p);self.assertEqual(p.left.total,p.right.total)
        self.assertEqual(equal_partition([],max_entries=2),Partition(Subset(0,()),Subset(0,())))

    def test_balanced_partition_cardinality_and_integer_halves(self):
        for n in (0,2,4,6):
            for values in it.product((-2,0,3),repeat=n):
                full=[(s,ids)for s,ids in all_subsets(values)if len(ids)==n//2]
                result=balanced_partition(values,max_entries=2**(n//2)+2**(n//2));self.partition(values,result)
                self.assertEqual(len(result.left.indices),n//2)
                self.assertEqual(abs(result.left.total-result.right.total),min(abs(sum(values)-2*s)for s,ids in full))
        with self.assertRaises(ValueError):balanced_partition([1],max_entries=3)

    def test_same_average_proper_nonempty_subset_against_integer_cross_products(self):
        for n in range(7):
            for values in it.product((-1,0,2),repeat=n):
                expected=any(0<len(ids)<n and n*s==len(ids)*sum(values)for s,ids in all_subsets(values))
                p=same_average_split(values,max_entries=2**(n//2)+2**(n-n//2));self.assertEqual(p is not None,expected)
                if p is not None:
                    self.partition(values,p);self.assertTrue(p.left.indices and p.right.indices)
                    self.assertEqual(len(p.right.indices)*p.left.total,len(p.left.indices)*p.right.total)

    def test_cardinality_not_implied_by_equal_sum(self):
        values=[1,2,3,6]
        self.assertEqual(exact_subset(values,6,max_entries=8).total,6)
        balanced=balanced_partition(values,max_entries=8)
        self.assertEqual(abs(balanced.left.total-balanced.right.total),2)
        self.assertIsNone(same_average_split([1,2],max_entries=4))
        self.assertIsNotNone(same_average_split([0,0],max_entries=4))
        self.assertIsNone(same_average_split([0],max_entries=3))

    def test_four_array_counts_all_small_occurrence_domains(self):
        rows=[tuple(values)for length in range(3)for values in it.product((-1,0,1),repeat=length)]
        for a,b,c,d in it.product(rows,repeat=4):
            expected=sum(sum(t)==0 for t in it.product(a,b,c,d));budget=len(a)*len(b)+len(c)*len(d)
            self.assertEqual(four_array_count(a,b,c,d,max_pair_probes=budget),expected)

    def test_four_array_duplicates_goal_and_wide_sums(self):
        self.assertEqual(four_array_count([0,0],[0,0],[0,0],[0,0],max_pair_probes=8),16)
        self.assertEqual(four_array_count([1,2],[-2,-1],[-1,2],[0,2],max_pair_probes=8),2)
        self.assertEqual(four_array_count([1],[2],[1],[2],target=6,max_pair_probes=2),1)
        hi=(1<<31)-1
        self.assertEqual(four_array_count([hi],[1],[hi],[1],max_pair_probes=2),0)
        huge=10**100;self.assertEqual(four_array_count([huge],[-huge],[huge],[-huge],max_pair_probes=2),1)

    def test_four_array_unequal_group_sizes_and_budget(self):
        self.assertEqual(four_array_count([0]*3,[0]*4,[0],[0]*2,max_pair_probes=14),24)
        self.assertEqual(four_array_count([1]*5,[2]*5,[],[3],max_pair_probes=0),0)
        with self.assertRaises(ValueError):four_array_count([0],[0],[0],[0],max_pair_probes=1)
        with self.assertRaises(ValueError):four_array_count([],[],[],[True],max_pair_probes=0)

    def test_four_distinct_indices_against_combinations(self):
        for n in range(7):
            for values in it.product((-1,0,2),repeat=n):
                possible={sum(values[i]for i in group)for group in it.combinations(range(n),4)}
                for target in range(-2,5):
                    result=four_distinct_indices(values,target,max_pair_probes=n*(n-1))
                    self.assertEqual(result is not None,target in possible)
                    if result is not None:self.assertEqual(len(set(result)),4);self.assertEqual(tuple(sorted(result)),result);self.assertEqual(sum(values[i]for i in result),target)

    def test_four_distinct_does_not_reuse_one_pair(self):
        self.assertIsNone(four_distinct_indices([1,2],6,max_pair_probes=0))
        self.assertEqual(four_distinct_indices([0,0,0,0],0,max_pair_probes=12),(0,1,2,3))
        with self.assertRaises(ValueError):four_distinct_indices([1,2,3,4],10,max_pair_probes=11)

    def test_inputs_unchanged_and_arbitrary_precision(self):
        values=[-(10**100),10**100+3,0,0];before=values.copy()
        for fn in (closest_subset,max_subset_leq,exact_subset):
            result=fn(values,3,max_entries=8);self.assertIsNotNone(result);self.assertEqual(values,before)
        self.assertIsNotNone(equal_partition([10**100,10**100],max_entries=4))

    def test_reused_bidirectional_directed_reverse_and_witness(self):
        graph=Graph(4,[(0,1),(0,2),(1,3),(2,3)],directed=True)
        route=bidirectional_bfs(graph,0,3);self.assertEqual(route.cost,2);self.assertEqual(route.vertices[0],0);self.assertEqual(route.vertices[-1],3)
        for i,a,b in zip(route.edge_ids,route.vertices,route.vertices[1:]):self.assertEqual(graph.edges[i][:2],(a,b))
        self.assertIsNone(bidirectional_bfs(graph,3,0));self.assertEqual(bidirectional_bfs(graph,1,1).vertices,(1,))
        with self.assertRaises(ValueError):bidirectional_bfs(Graph(3,[(0,1,1),(2,2,2)]),0,1)


if __name__=='__main__':unittest.main()
