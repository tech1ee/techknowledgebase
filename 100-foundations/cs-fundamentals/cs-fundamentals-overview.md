---
title: "Computer science fundamentals: algorithms, data structures and reasoning"
created: 2025-12-29
modified: 2026-10-31
type: overview
status: published
confidence: high
tags:
  - topic/cs-fundamentals
  - type/overview
  - level/beginner
  - interview
related:
  - "[[coding-challenges]]"
  - "[[technical-interview]]"
  - "[[programming-overview]]"
reading_time: 22
difficulty: 2
primary_sources:
  - url: "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/"
    title: "MIT 6.006: Introduction to Algorithms"
    accessed: 2026-10-31
  - url: "https://algs4.cs.princeton.edu/home/"
    title: "Sedgewick and Wayne: Algorithms, fourth edition booksite"
    accessed: 2026-10-31
  - url: "https://www.cs.dartmouth.edu/~thc/"
    title: "Thomas Cormen: CLRS authors, fourth edition and errata"
    accessed: 2026-10-31
---

# Computer science fundamentals: algorithms, data structures and reasoning

An algorithm turns a stated problem into a sequence of steps; a data structure organizes information so that those steps are practical. Learning them together means asking three connected questions: what result is required, why does the procedure produce it, and how do its resource needs change with the workload? Recognizing an interview pattern can help, but it cannot replace the problem's assumptions or a correctness argument.

This directory contains **63 Markdown notes**, including this map, programming explanations, complexity analysis, structures, algorithms, practice patterns and study guidance. The separate [[cs-foundations-overview]] covers the now-reviewed runtime route: memory, compilation, CPU behavior, concurrency, types, interoperability and graphics mathematics. Here we build the reasoning needed to select and analyze algorithms. Linked chapters have individual review status; this map does not certify all their code or claims.

## Start from the program you can explain

If you are new to code, begin with [[code-explained-from-zero]] and learn to trace variables, conditions, loops, function calls and collection access on a small input. Write down the state after each step before running it. Reading a loop and predicting its result is a prerequisite for analyzing its complexity; a list of asymptotic names cannot supply that ability.

Then use [[problem-solving-framework]] to turn an informal request into an input/output contract. Specify empty input, duplicates, ordering, mutation, invalid values and the meaning of indices. Write a straightforward solution first, even if it is expensive, because it can serve as an independently understandable reference for later optimization. [[big-o-complexity]] develops cost analysis, while [[code-explained-advanced]] connects more involved implementations to the earlier mechanics.

A useful learning milestone is observable: you can state a loop invariant, trace an adverse input, explain why the loop terminates and derive the result at exit. A fixed number of weeks or completed problems does not establish that skill. Interview readiness, competitive-programming speed and production engineering overlap, but they are different goals with different evidence.

```mermaid
flowchart TB
  Code["Trace values, control flow and functions"] --> Contract["State a contract and build a reference solution"]
  Contract --> Cost["Count work under a declared input and cost model"]
  Contract --> Linear["Arrays, strings, maps, stacks and queues"]
  Linear --> Search["Search, sorting and sequence invariants"]
  Linear --> Graph["Trees, graphs and traversal"]
  Linear --> Rec["Recursive subproblems and explicit state"]
  Cost --> Search
  Cost --> Graph
  Cost --> Rec
  Rec --> Choices["Divide-and-conquer, backtracking and dynamic programming"]
  Search --> Advanced["Specialized structures, proofs and workload tradeoffs"]
  Graph --> Advanced
  Choices --> Advanced
```

The arrows describe useful dependencies rather than one rigid schedule. An iterative breadth-first traversal needs a queue and a visited-state invariant, not mandatory mastery of recursive DFS. Dynamic programming can be expressed through memoized recursion or an iterative dependency order. Return to earlier concepts when a new problem exposes a gap instead of collecting templates without their preconditions.

## Follow one problem through the tradeoffs

Suppose a sequence holds daily integer counts, and clients ask for the total in a half-open interval `[left,right)`. The left endpoint is included and the right endpoint excluded, so an empty range has equal endpoints. For `[3,1,4,1,5]`, the queries `[0,5)`, `[1,4)` and `[2,2)` return `14`, `6` and `0`.

The direct solution visits every value in each requested interval. For `q` full-length queries over `n` values, it performs `n*q` visits and additions in this simple model. A prefix structure instead stores `P[0]=0` and `P[i+1]=P[i]+values[i]`; then the answer is `P[right]-P[left]`. Subtracting removes exactly the shared prefix, which is the correctness argument rather than merely a recognizable formula.

The [runnable range-total example](examples/range_totals.py) counts its own arithmetic work:

```python
from range_totals import compare_queries

report = compare_queries([3, 1, 4, 1, 5], [(0, 5), (1, 4), (2, 2)])
assert report["answers"] == [14, 6, 0]
assert report["naive_value_visits_and_additions"] == 8
assert report["prefix_build_additions"] + report["prefix_query_subtractions"] == 8
print(report)
```

Run it from the examples directory. In this small workload, the counted arithmetic totals tie: eight direct additions versus five prefix-build additions and three query subtractions. This is not a runtime tie or a benchmark. For twenty full queries over one hundred values, the same model counts 2,000 direct additions versus 100 build additions and twenty subtractions. For one single-element query, scanning one value is less work than building the whole prefix array. The workload, including preprocessing, decides the useful comparison.

Under a bounded-word arithmetic model, prefix construction takes linear work, each query constant work, and the structure stores `n+1` prefix values. Python integers are arbitrary precision, so addition/subtraction cost also depends on operand size when values become large. Counts of operations, asymptotic bounds, measured latency and memory bytes are distinct quantities. This example deliberately reports visits and arithmetic rather than inventing milliseconds from Big O.

Now change the first source value from one to ten after building a prefix snapshot. The old structure still answers for the old data; it is not a live view. Updating one original value can change every later prefix total. If queries and updates are interleaved, [[fenwick-tree]] or [[segment-tree]] may offer a better tradeoff, with different operations and algebraic assumptions. [[sparse-table]] is useful for suitable static range queries, and [[persistent-structures]] explores retaining versions through structural sharing. A new requirement changes the design rather than proving the first solution was universally bad.

The [twenty named tests](examples/test_range_totals.py) cover the worked answers and counts, empty and negative-valued ranges, every interval of a small independent oracle input, a mutation counterexample, preprocessing tradeoffs and invalid endpoints. Multiple oracle intervals are one bounded test case, not additional review credit. The [map evidence record](../../900-system/_audits/dsa-map-checks-2026-10-31.json) retains the actual execution and its scope.

## Learn the operation contract before the structure's name

An abstract data type describes permitted operations and their semantics; an implementation supplies representation and resource costs. A queue promises first-in-first-out behavior, but a linked queue, ring buffer and resizable-array queue need not have the same locality, allocation or resizing behavior. A map promises key/value association, while hashing and ordered search trees supply different ordering and performance properties.

| Learning question | Chapters | What to explain before moving on |
|---|---|---|
| How are sequences represented and indexed? | [[arrays-strings]], [[linked-lists]] | Indexing, insertion/deletion, ownership or aliasing, and the representation being analyzed |
| Which element must be processed next? | [[stacks-queues]], [[heaps-priority-queues]] | LIFO, FIFO or priority order; a heap is not a fully sorted sequence |
| How do keys locate values? | [[hash-tables]], [[trees-binary]], [[trees-advanced]], [[tries]] | Hashing versus comparison or prefix structure, ordering, balancing and key costs |
| How are relationships represented? | [[graphs]], [[trees-binary]] | Directedness, edge weights, cycles, adjacency representation and visited state |
| Which range queries and updates matter? | [[fenwick-tree]], [[segment-tree]], [[sparse-table]], [[persistent-structures]] | Static versus dynamic data, supported aggregates and version semantics |

Expected constant-time hash lookup is not a worst-case guarantee independent of hashing, load factor, collision handling and key cost. A balanced search-tree lookup has a different model from an arbitrarily unbalanced binary search tree. Traversal bounds also depend on representation: adjacency-list BFS is usually analyzed in vertices and edges, whereas scanning an adjacency matrix can require quadratic work in the vertex count.

Official library documentation helps expose these distinctions. Python's `bisect` locates an insertion point with logarithmic search work, but inserting into a list shifts elements, so `insort` remains linear overall. Python's `heapq.heapify` constructs a heap in linear time; repeatedly pushing values is a different construction analysis. Use the documentation for the actual language and version, including mutability and failure behavior. [Bisect performance notes](https://docs.python.org/3/library/bisect.html), [heap construction contract](https://docs.python.org/3/library/heapq.html).

## Algorithms need a proof as well as a template

[[sorting-algorithms]] and [[searching-algorithms]] develop ordering and search invariants. Sorting may enable a faster later search or two-pointer pass, but it adds preprocessing and may discard original order. Binary search requires a monotone decision boundary in the representation being searched, not simply a problem containing a large numeric answer.

[[recursion-fundamentals]] explains call structure and termination; [[divide-and-conquer]] divides and combines subproblems; [[backtracking]] explores choices with restoration and pruning. [[dynamic-programming]] identifies state, recurrence, base cases and a valid evaluation order. Memoization is not a general cure for every recursive program: repeated states, transition costs and state count determine its effect. [[dp-optimization]] extends selected recurrences only when their additional mathematical conditions hold.

[[greedy-algorithms]] needs an exchange argument, invariant or another correctness proof for its local choice. A heuristic that works on examples is not automatically a correct greedy algorithm. [[graph-algorithms]] introduces traversal; [[shortest-paths]] develops weighted distance problems; [[minimum-spanning-tree]] solves a different objective: connect all vertices with minimum total tree weight. [[graph-advanced]] and [[network-flow]] build on explicit graph models and their proof obligations. BFS gives shortest edge-count paths in an unweighted graph, while Dijkstra's usual correctness argument requires nonnegative weights; these are preconditions, not interchangeable shortest-path recipes.

For text and discrete mathematics, continue through [[string-algorithms]], [[string-advanced]], [[number-theory]], [[combinatorics]] and [[computational-geometry]]. These chapters bring further models: text encoding and alphabet costs, integer bit lengths, modular arithmetic, geometric degeneracy and numeric predicates. A constant-time arithmetic assumption suitable for bounded indices may be inappropriate for very large integers or exact geometry.

The [MIT 6.006 course calendar](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/pages/calendar/) provides a concrete academic route through data structures, sorting, hashing, trees, heaps, traversal, weighted paths, dynamic programming and complexity. It is one coherent curriculum rather than evidence that every learner needs the same number of weeks or every interview uses the same questions.

## Patterns are compressed reasoning, with conditions attached

Use [[patterns-overview]] to organize reusable ideas after understanding their invariants. A “pattern” label is useful when it recalls why operations can be skipped or states can be combined. It is harmful when it replaces checking the assumptions of the new problem.

| Family | Local chapters | Condition or counterexample to retain |
|---|---|---|
| Sequence boundaries and positions | [[two-pointers-pattern]], [[sliding-window-pattern]], [[fast-slow-pointers-pattern]], [[cyclic-sort-pattern]] | Movement rules need an invariant; an index-placement trick may require a bounded value domain |
| Ordered decisions and one-way summaries | [[binary-search-pattern]], [[intervals-pattern]], [[monotonic-stack-pattern]] | Search decisions must be monotone; interval semantics and equal endpoints must be specified |
| Traversal and dependencies | [[dfs-bfs-patterns]], [[topological-sort-pattern]], [[union-find-pattern]] | Topological order requires a DAG; disjoint-set operations do not replace arbitrary directed reachability |
| Priority and partitioned order | [[top-k-elements-pattern]], [[k-way-merge-pattern]], [[two-heaps-pattern]] | Define tie handling, stream order and whether all items fit in memory |
| State-space reduction | [[dp-patterns]], [[meet-in-the-middle]], [[bit-manipulation]] | Derive state count and arithmetic cost; halving an exponent is still exponential |
| Specialized string processing | [[string-algorithms-advanced]] | Match the alphabet, text model and query workload to the preprocessing |

For a common variable-size sliding-window rule on sums, nonnegative inputs provide the needed monotonicity: extending cannot decrease the sum, and removing the leftmost value cannot increase it. With `[4,-3,2]` and limit three, discarding the initial four immediately can miss the valid whole interval whose sum is three. Negative values do not make every sliding-window algorithm impossible, but they invalidate that particular monotone-sum argument. Preserve the counterexample alongside the successful pattern.

Likewise, the phrase “nested loops” does not by itself establish quadratic work. Two indices that each advance at most `n` times can produce linear aggregate work even if one loop appears inside another. Conversely, constant-looking library calls may scan or copy a collection. [[big-o-complexity]] supplies the formal upper/lower/tight bounds, and [[cpu-architecture-basics]] explains why equal operation-growth classes need not have equal measured time.

## Practice toward the work you intend to do

For early practice, choose small inputs that you can exhaustively trace, write a reference solution, and compare the optimized implementation on boundary and adversarial cases. Explain the contract and invariant aloud, then change one assumption and predict whether the solution still works. A failed prediction is a useful learning target, not a reason to memorize another large list.

Interview preparation adds communication under a bounded session: [[leetcode-roadmap]] organizes practice, [[common-mistakes]] examines recurring errors, and [[mock-interview-guide]] supports rehearsing explanation and revision. [[coding-challenges]], [[technical-interview]] and [[system-design-android]] connect the material to the broader career route. Problem counts and time targets can be personal planning tools; they do not prove understanding or promise an offer. An interview practice list is a selection made by its curator, not the boundary of computer science.

Competitive programming adds contest-specific implementation, scoring and time management. Use [[competitive-programming-overview]], [[contest-strategy]], [[implementation-tips]] and [[problem-classification]] according to that goal. Production development also requires maintainability, tests, failure handling, observability and workload evidence. [[programming-overview]], [[testing-fundamentals]], [[solid-principles]] and [[design-patterns-overview]] supply those neighboring topics; algorithmic skill complements them rather than certifying them automatically.

The same reasoning reaches modern systems. Search indexes trade preprocessing and update costs against query work; caches trade storage against repeated computation; [[retrieval-and-rag-foundations]] and [[vector-databases-guide]] add approximate retrieval and semantic-quality evaluation to the search problem. A faster approximate algorithm may change recall or answer quality, so [[ai-evaluation-foundations]] supplies another objective to measure. [[cs-foundations-overview]] connects abstract operation counts to actual representation, memory, compilation and concurrency constraints.

## Choose sources by the question they answer

For a mathematical foundation, *Introduction to Algorithms* by Thomas Cormen, Charles Leiserson, Ronald Rivest and Clifford Stein develops algorithms, proofs and analysis. Cormen's [author page](https://www.cs.dartmouth.edu/~thc/) confirms the fourth edition's April 2022 publication and points to edition-specific errata; the old third-edition reference is therefore not the current edition named here. This review checked that metadata and the available author route, not the complete contents of the book.

Robert Sedgewick and Kevin Wayne's [*Algorithms*, fourth-edition booksite](https://algs4.cs.princeton.edu/home/) supplies Java implementations, exercises and a route from programming fundamentals through sorting, searching, graphs and strings. It is particularly useful when you want to inspect a concrete implementation beside its explanation. Donald Knuth's [*The Art of Computer Programming* author catalog](https://www-cs-faculty.stanford.edu/~knuth/taocp.html) offers a deeper multi-volume reference; consult the catalog for current volumes and errata rather than treating a short introductory reading list as the whole work.

The [MIT 6.006 course](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/) provides lectures, notes and problem sets in a coherent sequence. Match source depth to your current gap: a library reference explains an operation's actual contract, an implementation reveals mechanics, a textbook develops proof and analysis, and exercises test whether you can transfer the idea. Accessible source routes and checked metadata are distinct from claiming every linked book or lesson was read.

The older [[100-foundations/cs-fundamentals/_meta/learning-path|learning-path guide]] and [[100-foundations/cs-fundamentals/_meta/template-deep-dive|article template]] retain their own review status. This revised map establishes the current prerequisite route, and each linked note has independent review evidence. The beginner tutorial, problem-solving framework, complexity chapter, arrays/strings, linked lists, stacks/queues, hash tables, binary trees/BSTs, balanced trees, heaps/priority queues, tries, segment trees, Fenwick trees, sparse tables, persistent structures, recursion fundamentals, divide and conquer, sorting, searching, graph foundations, graph algorithms, shortest paths, minimum spanning trees, network flow, advanced graph search/structure, basic/advanced string algorithms, number theory, combinatorics, computational geometry, dynamic programming foundations, patterns and optimization techniques, greedy algorithms, backtracking, DFS/BFS patterns, topological ordering, union-find, bit-manipulation, meet-in-the-middle, binary-search, two-pointer, sliding-window, monotonic-stack, fast/slow-pointer, cyclic-sort, top-k, k-way-merge, two-heaps, intervals and advanced string patterns, and the advanced code walkthrough now have substantive English review and runnable checks; the pattern map, learning route and authoring reference are also reviewed, and all 63 local notes now have substantive English review. Continue with [[code-explained-from-zero]], then connect working code to [[problem-solving-framework]] and [[big-o-complexity]]. Move on when you can explain and adapt the operation, not merely recognize its name.
