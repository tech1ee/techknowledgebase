---
title: "Problem Classification: From Requirements to a Justified Algorithm"
created: 2026-02-09
modified: 2026-11-01
sources_checked: 2026-11-01
type: reference
status: published
tags:
  - topic/cs-fundamentals
  - type/reference
  - level/intermediate
related:
  - "[[competitive-programming-overview]]"
  - "[[contest-strategy]]"
  - "[[patterns-overview]]"
prerequisites:
  - "[[big-o-complexity]]"
  - "[[arrays-strings]]"
  - "[[dynamic-programming]]"
reading_time: 30
difficulty: 5
---

# Problem Classification: From Requirements to a Justified Algorithm

Suppose an array has 100,000 values and there are 100,000 range queries. That information does not yet choose a segment tree because static sums, static minima, point updates and range assignments are different workloads, even when exactly the same pair of size bounds appears in every version of the statement. Classification becomes useful when it identifies those differences and turns a familiar technique into a hypothesis you can justify.

The goal is to connect the output contract, legal operations, input structure and resource model. Begin with the selection questions and counterexamples below. The later Kotlin examples assume comfort with [[dynamic-programming]] and binary-search invariants; they show why related labels can describe very different state spaces. [[competitive-programming-overview]] supplies the contest context, while [[patterns-overview]] connects individual techniques to their prerequisites.

## Ask what must remain true

First identify the requested object. Returning one solution, counting solutions, reporting every solution and minimizing a cost require different information. Two equal values at distinct positions may represent different choices in a counting task, while a unique-value output may intentionally combine them. An all-pairs distance matrix has different output requirements from a list of every shortest path. The latter can be very large.

Next identify operations and assumptions: whether values change, whether input order matters, whether edges are directed or weighted, and which numeric or text units are used. A grid can encode a DAG of right/down moves, an unweighted four-neighbor graph or a weighted state space. Its rectangular storage does not decide which interpretation is correct.

| Question | Why it changes the candidate method |
|---|---|
| What is the output and its possible size? | A count may fit one integer while explicit enumeration needs exponential output |
| Which operations occur, and in what order? | Static preprocessing, online queries and offline reordering expose different opportunities |
| What structure is guaranteed? | Sorted order, acyclicity, nonnegative weights and independence support specific proofs |
| What information does a state retain? | A scalar optimum may be insufficient for reconstructing an actual witness |
| Which parameters bound work and storage? | Item count, edge count, value magnitude, output length and test aggregation can dominate separately |
| What would falsify the proposed invariant? | A small counterexample can reject a keyword-based guess before implementation |

A keyword suggests a question, not a verdict. “Minimum” can lead to greedy reasoning, DP, shortest paths, a flow formulation or a direct formula. “Permutation” might request one construction rather than every ordering. If an approach seems plausible, state the property that makes it work and try to break that property on a small legal example.

## Use numeric bounds as a cost model

Separate input cardinality from numeric magnitude. A number near 10¹⁸ has a binary encoding of about sixty bits and is not necessarily an array with 10¹⁸ entries, whereas a list of a million items must be read even when every item is a tiny integer. A bound on the sum of sizes across test cases can matter more than the largest single case.

The following counts describe algorithm shapes, not promised completion times:

| Candidate computation | Concrete model | What remains to count |
|---|---|---|
| Enumerate permutations of ten positions | 10! = 3,628,800 orderings | Work per ordering, pruning and output |
| Enumerate subsets of twenty positions | 2²⁰ = 1,048,576 subsets | Work needed to obtain or update each subset's property |
| Examine twenty choices per subset | 20 × 2²⁰ = 20,971,520 visits | The actual transition, arithmetic and storage representation |
| Store twenty `Long` states per subset | 20 × 2²⁰ × 8 bytes = 160 MiB of payload | Input, runtime overhead, other live storage and allocation feasibility |
| Split forty positions into equal halves | Two lists of 2²⁰ subset sums | How the lists are joined, rather than their full cross-product |

There is no universal table proving that n ≤ 20 means bitmask DP or n ≤ 10⁵ requires exactly O(n log n). Several algorithms may fit, and the meaning of an “operation” changes with allocation, hashing, arithmetic width and memory access. Use [[big-o-complexity]] to bound the proposed method, then validate it in the actual execution environment rather than converting a guessed operations-per-second rate into a theorem.

Output creates its own lower bound. A request for every index subset can require Θ(2ⁿ) reported objects even when a related existence query has a compact answer. The same distinction explains why an efficient substring matcher must charge for reporting all matches, rather than claiming runtime solely from text length.

## Select a structure from the operations and algebra

For static sums, a prefix array gives constant-time range subtraction after linear preprocessing. For static minimum, an ordinary sparse table can combine two overlapping blocks because repeating an element does not change a minimum. Adding the same overlapping blocks would count shared elements twice; associativity alone does not make that particular constant-time query correct.

For `[1,2,3]`, the overlapping blocks `[1,2]` and `[2,3]` have sums three and five. Their sum is eight rather than the desired six. Their minimum values can be combined safely. The [sparse-table reference](https://cp-algorithms.com/data_structures/sparse-table.html) makes this idempotence requirement explicit and distinguishes related structures that support other associative queries.

| Workload | Candidate | Important condition or alternative |
|---|---|---|
| Static range sums | Prefix sums | The prefix array represents a snapshot; subtraction needs the appropriate inverse operation |
| Static idempotent range aggregate | Ordinary sparse table | Its overlapping-block query relies on idempotence, not only associativity |
| Point additions and prefix/range sums | Fenwick tree | The standard sum variant supports those updates; specialized variants have additional restrictions |
| Point assignments and an associative aggregate | Segment tree | Preserve order and define an identity when empty ranges are allowed |
| Range updates and range aggregates | A compatible lazy segment tree | Update composition and its action on the stored aggregate must be defined |
| Only unions and connectivity questions | Standard DSU | It merges components; arbitrary edge deletion needs additional machinery |

Adding x to every value in a segment changes its sum by x times its length. This is why a lazy update needs more than the name of an associative operation. Likewise, some Fenwick variants support restricted minimum queries, so “Fenwick can only sum” is too broad; the useful question is whether the required operation contract matches the particular variant.

```mermaid
flowchart LR
  A["Specify range operations"] --> B{"Values change?"}
  B -->|No| C{"Which aggregate?"}
  C -->|Sum| D["Prefix snapshot"]
  C -->|Idempotent minimum| E["Ordinary sparse table"]
  B -->|Yes| F["Specify update and aggregate algebra"]
  F --> G["Choose a compatible Fenwick or segment-tree variant"]
```

Use [[fenwick-tree]], [[segment-tree]] and [[sparse-table]] for their complete invariants and implementations. A smallest constant factor is not worth selecting an operation the structure cannot perform.

## Classify a graph by the question and edge model

“Cities and roads” identifies a possible graph representation, not an objective. Reachability, connected components, a minimum spanning tree and a shortest route optimize or report different objects. Directed graphs also distinguish weak connectivity from strongly connected components; ordinary DSU does not preserve directed reachability.

| Requested distance problem | Candidate and scope |
|---|---|
| Fewest edges from a source | BFS for an unweighted graph |
| Edge weights restricted to zero and one | 0–1 BFS with its specialized distance-order invariant |
| Nonnegative edge weights, including zero | Dijkstra with an implementation-appropriate cost bound |
| A DAG, including negative edges | Relax in topological order |
| General negative edges | Bellman–Ford, with reachable negative-cycle handling |
| All-pairs distances on a suitable small/dense graph | Floyd–Warshall, with unreachable and negative-cycle semantics |
| Many sources in a nonnegative sparse graph | Repeated Dijkstra may be a useful alternative; count all source runs |

BFS minimizes edge count, so it can prefer a direct edge of cost ten over a two-edge route of costs one and one. That is not a minimum-weight solution. [Dijkstra's nonnegative-weight precondition](https://cp-algorithms.com/graph/dijkstra.html), [0–1 BFS's restricted weights](https://cp-algorithms.com/graph/01_bfs.html) and [Bellman–Ford's negative-cycle treatment](https://cp-algorithms.com/graph/bellman_ford.html) are substantive selection criteria, rather than interchangeable names for a graph loop.

Do not turn every shortest-path problem into a DAG by sorting vertices by distance. Two zero-cost opposite edges form a cycle while both vertices have the same shortest distance. Dijkstra can still compute those distances, but the original graph has no topological ordering. A DP representation can introduce a different acyclic state space; that is a separate construction to prove.

A negative cycle matters to a source–target distance when it is reachable from the source and can lead onward to the target; walk cost can then be made arbitrarily negative. Unrelated negative cycles do not automatically invalidate every pair. The [Floyd–Warshall discussion](https://cp-algorithms.com/graph/all-pair-shortest-path-floyd-warshall.html) separates those affected pairs. See [[shortest-paths]] for finite, unreachable and unbounded results and for the difference between a distance and a reconstructed path.

Even identifying a tree needs a structural guarantee: four vertices with a triangle and one isolated vertex have n − 1 edges but are not a tree. For an undirected simple graph, connectivity together with that edge count supplies the missing condition. A directed dependency problem instead needs its own direction and cycle analysis. Use [[graph-algorithms]], [[minimum-spanning-tree]], [[graph-advanced]] and [[network-flow]] to distinguish traversal, SCC, bridges, ancestry, spanning cost and flow/matching objectives.

## Keep the full family map without treating tags as laws

The original categories remain useful as an index. Their boundaries overlap because one solution can combine a representation, an algorithm and a proof technique. Tag counts without a dated dataset, task-letter difficulty tables and a promise that a fixed rule works in ninety percent of problems do not supply additional reasoning.

| Family | What to investigate | An assumption or distinction to test |
|---|---|---|
| Ad hoc and implementation | Model the specified process, transformations or invariants | “No standard template” does not remove the need for a proof and careful parsing |
| Greedy | An exchange, dominance or coverage argument | A local choice must preserve an optimum; absence of repeated subproblems is not the definition |
| Dynamic programming | Sufficient states, transitions, evaluation order and reconstruction | DP can count or decide, not only optimize; total transitions matter as well as states |
| Graphs | Traversal, paths, components, trees, flows and matching | Objective, direction, weights and reachable cycles determine the method |
| Strings | Exact matching, indexing, palindromes and string DP | Substrings are contiguous, subsequences need not be; text units and output count matter |
| Number theory | GCD, factors, primes and modular structure | Numeric magnitude and bit length differ; an inverse exists only under its required conditions |
| Combinatorics | Count or construct with clear multiplicity | “Number of ways” does not decide between a formula, DP and enumeration |
| Data structures | Match updates, queries and aggregate laws | Static/dynamic, online/offline and ordered/unordered operations differ |
| Geometry | Orientation, distances, intersections and ordered sweeps | Coordinate compression does not preserve physical lengths; exact predicates and degeneracies matter |
| Games and construction | Legal moves, terminal states, invariants or a witness | A winner question is not automatically Nim, and producing one object differs from enumerating all objects |

For DP, distinguish sequence, interval, knapsack, subset, digit, tree and DAG states by the information needed for future decisions. A digit state might retain a prefix restriction and a residue; a tree state may need more than one value to describe a boundary choice. Convex-hull, divide-and-conquer and subset-transform optimizations have additional recurrence conditions, so a large state count is not permission to apply them blindly. [[dynamic-programming]], [[dp-patterns]] and [[dp-optimization]] develop those obligations.

For strings, KMP and the Z-function support exact matching, while Rabin–Karp needs a collision policy. Multiple-pattern search suggests Aho–Corasick; suffix arrays and suffix automata support different indexing questions, and Manacher addresses palindrome radii. LCS, edit distance and distinct-subsequence counting introduce DP over different state/output definitions. A trie by itself does not answer every substring query. Continue through [[string-algorithms]] and [[string-advanced]] after deciding what must be matched or reported.

For arithmetic, separate sieving many values, factoring one value, primality testing and modular computation. Trial division, binary exponentiation, a modular inverse, the Chinese Remainder Theorem, binomial coefficients and Lucas-style decompositions have different costs and domain assumptions. A Miller–Rabin implementation must state its base-selection and numeric-range guarantee. [[number-theory]] and [[combinatorics]] provide the appropriate route rather than a universal formula for every input near 10¹⁸.

Advanced tree or graph queries may justify LCA/binary lifting, heavy-light or centroid decomposition, persistent structures, dynamic trees, or a flow model. Geometry can combine sorting and a sweep; game sums require the independence and play assumptions behind their algebra. Treat these as directions for a specific unresolved requirement, not a checklist that every advanced problem must contain.

## Worked combination: LIS is DP with an ordered summary

For the strictly increasing subsequence length, a quadratic reference can consider every earlier element as a possible predecessor. The faster summary retains, for each achievable length, the smallest possible final value among subsequences in the processed prefix. A smaller ending value is at least as easy to extend, so larger endings of the same length can be discarded for a length-only query.

These minimum tails remain strictly ordered. For a new value x, replace the first tail at least x, or append x if none exists. The preceding tail, when present, is smaller than x and represents a real subsequence that can be extended; replacing a larger ending preserves future options. The summary is a DP state reduction, while binary search locates the single state that changes.

```kotlin
fun lisLength(values: IntArray): Int {
    val tails = ArrayList<Int>()
    for (value in values) {
        val found = tails.binarySearch(value)
        val position = if (found < 0) -found - 1 else found
        if (position == tails.size) tails.add(value) else tails[position] = value
    }
    return tails.size
}
```

[Kotlin's `binarySearch` contract](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/binary-search.html) returns an index when present and `−insertionPoint − 1` otherwise. The tails are strictly ordered, so equality identifies a unique position. On `[2,2,2]`, each later value replaces the same tail and the strict length remains one. A nondecreasing subsequence allows equal values to extend; its update must find the first tail strictly greater than x instead.

```mermaid
flowchart LR
  A["Read 2: tails [2]"] --> B["Read 3: tails [2,3]"]
  B --> C["Read 1: tails [1,3]"]
  C --> D["Length 2; tails are not the witness"]
```

The final `[1,3]` in that trace is not a subsequence of `[2,3,1]`; the actual length-two witness is `[2,3]`. Returning a witness requires predecessor/position information rather than interpreting the summary as a path. With n values and final length L, the length-only implementation uses O(n log(L + 1)) time and O(L) additional space. The [LIS reference](https://cp-algorithms.com/dynamic_programming/longest_increasing_subsequence.html) explains the minimum-tail invariant and reconstruction as distinct requirements.

## Worked combination: subset DP makes a tour state acyclic

Consider the minimum Hamiltonian tour of a complete directed cost matrix. The tour starts at vertex zero and visits every other vertex exactly once before returning. Costs may be negative `Int` values: the number of visits is constrained, so repeatedly traversing a negative cycle is not allowed. Missing edges are outside this example's contract; `Int.MAX_VALUE` remains a valid finite edge cost.

Use `dp[mask,last]` for the cheapest path from zero that visits exactly the mask and ends at last. The initial reachable state is `dp[1,0] = 0`. A transition appends one unvisited vertex, and the final calculation adds the return edge. Cardinality increases on every DP transition, so this state graph is acyclic even when the original city graph has cycles and negative edges.

```mermaid
flowchart LR
  A["Visited {0}; last 0"] --> B["Visited {0,1}; last 1"]
  A --> C["Visited {0,2}; last 2"]
  B --> D["Visited {0,1,2}; last 2"]
  C --> E["Visited {0,1,2}; last 1"]
  D --> F["Add return edge only after full mask"]
  E --> F
```

```kotlin
fun minimumTour(cost: Array<IntArray>): Long {
    val n = cost.size
    require(n <= 16 && cost.all { it.size == n })
    if (n <= 1) return 0L
    val states = 1 shl n
    val unreachable = Long.MAX_VALUE
    val dp = LongArray(states * n) { unreachable }
    dp[n] = 0L // Mask 1 contains only the starting vertex 0.
    for (mask in 1 until states) {
        if (mask and 1 == 0) continue
        for (last in 0 until n) {
            if (mask and (1 shl last) == 0) continue
            val current = dp[mask * n + last]
            if (current == unreachable) continue
            for (next in 1 until n) {
                if (mask and (1 shl next) != 0) continue
                val newMask = mask or (1 shl next)
                val index = newMask * n + next
                val candidate = current + cost[last][next].toLong()
                dp[index] = minOf(dp[index], candidate)
            }
        }
    }
    val full = (states - 1) * n
    return (1 until n).minOf { dp[full + it] + cost[it][0].toLong() }
}
```

The explicit teaching limit is sixteen vertices, not a claim that sixteen is a mathematical tractability boundary. The matrix must be square; empty and one-vertex inputs return zero under an empty-tour convention that does not use a self-edge. Finite path sums fit in `Long` because at most sixteen `Int` edge costs are combined. An unreachable state is distinct from a legal large cost and is skipped before addition.

That distinction repairs a concrete error in the original function. With two opposite edges costing 600,000,000 each, the exact tour is 1,200,000,000, yet the old finite `Int.MAX_VALUE / 2` sentinel won as an apparent answer of 1,073,741,823. This failure occurs even though the true answer fits in `Int`. Two maximum `Int` edges also exposed arithmetic wraparound; widening the return value after such a computation would not recover the lost value.

The implementation allocates n2ⁿ `Long` entries, so it has O(n2ⁿ) memory and O(n²2ⁿ) time bounds. At n = 16 the DP payload alone is 8 MiB; input, runtime and other storage add to it. A formula that counts only 2ⁿ masks would omit the endpoint dimension and possible next-vertex transitions. The same state-design question appears in subset scheduling and constrained visit problems.

## Worked combination: meet in the middle needs an efficient join

To count index subsets with a target sum, a direct reference can enumerate every subset. Splitting the positions into two halves creates two smaller sum lists, but pairing every left sum with every right sum would still examine 2ⁿ combinations, so the split alone supplies no asymptotic improvement.

Instead, sort one list and search its equal range for `target − leftSum`. Every full subset decomposes uniquely into one left and one right subset; counting matching partners for each left subset therefore counts each full index subset once. Keep repeated sums because different index choices can have the same value. Deduplicating the sum lists would change the answer.

```kotlin
fun countTargetSubsets(values: IntArray, target: Long): Long {
    require(values.size <= 40)
    var minimum = 0L
    var maximum = 0L
    for (value in values) {
        if (value < 0) minimum += value.toLong() else maximum += value.toLong()
    }
    if (target < minimum || target > maximum) return 0L
    fun sums(offset: Int, size: Int): LongArray {
        val result = LongArray(1 shl size)
        for (mask in 1 until result.size) {
            val bit = Integer.numberOfTrailingZeros(mask)
            result[mask] = result[mask and (mask - 1)] + values[offset + bit].toLong()
        }
        return result
    }
    val middle = values.size / 2
    val left = sums(0, middle)
    val right = sums(middle, values.size - middle)
    right.sort()
    fun bound(value: Long, afterEqual: Boolean): Int {
        var low = 0
        var high = right.size
        while (low < high) {
            val mid = low + (high - low) / 2
            if (right[mid] < value || (afterEqual && right[mid] == value)) low = mid + 1
            else high = mid
        }
        return low
    }
    var count = 0L
    for (sum in left) {
        val complement = target - sum
        count += (bound(complement, true) - bound(complement, false)).toLong()
    }
    return count
}
```

This implementation accepts at most forty signed `Int` values and a `Long` target. It counts the empty subset when the target is zero. A preliminary attainable-range bound rejects impossible extreme targets before complement subtraction; with this input-size/type contract, the remaining sums and differences fit in `Long`, as does the maximum count of 2⁴⁰ subsets. The cap also keeps the half-mask shifts and array sizes within their intended representation.

For `[1,2,3,2]` and target five, the two half-sum lists expose three index-subset matches. This agrees with the [CSES Meet in the Middle example](https://cses.fi/problemset/task/1628), whose published constraints are narrower: nonempty input and positive bounded values/target. Our signed and empty cases are explicit extensions, not claims about that judge's input domain.

```mermaid
flowchart LR
  A["Split positions: [1,2] and [3,2]"] --> B["Left sums: 0,1,2,3"]
  A --> C["Sorted right sums: 0,2,3,5"]
  B --> D["Search equal range for 5 minus each left sum"]
  C --> D
  D --> E["Partner counts: 1,0,1,1; total 3"]
```

Let m be approximately 2^(n/2) half subsets. Generation uses O(m) work per half; sorting and repeated binary searches give O(m log m) time, while the stored lists require O(m) memory. For odd n, use the larger half's size in the bound. Each sum reuses the subset obtained by removing its lowest set bit, so generation does not need an additional scan of all selected positions.

The forty-zero case has 2⁴⁰ matching subsets for target zero, even though every sum value is identical. That is both a multiplicity example and a check that the result type must be wider than `Int`. See [[meet-in-the-middle]] for other joins, dominance reductions and cases where discarded information would change the requested output.

## Run and compare the examples

The complete [Kotlin companion](../examples/ClassificationStudy.kt) includes these functions and this entry point:

```kotlin
fun main() {
    check(lisLength(intArrayOf(2, 2, 2)) == 1)
    check(lisLength(intArrayOf(2, 3, 1)) == 2)
    check(minimumTour(arrayOf(intArrayOf(0, 600_000_000), intArrayOf(600_000_000, 0))) == 1_200_000_000L)
    check(minimumTour(emptyArray()) == 0L)
    check(countTargetSubsets(intArrayOf(1, 2, 3, 2), 5L) == 3L)
    check(countTargetSubsets(intArrayOf(), 0L) == 1L)
    println("Six classification examples passed")
}
```

The local [verification companion](../examples/check_classification_study.py) compares actual JVM results with independently enumerated subsequences, visit-order permutations and index subsets on bounded inputs. It checks signed/extreme costs, duplicate multiplicity, declared resource limits and the actual published entry point. Those checks support the stated examples and contracts; they do not establish a runtime guarantee for an arbitrary judge or prove a complexity-theory lower bound.

## Distinguish problem complexity from an algorithm's bound

P and NP concern families of decision problems and their encoded input size, not a small table of contest categories. NP-completeness of a general decision problem does not prove that every exact algorithm needs precisely 2ⁿ steps. The [P versus NP question remains open](https://www.claymath.org/millennium/p-vs-np/), and a known exponential algorithm is an upper bound for that algorithm, not automatically a matching lower bound for the problem.

The threshold decision version of a minimum-tour task asks whether a tour of cost at most a given bound exists, so it has a yes-or-no answer and a proposed tour that can be checked efficiently; the optimization version asks for the best attainable cost. The exact subset DP above exploits a particular state space and an explicit small resource cap. Its successful execution does not resolve the unrestricted theoretical question, just as a large integer in a statement does not force an exponential algorithm.

## Turn classification into a learning plan

When the type is unclear, construct a small correct reference, inspect where it repeats work, and identify a property that could remove that work. Test a candidate against examples designed to violate its assumptions. For coins of sizes four, three and one, greedy change for six takes three coins while two threes suffice; the phrase “minimum coin count” cannot supply the missing greedy proof.

A useful progression starts with parsing, simulation, sorting, basic arithmetic and prefix reasoning. Continue through search, stacks, graph traversal, sufficient DP states and simple data structures. Add advanced strings, flows, geometry, richer DP optimizations, decompositions and persistent structures as particular requirements demand them. A successful milestone is an explanation and implementation that survive a meaningful change, not crossing a fixed rating boundary assigned to a topic.

For each solved task, record the decisive assumption, the state it justified, a rejected alternative and the evidence from validation. This makes later recognition more precise than memorizing “minimum means DP” or “range means segment tree.” [[contest-strategy]] can then use a realistic estimate of proof and implementation work when choosing the next task in a round, while [[implementation-tips]] develops the testing and representation checks that turn the argument into code.

[CSES](https://cses.fi/problemset/), [USACO Guide](https://usaco.guide/) and [CP-Algorithms](https://cp-algorithms.com/) provide complementary problem, teaching and reference routes. Tags and third-party ladders can help find practice, but their live counts and difficulty assignments are not timeless facts. Antti Laaksonen's [book page](https://cses.fi/book.html) distinguishes the free handbook from the printed guide, and [Cormen's author page](https://www.cs.dartmouth.edu/~thc/) identifies the fourth-edition CLRS route and errata.

For historical context, Michael Held and Richard M. Karp's [1962 sequencing paper](https://doi.org/10.1137/0110015) is a primary research reference for dynamic-programming formulations. Garey and Johnson's [*Computers and Intractability*](https://openlibrary.org/isbn/9780716710455) is a classic source on reductions and NP-completeness. These are further-reading directions; identifying a publication is different from reading its complete argument or using its title to justify an unsupported lower bound.

## Questions that reveal a missing condition

> [!question]- A graph has n − 1 edges. Which additional information is needed before selecting tree DP?
> Establish the intended undirected tree structure, including connectivity; the edge count alone admits a disconnected cyclic example. Then choose a root and a state whose boundary information is sufficient for the requested result.

> [!question]- A sparse table combines two overlapping blocks. Why can that answer a minimum query but not the same sum query?
> The overlap can repeat elements. Minimum is unchanged by repetition, while sum counts those contributions again; choose a query decomposition or structure with the required algebra.

> [!question]- Does a cycle in the input graph prevent the tour example from using DP?
> No. Its state includes the visited subset, and every transition increases that subset. Acyclicity belongs to the constructed state dependency graph, not necessarily to the input representation.

> [!question]- Would keeping only distinct half sums preserve the subset count?
> No. Equal sums can represent different index choices. The equal-range lookup deliberately counts their multiplicities, and the requested output determines whether that information may be discarded.
