---
title: "Competitive Programming: Contracts, Algorithms and Contest Practice"
created: 2026-02-09
modified: 2026-11-01
sources_checked: 2026-11-01
type: overview
status: published
tags:
  - topic/cs-fundamentals
  - type/overview
  - level/intermediate
related:
  - "[[cs-fundamentals-overview]]"
  - "[[contest-strategy]]"
  - "[[implementation-tips]]"
  - "[[problem-classification]]"
prerequisites:
  - "[[big-o-complexity]]"
  - "[[problem-solving-framework]]"
reading_time: 30
difficulty: 3
---

# Competitive Programming: Contracts, Algorithms and Contest Practice

Competitive programming turns a formally specified problem into a program that is evaluated under a contest's resource limits and scoring rules. Solving it requires both an algorithmic argument and an implementation that respects the input, numeric and output contracts. A fast program for a slightly different problem is still a wrong answer.

Start here when you can trace loops, use arrays and maps, and explain a basic time/space bound. The chapter develops a complete Kotlin batch program, then connects prefix sums, coordinate compression and binary search to their underlying assumptions. For deeper selection arguments, use [[problem-classification]]; for the mechanics of reliable code and decisions during a round, continue to [[implementation-tips]] and [[contest-strategy]].

A contest can exercise decomposition, proofs, implementation and debugging under a deadline. Those skills are useful in other settings, but contests do not automatically assess API design, durable state, deployment, teamwork or long-term maintenance. Treat a rating or accepted submission as evidence about the assessment that produced it, rather than a complete measure of engineering competence.

## Understand the event and its judge

A batch judge supplies an input and evaluates the program's output, termination and resource use. Some tasks accept only an exact answer, others use a checker that accepts several valid outputs, and some score partial solutions or optimization quality. Interactive tasks exchange messages during execution and require a different protocol from a program that buffers all answers until the end.

| Event or platform | Useful distinction | What to verify for the particular event |
|---|---|---|
| IOI | Individual olympiad tasks with formal competition and eligibility rules | The applicable regulations, task scoring and language environment |
| ICPC | Team-oriented algorithm contests with regional and finals rules | Team eligibility, equipment, scoring, allowed material and local format |
| Codeforces | Rounds, practice problems and platform-specific ratings | The announcement's division, rated eligibility, duration and scoring |
| AtCoder | Algorithm contests and heuristic contests with different objectives | The contest category, participation division, scoring and AI rules |
| LeetCode | Practice and contest routes often used alongside interview preparation | The actual statement, supported language and current contest format |
| CSES | A broad problem catalogue suited to systematic algorithm practice | Topic prerequisites and the actual input/output contract of each task |

The [IOI regulations index](https://ioinformatics.org/page/regulations/9) currently links a 2024 regulations document. Its competition clauses specify two competition days and independent work; an edition's approved contest rules supply further operational details. An old generic table should not silently become the current rulebook for every host or regional event.

Google Code Jam and Kick Start belong in the historical landscape. [Google's own farewell announcement](https://developers.googleblog.com/celebrate-googles-coding-competitions-with-a-final-round-of-programming-fun/) describes the April 2023 final event and preservation of problem material in an archive. Archived tasks remain useful study material; they are not evidence of an active annual contest series.

### Ratings describe a particular competitive system

A user's rating, a task's estimated difficulty, a contest's eligibility range and a platform color are different quantities, so “800–3500+” should not be treated as a universal participant domain or used to map problem letters to fixed difficulty bands across every division. A problem labelled A in one event can require different knowledge from A in another, and a late problem is not necessarily a research problem without a known solution.

For a concrete example, [AtCoder's official rating guide](https://info.atcoder.jp/overview/contest/rating) publishes this chart, dated January 22, 2026. It discusses algorithm and heuristic categories separately. The table identifies rated color bands, not a conversion to job seniority or a promise of reaching a band after a particular number of months.

| Rated band | Color |
|---|---|
| 1–399 | Gray |
| 400–799 | Brown |
| 800–1199 | Green |
| 1200–1599 | Cyan |
| 1600–1999 | Blue |
| 2000–2399 | Yellow |
| 2400–2799 | Orange |
| 2800 and above | Red |

Use the relevant platform's rules to understand rated participation and update calculations; the colors alone do not describe the formula. Cross-platform numeric comparisons also omit differences in participant populations and contest objectives. For training, a more actionable observation is that you can now explain and independently implement a previously unfamiliar invariant.

## AI assistance is part of the contest contract

Rules checked on November 1, 2026 differ even within AtCoder. Its current published documents have named versions and later amendments, so read the full applicable page rather than carrying an old editor setting from one event into another.

| Scope | Current published distinction |
|---|---|
| ABC, ARC and AGC | [Version 20261014](https://info.atcoder.jp/entry/llm-rules-en) generally prohibits generative-AI use during the contest, including AI code completion, with a tightly specified statement-translation exception. Reusing AI-generated code has pre-contest publication and source-citation conditions. |
| Short AHC | The [short-AHC rules](https://info.atcoder.jp/entry/short-ahc-llm-rules-en) generally prohibit contest-related conversational AI while allowing specified exceptions and explicitly approved completion features. The document includes an October 30 amendment about conversion of sample programs. |
| Long AHC, Human Only | The [long-AHC rules](https://info.atcoder.jp/entry/long-ahc-llm-rules-en) describe a separate restricted division and its listed exceptions; these are not a blanket permission for an autonomous coding loop. |
| Long AHC, With AI | The same rules permit broad AI use but restrict nonpublic models or harnesses developed with anyone else's involvement. Solely self-developed tools and publicly available offerings, including paid ones, are distinguished from private organizational or privately supplied collaborative tools. |

The [long-AHC announcement](https://atcoder.jp/posts/long-ahc-divisions-2026_en) describes choosing a division before the first submission and a one-way change from Human Only to With AI before an event-specific deadline. It also separates standings and explains that a disclosure requirement applies to earning specified GP30 points in the With AI division. Check that event's full rules before participation; an AI-enabled product being available on your machine does not determine whether its use is permitted.

During unrestricted personal study, an assistant can suggest a counterexample, explain a proof or generate a small oracle. Keep track of that help when evaluating your own independence. In an explicitly AI-enabled experiment, retain the prompt, model/tool identity, changes to the program, evaluation cases and resource budget so that a good score can be investigated. These records support reproducibility; they do not replace correctness checks or establish that the same workflow is allowed in another contest.

## Let constraints eliminate methods, then prove what remains

Input bounds help reject implausible work, but they rarely select a unique algorithm. At n = 20, an enumeration of 2ⁿ subsets has a different cost from a DP that also examines n transitions per subset. A numeric coordinate as large as 10⁹ does not imply there are 10⁹ input items or that every valid solution must be logarithmic.

| Input situation | Methods worth investigating | Assumption still needing justification |
|---|---|---|
| A small collection with subset choices | Enumeration or bitmask DP | The state captures the relevant decisions and transitions are affordable |
| Many items requiring order comparisons | Sorting, search structures or offline processing | Reordering is legal, or original identity is preserved |
| Repeated static range sums | Prefix sums | Queries refer to the unchanged snapshot represented by the prefix array |
| Large sparse numeric coordinates | Coordinate compression | Only ordering/equality is needed, or original distances remain available |
| A threshold with a monotone feasibility test | Binary search on the answer | Bounds are established and feasibility is actually monotone |

For n = 100,000, a full n-by-n loop body runs 10,000,000,000 times; enumerating unordered distinct pairs runs 4,999,950,000 times instead. These are counts for specific loop shapes, not measurements in seconds. Operation cost, numeric width, allocation, memory locality, input volume, compiler and judge hardware affect runtime. A universal “operations per second” table for C++ or Python hides those differences.

Establish correctness and a credible resource bound before relying on a submission. A simple quadratic algorithm can be the best complete solution when its actual bounds fit; it cannot earn a full accepted result merely because it works on samples while violating the task's scale. In a partial-scoring event, a smaller valid subtask solution may be an intentional strategy. Read the scoring rules before deciding what “working first” means.

## A complete batch program: static range sums

Consider this deliberately specified teaching task. Input begins with a test-count t from 0 to 1,000. Each case supplies n, q, then n signed Kotlin `Int` values, followed by q pairs of indices l, r describing half-open ranges `[l, r)`. Require `0 <= l <= r <= n`, allow empty arrays/ranges, and limit the sum of all n + q across cases to 200,000. Output one exact sum per query.

Tokens may be separated by spaces, tabs, form feeds or line breaks; line layout has no semantic meaning. This matters because destructuring a single `readLine().split(" ")` assumes both a particular line arrangement and particular spacing. The following reader keeps taking tokens across empty lines and explicitly rejects a missing required integer. Its complete imports and program are in [ContestFoundations.kt](../examples/ContestFoundations.kt).

```kotlin
class Tokens(private val reader: BufferedReader) {
    private var line = StringTokenizer("")
    fun nextOrNull(): String? {
        while (!line.hasMoreTokens()) {
            val nextLine = reader.readLine() ?: return null
            line = StringTokenizer(nextLine)
        }
        return line.nextToken()
    }
    fun int(): Int = (nextOrNull() ?: error("Missing integer")).toInt()
}
```

The implementation uses Java's `BufferedReader` and `StringTokenizer`; `toInt()` rejects an invalid or out-of-range token. This is a reader for the stated text format, not a general Unicode-whitespace parser. A task with one case, a different header or a function-call interface requires a different outer contract; there is no universal contest template that can invent t, n, m and an undefined answer.

### Prefix sums make cancellation explicit

Define `prefix[j]` as the sum of the first j values. Then the sum of `[l, r)` is `prefix[r] − prefix[l]`: both prefixes contain the same first l elements, which cancel. There is no extra `+1` at the query boundary because the right endpoint is excluded.

```mermaid
flowchart LR
  A["Values: 5, -2, 7"] --> B["Prefix: 0, 5, 3, 10"]
  B --> C["Range [1,3): prefix[3] minus prefix[1]"]
  C --> D["10 minus 5 = 5"]
```

```kotlin
fun prefixSums(values: IntArray): LongArray {
    require(values.size < Int.MAX_VALUE)
    val prefix = LongArray(values.size + 1)
    for (i in values.indices) prefix[i + 1] = prefix[i] + values[i].toLong()
    return prefix
}

fun rangeSum(prefix: LongArray, left: Int, right: Int): Long {
    require(prefix.isNotEmpty() && left >= 0 && left <= right && right < prefix.size)
    return prefix[right] - prefix[left]
}
```

The range helper expects an unchanged prefix array produced from the values, not an arbitrary caller-mutated `LongArray`. Bounds are checked; the arithmetic relies on that provenance. Building costs O(n) time and O(n) space, followed by O(1) work per query under a fixed-width arithmetic model. Modifying the original values later does not update this independent prefix snapshot.

An `IntArray` for accumulated sums is insufficient for the full input domain: `[Int.MAX_VALUE, 1]` sums to 2,147,483,648. The old prefix fragment actually wrapped that result to −2,147,483,648 on the JVM. With `Int` inputs and an `Int`-sized collection, exact contiguous sums fit in `Long`; this implementation also excludes the impossible `size + 1` index representation at `Int.MAX_VALUE`. Allocation still depends on available memory, which a type bound alone cannot guarantee.

Difference arrays reverse this direction of work. For an initially zero length-four array, adding two over `[1,3)` can be represented by boundary changes `[0,2,0,-2,0]`; a prefix scan reconstructs `[0,2,2,0]`. That is useful for accumulated offline range updates. When updates and queries alternate, however, neither a static prefix snapshot nor one final reconstruction answers the changing workload directly. Follow [[fenwick-tree]] for cumulative-frequency operations and [[segment-tree]] for a more general associative aggregate, since the choice depends on the operations that must remain efficient.

### Parsing, validation and output belong to the solution

```kotlin
fun solveRanges(input: Reader, output: Writer) {
    val tokens = Tokens(input.buffered())
    val out = output.buffered()
    val tests = tokens.int()
    require(tests in 0..1_000)
    var totalWork = 0L
    repeat(tests) {
        val n = tokens.int()
        val q = tokens.int()
        require(n in 0..200_000 && q in 0..200_000)
        totalWork += n.toLong() + q
        require(totalWork <= 200_000)
        val prefix = prefixSums(IntArray(n) { tokens.int() })
        repeat(q) {
            val left = tokens.int()
            val right = tokens.int()
            out.write(rangeSum(prefix, left, right).toString())
            out.newLine()
        }
    }
    require(tokens.nextOrNull() == null) { "Unexpected trailing token" }
    out.flush()
}

fun main() = solveRanges(System.`in`.reader(), System.out.writer())
```

Here is a valid input with two cases:

```text
2
3 2
1 2 3
0 3
1 2
2 1
2147483647 1
0 2
```

The output is `6`, `2` and `2147483648`, each on its own line. The second answer sums just the value at index one, and the final answer demonstrates why accumulated storage is wider than the input values. The program validates the shared work bound and rejects trailing tokens. This does not make invalid-input handling atomic: a writer may already have received earlier answers before a later malformed case is discovered.

For all cases together, numeric work is O(t + Σn + Σq), in addition to reading input text and formatting output. The current case uses O(n) numeric workspace and bounded I/O buffers. `readLine()` still materializes a line, so a very long line contributes its own storage; this implementation is not a claim of constant input-memory use for arbitrary formatting. The work bound controls the number of numeric tokens, not arbitrarily repeated whitespace, so text-processing cost depends on the actual input length.

[Java's Scanner API](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Scanner.html) describes regular-expression-based token parsing, while the [BufferedWriter API](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/io/BufferedWriter.html) explains buffered character output. Their mechanisms do not establish a universal tenfold or hundredfold runtime difference. Likewise, [PrintStream's buffering/flushing contract](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/io/PrintStream.html) does not imply one operating-system call for every `println`, or exactly one call for a final `flush`. Interactive protocols may require flushing a message before waiting for the next input.

## Coordinate compression preserves order, not geometry

Suppose values are `[1_000_000_000, 1, 500_000_000, 1]`. Sort the distinct values into a dictionary `[1, 500_000_000, 1_000_000_000]`, then replace each input value with its position in that dictionary. The resulting ranks are `[2,0,1,0]`; repeated values share a rank, while repeated input positions remain present.

```mermaid
flowchart LR
  A["Original coordinates: 100, 10000, 100"] --> B["Sorted distinct dictionary: 100, 10000"]
  B --> C["Ranks: 0, 1, 0"]
  C --> D["Order and equality retained; 9900-unit distance becomes 1 rank step"]
```

```kotlin
data class Compression(val ranks: IntArray, val coordinates: IntArray)

fun compress(values: IntArray): Compression {
    val coordinates = values.distinct().sorted().toIntArray()
    val rank = HashMap<Int, Int>()
    coordinates.forEachIndexed { index, value -> rank[value] = index }
    return Compression(IntArray(values.size) { rank.getValue(values[it]) }, coordinates)
}
```

The returned dictionary makes reconstruction explicit: `coordinates[ranks[i]]` equals the value originally at i. The output arrays belong to the caller and remain mutable, while sorting and assigning ranks leave the original input array unchanged.

Compression lets a Fenwick or segment tree index a compact ordered domain. It does not preserve differences, sums of coordinates, areas or physical lengths. If a geometry algorithm needs the interval length between neighboring values, use the original dictionary to recover it. For n input items and u distinct values, this hash-based construction has expected O(n + u log u) time and O(n + u) storage including the rank output; those expectations include the hash-table assumption.

## Binary search needs a monotone decision problem

A search over possible answers works when a decision predicate changes in one direction. For a capacity problem, increasing a feasible capacity preserves an existing valid assignment, giving a false-prefix/true-suffix structure. “The answer is monotone” is shorthand that conceals the actual object to prove: a predicate over a specified ordered domain.

This helper searches an inclusive nonnegative `Long` interval. It first checks the upper bound, returning `null` if no feasible value exists under the predicate's monotonicity contract. The caller supplies a stable predicate; the function does not inspect or prove that predicate's behavior.

```kotlin
fun firstFeasible(low: Long, high: Long, feasible: (Long) -> Boolean): Long? {
    require(0 <= low && low <= high)
    if (!feasible(high)) return null
    var left = low
    var right = high
    while (left < right) {
        val middle = left + (right - left) / 2
        if (feasible(middle)) right = middle else left = middle + 1
    }
    return left
}
```

At each iteration, the first possible feasible value remains in `[left,right]` and `right` is feasible. A successful middle value permits discarding everything above it for a first-feasible search; a failed middle value permits discarding it and everything below it. The endpoints move even when only two candidates remain, so the interval shrinks to one answer.

The midpoint arithmetic is safe for this nonnegative domain, including an upper endpoint of `Long.MAX_VALUE`: `right − left` is representable, and a middle value below right can be incremented safely. This formula is not a general guarantee for every arbitrary signed interval. The number of predicate calls is logarithmic in the domain size, plus the initial upper-bound probe; the predicate's own work must still be charged.

### A concrete predicate: contiguous work groups

Given nonnegative job sizes in a fixed order, partition them into at most k nonempty contiguous groups and minimize the largest group sum. Require k to be positive, including for the empty-input convention, which returns zero. Under a proposed limit, put the longest fitting prefix into each group before opening another.

Why is that greedy check valid? Nonnegative job sizes mean a group cannot become smaller by appending more work, so no valid first group can extend past the greedy first group's endpoint. Applying the same comparison to the remaining suffix shows that after a fixed number of groups, greedy has covered at least as many jobs as any valid alternative. It therefore uses the minimum necessary group count for that capacity.

```kotlin
fun minimumLargestGroupLoad(jobs: IntArray, maxGroups: Int): Long {
    require(maxGroups > 0 && jobs.all { it >= 0 })
    if (jobs.isEmpty()) return 0L
    val lower = jobs.max().toLong()
    val upper = jobs.sumOf { it.toLong() }
    return firstFeasible(lower, upper) { limit ->
        var groups = 1
        var load = 0L
        var possible = true
        for (job in jobs) {
            val weight = job.toLong()
            if (weight > limit) { possible = false; break }
            if (load > limit - weight) {
                groups++
                if (groups > maxGroups) { possible = false; break }
                load = weight
            } else load += weight
        }
        possible
    } ?: error("The total load must be feasible with one group")
}
```

For `[7,2,5,10,8]` and k = 2, a capacity of 17 requires three greedy groups, while 18 permits `[7,2,5]` and `[10,8]`. The maximum single job supplies a lower bound, and the total load is a feasible upper bound because one group is allowed. These bounds replace an unexplained constant such as one billion.

```mermaid
flowchart LR
  A["Capacity 17: [7,2,5], [10], [8]"] --> B["Three groups: infeasible for k=2"]
  C["Capacity 18: [7,2,5], [10,8]"] --> D["Two groups: feasible"]
  B --> E["First feasible capacity is 18"]
  D --> E
```

A single feasibility scan costs O(n); the search multiplies that by a logarithmic number of thresholds. Rejecting negative jobs is essential to this particular proof: with `[8,-3]` and limit five, the whole group has sum five even though the first job exceeds the limit. The current greedy test would reject it. A changed domain can require a different predicate, not merely a larger numeric type.

The [native verification companion](../examples/check_contest_foundations.py) checks the actual published code against direct range sums, the order/rank definition and exhaustive contiguous-cut partitions on bounded inputs. It also exercises cross-line tokens, malformed input, the exact declared work limit and full nonnegative `Long` search boundaries. These are executable contract checks, not a claimed live submission or a throughput benchmark.

## Diagnose verdicts by the failing contract

| Observation | Investigate | A misleading shortcut |
|---|---|---|
| Compilation failure | The selected language/version, entry point, imports and actual diagnostic | Assuming a local toolchain exactly matches the judge |
| Runtime failure | Bounds, integer division by zero, recursion depth, missing input and resource use | Treating every failure as an algorithmic complexity problem |
| Wrong answer | Specification, proof, representation, arithmetic and checker expectations | Replacing syntax blindly without tracing a counterexample |
| Time limit exceeded | Actual hot work, repeated transitions, I/O volume and test aggregation | Blaming all nested loops or every print call automatically |
| Memory limit exceeded | Stored states, output, object overhead, line buffers and recursion | Counting only the number of top-level arrays |

An access at `arr[arr.size]` is outside the array. By contrast, `0 until n-1` is a valid loop for adjacent pairs `(i,i+1)`; it is wrong only when the intended task needs the omitted position. Recursion has a stack budget affected by the runtime and configuration, not a universal failure threshold at exactly 100,000 calls. Output must match the stated format and checker; an omitted final newline is not intrinsically a wrong answer for every token-based checker.

When a submission fails, preserve a small input, the expected result and the observed result. Separate a proof failure from an arithmetic or implementation failure. A sample passing is useful evidence but rarely exercises every boundary that made the algorithm plausible. For more systematic reproduction and adversarial cases, continue to [[implementation-tips]].

## Build skill through feedback rather than quotas

Begin with parsing, array traversal, maps, sorting and simple invariants. Then add stacks, queues, binary search, recursion and graph traversal. Move into DP, greedy proofs and range-query structures when their state and operation contracts are clear. Advanced work can include flows, matching, richer DP, strings and number theory, but it should follow a need or a deliberate learning goal rather than a problem letter.

Use [[patterns-overview]] to connect an unfamiliar technique to its prerequisite. A beginner's visible progress might be a complete program that handles empty input cases correctly; an intermediate milestone might be proving why one proposed greedy choice fails; a more advanced milestone might be deriving a state-space reduction and defending its reconstruction cost. None requires an invented guarantee of a particular rating after fifty, two hundred or five hundred exercises.

After a round, choose an unfinished problem with a clear learning purpose. Try again, identify the missing observation, read the relevant editorial if needed, close it, and reconstruct the argument and implementation. This is upsolving. Record whether a hint supplied the decisive idea and whether you can handle a changed example later. Solving every remaining task immediately is not always a useful prerequisite for the next session.

Within a round, compare unfinished work with attainable progress elsewhere. Read enough tasks to understand the opportunities, choose a promising one, and reserve time to validate a finished solution. A fixed fifteen-minute switch rule can interrupt genuine progress or prolong a dead end; use evidence about the current obstacle and the event's scoring. [[contest-strategy]] develops that decision in more detail.

For structured study, [USACO Guide's introduction](https://usaco.guide/general/intro-cp), [CSES](https://cses.fi/problemset/) and [CP-Algorithms](https://cp-algorithms.com/) have complementary roles: an explanatory route, a problem catalogue and a technique reference. Their topics are more useful than an undated claim that the catalogue permanently contains exactly three hundred problems. [Antti Laaksonen's author-linked book page](https://cses.fi/book.html) distinguishes the free *Competitive Programmer's Handbook* from the related Springer *Guide to Competitive Programming*. Steven Halim, Felix Halim and Suhendry Effendy's [*Competitive Programming 4*](https://cpbook.net/) and Steven Skiena's [*The Algorithm Design Manual*, third edition](https://www.algorist.com/), offer further directions rather than universal rankings or claims of a fresh full-book read.

## Questions that test the reasoning

> [!question]- A compressed coordinate changes from 100 to 10000. Can one rank step be used as its physical distance?
> No. Retrieve the original endpoints from the dictionary and subtract in an appropriate numeric type. Compression changes the representation of order, not the underlying geometry.

> [!question]- A static prefix solution works, but the task now alternates updates with queries. What assumption changed?
> The precomputed snapshot no longer represents current values. Decide whether offline processing is possible or whether an update-aware structure is needed before reusing the complexity claim.

> [!question]- A binary search terminates and returns an endpoint. Has it established feasibility?
> Termination alone does not establish the predicate contract or that the initial interval contains a solution. The helper here checks the upper endpoint under a false-prefix/true-suffix assumption; a different boundary problem needs a different argument.

> [!question]- A long-AHC AI workflow gets a strong practice score. What does that tell you about a human-only algorithm round?
> It shows performance under the recorded workflow and evaluation conditions. It does not establish unaided reasoning, portability to another task distribution, or permission to use the same tools under a different rulebook.
