import unittest
from collections import deque
from itertools import combinations,product
from math import comb
from dp_models import *


def compositions(n):
    return sum(comb(n-k,k)for k in range(n//2+1))


def masks(n):
    return range(1<<n)


def bfs_coins(coins,amount):
    queue=deque([(0,0)]);seen={0}
    while queue:
        value,count=queue.popleft()
        if value==amount:return count
        for c in coins:
            if value+c<=amount and value+c not in seen:
                seen.add(value+c);queue.append((value+c,count+1))
    return None


def subsequences(s):
    return {''.join(c for i,c in enumerate(s)if mask>>i&1)for mask in masks(len(s))}


class DPChecks(unittest.TestCase):
    def test_01_nonnegative_domain(self):
        for f in (fib_brute,fib_memo,fib_tab,fib_rolling,stairs_memo,stairs_tab,stairs_rolling):
            for n in (-1,True,1.5):
                with self.assertRaises(ValueError):f(n)
    def test_02_fibonacci_against_binomial_compositions(self):
        for n in range(101):
            expected=0 if n==0 else compositions(n-1)
            self.assertEqual(fib_tab(n),expected);self.assertEqual(fib_rolling(n),expected)
    def test_03_actual_brute_calls(self):
        for n in range(16):
            value,calls=fib_brute(n)
            self.assertEqual(value,fib_tab(n));self.assertEqual(calls,2*compositions(n)-1)
    def test_04_brute_reference_cap(self):
        with self.assertRaises(ValueError):fib_brute(26)
    def test_05_memo_local_lifetime_and_misses(self):
        value,info=fib_memo(20);self.assertEqual(value,6765);self.assertEqual(info.misses,21)
        self.assertEqual(fib_memo(3)[1].misses,4)
    def test_06_zero_and_one(self):
        self.assertEqual([f(0)for f in (fib_tab,fib_rolling)],[0,0])
        self.assertEqual([f(0)for f in (stairs_memo,stairs_tab,stairs_rolling)],[1,1,1])
        self.assertEqual(stairs_rolling(1),1)
    def test_07_stairs_all_variants_and_compositions(self):
        for n in range(60):
            expected=compositions(n)
            self.assertEqual(stairs_memo(n),expected);self.assertEqual(stairs_tab(n),expected);self.assertEqual(stairs_rolling(n),expected)
    def test_08_large_exact_fibonacci(self):
        self.assertEqual(fib_rolling(100),354224848179261915075)
        self.assertEqual(fib_tab(1000),fib_rolling(1000))
    def test_09_coin_input_domain(self):
        for coins in ([0,1],[-1,2],[True],[1.5]):
            for f in (min_coins,min_coins_memo,coin_combinations,coin_sequences):
                with self.assertRaises(ValueError):f(coins,3)
        with self.assertRaises(ValueError):min_coins([1],-1)
    def test_10_min_coins_against_bfs_all_small_sets(self):
        for mask in range(64):
            coins=tuple(i+1 for i in range(6)if mask>>i&1)
            for amount in range(17):
                expected=bfs_coins(coins,amount);actual=min_coins(coins,amount)
                self.assertEqual(None if actual is None else actual.count,expected)
                self.assertEqual(min_coins_memo(coins,amount)[0],expected)
    def test_11_coin_witnesses(self):
        for amount in range(30):
            result=min_coins([2,3,7],amount)
            if result is not None:
                self.assertEqual(sum(result.coins),amount);self.assertEqual(len(result.coins),result.count)
                self.assertTrue(set(result.coins)<={2,3,7})
    def test_12_empty_coins_and_empty_amount(self):
        self.assertEqual(min_coins([],0),CoinSolution(0,()))
        self.assertIsNone(min_coins([],1));self.assertEqual(coin_combinations([],0),1);self.assertEqual(coin_sequences([],0),1)
    def test_13_unreachable_none_is_cached(self):
        answer,info=min_coins_memo([2,4],7)
        self.assertIsNone(answer);self.assertEqual(info.misses,4);self.assertGreater(info.hits,0)
    def test_14_coin_snapshot_deduplicates_types(self):
        source=[2,1,2];self.assertEqual(coin_combinations(source,4),3);self.assertEqual(source,[2,1,2])
        self.assertEqual(min_coins_memo([1,3,4],6)[0],2);self.assertIsNone(min_coins_memo([4],6)[0])
    def test_15_greedy_counterexample(self):
        self.assertEqual(min_coins([1,3,4],6),CoinSolution(2,(3,3)))
    def test_16_combinations_against_multiplicity_vectors(self):
        for coins in ((),(1,),(2,3),(1,2,4)):
            for amount in range(12):
                count=sum(sum(c*k for c,k in zip(coins,ks))==amount for ks in product(range(amount+1),repeat=len(coins)))
                self.assertEqual(coin_combinations(coins,amount),count)
    def test_17_sequences_against_ordered_words(self):
        for coins in ((1,2),(2,3)):
            for amount in range(9):
                count=sum(sum(word)==amount for length in range(amount+1)for word in product(coins,repeat=length))
                self.assertEqual(coin_sequences(coins,amount),count)
        self.assertEqual((coin_combinations([1,2],3),coin_sequences([1,2],3)),(2,3))
    def test_18_item_contracts(self):
        for items in ([(0,5)],[(-1,2)],[(1,True)],[(2,3,4)]):
            for f in (knapsack_table,knapsack_rolling):
                with self.assertRaises(ValueError):f(items,5)
    def test_19_knapsack_against_indexed_subset_enumeration(self):
        choices=[(1,-1),(1,2),(2,3),(3,4)]
        for items in product(choices,repeat=4):
            for capacity in range(7):
                expected=max((sum(items[i][1]for i in range(4)if mask>>i&1)for mask in masks(4)if sum(items[i][0]for i in range(4)if mask>>i&1)<=capacity),default=0)
                self.assertEqual(knapsack_table(items,capacity).value,expected)
                self.assertEqual(knapsack_rolling(items,capacity),expected)
    def test_20_knapsack_witness_uses_each_index_once(self):
        items=[(2,3),(2,3),(4,5),(1,-10)]
        for capacity in range(10):
            p=knapsack_table(items,capacity)
            self.assertEqual(len(set(p.indices)),len(p.indices));self.assertLessEqual(sum(items[i][0]for i in p.indices),capacity)
            self.assertEqual(sum(items[i][1]for i in p.indices),p.value)
    def test_21_loop_direction_changes_model(self):
        self.assertEqual(knapsack_rolling([(2,3)],4),3)
        self.assertEqual(knapsack_rolling([(2,3)],4,unbounded=True),6)
    def test_22_unbounded_against_multiplicity_vectors(self):
        items=[(2,3),(3,5),(4,-1)]
        for capacity in range(15):
            expected=max(sum(k*v for k,(w,v)in zip(ks,items))for ks in product(range(capacity+1),repeat=3)if sum(k*w for k,(w,v)in zip(ks,items))<=capacity)
            self.assertEqual(knapsack_rolling(items,capacity,unbounded=True),expected)
    def test_23_nonadjacent_against_subsets(self):
        for values in product((-2,0,3),repeat=6):
            expected=max(sum(v for i,v in enumerate(values)if mask>>i&1)for mask in masks(6)if not mask&(mask<<1))
            self.assertEqual(nonadjacent(values),expected)
        self.assertEqual(nonadjacent([]),0)
    def test_24_lcs_against_all_subsequences(self):
        words=[''.join(w)for n in range(4)for w in product('ab',repeat=n)]
        for a,b in product(words,repeat=2):
            common=subsequences(a)&subsequences(b);length,witness=lcs(a,b)
            self.assertEqual(length,max(map(len,common)));self.assertIn(witness,common);self.assertEqual(len(witness),length)
    def test_25_lcs_unicode_codepoints(self):
        self.assertEqual(lcs('a😀b','😀ab')[0],2)
        self.assertEqual(lcs('','abc'),(0,''))
    def test_26_dag_shared_state_and_multiple_edges(self):
        graph={'root':('left','right'),'left':('leaf',),'right':('leaf','leaf'),'leaf':()}
        value,states,edges=dag_fold(graph,'root',lambda s,c:1 if not c else sum(c))
        self.assertEqual((value,states,edges),(3,4,5))
    def test_27_dag_cycles_and_missing_states(self):
        with self.assertRaises(ValueError):dag_fold({'a':['b'],'b':['a']},'a',lambda s,c:0)
        with self.assertRaises(KeyError):dag_fold({'a':['b']},'a',lambda s,c:0)
        self.assertEqual(dag_fold({'a':[],'bad':['bad']},'a',lambda s,c:7),(7,1,0))
    def test_28_dag_explicit_stack(self):
        n=2500;graph={i:(i-1,)if i else ()for i in range(n)}
        self.assertEqual(dag_fold(graph,n-1,lambda s,c:1+sum(c)),(n,n,n-1))
    def test_29_dag_counting_and_boolean_algebras(self):
        graph={i:tuple(k for k in (i-1,i-2)if k>=0)for i in range(12)}
        self.assertEqual(dag_fold(graph,11,lambda s,c:1 if s==0 else sum(c))[0],stairs_rolling(11))
        self.assertTrue(dag_fold(graph,11,lambda s,c:s==0 or any(c))[0])
    def test_30_same_position_different_future(self):
        # A one-use coupon changes the continuation value at the same vertex.
        graph={('v',False):(),('v',True):(),('s',True):(('v',False),('v',True))}
        value,states,_=dag_fold(graph,('s',True),lambda state,c:min(1+c[0],4+c[1])if c else (10 if not state[1]else 0))
        self.assertEqual((value,states),(4,3))

if __name__=='__main__':unittest.main()
