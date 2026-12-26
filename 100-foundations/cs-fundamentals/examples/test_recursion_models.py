import unittest,math,itertools,tempfile,subprocess,sys,json,os
from pathlib import Path
from recursion_models import *
class RecursionChecks(unittest.TestCase):
    def test_sum_matches_closed_form(self):
        for n in range(150):self.assertEqual(sum_to_n(n),n*(n+1)//2)
    def test_sum_trace_continuations(self):
        value,trace=sum_trace(3);self.assertEqual(value,6);self.assertEqual(trace,[('call',3),('call',2),('call',1),('call',0),('return',0,0),('return',1,1),('return',2,3),('return',3,6)])
    def test_sum_empty_base(self):self.assertEqual(sum_trace(0),(0,[('call',0),('return',0,0)]))
    def test_invalid_natural_domain(self):
        for fn in (sum_to_n,factorial,fibonacci_naive,fibonacci_memo,fibonacci_iterative):
            for n in (-1,True,2.5,'3'):
                with self.assertRaises(ValueError):fn(n)
    def test_factorial_independent_math_reference(self):
        for n in range(100):self.assertEqual(factorial(n),math.factorial(n))
    def test_factorial_negative_is_not_empty_product(self):
        with self.assertRaises(ValueError):factorial(-3)
        self.assertEqual(factorial(0),1)
    def test_sum_sequence_without_slices(self):
        for a in itertools.product((-2,0,3),repeat=5):self.assertEqual(sum_sequence(a),sum(a))
    def test_sum_sequence_empty_and_bad_payload(self):
        self.assertEqual(sum_sequence([]),0)
        with self.assertRaises(ValueError):sum_sequence([1,True])
    def test_power_against_builtin(self):
        for base in range(-5,6):
            for n in range(31):self.assertEqual(power(base,n),pow(base,n))
    def test_power_zero_policy_and_invalid(self):
        self.assertEqual(power(0,0),1)
        for b,n in ((2,-1),(True,2),(2,True)):
            with self.assertRaises(ValueError):power(b,n)
    def test_fibonacci_naive_values_and_exact_calls(self):
        for n in range(18):
            value,calls,depth=fibonacci_naive(n);self.assertEqual(value,fibonacci_iterative(n));self.assertEqual(calls,2*fibonacci_iterative(n+1)-1);self.assertEqual(depth,max(1,n))
    def test_naive_demo_guard(self):
        with self.assertRaises(ValueError):fibonacci_naive(26)
    def test_memo_values_and_reachable_states(self):
        for n in range(2,100):
            value,m=fibonacci_memo(n);self.assertEqual(value,fibonacci_iterative(n));self.assertEqual(m,{'entries':2*n-1,'misses':n+1,'cached_states':n+1,'max_active_calls':n})
    def test_memo_base_inputs(self):
        for n in (0,1):self.assertEqual(fibonacci_memo(n),(n,{'entries':1,'misses':1,'cached_states':1,'max_active_calls':1}))
    def test_memo_not_a_depth_cure(self):
        _,m=fibonacci_memo(120);self.assertEqual(m['max_active_calls'],120)
    def test_memo_cache_is_per_invocation(self):self.assertEqual(fibonacci_memo(30),fibonacci_memo(30))
    def test_iterative_large_exact_fibonacci(self):
        self.assertEqual(fibonacci_iterative(100),354224848179261915075);self.assertEqual(fibonacci_iterative(1000),fibonacci_iterative(999)+fibonacci_iterative(998))
    def test_nested_recursive_and_iterative_reference(self):
        for a in itertools.product((-1,0,2),repeat=5):
            nested=[a[0],[a[1],[],[a[2],a[3]]],a[4]];self.assertEqual(nested_total(nested),sum(a));self.assertEqual(nested_total_iterative(nested),sum(a))
    def test_nested_alias_counts_occurrences(self):
        shared=[1,2];self.assertEqual(nested_total([shared,shared]),6);self.assertEqual(nested_total_iterative([shared,shared]),6)
    def test_nested_direct_and_indirect_cycles(self):
        direct=[];direct.append(direct);a=[];b=[a];a.append(b)
        for fn in (nested_total,nested_total_iterative):
            for value in (direct,a):
                with self.assertRaises(ValueError):fn(value)
    def test_nested_invalid_types_and_empty(self):
        for fn in (nested_total,nested_total_iterative):
            self.assertEqual(fn([]),0);self.assertEqual(fn([[],[]]),0)
            for value in (True,None,{},[1,2.5]):
                with self.assertRaises(ValueError):fn(value)
    def test_deep_nested_iterator_frames(self):
        value=7
        for _ in range(10000):value=[value]
        self.assertEqual(nested_total_iterative(value),7)
    def test_owned_filesystem_fixture_and_symlink_cycles(self):
        with tempfile.TemporaryDirectory(prefix='tech-recursion-files-')as d:
            root=Path(d);(root/'a').mkdir();(root/'a/b').mkdir();(root/'root.txt').write_text('r');(root/'a/b/deep.txt').write_text('d');(root/'a/skip.TXT').write_text('x');(root/'other.bin').write_text('x')
            (root/'a/back').symlink_to(root,target_is_directory=True);(root/'link.txt').symlink_to(root/'root.txt');(root/'broken.txt').symlink_to(root/'absent')
            expected={root/'root.txt',root/'a/b/deep.txt'};self.assertEqual(set(find_txt_files(root)),expected);self.assertEqual(set(find_txt_files_iterative(root)),expected)
    def test_empty_filesystem_and_root_validation(self):
        with tempfile.TemporaryDirectory(prefix='tech-recursion-empty-')as d:
            root=Path(d);self.assertEqual(find_txt_files(root),[]);(root/'file').write_text('x');(root/'link').symlink_to(root,target_is_directory=True)
            for fn in (find_txt_files,find_txt_files_iterative):
                for path in (root/'file',root/'link',root/'missing'):
                    with self.assertRaises(ValueError):fn(path)
    def test_recursion_error_child_only(self):
        code='''import sys,json
sys.setrecursionlimit(100)
def recurse(n):return n if n==0 else recurse(n-1)
try:recurse(10000)
except RecursionError:print(json.dumps({'caught':'RecursionError','limit':sys.getrecursionlimit()}))
else:raise AssertionError('expected guard')
'''
        before=sys.getrecursionlimit();p=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=10);self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout)['caught'],'RecursionError');self.assertEqual(sys.getrecursionlimit(),before)
    def test_fibonacci_call_counts_not_power_of_two_forecast(self):
        self.assertEqual(2*fibonacci_iterative(21)-1,21891);self.assertEqual(2*fibonacci_iterative(41)-1,331160281)
    def test_ignored_return_counterexample(self):
        def broken(a,i=0):
            if i==len(a):return 0
            broken(a,i+1);return a[i]
        self.assertEqual(broken([1,2,3]),1);self.assertEqual(sum_sequence([1,2,3]),6)
    def test_slicing_copy_budget_is_quadratic(self):
        for n in range(100):self.assertEqual(sum(range(n)),n*(n-1)//2)
if __name__=='__main__':unittest.main()
