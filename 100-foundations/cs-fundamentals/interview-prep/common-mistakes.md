---
title: "Common Coding Interview Mistakes"
aliases:
  - "Типичные ошибки на coding интервью"
created: 2026-02-09
modified: 2026-11-01
type: guide
status: published
tags:
  - topic/cs-fundamentals
  - type/guide
  - level/intermediate
  - interview
related:
  - "[[leetcode-roadmap]]"
  - "[[mock-interview-guide]]"
  - "[[coding-challenges]]"
  - "[[behavioral-interview]]"
  - "[[contest-strategy]]"
prerequisites:
  - "[[problem-solving-framework]]"
  - "[[big-o-complexity]]"
reading_time: 18
difficulty: 4
---

# Common Coding Interview Mistakes

A coding interview asks you to turn a stated problem into an implementation whose behavior you can explain. Errors can enter at several boundaries: understanding the required result, selecting a representation, translating an invariant into updates, handling arithmetic, or checking the finished program. Work through those boundaries deliberately and make the reasoning visible enough for another person to examine it.

This guide uses constructed scenarios to explain concrete failures and repairs. The examples do not establish population-wide rejection rates, diagnose a candidate's psychology, or guarantee an outcome after a particular number of practice problems. Their purpose is to help you identify what went wrong and choose a check that would reveal the same class of error again.

The [complete Kotlin/JVM study program](../examples/InterviewContracts.kt) contains the native functions and executable checks used below. The Kotlin excerpts come from that file and share its context. The [Python LRU demonstration](../examples/interview_cache_demo.py) supplies the cache example. Run Python imports from `100-foundations/cs-fundamentals/examples/`; the native file targets JVM 17 and uses ordinary Kotlin standard-library operations. From that directory, `python3 check_interview_contracts.py` runs this vault's cached-tool verification of the published examples.

## Establish the contract before committing to an approach

For two-sum, determine whether the output is a Boolean, two values, or two distinct indices. Ask whether duplicate values are allowed and how absence is represented. A single element equal to half the target cannot supply two distinct indices, while two different elements with that value can. A map-based solution must check an earlier element before inserting the current index if it is to preserve that distinction.

For a rank query, clarify whether duplicate occurrences count separately or whether the task asks for the kth distinct value. Establish whether k is one-based, which values of k are valid, and what the interface does outside that domain. Confirm the interpretation with a small example before building a heap or sorting the input.

[CodePath's UMPIRE guide](https://guides.codepath.org/compsci/UMPIRE-Interview-Strategy) organizes the process as Understand, Match, Plan, Implement, Review and Evaluate. Use these as useful questions, and revisit them when new information changes the task. Recognizing a pattern proposes a candidate solution; you still need the conditions and invariant that make its transitions correct.

Explain the important decisions, rather than narrating every keystroke. A useful statement is: “The output needs two original indices, so I will retain an earlier index for each value. I will compare the complement before storing the current item.” This communicates the representation and the reason for the update order.

If the interviewer asks about an input excluded by the stated contract, identify that boundary and discuss the proposed extension. Rejecting empty input can be valid for a documented nonempty interface; returning an optional result can be valid for a broader one. Silently changing the contract or dismissing the question obscures which problem your implementation solves.

## Make index and boundary conventions explicit

Kotlin's `until` excludes its upper endpoint, while an ordinary ascending `..` range includes it. To visit every element, `values.indices` states the intended index set directly. An inclusive range ending at `values.size` includes an invalid index when used to access that array.

Slicing also has a concrete API contract. `IntArray.slice` accepts an index range or collection and returns a list; it does not take separate start and end integers. For example, `values.slice(0 until 1)` selects index zero, whereas `values.slice(0..1)` selects indices zero and one when both exist. A primitive-array prefix can use `copyOfRange` with an exclusive end. [Kotlin arrays](https://kotlinlang.org/docs/arrays.html), [slice API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/slice.html)

```kotlin
fun prefixCopy(values: IntArray, endExclusive: Int): IntArray {
    require(endExclusive in 0..values.size)
    return values.copyOfRange(0, endExclusive)
}
```

The exclusive endpoint may equal the array length. An inclusive final index may not. The returned primitive array is an owned copy, so changing one of its elements leaves the original array unchanged; copying references to mutable objects would raise a different ownership question.

### Dima's search: progress and answer preservation

Suppose Dima writes an exact search with closed bounds and fails to inspect the last remaining candidate. A singleton input exposes the error. The repair depends on the chosen search contract: a closed exact-match loop can use `lo <= hi`, while a boundary search can correctly use `lo < hi` and interpret the final boundary afterward.

The study program separates those responsibilities. `firstPosition` requires a stable, nondecreasing input array, and the predicate must preserve its false-prefix/true-suffix meaning throughout the call. It first locates a false-prefix/true-suffix boundary on indices `[0, n)`, returning n when no index satisfies the predicate. The wrapper checks whether that insertion boundary actually contains the target.

```kotlin
fun firstPosition(values: IntArray, target: Int): Int? {
    val index = firstTrueIndex(values.size) { values[it] >= target }
    return if (index < values.size && values[index] == target) index else null
}

/** Stable false-prefix/true-suffix predicate on [0, n); n means absent. */
fun firstTrueIndex(n: Int, predicate: (Int) -> Boolean): Int {
    require(n >= 0)
    var lo = 0
    var hi = n
    while (lo < hi) {
        val mid = lo + (hi - lo) / 2
        if (predicate(mid)) hi = mid else lo = mid + 1
    }
    return lo
}
```

For the boundary search, all indices below lo are known false and all indices at or above hi are known true, when hi lies inside the domain. If the midpoint is true, the first true index is no later than that midpoint; if it is false, the midpoint and every earlier candidate can be discarded. The interval shrinks, and the final boundary retains the answer.

A generic “replace `lo = mid` with `lo = mid + 1`” rule loses this reasoning. A last-true search over a true-prefix/false-suffix predicate can legitimately retain the midpoint. It needs an upper midpoint to make progress when only two candidates remain. `lastTrueClosed` in the companion program implements that contract and widens its arithmetic before forming the gap.

```mermaid
flowchart LR
  A[Last true in closed 0..1 with both values true] --> B[Lower midpoint 0]
  B --> C[Retain lo 0 and hi 1]
  C --> B
  A --> D[Upper midpoint 1]
  D --> E[Retain lo 1 and hi 1]
  E --> F[Return last true value 1]
```

For nonnegative array indices, `lo + (hi - lo) / 2` avoids overflowing the sum of two large indices. It is not universally safe over arbitrary signed Int endpoints: `hi - lo` can then overflow. The companion's `firstTrueClosed` computes the gap in Long and keeps its absent-result sentinel wide until the result is known to be representable. [Kotlin numeric behavior](https://kotlinlang.org/docs/numbers.html)

## Treat absence, malformed input and text units separately

An empty collection has no maximum. If every Int value is legal, `Int.MIN_VALUE` cannot distinguish absence from a valid maximum with that value. Choose an optional result, an explicit tagged result, or a documented rejection policy. Kotlin's Int-array `maxOrNull` provides the optional-result form. [maxOrNull API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/max-or-null.html)

Do not treat a valid no-answer case as malformed input. A sorted array missing the target is an ordinary search result. An out-of-range rank, an unsupported negative height, or an invalid slice endpoint can instead violate the chosen input domain. Tests should cover the promised domain and separately check any rejection behavior the interface offers.

### Alex's window: define what a character means

Alex recognizes a longest-substring pattern, but “character” still needs a definition. A JVM `Char` represents a UTF-16 code unit, while a supplementary code point occupies two such units. Python strings expose code points through indexing and length. User-facing grapheme clusters can contain multiple code points, so that contract needs an appropriate segmentation procedure.

```python
face = "\U0001F600"
assert len(face) == 1
assert len(face.encode("utf-16-le")) // 2 == 2
accented = "a\u0301"
assert len(accented) == 2
```

For the well-formed supplementary character above, the native study program observes two UTF-16 units and one code point. Java's String APIs distinguish these units, and Unicode's segmentation specification defines default grapheme-cluster boundaries. Neither a Char set nor a code-point set automatically implements every possible meaning of “character.” [Java String contract](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/String.html), [Python Unicode model](https://docs.python.org/3/howto/unicode.html), [Unicode text segmentation](https://www.unicode.org/reports/tr29/)

```mermaid
flowchart TD
  A[Well-formed grinning-face text] --> B[JVM UTF-16 length is 2 units]
  A --> C[Python length is 1 code point]
  A --> D[User-facing boundaries need a segmentation contract]
```

A fixed alphabet of 26 symbols bounds the length of a substring with distinct symbols. It does not generally eliminate the input scan. For length at least two, an all-`a` input has answer one, while changing an uninspected position to `b` can raise it to two; the worst case still requires inspecting the input. If the algorithm actually reaches a proven alphabet-sized optimum, that established upper bound may justify early termination.

The relevant lesson is to compare the new task's units, domain and output with the familiar pattern. [[sliding-window-pattern]] and [[string-algorithms-advanced]] develop those representation choices without assuming that every string problem has the same contract.

## Check arithmetic before trusting readable code

Meaningful names help someone review an algorithm, but renaming variables does not widen an arithmetic operation. Both the short and expanded container-area versions in the original material multiplied Int width by Int height. With three heights equal to `Int.MAX_VALUE`, both return 2,147,483,647, while the exact optimum is 4,294,967,294.

The product must be widened before multiplication. For fewer than two bars, this contract defines area zero; a request to return an actual endpoint pair would need an absent-result representation. Under the stated domain of nonnegative Int heights and an Int-sized array, every width-height product fits Long. Converting an already wrapped Int result afterward cannot recover the lost value.

```kotlin
fun maxContainerArea(heights: IntArray): Long {
    require(heights.all { it >= 0 })
    var left = 0
    var right = heights.lastIndex
    var best = 0L
    while (left < right) {
        val width = right - left
        val height = minOf(heights[left], heights[right])
        val area = width.toLong() * height
        best = maxOf(best, area)
        if (heights[left] < heights[right]) left++ else right--
    }
    return best
}
```

The algorithm also needs its elimination argument: after evaluating the endpoints, moving the smaller height can discard that endpoint because reducing width while retaining the same limiting height cannot improve the area. [[two-pointers-pattern]] develops that proof. The arithmetic representation preserves the quantities the proof compares.

Two-sum has a related issue. A pair of Int values can sum outside Int, and a complement computed by overflowing subtraction can match an unrelated stored value. The study program accepts an exact Long target, returns no pair immediately for targets outside the possible sum range for two Int values, and computes the remaining complement in Long before narrowing a representable lookup key.

```kotlin
fun twoSumIndices(values: IntArray, target: Long): Pair<Int, Int>? {
    if (target < 2L * Int.MIN_VALUE || target > 2L * Int.MAX_VALUE) return null
    val firstIndex = HashMap<Int, Int>()
    for (right in values.indices) {
        val complement = target - values[right].toLong()
        if (complement in Int.MIN_VALUE.toLong()..Int.MAX_VALUE.toLong()) {
            val left = firstIndex[complement.toInt()]
            if (left != null) return left to right
        }
        firstIndex.putIfAbsent(values[right], right)
    }
    return null
}
```

The lookup happens before insertion, so a returned pair uses distinct indices. This interface returns one valid pair; it does not promise every pair or a globally optimal tie order. If the requested output changes, preserve the additional information that new contract requires.

## Derive a resource budget from the actual work

Count expensive operations inside loops. A single loop containing a linear list lookup can perform quadratic total work, while nested loops whose pointers each advance at most n times can have linear aggregate work. The number of syntactic loop levels does not settle the bound.

For duplicate detection by comparing each new element with every earlier one, an all-distinct input of length n requires `n(n - 1) / 2` pair comparisons. A hash-set approach retains distinct values and has expected linear processing under suitable hashing assumptions and bounded-cost Int operations. It also uses additional storage. [[hash-tables]] explains the qualifications.

Operation costs belong to concrete representations. Prepending to an array-backed list shifts elements, while a linked structure can support local head insertion with different access costs. Tree-map bounds depend on the balanced-tree implementation and key comparisons. State the sort or traversal model you are using rather than assigning one universal cost to a method name.

Input-size thresholds are planning hints only after the work and memory model are specified. For a dense all-pairs distance implementation with three full 500-index loops, there are 125 million update visits and a 500-by-500 table of 250,000 distance slots. If those slots are packed 64-bit integers, their payload alone occupies 2,000,000 bytes, before representation overhead or other inputs. Those arithmetic counts do not establish a runtime deadline on a particular machine.

Include construction, output and peak retained state. A materialized merge needs storage for its full result, even when its comparison loop is linear. An implicit domain can support a logarithmic number of predicate calls without allocating one item per candidate; reading a complete explicit input can impose its own cost. Discuss those distinctions before deciding that an approach fits the available budget.

A useful explanation names the baseline and the change: “Pair comparison uses constant retained state and quadratic comparisons in the distinct-input case. A set removes repeated scanning while retaining distinct values. Its expected lookup cost depends on hashing.” This is more informative than promising a better bound that you have not established.

## Plan the state and operations before building a structure

### Maria's LRU: a collection name is not an operation contract

Maria begins an LRU cache with a map, then discovers that access must change recency and eviction must remove the least recently used entry. The missing design is the relationship between key lookup and the recency order. A common implementation combines a map of keys to node handles with a doubly linked recency list.

The node handle matters. A library list whose removal operation first searches for a value does not provide constant arbitrary-node removal merely because its internal nodes are doubly linked. Specify the operations your representation actually exposes, including updates to an existing key, misses, zero capacity and the values that can be cached.

The single-threaded [teaching LRU](../examples/interview_cache_demo.py) uses Python's OrderedDict operations to make the recency policy visible. It returns a presence flag with the value, so a stored `None` remains distinguishable from a miss. Hits and replacements move an entry to the recent end; misses leave the order unchanged, and inserting past capacity removes the least recent entry. [OrderedDict documentation](https://docs.python.org/3/library/collections.html#collections.OrderedDict)

```python
from interview_cache_demo import TeachingLRU

cache = TeachingLRU(2)
cache.put("a", None)
cache.put("b", 2)
assert cache.order() == ("a", "b")
assert cache.get("a") == (True, None)
assert cache.order() == ("b", "a")
cache.put("c", 3)
assert cache.get("b") == (False, None)
assert cache.order() == ("a", "c")
zero = TeachingLRU(0)
zero.put("x", 1)
assert zero.get("x") == (False, None)
```

```mermaid
flowchart LR
  A[Order a then b from least to most recent] -->|Hit a with cached None| B[Order b then a]
  B -->|Insert c and evict b| C[Order a then c]
  C -->|Miss on b| D[Order stays a then c]
```

The `order()` method creates a tuple snapshot, so inspecting the entire recency order takes work proportional to the retained entries. This example isolates recency for stable, hashable keys; it does not implement a TTL policy or concurrent coordination. Its purpose is to let you trace the state needed by the requested operations. [[linked-lists]] explains node-level relinking; [[caching-strategies]] connects cache policies to wider systems requirements. State the corresponding scope when choosing a standard collection or building node-level links yourself.

Copy-and-paste errors also change represented state. If both child-enqueue blocks refer to `node.left`, a tree with left value 1 and right value 2 queues `[1, 1]` and never queues the right child. The corrected traversal names each relationship explicitly and uses a queue whose role matches breadth-first processing.

```kotlin
fun breadthValues(root: StudyNode?): List<Int> {
    if (root == null) return emptyList()
    val result = ArrayList<Int>()
    val queue = ArrayDeque<StudyNode>()
    queue.addLast(root)
    while (queue.isNotEmpty()) {
        val node = queue.removeFirst()
        result.add(node.value)
        node.left?.let { queue.addLast(it) }
        node.right?.let { queue.addLast(it) }
    }
    return result
}
```

This function assumes a finite tree. For a finite tree, each node is enqueued once; the output retains the visited values and the queue follows the frontier width. A graph traversal needs a policy for repeated visits and cycles, developed in [[dfs-bfs-patterns]]. Clear names make the distinction reviewable, but the relationship still needs a test that includes both children and can distinguish their values.

## Review transitions and exhaustion with an actual example

### Lena's merge: guard the reads that the loop performs

Lena merges two sorted arrays and assumes both current elements remain available throughout the loop. A case where one input ends first exposes that assumption. Before comparing two heads, establish that both heads exist; after that phase, copy the remaining tail under its own bound.

```kotlin
fun mergeSorted(first: IntArray, second: IntArray): IntArray {
    require((1 until first.size).all { first[it - 1] <= first[it] })
    require((1 until second.size).all { second[it - 1] <= second[it] })
    val total = first.size.toLong() + second.size.toLong()
    require(total <= Int.MAX_VALUE.toLong())
    val result = IntArray(total.toInt())
    var left = 0
    var right = 0
    var out = 0
    while (left < first.size && right < second.size) {
        result[out++] = if (first[left] <= second[right]) first[left++] else second[right++]
    }
    while (left < first.size) result[out++] = first[left++]
    while (right < second.size) result[out++] = second[right++]
    return result
}
```

The invariant is that the written prefix contains the smallest already consumed values in sorted order. Each guarded iteration consumes one available head, and each tail loop reads only while its input still has an element. The result preserves duplicate occurrences and owns its primitive-array storage. The function validates sorted inputs and widens the combined length before checking whether the materialized result is representable.

```mermaid
flowchart LR
  A[Written prefix 1 2 3 4] --> B[First head 5 exists and second input is exhausted]
  B --> C[Stop comparing two heads]
  C --> D[Copy the guarded first tail]
  D --> E[Result 1 2 3 4 5]
```

Trace `[1, 3, 5]` with `[2, 4]`, then try an empty side, equal values on both sides, and both sides empty. These cases challenge different branches. Testing only two equal-length arrays can leave the exhaustion error invisible.

For a map-based two-sum trace, record the current index, complement and earlier entries, then show why a found pair uses two different records. For a tree, include separate left and right children. For a graph, choose disconnected and cyclic cases only when the interface accepts them or promises to reject them. Select cases from the assumptions and transitions, not from a universal checklist detached from the task.

When execution is available, run the published implementation and inspect the result. When it is not available, label the exercise as a manual trace and track the actual values carefully. Tool access and interview formats vary; establish the permitted environment rather than assuming every session excludes an IDE or permits arbitrary assistance.

## Recover by using the evidence you have

### Sasha's pivot: compare the remaining work

Sasha has spent time on a recursive formulation and is considering bottom-up DP. The elapsed time does not determine which version is better. Compare the unfinished transition logic, reachable state space, evaluation order, recursion depth, testing work and remaining session budget. A correct memoized formulation may be worth finishing; a simpler tabulation may make an unresolved dependency easier to see.

Explain the specific reason for a change: “The state is now clear, but this recursion can reach linear depth. I will evaluate the same recurrence iteratively and preserve the boundary initialization.” That gives the interviewer something concrete to review. Changing syntax or structure without resolving the underlying invariant can reproduce the same bug.

When stuck, summarize the known input and output, the current candidate invariant, and the smallest case that fails. Then try a simpler reference method, a different representation or a targeted question. A hint is useful when you connect it to the state or assumption it changes.

When you find a bug, identify the failing input, explain the incorrect transition, make a narrow correction and rerun that case plus a nearby one. Avoid rewriting a working section merely to make it look more sophisticated. Clear functions and comments for nonobvious decisions help review; an arbitrary line-count target does not establish correctness.

Reserve time for validation throughout the session. In a 45-minute practice session, for example, you can set checkpoints after clarifying the result, after obtaining an executable baseline, and before the final explanation. Adjust their timing to the task. Essential input handling and a correct result contract are part of the solution, while an optional optimization can remain explicitly unfinished.

## Practice explanations as well as solutions

Use [[leetcode-roadmap]] to choose varied tasks, [[mock-interview-guide]] for feedback in an interview-like format, and [[coding-challenges]] for related techniques. Tests, code review and ordinary practice can also reveal mistakes; no single format is the only way to discover them. [[behavioral-interview]] connects the explanation of decisions to wider interview preparation.

After an exercise, record the contract you actually implemented, the first incorrect assumption or transition, the input that exposed it, and the explanation of the correction. Revisit the task later with a changed condition, such as a different text unit, a wider numerical range, an absent answer or a different output requirement. The changed task tests whether you can reconstruct the reasoning.

Compare interview and contest preparation carefully. [[contest-strategy]] develops time and resource decisions under a contest's rules; an interview can additionally require discussing tradeoffs and responding to a changed specification. Follow the actual format and criteria you are given, while preserving the same standards for correctness and honest reporting of tested behavior.

## Sources and further reading

The native contracts above are supported by the linked Kotlin and Java API documentation and the complete executable study program. CodePath provides the cited UMPIRE strategy. Joshua Bloch's [2006 first-person account of binary-search overflow](https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/) is a useful historical example of why an invariant and arithmetic representation both matter; a classroom anecdote is not a current hiring-population estimate.

For further practice, Gayle Laakmann McDowell's [*Cracking the Coding Interview*](https://www.crackingthecodinginterview.com/) has an author-maintained description of its questions and solution process. [*Elements of Programming Interviews* and its judge](https://elementsofprogramminginterviews.com/) offer language-specific practice and local test tooling. [Tech Interview Handbook](https://www.techinterviewhandbook.org/) provides another authored preparation route. Jon Bentley's [*Programming Pearls*](https://openlibrary.org/isbn/9780201657883) is a further reading route for program reasoning, and Gerald M. Weinberg's [*The Psychology of Computer Programming*](https://openlibrary.org/isbn/9780932633422) offers historical context for programming practice. Catalogue records identify editions; they are not evidence for invented interview rejection percentages or unverified experimental claims.

[[cs-fundamentals-overview|← CS Fundamentals]] · [[interview-prep/leetcode-roadmap|Practice roadmap →]]
