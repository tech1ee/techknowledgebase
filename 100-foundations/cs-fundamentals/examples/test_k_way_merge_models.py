"""Independent full-sort, Cartesian-cover and node-identity references."""
import heapq
import itertools as it
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from k_way_merge_models import *

POOL = [tuple(x) for n in range(4) for x in it.combinations_with_replacement((-1,0,2), n)]

def rowsets():
    return it.product(POOL, repeat=3)

def reference(rows):
    return sorted((v,i,j) for i,row in enumerate(rows) for j,v in enumerate(row))

def chain(values):
    nodes = [ListNode(v) for v in values]
    for a,b in zip(nodes,nodes[1:]): a.next=b
    return (nodes[0] if nodes else None), nodes

def collect(node):
    result, seen = [], set()
    while node is not None:
        if id(node) in seen: raise AssertionError('result cycle')
        seen.add(id(node));result.append(node);node=node.next
    return result


class KWayTests(unittest.TestCase):
    def test_01_merge_full_sort_all_small_rows(self):
        for rows in rowsets():
            self.assertEqual(merge_k_sorted_arrays(rows), [x[0] for x in reference(rows)])

    def test_02_provenance_ties_and_exact_multiplicity(self):
        for rows in rowsets(): self.assertEqual(list(iter_entries(rows)),reference(rows))

    def test_03_empty_and_single_row_cases(self):
        for rows in ([],[[]],[[],[],[]],[[1,1,4]],[[],[-2,3],[]]):
            self.assertEqual(merge_k_sorted_arrays(rows),sorted(sum(rows,[])))

    def test_04_array_domain_and_order_before_result(self):
        for rows,error in (([[2,1]],ValueError),([[True]],TypeError),([[float('nan')]],TypeError),([['1']],TypeError),([1],TypeError)):
            with self.assertRaises(error): iter_entries(rows)
        rows=[[1,2],[0,4]];before=[r[:] for r in rows];merge_k_sorted_arrays(rows);self.assertEqual(rows,before)

    def test_05_lazy_initial_heads_and_demand_refill(self):
        counts=[0,0,0]
        def source(i,values):
            for value in values: counts[i]+=1;yield value
        sources=[source(0,[1,4,7]),source(1,[2,5]),source(2,[3,6])]
        merged=iter_merge(sources);self.assertEqual(counts,[0,0,0])
        self.assertEqual(next(merged),1);self.assertEqual(counts,[1,1,1])
        self.assertEqual(next(merged),2);self.assertEqual(counts,[2,1,1])
        merged.close();self.assertEqual(counts,[2,1,1])
        self.assertEqual(next(sources[1]),5)

    def test_06_lazy_infinite_ordered_sources(self):
        merged=iter_merge([it.count(0,2),it.count(1,2)])
        self.assertEqual(list(it.islice(merged,20)),list(range(20)));merged.close()

    def test_07_lazy_violation_has_already_emitted_prefix(self):
        merged=iter_merge([[4,1],[2]])
        self.assertEqual(next(merged),2);self.assertEqual(next(merged),4)
        with self.assertRaises(ValueError): next(merged)
        with self.assertRaises(TypeError): next(iter_merge([[True]]))

    def test_08_real_heapq_merge_agrees(self):
        for rows in rowsets():self.assertEqual(list(iter_merge(rows)),list(heapq.merge(*rows)))

    def test_09_linked_reuses_exact_nodes_and_stable_sources(self):
        for rows in rowsets():
            built=[chain(row) for row in rows];heads=[v[0] for v in built]
            expected=[built[i][1][j] for _,i,j in reference(rows)]
            self.assertEqual(collect(merge_k_lists_checked(heads)),expected)

    def test_10_linked_cycles_rejected_before_rewiring(self):
        for size in range(1,8):
            for entry in range(size):
                head,nodes=chain(range(size));nodes[-1].next=nodes[entry];before=[n.next for n in nodes]
                with self.assertRaises(ValueError):merge_k_lists_checked([head])
                self.assertEqual([n.next for n in nodes],before)

    def test_11_shared_tail_and_duplicate_head_rejected(self):
        shared=ListNode(4);a=ListNode(1,shared);b=ListNode(2,shared)
        for heads in ([a,b],[a,a],[shared,shared]):
            with self.assertRaises(ValueError):merge_k_lists_checked(heads)
            self.assertIs(a.next,shared);self.assertIs(b.next,shared);self.assertIsNone(shared.next)

    def test_12_unsorted_linked_guard_and_empty(self):
        a,b=ListNode(2),ListNode(1);a.next=b
        with self.assertRaises(ValueError):merge_k_lists_checked([a])
        self.assertIs(a.next,b);self.assertIsNone(merge_k_lists_checked([None,None]))

    def test_13_general_rows_rank_full_sort(self):
        for rows in rowsets():
            expected=[v for v,_,_ in reference(rows)]
            for k,value in enumerate(expected,1): self.assertEqual(kth_smallest_rows(rows,k),value)

    def test_14_monotone_rectangular_matrix_all_small(self):
        for height,width in ((1,3),(3,1),(2,2),(2,3)):
            for flat in it.product((-1,0,2),repeat=height*width):
                rows=[flat[i*width:(i+1)*width] for i in range(height)]
                if any(list(r)!=sorted(r) for r in rows):continue
                if any(rows[i][j]<rows[i-1][j] for i in range(1,height) for j in range(width)):continue
                for k,value in enumerate(sorted(flat),1):self.assertEqual(kth_smallest(rows,k),value)

    def test_15_pruning_requires_ordered_row_heads(self):
        rows=[[1,100],[0,2]]
        self.assertEqual(kth_smallest_rows(rows,1),0)
        with self.assertRaises(ValueError):kth_smallest(rows,1)
        self.assertEqual(kth_smallest([[1,5,9],[10,11,13],[12,13,15]],8),13)

    def test_16_rank_shape_and_type_contracts(self):
        for f in (kth_smallest,kth_smallest_rows):
            for rows,k in (([],1),([[]],1),([[1]],0),([[1]],2)):
                with self.assertRaises(ValueError):f(rows,k)
            with self.assertRaises(TypeError):f([[1]],True)
        with self.assertRaises(ValueError):kth_smallest([[1],[2,3]],1)
        self.assertEqual(kth_smallest_rows([[],[0,3],[-1]],1),-1)

    def test_17_cover_cartesian_product_reference(self):
        for rows in rowsets():
            if any(not r for r in rows): self.assertIsNone(smallest_range(rows));continue
            expected=min((max(xs)-min(xs),min(xs),max(xs))for xs in it.product(*rows))
            self.assertEqual(smallest_range(rows),list(expected[1:]))

    def test_18_cover_empty_tie_and_single_source(self):
        self.assertIsNone(smallest_range([]));self.assertIsNone(smallest_range([[],[1]]))
        self.assertEqual(smallest_range([[1,4],[2,5]]),[1,2])
        self.assertEqual(smallest_range([[2,4,9]]),[2,2])

    def test_19_cover_signed_extremes_and_canonical(self):
        self.assertEqual(smallest_range([[-2**31,0],[2**31-1]]),[0,2**31-1])
        self.assertEqual(smallest_range([[4,10,15,24,26],[0,9,12,20],[5,18,22,30]]),[20,24])
        self.assertEqual(smallest_range([[-2**200],[2**200]]),[-2**200,2**200])

    def test_20_pairs_full_cartesian_sum_index_reference(self):
        for a,b in it.product(POOL,repeat=2):
            expected=sorted((x+y,i,j)for i,x in enumerate(a)for j,y in enumerate(b))
            for k in range(len(expected)+3):
                self.assertEqual(smallest_pair_indices(a,b,k),[(i,j)for _,i,j in expected[:k]])
                self.assertEqual(k_smallest_pairs(a,b,k),[[a[i],b[j]]for _,i,j in expected[:k]])

    def test_21_pairs_duplicate_occurrences_and_ties(self):
        self.assertEqual(smallest_pair_indices([1,1],[1,1],10),[(0,0),(0,1),(1,0),(1,1)])
        self.assertEqual(k_smallest_pairs([1,7,11],[2,4,6],3),[[1,2],[1,4],[1,6]])

    def test_22_pairs_widen_before_add_and_unsorted_inputs(self):
        low=-2**31
        self.assertEqual(k_smallest_pairs([low,0],[low,0],1),[[low,low]])
        with self.assertRaises(ValueError):k_smallest_pairs([1,-3],[0],1)
        with self.assertRaises(ValueError):k_smallest_pairs([1],[0],-1)
        with self.assertRaises(TypeError):k_smallest_pairs([1],[0],True)

    def test_23_pairs_empty_zero_oversized_and_ownership(self):
        self.assertEqual(k_smallest_pairs([],[],5),[]);self.assertEqual(k_smallest_pairs([1],[2],0),[])
        a,b=[1,2],[3,4];out=k_smallest_pairs(a,b,20);out[0][0]=99
        self.assertEqual(a,[1,2]);self.assertEqual(b,[3,4]);self.assertEqual(out[1],[1,4])

    def test_24_sequential_vs_balanced_merge_work(self):
        def merge(a,b):
            result=[];i=j=0;work=len(a)+len(b)
            while i<len(a) and j<len(b):
                if a[i]<=b[j]:result.append(a[i]);i+=1
                else:result.append(b[j]);j+=1
            result.extend(a[i:]);result.extend(b[j:]);return result,work
        rows=[[i]for i in range(8)];acc=rows[0];sequential=0
        for row in rows[1:]:acc,w=merge(acc,row);sequential+=w
        balanced=0
        while len(rows)>1:
            following=[]
            for i in range(0,len(rows),2):
                row,w=merge(rows[i],rows[i+1]);balanced+=w;following.append(row)
            rows=following
        self.assertEqual((sequential,balanced),(35,24));self.assertEqual(acc,rows[0])

    def test_25_external_pass_traffic_model(self):
        self.assertEqual(external_plan(100,1,10),{'initial_runs':100,'merge_passes':2,'read_plus_write_bytes':600})
        self.assertEqual(external_plan(8,1,2)['merge_passes'],3)
        self.assertEqual(external_plan(0,1,2)['read_plus_write_bytes'],0)
        self.assertEqual(external_plan(1,1,2)['merge_passes'],0)
        for args in ((1,1,1),(1,0,2),(-1,1,2)):
            with self.assertRaises(ValueError):external_plan(*args)

    def test_26_real_file_merge_and_resource_lifetime(self):
        with tempfile.TemporaryDirectory(prefix='tech-kway-files-') as d:
            base=Path(d);a,b,out=[base/x for x in ('a','b','out')]
            a.write_text('1\n4\n7\n');b.write_text('2\n3\n')
            opened=[];real_open=Path.open
            def tracked(path,*args,**kwargs):
                handle=real_open(path,*args,**kwargs);opened.append(handle);return handle
            with patch.object(Path,'open',tracked):merge_integer_files([a,b],out)
            self.assertEqual(len(opened),3);self.assertTrue(all(handle.closed for handle in opened))
            self.assertEqual(out.read_text(),'1\n2\n3\n4\n7\n')
            a.unlink();b.unlink();out.unlink()

    def test_27_file_alias_guard_and_partial_error_contract(self):
        with tempfile.TemporaryDirectory(prefix='tech-kway-files-') as d:
            a=Path(d)/'a';alias=Path(d)/'alias';out=Path(d)/'out';a.write_text('4\n1\n');alias.hardlink_to(a)
            for target in (a,alias):
                with self.assertRaises(ValueError):merge_integer_files([a],target)
                self.assertEqual(a.read_text(),'4\n1\n')
            opened=[];real_open=Path.open
            def tracked(path,*args,**kwargs):
                handle=real_open(path,*args,**kwargs);opened.append(handle);return handle
            with patch.object(Path,'open',tracked):
                with self.assertRaises(ValueError):merge_integer_files([a],out)
            self.assertEqual(len(opened),2);self.assertTrue(all(handle.closed for handle in opened))
            self.assertEqual(out.read_text(),'4\n')

    def test_28_available_minimum_is_not_unknown_source_bound(self):
        available=[5];unseen=[3]
        self.assertEqual(heapq.heappop(available),5)
        self.assertEqual(sorted([5,*unseen]),[3,5])
        self.assertGreater(5,min(unseen))


if __name__ == '__main__':unittest.main()
