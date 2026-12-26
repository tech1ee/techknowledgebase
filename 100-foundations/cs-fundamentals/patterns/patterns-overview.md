---
title: "Algorithmic Patterns: A Learning Map"
aliases:
  - "Алгоритмические паттерны: карта паттернов решения задач"
created: 2026-01-09
modified: 2026-11-01
type: overview
status: published
confidence: high
tags:
  - topic/cs-fundamentals
  - type/overview
  - level/intermediate
  - pattern
  - interview
related:
  - "[[cs-fundamentals-overview]]"
  - "[[problem-solving-framework]]"
  - "[[big-o-complexity]]"
reading_time: 16
difficulty: 3
---

# Algorithmic Patterns: A Learning Map

A pattern connects a problem's structure to a reusable argument. Two pointers become useful when moving an endpoint safely excludes candidates; a sliding window becomes useful when a maintained interval contains enough information to answer the question. Recognizing either shape is the beginning of a solution. The remaining work is to establish why the movement is safe, what state must survive, and how much work the complete implementation performs.

This directory contains **17 substantive pattern chapters**, indexed below. They connect to the separate algorithm and data-structure chapters rather than defining a universal list of patterns. Follow the learning route to build prerequisites, or use the index when you already have a concrete problem. [[problem-solving-framework]] develops the broader process: understand the task, make a plan, execute it and check the result.

## Build the prerequisites, then the argument

Start with [[code-explained-from-zero]] if variables, loops, function calls or collection updates are unfamiliar. Continue through [[arrays-strings]], [[hash-tables]] and [[big-o-complexity]] until you can distinguish an index from a value, describe which input an operation changes, and count work across nested loops. Hash lookup has expected constant cost under suitable hashing assumptions; that does not make every operation on a long string or a large integer constant time.

The first stage studies [[two-pointers-pattern]] and [[binary-search-pattern]]. Practice explaining which candidates disappear after one step. For a sorted array and a target sum, an endpoint argument can eliminate a row or column of possible pairs. Binary search instead needs a monotone boundary: an interval of false predicate results followed by true results, or the reversed convention stated explicitly. A sorted array alone does not define which boundary the caller wants.

Next study [[sliding-window-pattern]], [[fast-slow-pointers-pattern]], [[cyclic-sort-pattern]] and [[monotonic-stack-pattern]]. These chapters teach different reasons that a scan can remain linear: controlled boundary movement, a repeated-state trajectory, placements that make permanent progress, or elements that enter and leave a stack a bounded number of times. Be able to name the progress measure before treating two nested loops as quadratic or linear.

Then branch into graph exploration and ordered frontiers. [[dfs-bfs-patterns]] explains traversal state; [[topological-sort-pattern]] adds dependency readiness; [[union-find-pattern]] maintains equivalence classes under unions. In parallel, [[top-k-elements-pattern]], [[two-heaps-pattern]] and [[k-way-merge-pattern]] show how a small frontier can answer rank, median and merge questions. Their shared use of heaps does not make their retained state or memory bounds interchangeable.

The later stage combines state definitions with stronger proofs. Read [[dp-patterns]], [[intervals-pattern]], [[bit-manipulation]], [[meet-in-the-middle]] and [[string-algorithms-advanced]], returning to their linked foundations as needed. [[code-explained-advanced]] then connects complete implementations of interval and subset DP, transforms, tree decompositions, flow and exact geometry. Understanding a union-find interface can come earlier than proving its inverse-Ackermann bound; difficulty belongs to the particular contract and proof, not just the topic's name.

```mermaid
flowchart LR
  A[Collections and cost models] --> B[Elimination and scan invariants]
  B --> C[Traversal and dependency state]
  B --> D[Heap frontiers and ordering]
  C --> E[DP and structured enumeration]
  D --> E
  E --> F[Specialized indexes and complete integrations]
```

At each stage, advance when you can implement a representative solution, justify its invariant, and produce a small input that violates one of its assumptions. Revisit the technique in a different setting and explain what changes. This gives a useful assessment of understanding without assuming that everyone learns a topic in the same number of days.

## Choose from the required behavior

Begin by writing the output precisely: one witness, every witness, a count, an optimum, a boundary, or a stream of updates. These requests can have different costs on the same input. A traversal may discover all reachable vertices in linear graph work, while listing every simple path can produce factorially many paths. Likewise, a longest palindrome radius and a materialized list of every palindromic substring have different output costs.

Identify the structure that can support the answer. Ask whether order is present or can be introduced without losing original positions, whether updates occur, and whether two partial histories can share one future state. Then state the hypothesis that licenses each discarded candidate or merged state. An optimization objective suggests investigating greedy arguments or DP states; it does not prove either one applies.

```mermaid
flowchart LR
  A[Define the exact output and update model] --> B[Identify order, dependencies and repeated state]
  B --> C[Propose a maintained invariant]
  C --> D{Can a small input break the argument?}
  D -->|Yes| E[Change the model or retain more state]
  E --> C
  D -->|No counterexample found| F[Prove progress and answer preservation]
  F --> G[Count processing, storage and output costs]
```

Failing to find a counterexample is useful investigation, but a proof must still explain why every permitted input is covered. Test the implementation separately against a small independent reference, because a correct recurrence can still be coded with a wrong boundary or an overflowing intermediate value.

## The local pattern index

The following rows name representative applications and their conditions. Here, *n* is the number of processed items, *V* and *E* count graph vertices and edges, *k* is a retained rank or number of input streams, and *N* is the total number of merged output items. Costs assume constant-cost item comparisons or word operations unless the linked chapter says otherwise.

| Chapter | Structure that makes it useful | Representative cost and qualification |
|---|---|---|
| [[two-pointers-pattern]] | Ordered pair elimination, palindrome endpoints, or a justified pair of advancing indices | A sorted two-sum scan is O(n); sorting first adds its own time and may require preserving original positions. |
| [[binary-search-pattern]] | A monotone predicate or ordered boundary | O(log n) predicate calls over n candidates; include the cost of evaluating the predicate. |
| [[sliding-window-pattern]] | A contiguous interval with incrementally maintained state | Many expand/shrink scans are O(n); a valid movement rule and bounded-cost updates are required. |
| [[fast-slow-pointers-pattern]] | A deterministic successor relation with a tail and a possible cycle | Floyd cycle detection uses O(μ + λ) successor calls and O(1) retained nodes, where μ is tail length and λ is cycle length. |
| [[cyclic-sort-pattern]] | Values identify a bounded set of valid destination slots | Standard guarded placement is O(n); bounds, duplicates and the permitted mutation must be explicit. |
| [[monotonic-stack-pattern]] | An ordered frontier whose dominated candidates can be removed permanently | Next-greater-element processing is O(n), since each index is pushed and popped at most once. |
| [[dfs-bfs-patterns]] | Reachability, traversal order, or unit-edge shortest paths | Full adjacency-list traversal is O(V + E); enumerating all paths has a separate output cost. |
| [[topological-sort-pattern]] | Directed dependencies with a required prerequisite order | O(V + E) with ordinary queues or DFS; a complete order exists only for a DAG. |
| [[union-find-pattern]] | Components joined by additions, or equivalence classes built by unions | Rank/size plus path compression gives amortized O(α(n)) operations after initialization; arbitrary deletions need another model. |
| [[dp-patterns]] | A sufficient state, reusable subproblems and a valid evaluation order | Count reachable states and transitions; subset, grid, sequence and interval DP have different bounds. |
| [[top-k-elements-pattern]] | A limited rank frontier among many candidates | A size-k heap scans n items in O(n log(k + 1)) time and O(k) retained items; boundary ties can change the output size. |
| [[two-heaps-pattern]] | An ordered lower/upper partition around a median | Insert-only median maintenance takes O(log n) per insertion; deletions and lazy stale entries need their own storage analysis. |
| [[k-way-merge-pattern]] | Sorted input streams with one eligible head per live stream | A heap merge uses O(N log(k + 1)) processing and O(k) frontier storage, excluding materialized output. |
| [[intervals-pattern]] | Ordered endpoints with a stated overlap or scheduling objective | Sorting and merging n intervals takes O(n log n); already ordered inputs and other interval objectives differ. |
| [[bit-manipulation]] | Bitwise representation, parity, masks or subset encodings | One fixed-width word operation and enumeration of 2ⁿ masks are fundamentally different workloads. |
| [[meet-in-the-middle]] | A search that can be split into joinable halves | Balanced halves produce about 2^(n/2) subsets each; include enumeration, join, sorting and output costs. |
| [[string-algorithms-advanced]] | Exact sequence matching, borders, dictionary states, suffix order or palindrome symmetry | KMP/Z and Manacher have linear processing models; automaton, suffix and fingerprint guarantees depend on their representations. |

A hash map also supports counting frequencies, grouping anagrams and unsorted two-sum, even though this folder has no separate hash-pattern article. [[hash-tables]] explains collision handling, equality and ownership. Prefix sums and Kadane's maximum-subarray recurrence are developed through [[arrays-strings]] and [[dynamic-programming]]; a static prefix table needs O(n) construction before constant-time range-sum queries in the stated arithmetic model.

Tree traversal and ordered search lead to [[trees-binary]] and [[trees-advanced]]. A binary search tree operation costs O(h) for height h; logarithmic height requires a balancing guarantee. Prefix lookup belongs in [[tries]], while updateable range aggregates lead to [[segment-tree]] and [[fenwick-tree]]. These are related structures with different query and update contracts, rather than additional names for one search operation.

## Examples that separate similar choices

### A boundary is not automatically a match

Python's `bisect_left` returns an insertion boundary. For a sorted sequence, all values before that position are smaller than the target; the position itself may hold a larger value or be beyond the array. The equality check below turns the boundary into a first-occurrence search without indexing past the end.

```python
from bisect import bisect_left

values = [-3, 1, 1, 4]

def first_position(target):
    i = bisect_left(values, target)
    return i if i < len(values) and values[i] == target else None

assert first_position(1) == 1
assert first_position(2) is None
assert first_position(9) is None
```

Sorting an unsorted input could make this search applicable, but the construction cost matters for a single query. If the result must name original records, keep their identities when sorting. A hash-based lookup offers another tradeoff; choose after accounting for equality costs, memory and the number of queries.

### A contiguous answer does not guarantee a shrink rule

Consider finding the shortest subarray whose sum is at least three in `[1, -2, 3]`. Its final element alone is a valid answer, but the entire array sums to two. A rule that shrinks only after the current sum reaches three never starts shrinking and misses that answer.

For nonnegative elements, removing a prefix cannot increase the sum, which supports the familiar threshold-window proof. Negative elements remove that guarantee. The signed-input case can instead use prefix sums and a justified monotone deque, developed in [[sliding-window-pattern]]. The distinction is the movement argument, not whether the output happens to be a subarray.

### A local preference needs a global justification

With unlimited positive coin denominations `{1, 3, 4}`, choosing the largest affordable coin first produces `4 + 1 + 1` for amount six. The better answer is `3 + 3`. DP keeps the best cost for each remaining amount. Histories with the same relevant future can then share a state instead of requiring every complete sequence to be enumerated.

Run this and the next example from `100-foundations/cs-fundamentals/examples/`, where the already reviewed implementations live. Their detailed recurrences and invariants are in [[dynamic-programming]] and [[string-algorithms]].

```python
from dp_models import min_coins

answer = min_coins([1, 3, 4], 6)
assert answer is not None
assert answer.count == 2
assert answer.coins == (3, 3)
assert min_coins([4], 6) is None
```

Greedy interval scheduling has a different argument: choosing the earliest finishing compatible interval leaves room for the remaining intervals when maximizing their count. Changing the objective to total weight changes the problem. [[greedy-algorithms]] develops exchange arguments, while [[intervals-pattern]] connects weighted scheduling to a DP predecessor state.

### The sequence representation changes the problem

A substring is contiguous; a subsequence may skip positions. Exact occurrence reporting, longest common subsequence and semantic similarity therefore require different specifications. Even within exact matching, overlapping answers matter: the three occurrences below begin at positions zero, one and two.

```python
from string_models import kmp_search

assert kmp_search("aaaaa", "aaa").positions == (0, 1, 2)
assert kmp_search("a$", "a").positions == (0,)
assert kmp_search("abc", "z").positions == ()
```

These Python positions count Unicode code points; byte offsets and UTF-16 positions can differ. User-perceived characters can contain several code points.

[[string-algorithms-advanced]] connects KMP and Z to border reuse, Aho–Corasick to multi-pattern state, suffix arrays and LCP to substring order, and Manacher to palindrome radii. A rolling hash is a fingerprint that can collide; verifying candidate equality makes a different guarantee from trusting the fingerprint. Suffix construction bounds also depend on the builder: sorting comparison keys at each doubling round differs from radix sorting integer ranks.

## Graph questions need their own distinctions

BFS minimizes the number of edges in an unweighted graph, or path cost when every edge has the same positive cost. Suppose a direct edge costs ten, while a two-edge route costs one plus one. The fewest-edge route is then more expensive. [[shortest-paths]] explains nonnegative weighted shortest paths, zero–one edges and the consequences of negative weights.

DFS can find a path, detect suitable cycle conditions and support traversal-based constructions, but enumerating every simple path requires additional backtracking state and output work. Union-find can report whether two vertices belong to the same accumulated component without retaining a route between them. Directed reachability, weak connectivity and strongly connected components also ask different questions about direction.

Topological sorting repeatedly processes vertices whose prerequisites are satisfied, or uses a valid DFS ordering. It produces a dependency order for a DAG; it does not by itself optimize duration, reward or latency. Requiring the lexicographically smallest available next vertex adds a priority policy and its associated heap cost.

```mermaid
flowchart TD
  A[Graph question] --> B[Reachability: traversal]
  A --> C[Unit-edge distance: BFS]
  A --> D[Weighted distance: inspect weights]
  A --> E[Dependency order: check for cycles]
  A --> F[Components under unions: disjoint sets]
```

## Compose techniques and assess understanding

A real solution may use several techniques with separate responsibilities. Merging sorted event streams can establish global order; a following interval scan can combine overlaps under a stated endpoint convention. The heap maintains the next eligible event, while the scan maintains the current union interval. Explain both invariants and include retained frontier, unfinished interval and output storage in the total analysis.

[[backtracking]] covers combinations, permutations and constraint search. [[divide-and-conquer]] covers recursive decomposition and combination; a heap-based k-way merge need not use that recursion. [[dp-patterns]] connects 0/1 and unbounded knapsack, LCS/LIS, grid states, interval states and memoization to their individual dependencies. A shared name such as “optimization” cannot replace the state definition or recurrence.

For self-assessment, take one solved problem and change a single condition: permit negative values, retain duplicate identities, require every witness, add deletions, or change the objective to a weighted score. Explain exactly which proof or resource bound survives. Then use the chapter's runnable models to compare a small case with an independent reference before attempting a larger input.

Keep a brief explanation beside each exercise: the input and output contract, the invariant, a reason for progress, a counterexample to a tempting alternative, and the total cost. Once you can reconstruct that explanation without copying, move between related chapters and attempt a new application. [[100-foundations/cs-fundamentals/_meta/learning-path]] offers the wider route; [[coding-challenges]] and [[competitive-programming-overview]] connect the material to interview and contest practice.

Practice bookmarks: [LeetCode Explore](https://leetcode.com/explore/), [NeetCode](https://neetcode.io/), [Grokking the Coding Interview](https://designgurus.org/course/grokking-the-coding-interview) and [Codeforces](https://codeforces.com/). The technical explanations and executable references are in the linked local chapters; the bookmarks carry no assumed coverage percentages or fixed difficulty rankings. Python's [bisect documentation](https://docs.python.org/3/library/bisect.html) specifies the insertion-boundary behavior used above.

[[cs-fundamentals-overview|← CS Fundamentals]] · [[two-pointers-pattern|Begin with Two Pointers →]]
