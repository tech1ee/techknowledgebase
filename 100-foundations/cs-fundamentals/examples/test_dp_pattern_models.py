import unittest
from collections import deque
from itertools import product
from math import comb
from dp_pattern_models import *
from dp_models import lcs


def monotone_paths(h,w):
    if not h or not w:return []
    def visit(i,j,path):
        path=path+((i,j),)
        if(i,j)==(h-1,w-1):return [path]
        return (visit(i+1,j,path)if i+1<h else [])+(visit(i,j+1,path)if j+1<w else [])
    return visit(0,0,())


def edit_bfs(a,b):
    queue=deque([(a,0)]);seen={a};limit=max(len(a),len(b))
    while queue:
        s,d=queue.popleft()
        if s==b:return d
        candidates={s[:i]+s[i+1:]for i in range(len(s))}
        candidates|={s[:i]+c+s[i+1:]for i in range(len(s))for c in 'ab'}
        if len(s)<limit:candidates|={s[:i]+c+s[i:]for i in range(len(s)+1)for c in 'ab'}
        for t in candidates-seen:seen.add(t);queue.append((t,d+1))
    raise AssertionError('unreachable edit target')


class PatternChecks(unittest.TestCase):
    def test_01_partition_against_indexed_subsets(self):
        for values in product(range(4),repeat=5):
            total=sum(values)
            possible=any(2*sum(x for i,x in enumerate(values)if mask>>i&1)==total for mask in range(32))
            self.assertEqual(partition_equal(values),possible)
    def test_02_partition_empty_and_zero(self):
        self.assertTrue(partition_equal([]));self.assertTrue(partition_equal([0,0]));self.assertFalse(partition_equal([1,2]))
    def test_03_partition_domain(self):
        for values in ([-1],[True],[1.5]):
            with self.assertRaises(ValueError):partition_equal(values)
    def test_04_target_sign_assignments(self):
        for values in product(range(3),repeat=5):
            counts={}
            for signs in product((-1,1),repeat=5):
                total=sum(v*s for v,s in zip(values,signs));counts[total]=counts.get(total,0)+1
            for target in range(-11,12):self.assertEqual(target_sum(values,target),counts.get(target,0))
    def test_05_target_zeros_and_big_counts(self):
        self.assertEqual(target_sum([0]*70,0),1<<70)
        self.assertEqual(target_sum([0,0,1],1),4)
        self.assertEqual(target_sum([1]*5,3),5)
    def test_06_target_parity_bounds_and_empty(self):
        self.assertEqual(target_sum([],0),1);self.assertEqual(target_sum([],1),0)
        self.assertEqual(target_sum([2,4],3),0);self.assertEqual(target_sum([1,2],1000),0)
        with self.assertRaises(ValueError):target_sum([1],True)
    def test_07_lcs_rolling_matches_full_and_subsequences(self):
        words=[''.join(p)for n in range(4)for p in product('ab',repeat=n)]
        for a,b in product(words,repeat=2):
            subs=lambda s:{''.join(c for i,c in enumerate(s)if mask>>i&1)for mask in range(1<<len(s))}
            expected=max(map(len,subs(a)&subs(b)))
            self.assertEqual(lcs_length(a,b),expected);self.assertEqual(lcs(a,b)[0],expected)
    def test_08_lcs_codepoints_and_empty(self):
        self.assertEqual(lcs_length('😀','😀'),1);self.assertEqual(lcs_length('abc',''),0)
    def test_09_edit_against_state_graph_bfs(self):
        words=[''.join(p)for n in range(4)for p in product('ab',repeat=n)]
        for a,b in product(words,repeat=2):self.assertEqual(edit_distance(a,b),edit_bfs(a,b))
    def test_10_edit_operations_and_units(self):
        self.assertEqual(edit_distance('horse','ros'),3)
        self.assertEqual(edit_distance('😀',''),1)
        self.assertEqual(edit_distance('ab','ba'),2)
        self.assertEqual(edit_distance('','abc'),3)
    def test_11_lis_variants_against_subsets(self):
        for values in product(range(3),repeat=6):
            for weak in (False,True):
                candidates=[tuple(x for i,x in enumerate(values)if mask>>i&1)for mask in range(64)]
                expected=max(len(p)for p in candidates if all(a<=b if weak else a<b for a,b in zip(p,p[1:])))
                self.assertEqual(lis_quadratic(values,nondecreasing=weak),expected)
                self.assertEqual(len(lis(values,nondecreasing=weak).indices),expected)
    def test_12_lis_witness_is_ordered_input_indices(self):
        for values in ([3,4,5,1,2],[2,2,2],[10,9,2,5,3,7,101,18],[]):
            result=lis(values)
            self.assertEqual(tuple(sorted(set(result.indices))),result.indices)
            self.assertEqual(result.values,tuple(values[i]for i in result.indices))
            self.assertTrue(all(a<b for a,b in zip(result.values,result.values[1:])))
        self.assertEqual(lis([3,4,5,1,2]).values,(3,4,5))
    def test_13_lis_strictness_empty_and_domain(self):
        self.assertEqual(lis_quadratic([]),0)
        self.assertEqual((len(lis([2,2]).indices),len(lis([2,2],nondecreasing=True).indices)),(1,2))
        with self.assertRaises(ValueError):lis([float('nan')])
    def test_14_unobstructed_grid_matches_binomial(self):
        for h in range(15):
            for w in range(15):self.assertEqual(unique_paths(h,w),comb(h+w-2,h-1)if h and w else 0)
    def test_15_obstacles_against_all_monotone_paths(self):
        paths=monotone_paths(3,3)
        for mask in range(512):
            blocked=[[bool(mask>>(i*3+j)&1)for j in range(3)]for i in range(3)]
            expected=sum(not any(blocked[i][j]for i,j in p)for p in paths)
            self.assertEqual(grid_paths(blocked),expected)
    def test_16_grid_edges_and_domain(self):
        self.assertEqual(grid_paths([]),0);self.assertEqual(grid_paths([[]]),0)
        self.assertEqual(grid_paths([[False]]),1);self.assertEqual(grid_paths([[True]]),0)
        with self.assertRaises(ValueError):grid_paths([[False],[]])
        with self.assertRaises(ValueError):grid_paths([[0]])
        with self.assertRaises(ValueError):unique_paths(-1,2)
    def test_17_path_cost_against_all_signed_paths(self):
        paths=monotone_paths(2,3)
        for cells in product((-2,0,3),repeat=6):
            grid=[list(cells[:3]),list(cells[3:])]
            expected=min(sum(grid[i][j]for i,j in p)for p in paths)
            self.assertEqual(min_grid_path(grid).cost,expected)
    def test_18_path_witness_and_input_ownership(self):
        grid=[[1,3,1],[1,5,1],[4,2,1]];before=[row.copy()for row in grid]
        p=min_grid_path(grid);self.assertEqual(grid,before)
        self.assertEqual(p.cost,7);self.assertEqual(sum(grid[i][j]for i,j in p.cells),7)
        self.assertEqual(p.cells[0],(0,0));self.assertEqual(p.cells[-1],(2,2))
        self.assertTrue(all((c-a,d-b)in((1,0),(0,1))for(a,b),(c,d)in zip(p.cells,p.cells[1:])))
    def test_19_empty_and_ragged_cost_grid(self):
        self.assertIsNone(min_grid_path([]));self.assertIsNone(min_grid_path([[]]))
        with self.assertRaises(ValueError):min_grid_path([[1],[]])
    def test_20_kadane_against_all_nonempty_intervals(self):
        for values in product((-2,0,3),repeat=6):
            expected=min((Subarray(sum(values[i:j]),i,j)for i in range(6)for j in range(i+1,7)),key=lambda x:(-x.total,x.start,x.stop))
            self.assertEqual(max_subarray(values),expected)
    def test_21_kadane_empty_negative_and_big(self):
        self.assertIsNone(max_subarray([]));self.assertEqual(max_subarray([-4,-2,-7]),Subarray(-2,1,2))
        self.assertEqual(max_subarray([10**40,10**40]).total,2*10**40)
    def test_22_palindrome_against_all_intervals(self):
        for n in range(8):
            for p in product('ab',repeat=n):
                s=''.join(p)
                intervals=[(i,j)for i in range(n+1)for j in range(i,n+1)if s[i:j]==s[i:j][::-1]]
                i,j=min(intervals,key=lambda q:(-(q[1]-q[0]),q[0]))
                self.assertEqual(longest_palindrome(s),s[i:j])
    def test_23_palindrome_ties_and_codepoints(self):
        self.assertEqual(longest_palindrome('babad'),'bab');self.assertEqual(longest_palindrome('😀a😀'),'😀a😀')
        self.assertEqual(longest_palindrome(''),'')
    def test_24_wordbreak_against_cut_masks(self):
        dictionaries=[(),('a',),('a','b'),('ab','ba'),('a','aa','aba')]
        for n in range(7):
            for chars in product('ab',repeat=n):
                s=''.join(chars)
                for words in dictionaries:
                    valid=not s
                    for mask in range(1<<max(0,n-1)):
                        cuts=[0]+[i for i in range(1,n)if mask>>(i-1)&1]+[n]
                        valid=valid or all(s[a:b]in words for a,b in zip(cuts,cuts[1:]))
                    self.assertEqual(word_break(s,words)is not None,valid)
    def test_25_wordbreak_witness(self):
        words=['a','aa','aaa','leet','code','😀']
        for s in ('aaaa','leetcode','😀a',''):
            result=word_break(s,words);self.assertEqual(''.join(result),s);self.assertTrue(all(w in words for w in result))
    def test_26_wordbreak_empty_entry_and_impossible(self):
        with self.assertRaises(ValueError):word_break('',[''])
        self.assertIsNone(word_break('a',[]));self.assertEqual(word_break('',[]),())
    def test_27_target_complement_symmetry(self):
        for target in range(-10,11):self.assertEqual(target_sum([0,1,2,3],target),target_sum([0,1,2,3],-target))
    def test_28_grid_big_integer_count(self):
        self.assertEqual(unique_paths(20,20),35345263800)
    def test_29_segmentation_long_shared_prefixes(self):
        words=['a'*n for n in range(1,20)]
        self.assertIsNone(word_break('a'*100+'b',words))
        result=word_break('a'*100,words);self.assertEqual(''.join(result),'a'*100)
    def test_30_costs_need_no_nonnegative_assumption(self):
        p=min_grid_path([[0,-5],[-1,0]])
        self.assertEqual(p.cost,-5)
        self.assertEqual(edit_distance('a','b'),1)

if __name__=='__main__':unittest.main()
