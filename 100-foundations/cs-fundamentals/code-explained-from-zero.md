---
title: "Code explained from zero: Kotlin, algorithms and data structures"
created: 2026-02-09
modified: 2026-10-31
type: tutorial
status: published
tags:
  - topic/cs-fundamentals
  - type/tutorial
  - level/beginner
related:
  - "[[code-explained-advanced]]"
  - "[[arrays-strings]]"
  - "[[recursion-fundamentals]]"
reading_time: 65
difficulty: 2
primary_sources:
  - url: "https://kotlinlang.org/docs/basic-syntax.html"
    title: "Kotlin basic syntax and language references"
    accessed: 2026-10-31
  - url: "https://kotlinlang.org/docs/numbers.html"
    title: "Kotlin numbers and overflow"
    accessed: 2026-10-31
  - url: "https://algs4.cs.princeton.edu/41graph/BreadthFirstPaths.java.html"
    title: "Sedgewick and Wayne: breadth-first paths implementation"
    accessed: 2026-10-31
---

# Code explained from zero

A program changes state according to rules. To understand one, follow the values, identify which statement runs next, and connect that step to the result the program promises. Syntax matters because it expresses those rules; memorizing a long list of algorithms without tracing their state does not supply the same understanding.

This tutorial starts with Kotlin variables, arrays, control flow and functions, then develops search, sorting, containers, recursion, dynamic programming, graphs and range structures. The later sections are a return route, not prerequisites for writing your first loop. Work through the early traces until you can predict them, then revisit the advanced examples after their linked chapters. [[cs-fundamentals-overview]] supplies the broader dependency map.

The [complete algorithm module](examples/FromZeroAlgorithms.kt) retains runnable implementations of all these topics, with a separate [verification program](examples/FromZeroChecks.kt). Examples target **Kotlin/JVM**: the recorded compiler is 2.4.21 and the runtime is Java 17. The code uses JVM APIs such as `PriorityQueue` and checked arithmetic where stated; copying it into a Native, JS or Android project requires that target's own build and API checks. The [runner](examples/check_from_zero.py) and [dated record](../../900-system/_audits/from-zero-checks-2026-10-31.json) make the actual execution reproducible.

## Read a small program before reading an algorithm

A Kotlin console program begins at `fun main()`. Braces group statements; parentheses contain arguments or a condition; `//` begins a comment. Comments explain intent but do not change execution. The following is a complete independent program:

```kotlin
fun main() {
    val name: String = "Alice"
    var visits: Int = 2
    visits = visits + 1
    val counts = intArrayOf(3, 1, 4)
    counts[0] = 5
    println("$name has $visits visits; first count = ${counts[0]}")
    check(visits == 3 && counts[0] == 5)
}
```

`val name` declares a binding that cannot later be reassigned; `: String` states its type; `=` supplies its initial value. Kotlin can often infer a type, so `val name = "Alice"` is equivalent here. `var visits` permits assignment of another `Int`. The right side of `visits = visits + 1` is evaluated using the old value two, then the result three replaces it. `==` compares values; it does not assign them.

The `val counts` binding still points to the same array after `counts[0] = 5`. Its elements are mutable even though the binding is fixed. Thus `val` does not mean that an entire reachable object graph is immutable. A `List<T>` interface is read-only through that reference, but a separate mutable alias can still change the underlying collection. [Basic syntax](https://kotlinlang.org/docs/basic-syntax.html), [array mutability](https://kotlinlang.org/docs/arrays.html), [collection interfaces](https://kotlinlang.org/docs/collections-overview.html).

The string uses `$name` to insert a simple value and `${counts[0]}` to insert an expression. `println` displays text and ends the output line. `check(condition)` throws if a demonstration's expected result is false, so a mistaken prediction stops the program. Public input preconditions in the module usually use `require`, which throws `IllegalArgumentException` when callers violate the stated domain.

### Types and arithmetic have limits

`Int` is a signed 32-bit integer, ranging from −2,147,483,648 to 2,147,483,647; `Long` is signed 64-bit. An `L` suffix selects a Long literal, as in `10_000_000_000L`; underscores improve readability without changing the value. `Double` represents floating-point numbers with finite precision, `Boolean` holds `true` or `false`, and a single-quoted `Char` differs from a double-quoted `String`.

On the JVM, overflowing ordinary Int arithmetic does not automatically throw. Converting the already-overflowed result to Long cannot recover the lost value: `a.toLong() + b` widens before addition, while `(a + b).toLong()` widens afterward. The fixture observes this difference at `Int.MAX_VALUE`. Checked operations such as `Math.addExact` or `Math.multiplyExact` can reject overflow when that is the chosen contract. Using Long moves the boundary; it does not create unlimited integers. An integer literal can take an expected parameter type, while an Int variable needs an explicit conversion when a Long parameter is required. [Numbers and overflow](https://kotlinlang.org/docs/numbers.html).

Integer division discards the fractional part toward zero: `7 / 2` is three, while `7.0 / 2` is 3.5. `%` is remainder. Choose the numeric model before interpreting a formula, especially when a loop accumulates counts, distances or money. Algorithmic correctness over mathematical integers does not prove correctness after machine overflow.

A Kotlin `Char` stores one UTF-16 code unit, not necessarily a complete Unicode character. For example, the supplementary emoji represented by `"\uD83D\uDE00"` occupies two Char values in the tested String. A user-perceived character can involve still more code points. ASCII examples are useful for learning syntax, but a string algorithm must state whether it processes code units, code points or grapheme clusters. [Characters](https://kotlinlang.org/docs/characters.html), [strings](https://kotlinlang.org/docs/strings.html).

### Arrays, indexing and copies

`intArrayOf(10,20,30)` creates a primitive integer array. Its three entries occupy indices `0`, `1` and `2`, while `size` reports `3`. The last valid index is `size-1`; an empty array has no valid index. `values.indices` supplies exactly the valid range, so the code needs no hard-coded boundary. `IntArray(5)` creates five zeros, while `IntArray(5) { index -> index * index }` calls an initializer for each index and produces `[0,1,4,9,16]`.

The braces in that initializer contain a lambda, a function value. `index ->` names its input and the expression after the arrow computes the element. A primitive `IntArray` differs from a generic `Array<Int>`; the latter uses boxed elements on the JVM. Array `==` does not perform element-by-element equality, so the tests use `contentEquals`. `copyOf()` creates a distinct primitive array; assigning `val second = first` creates another reference to the same array. [Array creation, representation and comparison](https://kotlinlang.org/docs/arrays.html).

## Control flow turns state into a process

`for (index in 0..3)` visits zero through three inclusively. The exclusive upper bound in `0 until 3` means the loop never visits index three. In this tutorial, sequence ranges are usually **half-open**: `[left,right)` includes left and excludes right, so their length is `right-left`. An empty range has equal endpoints. The module's binary search deliberately uses a closed candidate interval instead; each algorithm states its own boundaries.

A `while` loop reevaluates a condition before each iteration. A loop needs an argument for progress: which state changes so the condition eventually becomes false? A `for` over a finite array range supplies a finite iteration sequence, but a nested operation can still fail or do more work than expected. An `if/else` selects a branch, `&&` combines conditions with short-circuit evaluation, and `when` chooses among alternatives. [Kotlin control flow](https://kotlinlang.org/docs/control-flow.html).

```kotlin
fun main() {
    val values = intArrayOf(3, 1, 4)
    var total = 0L
    for (index in values.indices) {
        total += values[index]
    }
    val description = if (total >= 8) "at least eight" else "below eight"
    when {
        values.isEmpty() -> println("No values")
        total > 0 -> println("Positive total: $description")
        else -> println("Nonpositive total")
    }
    check(total == 8L)
}
```

Before the loop, total is zero. After index zero it is three, after index one it is four, and after index two it is eight. The invariant is: before processing index `i`, total equals the sum of elements before `i`. Adding `values[i]` extends that prefix by one element. At exit every element has been processed, so the invariant proves the final sum. This explanation is stronger than saying that the loop “goes through the array.”

### Functions name a contract

A function declaration names inputs and a result: `fun add(a: Int, b: Int): Int { return a + b }`. Calling `add(3,5)` binds those arguments to the parameters for that call. `return` ends that invocation with a value; reaching the end of a Unit-returning function produces no separate data result. An expression-bodied function can write `fun multiply(a: Int, b: Int) = a*b` when the result is a single expression.

Default arguments reduce repeated call syntax, but they do not change a function's numeric domain. The module's `checkedPower(base: Long, exponent: Int = 2)` multiplies a result initialized to one by the base `exponent` times, requires a nonnegative exponent and rejects Long overflow. Thus `checkedPower(3)` is nine, `checkedPower(3,3)` is twenty-seven, and exponent zero returns the empty product one. Negative exponents would need a different result type and contract. [Functions and arguments](https://kotlinlang.org/docs/functions.html).

A nullable type such as `Link<T>?` can hold either a link or `null`, meaning no link. `?.` accesses a member only when the receiver is nonnull; `?:` supplies an alternative; `!!` asserts nonnull and can fail at runtime. Prefer a checked local value or an explicit branch when explaining an invariant. The fixture separately verifies that direct member access through a nullable receiver is rejected by the compiler. [Null safety](https://kotlinlang.org/docs/null-safety.html).

## Search: keep track of what has been ruled out

### Maximum and linear search

To find a maximum, start from the first value and retain the largest seen so far. Starting from zero would incorrectly return zero for `[-7,-2,-9]`, whose maximum is −2. Since an empty array has no maximum under this result contract, `maximum` rejects it rather than inventing a value. Each later comparison preserves the invariant that `best` is the maximum of the processed prefix.

The full function appears in the [module](examples/FromZeroAlgorithms.kt); its essential loop is:

```kotlin
var best = values[0]
for (index in 1 until values.size) {
    if (values[index] > best) best = values[index]
}
```

```mermaid
flowchart TB
  Input["Receive a nonempty array"] --> Init["best = first value; index = 1"]
  Init --> More{"index less than size?"}
  More -->|No| Return["Return best: maximum of the complete prefix"]
  More -->|Yes| Compare{"current value greater than best?"}
  Compare -->|Yes| Update["Replace best with current value"]
  Compare -->|No| Advance["Advance index by one"]
  Update --> Advance
  Advance --> More
```

Here `values` is a nonempty IntArray supplied to the function. This is an excerpt, not a complete standalone program. `best` must be mutable because a later value can replace it. The algorithm uses one candidate and scans each remaining element once: linear work and constant extra storage under the usual array-operation model.

`linearSearch` instead scans indices and returns the first whose value equals the target, or −1 if none matches. The −1 is a documented absence marker because it is not a valid array index. Empty input naturally produces −1 without accessing an element. Worst-case work is linear, while a first-element match can finish immediately; best- and worst-case statements describe different inputs, not conflicting complexity claims.

### Binary search requires an ordered candidate interval

For ascending sorted input, maintain possible target positions in the closed interval `[left,right]`. Choose `middle=left+(right-left)/2`, which avoids adding two potentially large indices. If the middle value is too small, every position through middle can be excluded; if too large, exclude middle through right. Equality returns a matching index, which need not be the first among duplicates.

For `[1,3,5,7,9,11,13]` and target eleven, the first interval is `[0,6]`; middle three holds seven, so the interval becomes `[4,6]`. Middle five holds eleven and is returned. For missing target ten, the next comparisons eventually make left exceed right, which proves the candidate interval empty. An empty input starts with right −1, so the loop never indexes it.

The provided function assumes sorted input without scanning to validate it on every query; otherwise that validation would dominate its logarithmic search work. Sorting unsorted input is a separate preprocessing step with its own cost and effect on original indices. A binary search is correct because its exclusion rule follows ordering, not because repeatedly halving any array is inherently a valid search. [[searching-algorithms]] and [[binary-search-pattern]] develop boundary variants and monotone predicates.

```kotlin
import fromzero.binarySearch
import fromzero.maximum
import fromzero.mergeSort

fun main() {
    val original = intArrayOf(7, 1, 5, 3)
    val sorted = mergeSort(original)
    check(maximum(original) == 7)
    check(sorted.contentEquals(intArrayOf(1, 3, 5, 7)))
    check(binarySearch(sorted, 5) == 2)
    println(sorted.joinToString())
}
```

This independent main uses the accompanying module. Sorting returns a copy, so searching its result gives an index in that sorted copy; it does not claim index two was the original position of five.

## Sorting: explain mutation, order and temporary storage

### Bubble sort makes one final position per pass

The in-place bubble sort compares adjacent values and swaps only when the left one is greater. On `[3,1,2]`, the first comparison produces `[1,3,2]`, and the next produces `[1,2,3]`; the largest value has reached its final position. The next pass need not inspect that settled suffix. A `swapped` flag stops when an entire pass changes nothing.

This version therefore has linear comparison work on an already sorted array, but quadratic worst-case work. Strict greater-than avoids swapping equal neighbors, which is the key to stability in a corresponding keyed-record version. The numeric fixture verifies ordering against an independent standard-library sort; it does not pretend integer equality alone reveals the relative identity of equal records. Bubble sort is useful for visible invariants, not a universal production sorting recommendation.

### Merge sort combines two already ordered answers

The copying merge sort splits an array into two smaller arrays, sorts each recursively, then merges their fronts into a new result. In the merge loop, the next output is the smaller available front; if equal, choose the left front. Once one side is exhausted, append the remaining side in order. The invariant is that the output prefix is sorted and contains precisely the consumed input elements.

The base case returns a distinct copy even for empty or singleton input, so the nonmutation and aliasing contract stays consistent. The conceptual recurrence has logarithmic depth and linear merge/copy work per level, giving `O(n log n)` work. This educational version creates slices and new arrays; it has linear peak live auxiliary storage under the usual reachability model but more cumulative allocation than a reusable-buffer implementation. Actual garbage-collector retention is a separate runtime concern.

Sedgewick and Wayne's [merge implementation](https://algs4.cs.princeton.edu/22mergesort/Merge.java.html) provides an authored comparison with an auxiliary-buffer design. [[sorting-algorithms]], [[divide-and-conquer]] and [[garbage-collection-explained]] connect correctness, allocation and runtime behavior. The tests check the input stays unchanged and every result agrees with `sortedArray()` on bounded adverse samples.

## Containers: choose the next element according to the problem

### Stack and bracket matching

A stack removes the most recently pushed element: last in, first out. The generic `Stack<T : Any>` uses `T` as its element type and excludes nullable payloads for this example. Its private ArrayDeque receives `push` at the end and `pop` from the same end; `peek` reads without removing. Empty removal throws, so callers must either check emptiness or choose an explicitly optional API.

For bracket matching, push an opening bracket. A closing bracket must match the last unmatched opening bracket, which is exactly the stack's next element. `([)]` fails because `)` encounters `[` at the top; `(()` fails because one opening bracket remains at the end. Non-bracket characters are ignored under this function's contract. It is not a programming-language parser: brackets inside quoted text are not specially lexed or ignored.

### Queue and breadth-first work

A queue removes the earliest enqueued element: first in, first out. The module adds at the deque's end and removes at its front. A queue backed by an array list must shift following elements when `removeAt(0)` removes its first element, so repeated front removal can turn otherwise linear queue work quadratic. A resizable deque avoids that repeated shifting for end operations, although occasional resizing and other indexed operations have their own costs. [Kotlin ArrayDeque API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/-array-deque/).

These wrappers do not add synchronization. A single-thread teaching queue is not automatically a concurrent work queue or a coroutine channel. [[stacks-queues]], [[synchronization-primitives]] and [[async-models-overview]] explain those different contracts. The tests check order, nonremoving peek, empty behavior and reuse after draining.

### Linked nodes, null and a tail pointer

A singly linked list stores a value and a reference to the next link. `head` identifies the first link, and a null next reference ends the chain. The module keeps links private so callers cannot splice arbitrary cycles into its representation. `addFirst` links a new node to the old head; `removeFirstOrNull` returns the old head's value and advances head to its next link.

A head-only implementation must walk to the end to append. This version also stores `tail`, so `addLast` can attach directly. When the last link is removed, both head and tail must become null; otherwise appending after a drain can attach to an obsolete node. The verification includes that empty–refill sequence. Searching still needs a traversal, and a tail pointer does not make arbitrary indexed access constant-time.

The list excludes null payloads, so a null return from `removeFirstOrNull` unambiguously means empty. A returned value snapshot copies references to elements rather than deeply copying arbitrary objects. [[linked-lists]], [[generics-parametric-polymorphism]] and [[memory-model-fundamentals]] supply the next layer of representation and type reasoning.

## Recursion and dynamic programming: make progress and reuse work

### A recursive call needs a smaller problem

Factorial satisfies `0!=1` and `n!=n*(n-1)!` for positive integers. `factorial(4)` waits for `factorial(3)`, which waits for two and then one and zero; results return in reverse call order. Each invocation has its own parameters and pending work on the call stack. The implementation accepts only zero through twenty because 20! fits Long and 21! does not; negative input is rejected rather than silently returning one.

A recursive algorithm needs a base case **and** a well-founded progress argument. A condition that stops some inputs does not prove all calls reach it. Ordinary JVM recursion can exhaust stack space; the JIT does not make arbitrary recursive code safe or automatically faster than iteration. Kotlin's `tailrec` optimization has specific syntactic conditions, and a factorial written as `n*factorial(n-1)` is not tail-recursive in that form. [[recursion-fundamentals]] develops the call-stack model.

### Fibonacci exposes repeated states

Define `F(0)=0`, `F(1)=1` and `F(n)=F(n-1)+F(n-2)`. Naive recursion recomputes overlapping states: `F(5)` requests `F(4)` and `F(3)`, while `F(4)` requests another `F(3)`. The tutorial's naive version is deliberately capped at thirty to keep demonstration work bounded. That cap is a teaching policy; the larger numeric boundary is separate.

Memoization stores a solved state and reuses it on later calls. Bottom-up tabulation computes the same dependency order explicitly, from the base values toward `F(n)`. The constant-space version retains only the previous two numbers because the next transition needs no earlier values. All three optimized versions accept zero through ninety-two, the last Fibonacci index whose result fits signed Long.

The [module](examples/FromZeroAlgorithms.kt) includes all four versions. The memo is created locally for each call rather than accepting an externally prefilled cache that could contain incorrect answers. The conceptual state count is linear, each transition uses bounded-width arithmetic here, and top-down recursion/table storage are linear; retaining two values reduces auxiliary data to constant size. This does not make every recursive problem a linear dynamic program: state count and transition costs must be derived anew.

### Zero–one knapsack needs an item dimension

Given item weights `[1,2,3]`, values `[6,10,12]` and capacity five, the optimum is twenty-two by taking the weight-two and weight-three items. The weight-one and weight-three combination gives eighteen at capacity four, not twenty-two. State `table[i][room]` means the best value using the first `i` items within that capacity.

For each item, either skip it and retain `table[i-1][room]`, or take it when it fits and add its value to `table[i-1][room-weight]`. Both choices read the **previous item row**, so an item cannot be reused in the same transition. Zero-weight items can still be taken once, and negative-valued items can be skipped because choosing nothing is allowed.

| Items available | Capacity 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| None | 0 | 0 | 0 | 0 | 0 | 0 |
| Weight 1, value 6 | 0 | 6 | 6 | 6 | 6 | 6 |
| Plus weight 2, value 10 | 0 | 6 | 10 | 16 | 16 | 16 |
| Plus weight 3, value 12 | 0 | 6 | 10 | 16 | 18 | 22 |

The implementation validates matching array sizes, nonnegative integral weights and nonnegative capacity, and uses Long values. Its work and table storage are `O((n+1)*(C+1))` for capacity `C`, commonly written `O(n*C)` for positive parameters. This is pseudopolynomial in the numeric capacity rather than polynomial in the number of bits encoding it. Large capacity can therefore make this table impractical. The test uses exhaustive subset enumeration as an independent oracle on bounded examples. [[dynamic-programming]] and [[dp-patterns]] develop further state designs.

## Graphs: distinguish reachability, edge counts and weighted distance

A graph contains vertices and edges. A directed edge has a direction; an undirected edge can be traversed both ways. An adjacency list stores neighbors per vertex, while an adjacency matrix stores a value for each vertex pair. The module's undirected builder adds both directions and validates endpoints. Duplicate edges and self-loops are allowed; traversal's visited state prevents repeated output of a vertex.

An adjacency list uses space proportional to vertices plus stored edges. A matrix uses quadratic vertex space even when few edges exist. A matrix lookup can test one edge directly, while listing all neighbors scans a row. Representation is part of an algorithm's cost model, not merely a different spelling of the same container.

### DFS follows a branch and then resumes

Recursive depth-first search marks a vertex before exploring its unvisited neighbors. That mark prevents a cycle from reentering it. Only vertices reachable from the chosen start are returned; traversing the entire disconnected graph requires additional roots. The explicit-frame implementation stores the current vertex and next-neighbor position, then reproduces the recursive neighbor order without growing the JVM call stack.

A simpler stack that pushes every neighbor can also find reachable vertices, but its marking policy affects duplicate entries, memory and order. Do not claim every iterative DFS produces the same order as recursion. The provided frame-based variant makes that correspondence explicit, and the test compares both traversals on a cyclic graph. Validation scans the supplied adjacency representation once; overall work remains `O(V+E)` with `O(V)` visited/frame state for this implementation.

### BFS discovers successive edge-distance layers

Breadth-first search puts the start into a queue and marks it immediately. When processing a vertex, it marks each newly discovered neighbor **when enqueuing**, so multiple incoming edges cannot enqueue it repeatedly. FIFO processing completes earlier distance layers before later ones, which proves shortest edge-count paths in an unweighted graph.

For edges `0–1`, `0–2`, `1–3`, `2–3`, BFS from zero visits `[0,1,2,3]` under the supplied neighbor order. Vertex four is isolated and not visited. Either `[0,1,3]` or `[0,2,3]` is a shortest path to three; the retained parent chooses the first discovered route. The function appends parents while walking backward, then reverses once. Repeated insertion at the front of an array list would add quadratic path-reconstruction work.

```mermaid
graph LR
  v0["0: distance 0"] --- v1["1: distance 1"]
  v0 --- v2["2: distance 1"]
  v1 --- v3["3: distance 2"]
  v2 --- v3
  v4["4: unreachable from 0"]
  classDef start fill:#dcecff,stroke:#2864a0,color:#152c42
  classDef next fill:#dff1e3,stroke:#348258,color:#173d25
  classDef later fill:#fff0cd,stroke:#ad7b16,color:#4b3508
  classDef isolated fill:#eeeeee,stroke:#777777,color:#333333
  class v0 start
  class v1,v2 next
  class v3 later
  class v4 isolated
```

```kotlin
import fromzero.bfs
import fromzero.shortestUnweightedPath
import fromzero.undirectedGraph

fun main() {
    val graph = undirectedGraph(5, listOf(0 to 1, 0 to 2, 1 to 3, 2 to 3))
    check(bfs(graph, 0) == listOf(0, 1, 2, 3))
    check(shortestUnweightedPath(graph, 0, 3) == listOf(0, 1, 3))
    check(shortestUnweightedPath(graph, 0, 4).isEmpty())
    println(bfs(graph, 0))
}
```

Sedgewick and Wayne's [breadth-first path implementation](https://algs4.cs.princeton.edu/41graph/BreadthFirstPaths.java.html) supplies an authored reference for marked discovery, parents and edge distances. A start-to-itself path contains that one vertex; an unreachable destination returns an empty path in this API. Out-of-range endpoints are rejected. [[graphs]], [[graph-algorithms]] and [[dfs-bfs-patterns]] develop directed graphs, components and cycle-sensitive tasks.

### Dijkstra requires nonnegative weights and a numeric bound

BFS minimizes edge count; it need not minimize cost when edges have different weights. Dijkstra maintains the best known distance and processes the currently smallest pending distance. With nonnegative weights, a smaller alternative cannot emerge through a route whose pending prefix is already larger. Negative weights invalidate that argument; the module rejects them even when an offending edge is in an unreachable component.

This version uses a Java PriorityQueue and permits multiple queued states for a vertex. A later improvement leaves an older entry behind, so extraction skips a state when its distance differs from the latest stored distance. It does not use a decrease-key operation. In a general multigraph, heap size can depend on edges, giving a bound expressed with `log(E+2)`; the familiar `O((V+E) log V)` form applies under the usual simple-graph relationship. Pending entries can require `O(E+1)` space in addition to vertex distances, unlike an indexed-heap implementation with one entry per vertex.

Distances use Long while each edge has a nonnegative Int weight. A path of two edges weighing two billion each must produce four billion, which overflows Int. A simple shortest path needs at most `V-1` edges; with Int-sized vertex counts and Int weights, the relevant finite sums fit Long, leaving `Long.MAX_VALUE` available as the unreachable marker. Changing the API to arbitrary Long weights would require a different overflow/sentinel policy.

The tests compare this implementation to a bounded Floyd–Warshall oracle, including parallel edges, zero weights and unreachable vertices. [Princeton's Dijkstra implementation](https://algs4.cs.princeton.edu/44sp/DijkstraSP.java.html) uses an indexed priority queue, so its exact storage and operation contract should not be copied onto this lazy-entry variant. [Java PriorityQueue](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/PriorityQueue.html) documents its operations; [[shortest-paths]] develops other weight domains and algorithms.

## Range structures and connectivity: return after the basics

### Segment trees combine summaries

A sum segment tree stores values in leaves and each parent's sum above them. For `[3,1,4,1]`, the two child summaries are four and five, and the root is nine. Changing index two from four to ten changes only its ancestor chain: the right child becomes eleven and the root fifteen. Unrelated branches remain valid.

```mermaid
flowchart TB
  Root["Total: 9 → 15"] --> Left["Left sum: 4"]
  Root --> Right["Right sum: 5 → 11"]
  Left --> A["index 0: 3"]
  Left --> B["index 1: 1"]
  Right --> C["index 2: 4 → 10"]
  Right --> D["index 3: 1"]
  classDef changed fill:#dcecff,stroke:#2864a0,color:#152c42
  class Root,Right,C changed
```

The module uses a power-of-two leaf base, pads unused leaves with additive identity zero, and builds parents from the bottom up. A half-open query `[left,right)` selects a set of disjoint covered nodes whose sums combine to the answer. A point update replaces one leaf and rebuilds parents up to the root. This provides linear construction/storage and logarithmic query/update work for positive input size.

Empty input has a valid empty sum query `query(0,0)=0`; it is not sent into an invalid recursive interval. Invalid update positions and reversed or out-of-range queries are rejected, and checked index-size arithmetic prevents silent array-size overflow. Allocation can still fail if a caller requests more memory than the runtime can provide. The constructor copies values into its own tree, so later source-array mutation does not secretly update it. [[segment-tree]] develops other aggregates and range-update variants; this implementation supports point updates, not lazy range updates.

### Disjoint sets maintain a partition

Disjoint-set union keeps a partition of vertex IDs. `find` returns a representative; `union` merges two groups and reports whether a merge occurred; `connected` compares representatives. Initially each ID is its own component. Repeating a union within one group does not decrease the component count again.

The implementation links roots by rank and shortens find paths by halving. Rank is a balancing summary, not the exact current height after compression. The familiar inverse-Ackermann bound is amortized over an operation sequence, not a promise that every individual operation takes one machine instruction or strict worst-case constant time. [Sedgewick and Wayne's union-find implementation](https://algs4.cs.princeton.edu/15uf/UF.java.html) provides an authored rank/path-halving comparison.

An independent set-partition oracle checks random bounded unions and connectivity. Disjoint sets do not represent arbitrary directed reachability and do not support general edge deletion through the same simple operations. [[union-find-pattern]], [[minimum-spanning-tree]] and [[trees-advanced]] explain appropriate applications and related representations.

## Sequence patterns: state the property that makes movement safe

### Two pointers on sorted input

For a target sum in an ascending array, compare the leftmost-plus-rightmost candidate. If too small, moving the right pointer left cannot help that left value, so discard the left value; if too large, discard the right value. Each boundary moves inward at most the array length. The module validates ascending order and widens each Int before adding, so a valid pair of maximum Int values can match target 4,294,967,294 as a Long.

The returned pair contains two distinct indices in the supplied sorted array, not necessarily original positions before a separate sorting step. Sorting can change both ordering and index meaning. The function returns null when no pair exists; it does not reuse one element twice. [[two-pointers-pattern]] extends this invariant to other contracts.

### Fixed and variable windows need different arguments

A fixed-width sum removes the value leaving the window and adds the new value entering it. For `[-5,-2,-3]` with width two, the sums are −7 and −5, so the answer is −5, not zero. Width must be between one and the array size; the implementation rejects invalid width rather than returning a fake zero indistinguishable from a genuine result.

The variable-width example asks for the shortest **nonempty** interval of sum at least a positive target, with nonnegative values. Increasing the right boundary cannot decrease its sum; removing the left value cannot increase it. Once a window reaches the target, repeatedly shrink it while recording the best length. Across the whole algorithm, each boundary advances at most `n` times, so nested syntax does not make the work quadratic.

Negative values invalidate that monotone-sum proof, and a nonpositive target changes the empty/nonempty contract. The function explicitly rejects both unsupported cases. Zero means no qualifying nonempty interval, not an invalid call. [[sliding-window-pattern]] explores fixed and variable windows with other maintained properties; no single window template solves every substring or subarray problem.

### One- and two-dimensional prefix sums

A one-dimensional prefix array stores `P[0]=0` and `P[i+1]=P[i]+values[i]`. For the half-open interval `[left,right)`, subtract `P[left]` from `P[right]`. This convention includes empty intervals without a special last-index adjustment. [[cs-fundamentals-overview]] supplies a complete counted example and the tradeoff between preprocessing, queries and later updates.

For a rectangular matrix, define `P[r][c]` as the sum in `[0,r) × [0,c)`. To query `[top,bottom) × [left,right)`, start with `P[bottom][right]`, subtract the area above and the area to the left, and add the overlap once because it was subtracted twice. Equivalently subtract two row-strip prefixes, as the implementation does with checked Long arithmetic.

The builder validates rectangular rows and handles both an empty matrix and zero columns. Query functions expect the prefix produced by their builder and kept unchanged; they do not rescan the entire matrix to certify that precondition on every constant-work query. Arbitrary externally supplied or mutated prefix storage needs validation at its boundary. Two-dimensional totals can exceed Long in sufficiently large mathematical inputs, so checked intermediate arithmetic rejects overflow rather than claiming unlimited exact range sums.

An independent oracle enumerates every rectangle of a small mixed-sign matrix, including empty rectangles. This tests the overlap rule rather than comparing one inclusion–exclusion implementation to another. [[arrays-strings]], [[fenwick-tree]] and [[segment-tree]] connect prefix reasoning to static and dynamic range queries.

```kotlin
import fromzero.SegmentTree
import fromzero.prefixSums
import fromzero.rangeSum

fun main() {
    val values = intArrayOf(3, 1, 4, 1)
    val prefix = prefixSums(values)
    val tree = SegmentTree(values)
    check(rangeSum(prefix, 0, 4) == 9L)
    tree.update(2, 10)
    check(tree.query(0, 4) == 15L)
    check(rangeSum(prefix, 0, 4) == 9L)
    println("Updated tree = ${tree.query(0, 4)}; old prefix snapshot = ${rangeSum(prefix, 0, 4)}")
}
```

The point update changes the tree's own state; it does not retroactively change an independently built prefix snapshot. This is the design distinction between maintaining a dynamic summary and storing a static preprocessing result.

## Read complexity with the implementation beside it

| Implementation here | Work model | Auxiliary state or qualification |
|---|---|---|
| Maximum / linear search | Linear worst case | Constant extra data; maximum rejects empty input |
| Binary search | Logarithmic search | Sorted-input precondition; constant extra data |
| Bubble sort with early exit | Linear best, quadratic worst | In-place, constant extra data |
| Copying merge sort | `O(n log n)` | Linear peak live auxiliary arrays under the usual model; cumulative copying differs |
| BFS / explicit-frame DFS | `O(V+E)` with adjacency lists | `O(V)` traversal state, excluding stored graph |
| Lazy-entry Dijkstra | `O((V+E) log(E+2))` general bound | Nonnegative Int weights; pending entries can be `O(E+1)` |
| Zero–one knapsack table | `O((n+1)*(C+1))` | Same order of table storage; pseudopolynomial in capacity |
| Sum segment tree | Linear build, logarithmic point update/query | Linear tree storage; explicit empty-input behavior |
| Rank/compressed union-find | Inverse-Ackermann amortized sequence bound | Linear parent/rank arrays; not strict per-call constant time |
| Two pointers / valid sum windows | Linear aggregate pointer movement | Their ordering/sign/width contracts must hold |
| Static prefix sums | Linear build, constant arithmetic per query | Stored prefix snapshot; numeric and mutation preconditions |

These are declared algorithmic models, not predictions that a million elements take a particular number of milliseconds. Libraries, copying, numeric representation, cache locality and runtime behavior can change measured costs within the same growth class. [[big-o-complexity]], [[cpu-architecture-basics]] and [[memory-layout-marshalling]] develop those layers. Correctness, resource bounds, measured speed and maintainability are separate questions to assess together.

## Run, inspect and adapt the examples

The verification program checks 68 named Kotlin conditions and four expected compiler refusals: reassignment of a val, implicit Long-to-Int narrowing, unsafe nullable member access and mutation through a read-only List interface. Bounded independent oracles cover sorting, subsets for knapsack, Floyd–Warshall distances, set partitions and range queries. Many samples inside one property check are not counted as separate named conditions. The [record](../../900-system/_audits/from-zero-checks-2026-10-31.json) identifies versions, hashes, complete main programs and visual checks.

With a compatible Kotlin/JVM compiler and JDK available, the two source files form one executable program:

```bash
kotlinc examples/FromZeroAlgorithms.kt examples/FromZeroChecks.kt -include-runtime -d /tmp/from-zero.jar
java -jar /tmp/from-zero.jar
```

The recorded local runner invokes the installed compiler dependencies directly; no Gradle project is required for these examples. A compile error, runtime exception and incorrect algorithmic result are different failure classes. Keep the smallest input that demonstrates each failure and compare the behavior to the stated contract before changing the implementation.

For self-checking, explain why `val` permits an array element to change, why widening after overflow is too late, and why a nullable link needs a checked access. Trace a missing binary-search target until the candidate interval becomes empty. Then explain why BFS finds minimum edge count but Dijkstra needs a nonnegative weighted model, and why the segment tree's point update does not authorize arbitrary range updates. Each answer should name an invariant or precondition rather than simply restating the algorithm's title.

Continue with [[problem-solving-framework]] and [[big-o-complexity]], then use [[code-explained-advanced]] and the individual [[cs-fundamentals-overview|data-structure and algorithm chapters]] for deeper proofs and variants. A reference brute-force solution is useful when it is independently understandable and correct on the tested domain; passing its finite comparisons does not prove every possible input. Practice consists of explaining, testing and adapting these arguments, not reaching a universal problem count or memorizing a fixed set of templates.
