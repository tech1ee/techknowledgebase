---
title: "Complexity analysis: growth, cost models and asymptotic bounds"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
confidence: high
cs-foundations:
  - asymptotic-analysis
  - mathematical-notation
  - algorithm-efficiency
  - growth-functions
  - computational-complexity
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/beginner
  - interview
related:
  - "[[cs-fundamentals-overview]]"
  - "[[sorting-algorithms]]"
  - "[[searching-algorithms]]"
  - "[[problem-solving-framework]]"
reading_time: 36
difficulty: 3
---

# Complexity analysis: growth, cost models and asymptotic bounds

Complexity analysis asks how a specified resource changes as a problem grows. That resource might be comparisons, dictionary operations, arithmetic work, allocated words, live bytes, disk transfers or network requests. Before attaching a Big O label, identify which quantity you are bounding and which properties of the input can change it.

For a first example, compare finding a title in an unordered shelf of books with searching a sorted catalog. A sequential search may inspect every entry; binary search can repeatedly discard half of a sorted range. Sorting or building the catalog costs work too. The useful question is therefore not just “which query is faster?” but how many queries, updates and stored records the whole workload contains.

You need to be able to trace loops and function calls from [[code-explained-from-zero]]. [[problem-solving-framework]] supplies the contract and correctness argument; this chapter adds resource analysis. A fast procedure that solves the wrong problem remains wrong, and a correct procedure may still exceed the caller's memory or latency budget.

## Start with an input and a counted operation

Let `n` be the number of elements in a sequence. A linear search compares the target with each element until a match appears or the sequence ends. If the first element matches, it performs one equality check. If no element matches, it performs `n`. Empty input requires zero element checks, although calling and returning from the function still takes some work.

The [counted examples](examples/complexity_models.py) return both the answer and a declared operation count:

```python
from complexity_models import linear_search, binary_search

values = list(range(16))
assert linear_search(values, -1) == (-1, 16)
assert binary_search(values, -1) == (-1, 5)
```

Here a binary-search “probe” is one midpoint inspection, not one primitive comparison or processor instruction. That iteration can perform both equality and ordering comparisons. The example counts neither list construction nor function-call overhead in the probe total; it does not claim that sixteen CPU instructions became five.

For a nonempty sorted random-access array, each failed binary-search probe leaves at most half the previous candidates. After `k` reductions, at most about `n/2^k` remain. Solving `n/2^k ≤ 1` gives logarithmic growth. The supplied half-open implementation uses at most `floor(log2(n))+1` midpoint probes for `n≥1`; it returns immediately on equality and accepts empty input. It does not scan the array to validate sortedness on every query, because that would add linear work.

This logarithmic count depends on the representation. An array provides constant-time indexed access in the usual word-RAM model, whereas a linked list does not. Translating the same midpoint indices into repeated linked-list traversals changes the cost. Even the word “comparison” needs care: comparing bounded integers and comparing long strings are different operations when key length is allowed to grow.

## Big O bounds a function, not an input case

For eventually nonnegative functions `f` and `g`, write

$$
f(n)\in O(g(n))
\quad\Longleftrightarrow\quad
\exists c>0,\enspace n_0:\enspace \forall n\ge n_0,\enspace 0\le f(n)\le c\thinspace g(n).
$$

The multiplier `c` and threshold `n₀` are fixed; they cannot secretly depend on `n`. [NIST's definition of Big O](https://xlinux.nist.gov/dads/HTML/bigOnotation.html) states this eventual upper-bound relationship. Writing `f(n)=O(g(n))` is conventional shorthand, but set membership makes the meaning clearer: Big O denotes a class of functions, not an exact count, and the threshold says where the comparison starts rather than predicting the program’s behavior on smaller inputs.

For instance, `f(n)=3n+7` is in `O(n)` because `3n+7≤10n` for every integer `n≥1`. It is also in `O(n²)`, since `10n≤10n²` on the same domain. Both statements are true; the linear bound is more informative. A loose upper bound does not become false merely because a tighter one exists. Precision and truth are separate questions.

To see why the direction of the bound matters, try to prove `n²∈O(n)`: for any proposed fixed multiplier `c`, an integer `n>c` makes `n²>cn`, so no fixed multiplier can cover every sufficiently large input. The proposed bound fails. By contrast, `n∈O(n²)` holds with `c=1` for all integers `n≥1`, because dividing by the positive `n` leaves the true inequality `1≤n`.

| Notation | Relationship for sufficiently large `n` | What it establishes |
|---|---|---|
| `f ∈ O(g)` | `f ≤ c g` for some fixed positive `c` | An upper bound |
| `f ∈ Ω(g)` | `f ≥ c g` for some fixed positive `c` | A lower bound |
| `f ∈ Θ(g)` | `c₁g ≤ f ≤ c₂g` for fixed positive constants | Matching upper and lower growth bounds |
| `f ∈ o(g)` | For every `c>0`, eventually `f < c g` | Strictly smaller asymptotic order |
| `f ∈ ω(g)` | For every `c>0`, eventually `f > c g` | Strictly larger asymptotic order |

When `g` is eventually positive, `f/g→0` characterizes little-o, and `f/g→∞` characterizes little-omega for nonnegative functions. Thus `n ∈ o(n²)`, whereas `2n ∈ Θ(n)`. Theta does not mean exact equality: `3n+7` and `n` have the same asymptotic order but different counts.

Keep the **choice of function** separate from the **bound on it**. Define the best-case count as the minimum over inputs of size `n`, the worst-case count as the maximum, and an average-case count as an expectation under a specified input distribution. Each resulting function can have O, Ω and Θ bounds. Big O does not itself select worst case, and Omega does not itself select best case.

For linear search on nonempty arrays, the best-case probe count is `Θ(1)` and the worst-case probe count is `Θ(n)`. If exactly one target is present and its position is uniformly distributed, the expected count is `(n+1)/2`, also `Θ(n)`. Change the distribution or allow absent targets and the expectation must be recomputed. “Average” without a probability model leaves an essential assumption unstated.

For further reading, NIST's entry lists Donald Knuth's “Big Omicron and Big Omega and Big Theta,” *SIGACT News* 8(2), pages 18–24, 1976. That bibliographic pointer connects the notation to its technical literature; the definitions and worked arguments here stand on their stated assumptions rather than on an unsupported claim that one author introduced every symbol.

## Simplify a count only after deriving it

Two complete scans contribute `n+n=2n` element visits. A half scan contributes `floor(n/2)`. Both have linear growth. This is why constant multipliers disappear from the asymptotic class, but the actual factor of two remains relevant to a latency budget, energy use or infrastructure bill. Asymptotic notation intentionally forgets some information; it does not declare that information worthless.

For `n²+n+1`, the quadratic term eventually dominates: for `n≥1`, the function lies between `n²` and `3n²`. Because both inequalities hold beyond the same fixed threshold, they prove a Theta bound rather than merely crossing out terms by convention. Addition combines sequential stages; the largest term dominates a finite sum of nonnegative terms in one variable, once their relative growth has been established.

Independent input sizes need independent variables unless you define a combined size. Scanning arrays of lengths `a` and `b` takes `Θ(a+b)` element visits. Visiting every cross-array pair takes `ab` visits, with `O(1+ab)` total control work if zero lengths are permitted. It is also legitimate to define `N=a+b` and give a worst-case `O(N²)` upper bound for the pair count, but that loses information when one array is much smaller.

A maximum search illustrates the value of a precise count. Initialize the candidate from the first element of a nonempty sequence, then compare each remaining element with it. This implementation performs exactly `n-1` comparisons, while candidate assignments depend on the values. Calling that “exactly `2n+2` operations” would be unsupported unless every operation and branch were defined in the counting model. The example rejects empty input because no maximum element exists there.

For pairwise duplicate detection, examine `(i,j)` with `i<j`. If all values differ, the number of equality checks is

$$
(n-1)+(n-2)+\cdots+1=\frac{n(n-1)}{2}.
$$

A duplicate in the first pair returns after one check. No later pair is visited. The same code therefore has a quadratic worst-case comparison count and a constant best-case count for `n≥2`. Returning early is part of the analysis, not an implementation detail that can be ignored because the source contains two loops.

### Count total progress across nested loops

Multiplication applies when each outer iteration independently performs the full inner work. It does not follow from indentation alone. In a sliding window, the right boundary may advance once per element while the inner loop advances a shared left boundary. If left never moves backwards, the entire run has at most `n` left advances, even though some outer iterations perform several removals.

```python
def consume_frontier(values):
    left = visits = 0
    for right in range(len(values)):
        while left <= right:
            left += 1
            visits += 1
    return visits
```

This deliberately simple program executes the inner body exactly `n` times. It exposes the counting mechanism without another algorithm's state obscuring it. The unique-symbol window in [[problem-solving-framework]] uses the same global-progress argument for a useful task. Its set operations still need their own cost assumptions.

The same counting discipline applies when a library call hides a loop: its work remains part of the total. Removing the first entry from a contiguous array-backed list typically shifts the remaining tail. When every entry is removed this way, the shifted-entry count is `(n-1)+(n-2)+…+1`, so total movement is quadratic. Removing the last entry avoids those shifts for that representation. A `MutableList` interface alone does not establish either implementation's cost.

## Constants and growth classes answer different questions

Common reference functions include `1`, `log n`, `√n`, `n`, `n log n`, `n²`, `n³`, `2ⁿ` and `n!`. For sufficiently large `n`, each grows more slowly than the next. This comparison is about functions; an `O(n²)` algorithm may actually have linear cost because an upper bound need not be tight. Compare actual cost functions or matching bounds when discussing which procedure eventually wins.

Logarithm bases larger than one differ by a fixed factor, so they define the same O class. Halving suggests base two, but the asymptotic conclusion is independent of that choice. For doubling the input, a tight polynomial count `c n^p` multiplies by `2^p`; a logarithmic count adds a constant. These are model-based growth statements, not predictions of an exact wall-clock ratio on a particular computer.

Take two explicitly defined synthetic costs, `A(n)=n²` and `B(n)=1,000,000n`, in the same arbitrary work units. For positive `n<1,000,000`, A is smaller; at one million they tie; above it B is smaller. The crossing is one million, not one thousand. No benchmark is involved, and the multiplier was chosen to make the distinction visible rather than to describe a real library.

![Counted doubling-buffer operations and a synthetic cost crossover](figures/complexity-operation-models.svg)

The [figure generator](examples/plot_complexity_models.py) plots individual append costs, cumulative costs and those two synthetic functions. The first two panels count writes plus copied old entries under the explicit buffer model below; they exclude allocation and initialization costs. The third panel uses logarithmic axes and marks the analytic crossover. These axes are work units, not seconds or bytes.

A larger input can expose a bad growth rate, but a small benchmark cannot prove a complexity bound. Caches, compilation, allocation and input distributions can change measured behavior across sizes. Derive the algorithmic count, then measure representative workloads with documented runtimes, warmup and repetitions. [[cpu-architecture-basics]] and [[performance-optimization]] connect those measurements to the underlying machine and system.

## Space analysis needs a boundary and a representation

State whether you mean **auxiliary space** beyond the input and required output, or the total storage. A function that doubles every input value into a new output needs `Θ(n)` output entries. It can use `O(1)` auxiliary machine words while constructing that output, but calling the whole operation constant-space without excluding the result would be misleading.

An iterative sum uses a constant number of accumulator variables under bounded-word arithmetic. Python's accumulator is an arbitrary-precision integer, so its bit length may grow with the values being added. Counting variables and counting bits are different space models. A slice illustrates another hidden cost: it can allocate new storage even if a recursive function appears to pass only one parameter.

Recursive factorial has a linear chain of active calls in an implementation that retains each frame. Iterative factorial avoids that stack, but the result `n!` itself needs `Θ(n log n)` bits, and multiplications do not have constant cost as operands grow. “O(n) time and O(1) space” is therefore only a bounded-word arithmetic statement for a restricted numeric domain, not a bit-complexity analysis of unbounded factorial.

Peak live storage differs from cumulative allocation. A copying merge sort can allocate many temporary arrays over its lifetime while keeping only linear total temporary entries live at once under a suitable implementation and reclamation model. Garbage collection may retain unreachable allocations longer; a language-level live-object argument is not a guarantee of observed process RSS. Include stack frames, temporary copies and the required output in the boundary you actually promise.

## Amortized analysis bounds a sequence of operations

When an append exhausts a dynamically grown array’s capacity, the container may allocate a larger backing store and copy existing entries before adding the new one. That append can cost linear work in the current size, even though most appends only write one slot. Amortized analysis distributes the **total cost of a sequence** over its operations. No probability is needed for this aggregate claim.

Use the declared model in [the counted buffer](examples/complexity_models.py): initial capacity one, double capacity when full, count one write for each new element and one copy for each old entry moved. After nine appends, capacity is sixteen, there have been nine writes and `1+2+4+8=15` old-entry copies, and the ninth append alone costs nine counted operations.

For `m≥1` appends, copied capacities form a geometric sum less than `2m`; writes contribute `m`, so the total is less than `3m`. That proves `O(m)` total counted work and `O(1)` amortized cost per append. One append can still be expensive. When the previous backing array is full, the next append must copy every existing entry before it can complete, even though the aggregate inequality continues to hold after that operation. Allocating and initializing doubled arrays adds another geometric series under a linear-allocation model; it preserves the asymptotic result while changing the counted constants.

The [Kotlin container](examples/ComplexityLab.kt) implements this exact doubling policy, exposes copy counts and checks a declared capacity limit before mutation. It accepts only positive power-of-two limits, so growth arithmetic stays within the chosen bound. The limit is a teaching resource boundary; the asymptotic model describes a family before that bound, not literally unlimited allocation on a finite JVM.

The [Java 17 `ArrayList` documentation](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/ArrayList.html) promises amortized constant-time append but does not specify the exact growth factor. Current [CPython list source](https://github.com/python/cpython/blob/3.14/Objects/listobject.c) uses its own over-allocation policy. Neither library should be described as doubling just because doubling makes the proof easy.

Three ideas often appear together but must remain distinct. **Average-case analysis** averages over a declared input distribution. **Expected analysis of a randomized algorithm** averages over its internal random choices, possibly for a fixed input. **Amortized analysis** bounds total sequence cost and may require no probability at all. Hash distribution assumptions concern lookup behavior; dynamic-table resizing concerns sequence cost. Saying “average/amortized O(1)” without choosing the relevant claim conceals the mechanism.

## Recursive time is a sum over calls, not just depth

For merge sort on powers of two, suppose each nontrivial call makes two half-size calls and performs a linear merge. With `T(1)=1` and a deliberately exact toll of `n`, the recurrence

$$T(n)=2T(n/2)+n$$

has the exact solution `T(n)=n(log₂n+1)` in this model. At each internal level, the combined toll is `n`, and `log₂n` internal levels contribute that amount; the leaves contribute another `n`. A real merge implementation has its own comparison counts and constants, but the resulting tight asymptotic bound is `Θ(n log n)` when its toll is `Θ(n)` at each level.

```mermaid
flowchart TB
  Root["One size-n call; level toll n"] --> Left["Size n/2; toll n/2"]
  Root --> Right["Size n/2; toll n/2"]
  Left --> LL["Size n/4; toll n/4"]
  Left --> LR["Size n/4; toll n/4"]
  Right --> RL["Size n/4; toll n/4"]
  Right --> RR["Size n/4; toll n/4"]
  LL --> More["Continue to n leaves; total leaf cost n"]
  LR --> More
  RL --> More
  RR --> More
```

The last node summarizes all later levels; it does not mean the recursive calls share one subproblem. The second level has two calls whose tolls sum to `n`, and the third has four with the same sum. Recursion depth is logarithmic, while the total number of calls is linear and their nonrecursive work sums to `Θ(n log n)`. Depth, calls and work are different quantities.

Because binary search explores only one half-size subproblem and performs constant work per call, its recurrence is `T(n)=T(n/2)+Θ(1)` and its work is `Θ(log n)`. Its iterative form avoids recursive stack growth. Passing array boundaries keeps the subproblem access constant-time; copying a half-array at each call adds linear total copying and changes the recurrence's nonrecursive work.

### The Master theorem has conditions

The basic Master theorem handles recurrences `T(n)=aT(n/b)+f(n)` with fixed `a≥1`, `b>1`, a constant-cost base case and eventually positive toll `f`. For a recursive call tree, `a` counts subproblems; use integer branching where that interpretation is intended. Analyze powers of `b` first, then justify rounding effects for an implementation. Put `p=log_b(a)`.

| Basic case | Condition for some fixed `ε>0` where needed | Conclusion |
|---|---|---|
| Leaves dominate | `f(n)∈O(n^(p−ε))` | `T(n)∈Θ(n^p)` |
| Balanced levels | `f(n)∈Θ(n^p)` | `T(n)∈Θ(n^p log n)` |
| Root dominates | `f(n)∈Ω(n^(p+ε))` **and** `a f(n/b)≤c f(n)` eventually for some fixed `c<1` | `T(n)∈Θ(f(n))` |

[MIT's Master theorem handout](https://people.csail.mit.edu/thies/6.046-web/master.pdf) includes the regularity condition and an extended logarithmic case. [Cornell's derivation](https://www.cs.cornell.edu/courses/cs3110/2012sp/lectures/lec20-master/lec20.html) relates these cases to recursion-tree level sums. The basic table is a sufficient test, not a solver for every recurrence. Unequal subproblem sizes, nonconstant branching or tolls in the gaps between cases need another argument.

For an explicit regularity counterexample, restrict to `n=2^k` and set `f(n)=n²` for even `k`, `n⁴` for odd `k`. This toll is at least quadratic, polynomially above the critical `n` for `a=b=2`. But for even `k`, the immediately preceding level contributes `2(n/2)⁴=n⁴/8`, far larger than the root's `n²`. Hence `T(n)/f(n)≥n²/8` on that subsequence, so `T` is not `O(f)`. Omitting regularity would produce a false conclusion.

The [recurrence tests](examples/test_complexity_models.py) compute exact finite sequences for halving, balanced, leaf-dominated and root-dominated models. They also verify that the alternating-toll counterexample grows beyond the asserted root bound. The algebra above supplies the unbounded argument; a finite test alone does not prove an asymptotic statement.

### Fibonacci exposes repeated subproblems and numeric growth

Naive Fibonacci makes two recursive calls for `n≥2`, but their sizes are `n−1` and `n−2`, not equal halves. Its call count satisfies `C(n)=1+C(n−1)+C(n−2)` with `C(0)=C(1)=1`, giving `C(n)=2F(n+1)−1`. For `n=10`, the result is 55 and the function is entered 177 times. It is not exactly `2ⁿ` calls.

Because `F(n)` grows as `Θ(φⁿ)`, where `φ=(1+√5)/2`, naive call count has that tight exponential order; `O(2ⁿ)` is a valid looser upper bound. Two recursive calls alone do not establish exponential growth: merge sort also makes two calls, but reduces subproblem sizes differently. Write the recurrence before choosing its label.

Memoization evaluates each reachable state once. For this implementation and `n≥2`, states zero through `n` are computed, while later visits use the cache. Under constant-cost arithmetic, it uses linear work and linear entries; iterative Fibonacci retains a constant number of state variables. With unbounded integers, `F(n)` has `Θ(n)` bits and even the iterative version needs linear live bits. Counting additions yields linear operations, while a straightforward growing-integer addition model gives quadratic bit work across those additions.

The executable naive example is capped at 25 and the recursive memoized example at 200 to keep the teaching run bounded. These are local execution policies, not universal runtime limits or speed thresholds. A fixed-width `Long` version instead needs a numeric contract, such as the result bound discussed in [[code-explained-from-zero]].

## Read library and algorithm tables with their assumptions

A useful operation table names the representation, operation and bound together. Before using the word “access,” specify whether it means indexed retrieval, key lookup, an extremum query or traversal to a position, because each selects a different operation and therefore a different bound. The following table uses bounded-cost keys and machine words and excludes the input or output payload's own growth.

| Representation and operation | Bound under the stated model | Qualification |
|---|---|---|
| Random-access array, indexed get/set | `O(1)` | Bounds and element representation are valid |
| Unsorted sequence, value search | Worst-case `O(n)` | Equality cost is bounded |
| Dynamic array, append | Amortized `O(1)` | Occasional growth may take linear work |
| Contiguous array, insert/remove near front | `O(n)` | Tail entries must move |
| Linked list, locate position `i` | `O(n)` in general | A known node is a different starting point |
| Linked list, splice a known location | `O(1)` link changes | Required predecessor/links are available; allocation excluded |
| Hash table, lookup/insert | Expected `O(1)` under suitable distribution/load | Hashing, equality, resizing and collision policy matter |
| Balanced search tree, key operations | `O(log n)` comparisons | An unbalanced BST can degenerate to a chain |
| Binary heap, peek extremum | `O(1)` | It does not support arbitrary rank access |
| Binary heap, insert/extract extremum | `O(log n)` heap maintenance | A backing-array growth step can add work |
| Deque-backed stack/queue, end operations | Usually amortized `O(1)` | Depends on the concrete deque contract |

The [Java 17 `HashMap` contract](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/HashMap.html) conditions basic constant-time performance on proper bucket dispersion. Its iteration depends on capacity plus size, and collision handling can use comparable-key order. A single “all collisions always mean a linked list” story is not a complete account of every implementation. The [Java `TreeMap` contract](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/TreeMap.html) separately guarantees logarithmic key operations.

A heap's operation names are similarly specific. [Java `PriorityQueue`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/PriorityQueue.html) documents logarithmic enqueue/dequeue, constant-time peek and linear `contains` or `remove(Object)`. Finding an arbitrary element is not the same operation as removing the minimum. Inspect the actual API before applying a textbook heap bound to an overloaded method.

### Sorting bounds depend on the variant

| Declared algorithm variant | Time | Auxiliary storage and stability |
|---|---|---|
| Basic array merge sort with linear merging | `Θ(n log n)` for ordinary full merging | `O(n)` temporary entries plus logarithmic stack; stable if ties prefer the earlier run |
| Standard randomized two-way quicksort | Expected `O(n log n)`; worst-case `O(n²)` | Partitioning can be in-place; ordinary recursion has expected logarithmic, worst-case linear depth; usually unstable |
| Binary heapsort | Worst-case `O(n log n)` | Can use constant auxiliary array storage; usually unstable |
| Insertion sort | Best linear, worst quadratic comparisons/movement | Constant auxiliary entries; stable if equal keys are not moved past each other |
| Bubble sort with a no-swap exit | Best linear, worst quadratic comparisons | Constant auxiliary entries; stable with strict out-of-order swaps |
| Stable counting sort for `n` records and key range `K` | `Θ(n+K)` | `Θ(n+K)` extra output/count entries in the usual stable version |
| Adaptive stable merge-based library sort | Consult the implementation and data runs | Linear best-case behavior can coexist with `O(n log n)` worst-case work and linear temporary storage |

The counting-sort row includes the output buffer; a frequency-only reconstruction of integer keys can use different storage and does not establish stability for records. [Sedgewick and Wayne's key-indexed counting material](https://algs4.cs.princeton.edu/51radix/) shows why the key range belongs in the analysis. The comparison-sort lower bound does not prohibit such methods, because array indexing by restricted keys changes the model.

Quicksort's stack is not always logarithmic. An implementation can recurse on the smaller partition and iterate over the larger one to bound stack depth, but that is a concrete transformation rather than a property of every quicksort. [The authored Princeton treatment](https://algs4.cs.princeton.edu/23quicksort/) explains its randomized variant and bad partitions. Duplicate-key handling and pivot selection also affect behavior.

[Python's sorting guide](https://docs.python.org/3/howto/sorting.html) documents stability and exploitation of existing runs. That does not imply every Java overload, primitive-array routine or language target uses the same implementation. Nor does a method named `sort` automatically perform only constant-cost comparisons: a key function, comparator or collation rule can dominate total cost. Specialized chapters can give tighter bounds once their variants are fixed.

### Immutable output construction can hide copying

Appending one unit by constructing a fresh immutable sequence can copy lengths `1,2,…,n`, for total `n(n+1)/2` units in the declared copying model. Building incrementally in a growable buffer and creating the immutable result once avoids repeatedly copying every prefix. [Python's sequence documentation](https://docs.python.org/3/library/stdtypes.html#common-sequence-operations) recommends `str.join` or `StringIO` for this construction pattern.

The Kotlin fixture compares repeated concatenation with `buildString` and verifies that their outputs match; it does not infer a runtime growth curve from that equality. Compilers and runtimes may optimize particular expressions. Use the copying model to explain the risk, then examine the concrete implementation and measure if output construction matters to the workload.

## The encoded input size can change the conclusion

If an input contains an integer capacity `W`, storing that capacity in binary takes only `Θ(log W)` bits. A dynamic-programming table with one entry for every value from zero to `W` therefore has size linear in the numeric value, but potentially exponential in the bit length of that one parameter. This is why a knapsack bound such as `O(nW)` is called pseudopolynomial rather than automatically polynomial in the encoded input size.

Similarly, an output of `n` records is not constant-size merely because a function returns one list object. The payload still contains `n` entries, and writing them takes work. A compressed representation, lazy iterator or aggregate answer changes what is returned; compare those alternatives only after the output contract says which are acceptable. For clients, generating the result and transmitting it can be separate resource bottlenecks.

These examples explain why the variable named `n` cannot be chosen casually. If it means element count, attach a key-size parameter when values grow; if it means total encoded bits, revisit arithmetic and comparison costs. The abstraction is useful because it makes selected operations simple, but its assumptions must remain visible when moving from a proof to a real implementation.

## Connect asymptotic analysis to engineering decisions

For graph traversal, retain both `V` and `E`: adjacency-list BFS scans reachable vertices and edges, while an adjacency matrix may require scanning an entire row per visited vertex. For dynamic programming, count reachable states and transition work per state; a table indexed by a numeric capacity can be pseudopolynomial in the input's bit length. For databases, disk-page transfers or index maintenance may be more useful units than in-memory comparisons.

A complete system adds client-visible requirements: preprocessing, repeated queries, updates, concurrency, memory peaks and output volume. Materializing a million results imposes work even when the index locates the first match quickly. A remote API call has network and service costs that a unit-cost arithmetic model omits. Use asymptotic reasoning to identify structural risks, then validate the resource the client actually experiences.

Complexity theory also differs from computability theory. [Computability asks whether a problem can be solved algorithmically at all; complexity asks which resources solvable problems require under a model](https://plato.stanford.edu/entries/computational-complexity/). P and NP concern classes of decision problems and verification/computation definitions, not labels attached to an arbitrary piece of code because it contains nested loops. Treat those definitions as a separate topic rather than deriving the classes from a cheat sheet.

The [39 named Python tests](examples/test_complexity_models.py) check exact search/duplicate counts, boundary behavior, amortized totals, a single expensive resize, crossover arithmetic, Fibonacci calls, recurrence formulas and the regularity counterexample. Bounded oracle samples stay within their named cases. The [Kotlin runner](examples/check_complexity_kotlin.py) checks sixteen actual conditions around container semantics, capacity refusal, removal and output construction. The [evidence record](../../900-system/_audits/complexity-checks-2026-10-31.json) distinguishes those executions from the mathematical proofs and the plotted models.

```bash
cd 100-foundations/cs-fundamentals/examples
python3 -m unittest -v test_complexity_models.py
python3 complexity_models.py
```

When explaining an analysis, state the input variables, resource and assumptions, derive a total, identify the case or expectation being bounded, and include storage under an explicit boundary. Then explain the workload tradeoff: what preprocessing or memory buys the faster operation, and which changed requirement would invalidate the choice. That is a reusable argument; a memorized O label is only its conclusion.

> [!question]- Can an algorithm's best-case count have a Big O bound?
> Yes. Big O is an upper bound on a chosen function. Best case, worst case and expectations each define different functions that can have O, Ω and Θ bounds.

> [!question]- Does amortized constant-time append guarantee low latency for every append?
> No. A resize can take linear work. The aggregate proof bounds total work over a sequence, while a latency requirement may demand reservation or a different representation.

> [!question]- Why are nested loops sometimes linear?
> A shared monotone boundary can advance only `n` times across the entire run. Count global progress rather than multiplying syntactic loop counts.

> [!question]- What is missing from “counting sort is linear and uses O(K) space”?
> The key-range parameter, output requirements and concrete variant. The usual stable record-sorting version uses both a count array and an output array, taking `Θ(n+K)` extra entries.

> [!question]- Why does Master theorem case three need regularity?
> A polynomial lower bound on the toll does not stop child levels from being much more expensive than the root on some sizes. The alternating quadratic/quartic example shows a ratio growing without bound.

Continue with [[arrays-strings]] to relate representations to operations, [[recursion-fundamentals]] for call-state reasoning, [[sorting-algorithms]] and [[searching-algorithms]] for complete algorithms, and [[dynamic-programming]] for state and transition counts. [[cs-fundamentals-overview]] connects this material to the rest of the learning route.

[[problem-solving-framework|← Problem solving]] | [[arrays-strings|Arrays and strings →]]
