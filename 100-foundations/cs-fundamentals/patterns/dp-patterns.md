---
title: "Dynamic Programming Patterns"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
confidence: high
difficulty: 7
prerequisites:
  - "[[dynamic-programming]]"
  - "[[recursion-fundamentals]]"
  - "[[big-o-complexity]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
  - pattern
  - interview
  - cs/optimal-substructure
  - cs/overlapping-subproblems
  - cs/state-space-design
  - cs/recurrence-relations
related:
  - "[[dynamic-programming]]"
  - "[[dp-optimization]]"
  - "[[backtracking]]"
  - "[[greedy-algorithms]]"
reading_time: 45
---

# Dynamic Programming Patterns

A pattern is useful when it explains which information a subproblem must preserve. “Two strings” suggests prefix states, but it does not tell us whether a mismatch costs one replacement or requires a deletion and an insertion. “Choose items” leaves open whether repeated values denote distinct items and whether each item may be reused. These choices determine the recurrence before a familiar template becomes safe to apply.

This catalogue builds on [[dynamic-programming]]. The route starts with item selection and repeated choices, then develops sequence alignment and ordering before turning to paths and intervals. Each family includes a contract and a counterexample to a tempting shortcut. Read [[binary-search-pattern]] for the lower-bound search used by LIS, and continue to [[dp-optimization]] after the underlying recurrences are clear.

The [Python companion](../examples/dp_pattern_models.py) and [Kotlin companion](../examples/DynamicPatterns.kt) implement the examples. Reviewed [foundation models](../examples/dp_models.py) supply the earlier counting and selection algorithms. Their reconstructing LCS and knapsack routines are reused without another implementation or repeated chapter credit. Kotlin reuses [DPAlgorithms.kt](../examples/DPAlgorithms.kt) for the existing native foundations. Run [check_dp_patterns.py](../examples/check_dp_patterns.py) for the independent references and every displayed program. Python examples require the companion directory on `PYTHONPATH`; Kotlin examples import the compiled modules.

## Linear history: define what the last position means

Stair counting keeps the number of ordered one-step and two-step compositions of a total. Its zero case is one empty composition, and its next value is the sum of the previous two. Nonadjacent selection uses a different operation on a similar frontier: either skip the next value or take it after skipping its neighbor. The two live variables represent optimal **prefixes**, not a promise that a particular endpoint was selected.

Maximum subarray asks for a contiguous, nonempty interval. Let $E_i$ be the best sum of a nonempty interval ending exactly at $i$. Either start at $i$ or extend the previous interval, so $E_i=\max(a_i,E_{i-1}+a_i)$. The answer is the maximum $E_i$. For an all-negative input the largest element is the answer; initializing the global optimum to zero would silently permit an empty interval.

The Python implementation returns the sum and a half-open interval `[start, stop)`. Ties prefer the earliest start, then the earliest stop. An empty input has no nonempty interval and returns `None`. Nonadjacent selection instead permits the empty selection and can return zero for negative values. A pattern label cannot replace these output conventions.

Decode-ways problems also use short histories, but only valid encodings contribute transitions. A zero digit cannot always stand alone, and a two-digit move must lie in the allowed code range. Circular nonadjacent selection adds an endpoint compatibility constraint; a usual reduction compares the two linear cases excluding one endpoint. These are extensions to derive, not implemented promises attached to the stair recurrence.

## Indexed items: feasibility and counted sign assignments

For equal partition of nonnegative indexed integers, a subset must total half the full sum. An odd full sum is impossible. Initialize feasibility of sum zero to true, then process each item with descending sum indices so it is used once. Empty input is partitionable into two empty parts under this API; requiring both parts nonempty would be another specification.

Target Sum assigns either a plus or a minus sign to **each indexed element**. If the positive and negative groups total $P$ and $N$, then $P-N=t$ and $P+N=S$, giving $P=(S+t)/2$. The nonnegative-input reduction requires $|t|\le S$ and matching parity. Count indexed subsets of the required sum with descending updates. Complementing a chosen subset is a bijection to subsets totaling $S-P$, so the Python implementation uses the smaller target for its table.

Five indexed ones with target three give five assignments: exactly one of the five positions receives a minus sign. Saying that four positions can be chosen from five in four ways is a counting error. Equal values do not erase index identity. A zero is especially instructive: its plus and minus choices produce the same numeric sum but different sign assignments, so it doubles every reachable count. Seventy zeros at target zero give $2^{70}$, beyond signed 64-bit range.

```mermaid
flowchart LR
    A[One indexed zero] --> B[Choose plus zero]
    A --> C[Choose minus zero]
    B --> D[Same numeric sum, one distinct assignment]
    C --> E[Same numeric sum, another assignment]
    D --> F[Counts add: multiply by two]
    E --> F
```

The Kotlin implementation evaluates sign assignments directly with a sparse map from exact sums to exact counts. It also uses sparse exact reachable sums for partition. This avoids overflowing a fixed-width total or allocating a numeric target table when only a few sums are reachable. It can still have exponentially many states. The Python dense reduction and Kotlin sparse formulation implement the same object contract with different resource costs. The [knapsack derivation](https://cp-algorithms.com/dynamic_programming/knapsack.html) and MIT's [pseudopolynomial analysis](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/mit6_006s20_lec18.pdf) explain the item-layer and capacity-size issues.

```python
from dp_models import stairs_rolling, nonadjacent, min_coins, knapsack_table
from dp_pattern_models import partition_equal, target_sum

assert stairs_rolling(0) == 1
assert nonadjacent([2, 7, 9, 3, 1]) == 12
assert min_coins([1, 2, 5], 11).count == 3
assert knapsack_table([(1, 1), (2, 6), (3, 10)], 5).value == 16
assert partition_equal([1, 5, 11, 5])
assert target_sum([1, 1, 1, 1, 1], 3) == 5
assert target_sum([0, 0, 1], 1) == 4
```

Unlimited coin types have a different identity model. Because denomination values identify unlimited types, duplicates are merged and all supplied values must be positive. Ascending amount updates preserve that reuse. For unordered combination counts, process types outside the amount loop; for ordered sequences, partition by the last coin with amounts outside. Minimum counts use `min` over feasible predecessors rather than adding their counts. Rod cutting has a related repeated-choice structure, but its price objective and exact-length base cases need their own definition.

```kotlin
import dpstudy.stairs
import dpstudy.minCoins
import dppstudy.*
import java.math.BigInteger

fun main() {
    check(stairs(5) == BigInteger.valueOf(8))
    check(minCoins(listOf(1, 2, 5), 11) == 3)
    check(partitionEqual(listOf(1, 5, 11, 5)))
    check(targetWays(List(5) { 1 }, BigInteger.valueOf(3)) == BigInteger.valueOf(5))
    check(coinWays(listOf(1, 2, 5), 5) == BigInteger.valueOf(4))
}
```

## Prefix pairs: LCS and edit distance share a table shape

For LCS, state $(i,j)$ is the best common subsequence length of two prefixes. Equal last symbols permit the diagonal value plus one; unequal symbols require discarding one prefix endpoint. A two-row implementation needs the previous row, the current row's left neighbor, and the previous diagonal. Keep those meanings intact when rows are exchanged. A local variable swap is an evaluation-order operation, not a thread-atomic synchronization mechanism.

The new rolling implementation returns a length with $O(\min(n,m))$ integer cells after choosing the shorter string as columns. The reviewed full-table implementation can reconstruct a witness. Discarding old rows loses the straightforward backward path; linear-space reconstruction requires an additional algorithm. Hirschberg's [1975 publication record](https://api.crossref.org/works/10.1145/360825.360861) identifies such a result, which is not implemented here.

Unit-cost Levenshtein distance allows insertion, deletion, and substitution, with no adjacent-transposition operation. Empty-prefix distances are their lengths. Matching symbols cost nothing; a mismatch takes one plus the minimum of the three predecessor choices. Omitting that one makes edits free. The identity $|a|+|b|-2\mathrm{LCS}(a,b)$ gives the insertion/deletion-only distance, not this unit-substitution distance: changing `a` to `b` costs one substitution but two insertion/deletion operations.

For `horse` to `ros`, one three-edit path is `horse → rorse → rose → ros`. For `ab` to `ba`, this API returns two, because swapping adjacent symbols is not an available single edit. The [Dasgupta–Papadimitriou–Vazirani chapter](https://people.eecs.berkeley.edu/~vazirani/algorithms/chap6.pdf) develops alignment costs; the [Wagner–Fischer record](https://api.crossref.org/works/10.1145/321796.321811) verifies the authorship of *The String-to-String Correction Problem*, rather than constituting a full-paper review.

Both companions operate on Unicode code points for these string problems. Kotlin explicitly converts a JVM string with `codePoints()`; ordinary `String.length` and indexing use UTF-16 code units, which would count many emoji twice. Code points still differ from user-perceived grapheme clusters, and canonically equivalent text may need normalization before comparison. See the official [Java String contract](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/String.html) and [Python Unicode discussion](https://docs.python.org/3/howto/unicode.html).

```python
from dp_models import lcs
from dp_pattern_models import lcs_length, edit_distance, lis

assert lcs("abcde", "ace") == (3, "ace")
assert lcs_length("abcde", "ace") == 3
assert edit_distance("horse", "ros") == 3
assert edit_distance("a", "b") == 1
assert edit_distance("😀", "") == 1
answer = lis([3, 4, 5, 1, 2])
assert answer.indices == (0, 1, 2) and answer.values == (3, 4, 5)
```

## Increasing subsequences: a frontier is not a witness

The quadratic LIS recurrence stores the best length ending at each index: $D_i=1+\max_{j<i,\ a_j<a_i}D_j$, with an empty maximum contributing zero. The answer is the maximum $D_i$, or zero for empty input. A nondecreasing version changes the comparison to $a_j\le a_i$. Consequently `[2, 2]` has strict LIS length one and nondecreasing length two.

The logarithmic method maintains the smallest possible final value for every attainable length. A smaller endpoint leaves at least as many future extension options as a larger one, which proves why replacing an endpoint is safe. For strict LIS, replace the first tail greater than or equal to the next value. For nondecreasing subsequences, replace the first tail strictly greater than it. Python's [bisect contract](https://docs.python.org/3/library/bisect.html) supplies these lower and upper bounds; the [authored LIS derivation](https://cp-algorithms.com/dynamic_programming/longest_increasing_subsequence.html) explains both recurrence and reconstruction.

Tail values need not form a subsequence of the input. Processing `[3, 4, 5, 1, 2]` leaves tails `[1, 2, 5]`, but the five appeared before the one and two. The implementation records each tail's input index and the predecessor index selected when extending it. Following the final endpoint's predecessor chain reconstructs a real witness, here `[3, 4, 5]`. Later tail replacements do not rewrite those historical predecessor links.

```mermaid
flowchart LR
    A[Input: 3, 4, 5, 1, 2] --> B[Final frontier: 1, 2, 5]
    B --> C[5 occurs before 1 and 2: not an input subsequence]
    A --> D[Stored endpoint and predecessor indices]
    D --> E[Indices 0, 1, 2 reconstruct 3, 4, 5]
```

Ordinary tails store only one best endpoint per length, so they do not count all LIS witnesses. Counting requires lengths together with multiplicities and careful treatment of equal values. For two-dimensional envelope nesting, a common strict reduction sorts width ascending and equal-width height descending before applying strict LIS to heights. The tie order prevents two equal-width envelopes from nesting merely because their heights increase. These extensions are discussed as derivations, without an executed LIS-count or envelope implementation claim.

```kotlin
import dppstudy.*

fun main() {
    val values = listOf(3, 4, 5, 1, 2)
    check(lisIndices(values).map { values[it] } == listOf(3, 4, 5))
    check(lisQuadratic(emptyList()) == 0)
    check(lisIndices(listOf(2, 2), nondecreasing = true).size == 2)
    check(lcsTable("abcde", "ace") == lcsLength("abcde", "ace"))
    check(editDistance("😀", "") == 1)
}
```

## Grids: old north, new west, and legal moves

A right/down path to cell $(i,j)$ arrives from its north or west neighbor. Counting paths adds their counts; minimizing cost takes their minimum and then adds the current cell's cost. A blocked cell has zero paths, including a blocked start or destination. A grid with no cells has zero paths in this API. A single unblocked cell has one path consisting of that cell.

A rolling row stores an old value above the current cell and a newly written value to its left. That mixed-age frontier is intentional. An obstacle resets the current entry to zero, preventing old-row reachability from leaking through it. The unrestricted count for an $h\times w$ grid is $\binom{h+w-2}{h-1}$ when both dimensions are positive: choose the positions of the down moves. This is the same move-versus-cell distinction developed in [[combinatorics]].

```mermaid
flowchart LR
    N[Old row: paths from north] --> X[Current unblocked cell: add]
    W[New row: paths from west] --> X
    X --> E[Next cell reads this new west value]
    B[Blocked cell] --> Z[Write zero, even if old north was reachable]
```

The minimum-cost variant accepts signed integer costs. Negative values are safe here because each right/down move increases the coordinate sum, so the path graph remains acyclic. Allowing arbitrary moves would require reconsidering cycles and possible unbounded cost. The Python result contains a path witness; Kotlin returns an exact cost using rolling storage. Both validate rectangular shape and preserve the supplied input. An empty grid has no path. The full Kotlin path-count table is retained beside its rolling version for comparison.

```python
from dp_pattern_models import unique_paths, grid_paths, min_grid_path

assert unique_paths(3, 3) == 6
assert unique_paths(20, 20) == 35345263800
assert grid_paths([[False, False], [False, True]]) == 0
costs = [[0, -5], [-1, 0]]
path = min_grid_path(costs)
assert path.cost == -5 and path.cells == ((0, 0), (0, 1), (1, 1))
assert costs == [[0, -5], [-1, 0]]
```

Maximal-square DP has another grid meaning: the largest all-valid square ending at a cell is one plus the minimum of its north, west, and northwest square sizes. It is not a path count. Dungeon-style survival problems may instead compute the minimum required resource backward from the destination. Recognizing a grid suggests a dependency layout; it does not choose the objective or transition for these later extensions.

## Intervals and segmentation

For a palindromic substring, define $P(i,j)$ as whether the inclusive interval is a palindrome. Its endpoints must match and its interior must be palindromic. Lengths one and two supply the base cases, so increasing interval length respects the dependencies. The implementation returns the earliest longest palindrome, choosing `bab` rather than the equally long `aba` in `babad`. Empty input returns an empty string.

```mermaid
flowchart LR
    A[Interval endpoints match?] -->|no| B[Not a palindrome]
    A -->|yes| C{Length at most two?}
    C -->|yes| D[Palindrome base case]
    C -->|no| E[Read the shorter interior interval]
    E --> F[Store current interval result]
```

This interval table uses quadratic cells and comparisons. [[string-advanced]] develops Manacher's linear-time palindrome radii; keeping the DP version here exposes interval dependencies rather than claiming it is the fastest available algorithm. Matrix-chain multiplication and other split-interval problems introduce a split loop and often take cubic time; they are separate recurrences to study in [[dp-optimization]].

Word Break asks whether a prefix can end at a dictionary word boundary. The empty prefix is reachable. A transition advances from a reachable start through a nonempty dictionary word. The companion returns an actual tuple of words, `None` for impossibility, and an empty tuple for empty input. Empty dictionary entries are rejected so every transition advances. Multiple segmentations may be valid; the API promises one witness rather than the minimum number of words.

Building and hashing every candidate substring can add work proportional to its length, turning a nominal quadratic pair-of-boundaries loop into cubic character work. The implementation builds a trie and walks characters from each reachable start, recording predecessor boundaries when a terminal node is reached. Dictionary duplicates are merged. If total dictionary length is $D$, maximum word length is $L$, and input length is $n$, expected hash-map work is $O(D+n\min(n,L))$, plus linear witness construction. The [Erickson chapter](https://jeffe.cs.illinois.edu/teaching/algorithms/book/03-dynprog.pdf) derives segmentation states; this trie supplies an explicit substring-cost model.

```python
from dp_pattern_models import max_subarray, longest_palindrome, word_break

assert max_subarray([-4, -2, -7]).total == -2
assert max_subarray([]) is None
assert longest_palindrome("babad") == "bab"
assert longest_palindrome("😀a😀") == "😀a😀"
assert word_break("leetcode", ["leet", "code"]) == ("leet", "code")
assert word_break("", []) == ()
assert word_break("a", []) is None
```

```kotlin
import dppstudy.*
import java.math.BigInteger

fun main() {
    fun b(n: Long) = BigInteger.valueOf(n)
    check(uniquePathsTable(3, 3) == uniquePaths(3, 3))
    check(minPath(listOf(listOf(b(0), b(-5)), listOf(b(-1), b(0)))) == b(-5))
    check(maxSubarray(listOf(b(-4), b(-2), b(-7))) == b(-2))
    check(longestPalindrome("😀a😀") == "😀a😀")
    check(wordBreak("leetcode", listOf("leet", "code")) == listOf("leet", "code"))
}
```

## Costs, checks, and the route onward

| Family and implementation | State/transition work | Extra storage and contract |
|---|---|---|
| Dense equal partition or sign-assignment reduction | $O(nT)$ numeric-target work | $O(T)$ Boolean cells or growing exact counts |
| Sparse Kotlin selection/sign maps | Work follows reachable sums at each layer | Can grow exponentially; exact sums and counts |
| Rolling LCS and unit edit distance | $O(nm)$ comparisons | Python keeps $O(\min(n,m))$ cells; Kotlin edit distance keeps its second-string row |
| Quadratic LIS | $O(n^2)$ comparisons | $O(n)$ lengths |
| Binary-search LIS with witness | $O(n\log n)$ comparisons | $O(n)$ tails, endpoints, and predecessors |
| Right/down path count | $O(hw)$ additions | Rolling row, plus code-specific input snapshots; exact counts grow |
| Reconstructing Python minimum grid path | $O(hw)$ comparisons/additions | Full cost and predecessor tables; signed costs; caller input preserved |
| Nonempty maximum subarray | $O(n)$ arithmetic | Constant live recurrence state; Python snapshots its input |
| Palindromic interval table | $O(n^2)$ comparisons | $O(n^2)$ Boolean cells |
| Trie segmentation | $O(D+n\min(n,L))$ expected map work | Trie, tokenized input, and predecessor boundaries |

These bounds separate transition work from integer bit costs and input ownership. Python's grid routines snapshot their full input, so their total extra storage is not just a rolling row. Kotlin's code-point conversions likewise allocate token arrays even when a recurrence uses two rows. Arbitrary precision prevents silent numeric overflow; it does not make large tables or exponential reachable-sum sets cheap. The official [BigInteger contract](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/math/BigInteger.html) describes the numeric model; modulo arithmetic would answer a different counting question unless the specification requests it.

The [checks](../examples/test_dp_pattern_models.py) contain thirty named Python cases. Indexed subset and sign enumeration verify partition and zero-sensitive target counts. All subsequences verify strict and nondecreasing LIS, while edit-state BFS independently verifies the alignment distance. Every obstacle pattern on a three-by-three grid is compared with explicitly enumerated monotone paths; signed grid costs are checked against all small paths. Nonempty interval enumeration checks Kadane and earliest palindrome ties, and cut-mask enumeration checks segmentation. Twenty-seven Kotlin conditions exercise the native families and full/rolling variants; bounded samples remain within their named cases.

Use the pattern as a proposed state model, then test a small case that distinguishes it from nearby models: repeated versus indexed items, strict versus nondecreasing order, a substitution versus two other edits, or a nonempty interval versus an empty selection. MIT's [prefix-state lecture](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/28461a74f81101874a13d9679a40584d_MIT6_006S20_lec16.pdf) offers more examples of expanding states when a recurrence lacks needed information. Once the full model and witness checks agree, [[dp-optimization]] can reduce its work without changing what its states mean.
