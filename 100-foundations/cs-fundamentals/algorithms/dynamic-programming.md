---
title: "Dynamic Programming"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
confidence: high
cs-foundations:
  - overlapping-subproblems
  - optimal-substructure
  - memoization-caching
  - tabulation-iteration
  - state-space-design
  - recurrence-relations
prerequisites:
  - "[[recursion-fundamentals]]"
  - "[[big-o-complexity]]"
teaches:
  - overlapping-subproblems
  - optimal-substructure
  - memoization
  - tabulation
  - state-design
  - dp-patterns
unlocks:
  - "[[dp-optimization]]"
  - "[[graph-advanced]]"
  - "[[dp-patterns]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - interview
related:
  - "[[dp-optimization]]"
  - "[[dp-patterns]]"
  - "[[recursion-fundamentals]]"

reading_time: 45
difficulty: 6
---

# Dynamic Programming

Suppose a cashier must make a total of six using unlimited coins worth one, three, or four. Taking the largest coin first produces four plus one plus one. Taking two threes uses fewer coins. The difficulty is not arithmetic: a locally attractive choice can leave an expensive remainder. Dynamic programming makes the alternatives explicit and reuses the answers to their remaining problems.

The central skill is choosing a **state**: enough information to determine the problem that remains. Once that state is sound, a recurrence explains how its answer depends on other states, and an evaluation order turns the recurrence into an algorithm. A cache cannot correct an incomplete state or an invalid recurrence; it only repeats the same mistake more efficiently.

Read [[recursion-fundamentals]] for call trees and termination, [[big-o-complexity]] for cost models, and [[arrays-strings]] for table storage. This chapter develops the method through exact counting and coin optimization, then explains item layers and reconstruction. Continue with [[dp-patterns]] for the broader catalogue before [[dp-optimization]]. A fixed quota of solved exercises is unnecessary; the useful prerequisite is being able to derive and test the unoptimized recurrence.

The complete [Python models](../examples/dp_models.py), [Kotlin implementation](../examples/DPAlgorithms.kt), and [Java implementation](../examples/DPJava.java) accompany the examples. Python also contains the dependency evaluator and reconstruction examples; Kotlin adds one-use packing. Both JVM languages implement Fibonacci through memoization, tabulation, and rolling storage, as well as stair counting and minimum coin counts. Run [check_dp.py](../examples/check_dp.py) to reproduce the named tests and execute every displayed program. Python examples assume the companion directory is on `PYTHONPATH`; JVM examples import the compiled companions.

## From repeated calls to reusable states

For Fibonacci numbers, $F_0=0$, $F_1=1$, and $F_n=F_{n-1}+F_{n-2}$. Plain recursion repeatedly recomputes the same indices. Its call count, including base-case calls, satisfies $C_0=C_1=1$ and $C_n=C_{n-1}+C_{n-2}+1$. Induction gives $C_n=2F_{n+1}-1$.

Thus `fib(5)` makes fifteen calls, while `fib(50)` would make 40,730,022,147 calls under this exact recursion. The latter number is calculated from the recurrence; the test suite does not run that enormous call tree. Describing its work as exactly $2^{50}$ and converting that number into an invented wall-clock duration would be misleading. The growth is $\Theta(\varphi^n)$, where $\varphi=(1+\sqrt5)/2$; $O(2^n)$ is a looser upper bound.

A memoized version identifies each subproblem by its index. On the first request it computes and stores the value; later requests read that entry. For $n\ge2$, this implementation evaluates $n+1$ distinct indices, including both base cases. The cache still receives repeated requests, and recursive depth still grows linearly with $n$. Saving answers reduces duplicated work; it does not remove pending calls.

```mermaid
flowchart LR
    A[F5] --> B[F4]
    A --> C[F3: shared state]
    B --> C
    B --> D[F2: shared state]
    C --> D
    C --> E[F1 = 1]
    D --> E
    D --> F[F0 = 0]
```

The diagram merges equal subproblems into one node. Its arrows point from a state to its dependencies, so dependencies must be evaluated before their parents. A topological evaluation order is therefore opposite to those arrows. Drawing edges in the other direction is also valid, provided the convention stays consistent.

```python
from dp_models import fib_brute, fib_memo, fib_tab, fib_rolling

assert fib_brute(5) == (5, 15)
value, statistics = fib_memo(20)
assert value == 6765 and statistics.misses == 21
assert fib_tab(50) == 12586269025
assert fib_rolling(100) == 354224848179261915075
```

This example counts objects rather than optimizing a policy. Boolean feasibility supplies another example. Probability recurrences need their own valid combination rules. Overlap explains the benefit of reusing results; optimal substructure explains a particular kind of optimization recurrence. They are useful ideas, not an “if and only if” definition restricting every DP to minimum or maximum problems. Erickson's [dynamic-programming chapter](https://jeffe.cs.illinois.edu/teaching/algorithms/book/03-dynprog.pdf) develops the transition from recursive specifications to stored subproblem solutions.

## A state must preserve the future

Two histories may share a cached answer only when they leave equivalent future choices and costs. Consider a one-use travel coupon. At a vertex $v$, the remaining fare costs ten without the coupon and zero with it. Reaching $v$ can cost one after spending the coupon, or four while keeping it. The cheaper prefix leads to total eleven; the more expensive prefix leads to total four. Position alone loses information that changes the continuation value.

Use the state $(v,\text{coupon available})$. The best cost associated with each state can then be stored separately. The state need not reproduce the entire history; it needs the part of the history that affects future decisions. This is the practical meaning of a sufficient state.

```mermaid
flowchart LR
    S[Start: coupon available] -->|cost 1, coupon spent| A[At v: coupon unavailable]
    S -->|cost 4, coupon kept| B[At v: coupon available]
    A -->|remaining fare 10| C[Total 11]
    B -->|remaining fare 0| D[Total 4]
```

For unlimited coin change with a fixed denomination set, the remaining amount is sufficient. For one-use items, the remaining amount alone usually omits which items are still available. A state such as $(i,w)$ can mean “best value using only the first $i$ items with capacity at most $w$.” An array indexed only by $w$ may still implement this two-parameter recurrence if the outer loop and update order preserve the missing item layer. Storage dimensions and mathematical state dimensions are different things.

A state definition should state its quantifiers. “Best value at house $i$” is ambiguous; “best value among the first $i$ houses, with no adjacent selections” is precise. Another valid formulation requires the solution to end at house $i$. If its value is $E_i$, then $E_i=v_i+\max(0,E_0,\ldots,E_{i-2})$. This state is not inherently wrong: it requires a transition and final aggregation matching that meaning.

The prefix formulation is simpler to evaluate: $P_0=0$ and $P_i=\max(P_{i-1},P_{i-2}+v_{i-1})$, with the missing two-step predecessor treated as zero. Skipping the last house and selecting it partition all feasible solutions. The empty selection remains available, so an all-negative input returns zero. The companion `nonadjacent` evaluates that recurrence with two live values.

A good state is sufficient before it is small. Removing a parameter requires a proof that it cannot change any continuation, or a storage invariant showing how that parameter remains encoded elsewhere. If two examples with the same proposed key need different answers, the key is incomplete.

## Recurrences need a correctness argument

For a minimization state $s$, a common form is

$$
V(s)=\min_{a\in A(s)}\bigl(c(s,a)+V(T(s,a))\bigr).
$$

This equation requires legal actions, a correct successor state, and an appropriate terminal value. Every constructed candidate must describe a feasible solution, and every optimal solution must be represented by some candidate. These two directions give soundness and completeness. Induction over the evaluation order then proves that combining correct smaller answers gives a correct answer at the current state.

Bellman's principle of optimality captures the continuation argument: once the state records everything relevant, an optimal policy's remaining decisions must be optimal for that resulting state. Replacing a nonoptimal continuation would otherwise improve the complete policy. Bellman's [*Dynamic Programming*](https://api.crossref.org/works/10.1515/9781400835386) is a foundational book; the linked publisher-deposited record identifies a later digital publication, rather than establishing the method's first publication date. “Programming” here concerns planning decisions, not a requirement to write code that changes at runtime.

For counting, replace minimization with a sum over disjoint alternatives. Disjointness matters: if one object has two decompositions, adding both counts it twice. For Boolean feasibility, combine alternatives with logical OR. Combining independent child choices may require multiplication rather than addition. DP is therefore broader than finding a shortest or longest path in an ordinary weighted graph.

Many elementary recurrences have an acyclic dependency graph. A decreasing amount, shorter string prefix, or increasing processed-item count provides a termination measure. Cyclic state equations need additional treatment; merely memoizing unfinished calls does not solve them. [[shortest-paths]] and the [authored Bellman–Ford derivation](https://cp-algorithms.com/graph/bellman_ford.html) explain finite edge-count layers and negative-cycle detection. Negative edges or cycles do not categorically prohibit DP; the state and the meaning of a finite or unbounded answer determine the algorithm.

## Memoization and tabulation evaluate the same specification

Memoization evaluates requested states on demand and retains their completed values. Recursion is a convenient way to follow dependencies, but an explicit continuation stack can do the same work. Tabulation chooses a dependency-respecting order in advance. It can evaluate a dense table or a selected reachable region; it is not required to fill every mathematically possible state.

| Choice | Strength | Cost or obligation |
|---|---|---|
| Local recursive memoization | Closely follows a terminating recurrence; skips unrequested states | Cache keys, recursion depth, and completed-versus-pending values must be correct |
| Dense tabulation | Predictable storage and traversal order | Allocates and usually visits the chosen table, including irrelevant cells |
| Sparse ordered evaluation | Stores only selected states without language recursion | Requires an explicit dependency order or traversal |
| Rolling storage | Retains only the values still needed | Must preserve layer provenance; may discard reconstruction information |

The [Python cache documentation](https://docs.python.org/3/library/functools.html) specifies hashable arguments and retention of cached arguments and results. An unbounded cache avoids evicting previously solved states; a bounded LRU cache can recompute evicted states and invalidate a “solve once” cost claim. The decorator makes cache updates thread safe, but concurrent calls can still execute the same uncached computation more than once. Do not infer exactly-once effects from memoization.

The companion memoized functions create their caches inside each public call. Coin denominations are copied into a validated immutable tuple captured by that call, so a cache key containing only the amount is sufficient within its lifetime. Reusing that cache for another denomination set without including the set in the key would return stale answers. Functions involving mutable external data need a snapshot or a versioned key; random output and side effects need a different design.

Unreachable results must be cached too. Checking whether a cached value is non-null confuses an absent entry with a completed impossible state when `None` is a valid result. Python's cache decorator distinguishes these cases internally. The tests confirm that unreachable odd amounts for denominations two and four are evaluated once per reached state.

Memoization does not prevent stack exhaustion. Python's [recursion-limit interface](https://docs.python.org/3/library/sys.html#sys.getrecursionlimit) describes the interpreter limit; raising it is not a general proof of stack safety. Use tabulation or an explicit stack when depth follows a large input. Arrays may be faster than hash maps for dense integer indices, but language overhead and sparsity should be measured rather than turned into a universal speed ranking.

## Derive stair counting before optimizing storage

Let $S_n$ count ordered sequences of one-step and two-step moves whose total is $n$. The empty sequence supplies exactly one way to make total zero. Thus $S_0=S_1=1$. Every nonempty sequence ends in either a one-step or a two-step move, so $S_n=S_{n-1}+S_{n-2}$ for $n\ge2$. The alternatives are disjoint because their last moves differ.

The first values are $1,1,2,3,5,8$. This is $F_{n+1}$, not $F_n$. A convention excluding the empty sequence would change the zero case and require corresponding care in the recurrence. The companion uses the empty-object convention consistently with [[combinatorics]].

The full table stores every $S_k$. Once iteration $k$ is complete, computing $S_{k+1}$ needs only $S_k$ and $S_{k-1}$. Rolling storage keeps that live frontier. Before overwriting a variable, its last consumer must already have read the old value. This is a data-dependency proof, not a blanket rule that any two-dimensional table can be replaced by two scalars.

```python
from dp_models import stairs_memo, stairs_tab, stairs_rolling

for n in range(20):
    assert stairs_memo(n) == stairs_tab(n) == stairs_rolling(n)
assert stairs_rolling(0) == 1
assert stairs_rolling(5) == 8
```

Kotlin and Java use `BigInteger` to preserve exact values beyond signed `Long` range. Their rolling variants keep a constant number of number objects, but those numbers grow with $n$. Since $F_n$ has $\Theta(n)$ bits, constant register count means $\Theta(n)$ live numeric bits, not constant byte storage. Summing the bit lengths of successive additions gives quadratic bit work for the straightforward exact recurrence, despite only linearly many additions. The [BigInteger API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/math/BigInteger.html) describes arbitrary-precision integer behavior; the supplied JVM programs are compiled for Java 17.

```kotlin
import dpstudy.*
import java.math.BigInteger

fun main() {
    check(fibMemo(50) == fibTab(50))
    check(fibRolling(100) == BigInteger("354224848179261915075"))
    check(stairs(0) == BigInteger.ONE)
    check(stairs(5) == BigInteger.valueOf(8))
}
```

```java
import dpstudy.DPJava;
import java.math.BigInteger;

public class DpJavaCounting {
    public static void main(String[] args) {
        if (!DPJava.fibMemo(50).equals(DPJava.fibTab(50))) throw new AssertionError();
        if (!DPJava.fibRolling(100).equals(new BigInteger("354224848179261915075"))) throw new AssertionError();
        if (!DPJava.stairs(0).equals(BigInteger.ONE)) throw new AssertionError();
    }
}
```

## Coin change: optimization, reachability, and a witness

For a fixed set of positive denominations $C$, let $M(a)$ be the minimum number of coins making exactly $a$. Set $M(0)=0$; an unreachable amount has no numeric answer. For $a>0$,

$$
M(a)=1+\min_{c\in C,\ c\le a,\ M(a-c)\text{ exists}}M(a-c).
$$

Removing a last coin from a feasible solution leaves one of these smaller states. Conversely, adding that coin to a feasible smaller solution constructs a valid candidate. Positivity makes every successor amount smaller, which supplies a termination measure and allows ascending tabulation. A zero denomination creates a self-dependency; a negative denomination can lead to larger amounts. Rejecting them is part of this problem's contract.

For coins one, two, and five, the table from amount zero through eleven is $0,1,1,2,2,1,2,2,3,3,2,3$. The answer at eleven is three, with witness five plus five plus one. For coins two and four, amount three is unreachable; zero coins is a valid answer only for amount zero.

The implementation uses `None` for unreachable states and records the selected last coin whenever a better candidate is found. Following those predecessor choices strictly decreases the amount and reconstructs an actual solution. The chosen witness is deterministic for the implementation's tie order, but another equally short witness may be correct. Tests verify its sum and membership as well as its reported count.

```python
from dp_models import min_coins, min_coins_memo

solution = min_coins([1, 3, 4], 6)
assert solution.count == 2 and solution.coins == (3, 3)
assert min_coins([2, 4], 3) is None
assert min_coins([], 0).coins == ()
answer, statistics = min_coins_memo([2, 4], 7)
assert answer is None and statistics.misses == 4
```

A finite sentinel such as `amount + 1` can also work when every denomination is at least one and every feasible count is at most `amount`. It needs a proof of that bound and arithmetic that cannot overflow while forming or updating it. `Int.MAX_VALUE + 1` is not infinity. Nullable state values make the reachability distinction direct; the Kotlin and Java versions check non-null predecessors before adding one.

```kotlin
import dpstudy.*
import java.math.BigInteger

fun main() {
    check(minCoins(listOf(1, 3, 4), 6) == 2)
    check(minCoins(listOf(2, 4), 7) == null)
    check(packOnce(listOf(2 to BigInteger.valueOf(3)), 4) == BigInteger.valueOf(3))
}
```

```java
import dpstudy.DPJava;

public class DpJavaCoins {
    public static void main(String[] args) {
        if (!Integer.valueOf(2).equals(DPJava.minCoins(new int[]{1, 3, 4}, 6))) throw new AssertionError();
        if (DPJava.minCoins(new int[]{2, 4}, 7) != null) throw new AssertionError();
        if (!Integer.valueOf(0).equals(DPJava.minCoins(new int[]{}, 0))) throw new AssertionError();
    }
}
```

Duplicate denomination values are merged because this model describes unlimited coin types by value. Two individually owned coins with the same value are different indexed items; deduplicating those would change a one-use problem. State the identity model before choosing a counting or optimization recurrence.

## Loop order is part of the specification

For one-use knapsack, let $K_i(w)$ be the best value using the first $i$ indexed items within capacity $w$. For an item of positive weight $q$ and value $v$, the candidates are $K_{i-1}(w)$ and $K_{i-1}(w-q)+v$ when $w\ge q$. Both read the **previous item layer**. Empty selection is permitted, so the base row is zero and negative-value items need not be selected.

A one-dimensional implementation processes items outside and capacities in descending order. When writing capacity $w$, the smaller index $w-q$ has not yet been updated for this item, preserving the previous-layer source. Ascending order reads a source already updated with the current item and permits reuse. With one item of weight two and value three at capacity four, descending updates return three; ascending updates return six. Neither loop direction is intrinsically correct independently of the intended multiplicity model.

```mermaid
flowchart LR
    A[One-use item: weight 2, value 3] --> B[Capacity 4 reads old capacity 2 = 0]
    B --> C[Descending result at capacity 4 = 3]
    A --> D[Ascending first writes capacity 2 = 3]
    D --> E[Capacity 4 reads updated capacity 2 = 3]
    E --> F[Reuse allowed: result at capacity 4 = 6]
```

Counting coin solutions exposes a second loop-order distinction. Coins outside and increasing amounts inside count unordered denomination multiplicities: each combination is built when its largest permitted type is processed. Amounts outside and coins inside count ordered sequences, partitioned by their final coin. For amount three with denominations one and two, the combinations are $1+1+1$ and $1+2$; the sequences also include $2+1$. Changing `min` to `sum` without checking the decomposition can silently change the objects being counted.

```mermaid
block-beta
    columns 3
    U["Unordered: 1 + 1 + 1"] V["Unordered: 1 + 2"] space
    A["Ordered: 1, 1, 1"] B["Ordered: 1, 2"] C["Ordered: 2, 1"]
    U --> A
    V --> B
    V --> C
```

The [authored knapsack derivation](https://cp-algorithms.com/dynamic_programming/knapsack.html) explains the previous-layer versus current-layer invariant. The full Python knapsack table reconstructs indexed items using its stored rows; the rolling implementation returns only the optimum value. Reconstructing from a destructively updated one-dimensional table needs additional provenance or recomputation, because a current value alone does not identify the historical layer that produced it.

```python
from dp_models import coin_combinations, coin_sequences, knapsack_table, knapsack_rolling

assert coin_combinations([1, 2], 3) == 2
assert coin_sequences([1, 2], 3) == 3
items = [(2, 3), (2, 3), (4, 5)]
packing = knapsack_table(items, 4)
assert packing.value == 6 and packing.indices == (0, 1)
assert knapsack_rolling([(2, 3)], 4) == 3
assert knapsack_rolling([(2, 3)], 4, unbounded=True) == 6
```

## Two prefixes and a dependency graph

For the longest common subsequence of strings $a$ and $b$, let $L(i,j)$ describe their prefixes of lengths $i$ and $j$. Empty prefixes give zero. Matching final symbols allow the diagonal answer plus one; otherwise discard the final symbol from either prefix and take the better result. A subsequence preserves order without requiring adjacent positions, which distinguishes it from a substring.

For `ABCD` and `AEBD`, one witness is `ABD`, of length three. The full table supports a backward walk through matching diagonals and selected predecessor cells. The companion defines positions as Python Unicode code points; grapheme-cluster matching would need a different tokenization. A rolling row can compute the length using $O(\min(n,m))$ cells after choosing the shorter string as columns, but that alone does not retain a full witness. The supplied implementation keeps the full table for reconstruction. The [prefix-state examples in MIT lecture 16](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/28461a74f81101874a13d9679a40584d_MIT6_006S20_lec16.pdf) develop this alignment reasoning further.

The generic `dag_fold` example uses an explicit traversal stack and distinguishes unseen, active, and completed states. Encountering an active dependency reveals a reachable cycle rather than returning a partially computed answer. A leaf is combined once, shared dependencies are reused, and duplicate dependency entries remain visible to the aggregation. Two edges representing distinct choices may legitimately contribute the same child count twice.

```python
from dp_models import dag_fold, lcs

graph = {"root": ("a", "b"), "a": ("leaf",),
         "b": ("leaf", "leaf"), "leaf": ()}
value, evaluated_states, dependency_entries = dag_fold(
    graph, "root", lambda state, children: 1 if not children else sum(children))
assert (value, evaluated_states, dependency_entries) == (3, 4, 5)
length, witness = lcs("ABCD", "AEBD")
assert length == 3 and witness == "ABD"
```

The evaluator snapshots every supplied dependency list, costing $O(V+E)$ for the input graph even if only some states are reachable from the requested root. Its subsequent traversal evaluates the reachable subgraph. The combine callback must be pure, and its work is additional. This separates a traversal guarantee from assumptions about the application's own recurrence. MIT's first DP lecture connects [Fibonacci and DAG evaluation](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/9eb3e9a51a7b5b60b0f67c2277f8b0ee_MIT6_006S20_lec15.pdf); the [Dasgupta–Papadimitriou–Vazirani chapter](https://people.eecs.berkeley.edu/~vazirani/algorithms/chap6.pdf) develops the same connection through several optimization problems.

## Analyze transitions, values, and live storage

Count the number of reached states and the work spent expanding each one. Include transition work and key construction, along with preprocessing and arithmetic costs. Counting $N$ states alone does not establish $O(N)$ time. An interval state can try linearly many split points, and a bitmask state can try every unvisited endpoint.

| Problem and representation | Arithmetic-operation cost | Stored cells or values |
|---|---|---|
| Fibonacci or stair counting, full table | $O(n)$ additions | $O(n)$ growing integers |
| Same recurrence, rolling | $O(n)$ additions | Constant register count; growing bit lengths |
| Minimum coins, $k$ denominations and amount $A$ | $O(kA)$, plus denomination preprocessing | $O(A)$ counts and predecessor choices |
| One-use knapsack with $n$ items and capacity $W$ | $O(nW)$ | $O(nW)$ for the reconstructing table; $O(W)$ for the value-only rolling version |
| LCS of lengths $n,m$, supplied full table | $O(nm)$ | $O(nm)$ cells and an output witness |
| Interval DP with every split tried | Commonly $O(n^3)$ | Commonly $O(n^2)$ |
| Subset-and-endpoint travelling salesman DP | $O(n^2 2^n)$ | $O(n2^n)$ |

The last two rows describe standard formulations for later study, not implemented algorithms in this chapter. A single numeric “safe $n$” for every bitmask problem would hide differences in state size and transition work. Exact output enumeration can also remain exponential even if a compact DP shares suffix computations.

Capacity-indexed and amount-indexed bounds are **pseudopolynomial**: the numeric capacity $W$ takes only $O(\log W)$ bits to encode, while a table with $W+1$ cells grows with its value. The [pseudopolynomial analysis in MIT lecture 18](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/mit6_006s20_lec18.pdf) distinguishes numeric magnitudes from their encoding lengths. The JVM implementations reject an index whose `n + 1` would overflow; that check prevents a representation bug, not an out-of-memory guarantee for every smaller index. Python's unbounded integers likewise do not imply unlimited available memory.

The usual divide-and-conquer Master Theorem is not a universal DP analysis tool. A recurrence such as $T(n)=T(n-1)+O(1)$ does not have its balanced subproblem shape. Analyze the state graph and transition work directly, then account for value sizes and live storage. [[divide-and-conquer]] explains the theorem's applicable recurrence families.

## A practical route from specification to implementation

A useful teaching mnemonic is FAST: find a first correct solution, analyze repeated states, save subproblem answers, and turn the recurrence into an evaluation order. It is a working route, not a rule that every DP must begin with recursive code. For a familiar grid recurrence, a direct iterative derivation may be clearer. Nikola Otasevic's authored [seven-step guide](https://www.freecodecamp.org/news/follow-these-steps-to-solve-any-dynamic-programming-interview-problem-cc98e508cd0e/) similarly emphasizes variables and recurrence before implementation; it should not be cited as the source of a differently named four-step framework.

Write one precise sentence defining each state. Derive the alternatives from a final action or a first decision, and show that they cover exactly the intended solutions. Identify terminal values, including the empty instance and unreachable states. Then establish a dependency order and check the smallest examples by hand before compressing storage. Once a full version agrees with a small independent oracle, an optimized version can be compared against it.

The supplied [test suite](../examples/test_dp_models.py) contains thirty named Python cases. Composition counts verify Fibonacci and stairs; breadth-first search verifies minimum coins over all subsets of six small denominations. Multiplicity vectors and ordered words distinguish the two coin-counting models. Indexed subset enumeration checks one-use knapsack and nonadjacent selection, while common-subsequence enumeration checks LCS. Other cases verify cached unreachable values, a 2,500-state explicit-stack chain, cycle rejection, and state sufficiency. Sixteen Kotlin conditions and twelve Java conditions exercise the native contracts separately; test samples inside a case are not counted as extra named cases.

For further practice, move from stair counting to nonadjacent selection, then derive coin change and one-use knapsack. Follow with grid paths and LCS before tackling edit distance, interval splitting, tree states, and subset states in [[dp-patterns]]. Compare each greedy proposal with a counterexample and an exchange argument: [[greedy-algorithms]] needs a justified greedy-choice property, while [[backtracking]] remains useful when actual solutions must be enumerated. Neither technique has a universal speed or correctness ranking independent of its algorithm and problem assumptions.

MIT's [course notes index](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/pages/lecture-notes/) provides a structured sequence. For book-length study, use the [Cormen's author page](https://www.cs.dartmouth.edu/~thc/) and Skiena's [*Algorithm Design Manual* page](https://www.algorist.com/) to identify editions and errata. These pages establish bibliographic details; they do not imply that a full book was reviewed here. The [authored DP introduction](https://cp-algorithms.com/dynamic_programming/intro-to-dp.html) supplies a shorter implementation-focused comparison. The next learning step is [[dp-patterns]], where the same state-design questions recur in different problem structures.
