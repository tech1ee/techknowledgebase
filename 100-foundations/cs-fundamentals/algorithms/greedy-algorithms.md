---
title: "Greedy Algorithms"
created: 2025-12-30
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - greedy-choice-property
  - optimal-substructure
  - locally-optimal-decisions
  - matroid-theory
  - exchange-argument-proof
  - greedy-stays-ahead-proof
prerequisites:
  - "[[sorting-algorithms]]"
  - "[[big-o-complexity]]"
  - "[[arrays-strings]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - interview
related:
  - "[[dynamic-programming]]"
  - "[[graphs]]"
  - "[[heaps-priority-queues]]"

reading_time: 40
---

# Greedy Algorithms

A greedy algorithm commits to a choice without exploring every continuation. The saving comes from a proof: among the optimal solutions still consistent with previous choices, at least one also contains the next greedy choice. A plausible local score alone provides no such guarantee. Choosing the earliest finishing activity works for maximizing the number of compatible activities; choosing the highest value per kilogram works when goods are divisible. Changing either objective or feasibility rule can invalidate the proof.

Read [[sorting-algorithms]], [[big-o-complexity]] and [[arrays-strings]] first. This chapter develops exchange arguments through intervals and fractional packing, then introduces frontier and elimination invariants. Huffman coding and matroids connect these arguments to [[heaps-priority-queues]], [[minimum-spanning-tree]] and [[dynamic-programming]]. The examples use explicit input contracts so that boundary conditions remain part of the algorithm being proved.

## From a promising rule to a correctness argument

Specify the feasible solutions, the quantity being optimized, and the information a choice removes. Then ask whether an optimal solution can be transformed to include the proposed choice without worsening that quantity. This is the *greedy-choice property*. After fixing that choice, the remaining problem must have an appropriate optimal substructure: replacing a suboptimal remainder with a better feasible remainder improves the whole solution.

For an exchange argument, start from an optimal solution that differs from the greedy result. Replace its first differing choice and prove both feasibility and the objective comparison. Repeat on the residual problem. A *stays-ahead* argument instead compares prefixes: after the same number of choices, the greedy solution leaves at least as much opportunity as any competitor. An invariant that merely says “the selected objects are legal” proves feasibility; it does not establish optimality. Erickson’s treatment develops these proof techniques through scheduling and coding. [Read the authored chapter](https://jeffe.cs.illinois.edu/teaching/algorithms/book/04-greedy.pdf).

A quick counterexample often saves more work than implementation. For coin denominations `{1, 3, 4}` and amount `6`, repeatedly taking the largest affordable coin produces `4+1+1`, while `3+3` uses fewer coins. Some denomination systems admit this rule, but arbitrary denominations require a different argument or a method such as the minimum-coin DP in [[dynamic-programming]]. Testing examples can disprove a rule; successful examples cannot replace a proof for every allowed input.

## Activities: exchange the first choice

An activity occupies a positive-duration half-open interval `[start, end)`. Two activities that meet at an endpoint are compatible: `[0,1)` and `[1,2)` never occupy the same instant. The objective is the largest number of selected activities, all worth one unit. Sort by finishing time, then accept each activity whose start is at least the previous selected finish. Return original input indices so that duplicate intervals retain their identities.

Let `g` be an earliest finishing activity, and let `o` be the first activity in some optimal schedule. Since `finish(g) ≤ finish(o)`, replacing `o` with `g` cannot conflict with any later activity in that schedule. The number of selected activities stays unchanged. An optimal solution therefore begins with `g`, and the same argument applies to activities starting after it finishes. Equivalently, the kth greedy finish is no later than the kth finish in any other compatible schedule of at least k activities. Kevin Wayne’s interval-scheduling slides give the exchange proof and counterexamples to earliest-start and shortest-duration rules. [See the lecture](https://www.cs.princeton.edu/~wayne/kleinberg-tardos/pdf/04GreedyAlgorithmsI.pdf).

```mermaid
flowchart LR
    A["Optimal schedule begins with o"] --> B["Earliest finish gives finish g ≤ finish o"]
    B --> C["Replace o with g: later activities still fit"]
    C --> D["Same count; solve the compatible suffix"]
```

The sentinel for “no activity selected” must represent absence. Initializing the last finish to zero wrongly discards activities before time zero. Zero-duration activities are rejected here because empty half-open intervals would require a separate feasibility convention. Sorting a copy preserves the caller’s order. Python’s unbounded integers avoid endpoint arithmetic overflow; the comparisons require no subtraction.

```python
from greedy_models import select_activities, minimum_removals

slots = [(-5, -3), (-3, -1), (-5, 0), (-1, 2)]
chosen = select_activities(slots)
assert chosen == (0, 1, 3)
assert all(slots[a][1] <= slots[b][0] for a, b in zip(chosen, chosen[1:]))
assert minimum_removals(slots) == 1
assert slots[0] == (-5, -3)  # Input order survives selection.
```

Minimum removals to obtain a compatible set is `n − maximum compatible count`, under the same interval convention and unit removal costs. Weighted interval scheduling changes the objective. With `[0,3)` worth 10 and `[0,1)`, `[1,3)` worth 3 each, earliest finish chooses value 6 instead of 10. The appropriate DP is `best[i] = max(best[i−1], weight[i] + best[p(i)])`, where `p(i)` is the last compatible predecessor after sorting by finish. See [[dp-patterns]] for the state and reconstruction viewpoint.

The Java implementation uses `Comparator.comparingLong`, followed by explicit tie breakers. Casting an endpoint difference to `int` can reverse the ordering; subtracting `long` endpoints can overflow before the cast. Direct comparator methods express the actual ordering contract. [See the official comparator API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/Comparator.html).

```java
import java.util.List;
import greedystudy.GreedyJava;

public class ActivityExample {
    public static void main(String[] args) {
        var slots = List.of(new GreedyJava.Slot(0, Long.MAX_VALUE),
                            new GreedyJava.Slot(Long.MIN_VALUE, -1));
        if (!GreedyJava.activities(slots).equals(List.of(1, 0)))
            throw new AssertionError("Both activities must survive endpoint ordering");
    }
}
```

## Similar intervals, different questions

Interval union and minimum arrow placement use **closed** intervals `[start, end]` in this chapter. A point interval `[2,2]` is allowed, and `[1,2]` intersects `[2,3]`. For union, sort by start and extend the current component while the next start is at most its end. The maintained component equals the union of the overlapping prefix; this is a sweep invariant rather than a choice maximizing a score.

For arrow placement, select as few points as possible so that every interval contains a selected point. Sort by right endpoint and put the next point at the first uncovered interval’s right endpoint `r`. Any solution must hit that interval somewhere at `p ≤ r`. Moving this hit to `r` preserves coverage of every still-uncovered interval it previously hit: each has right endpoint at least `r`, and its left endpoint is at most `p`. Continue after discarding intervals containing `r`.

The implementation returns the chosen points and the original indices of intervals that forced new points. Those witness intervals are pairwise disjoint: each next witness starts strictly after the previous selected endpoint. Every solution needs a different arrow for each witness. Because the returned arrows meet that lower bound, the witnesses provide a directly checkable optimality certificate.

| Question | Endpoint convention | Meaning of touching | Result for `(1,2), (2,3)` |
|---|---|---|---|
| Maximum compatible activities | Half-open; positive duration | Compatible | Two activities |
| Union of closed intervals | Closed; points allowed | One connected component | `[1,3]` |
| Minimum stabbing points | Closed; points allowed | One point can hit both | Point `2` |

```kotlin
import greedystudy.*
import java.math.BigInteger

fun main() {
    fun b(x: Long) = BigInteger.valueOf(x)
    val slots = listOf(Interval(b(1), b(2)), Interval(b(2), b(3)))
    check(activities(slots) == listOf(0, 1))
    check(mergeClosed(slots) == listOf(Interval(b(1), b(3))))
    check(stabClosed(slots).points == listOf(b(2)))
    check(slots.size == 2)
}
```

Activity selection, closed union and stabbing take `O(n log n)` comparisons with sorting, followed by a linear scan. Returning sorted indices, merged components or certificates uses up to `O(n)` storage. Calling the scan constant-space while silently excluding the sort copy and returned witness would hide useful implementation costs.

## Fractional packing: exchange mass, not whole objects

Each item has positive weight `wᵢ`, nonnegative value `vᵢ`, and an allowed fraction `0 ≤ xᵢ ≤ 1`. With capacity `C ≥ 0`, maximize `Σvᵢxᵢ` subject to `Σwᵢxᵢ ≤ C`. Sort by descending density `vᵢ/wᵢ` and fill available capacity in that order. Zero-value items can be left unused because the constraint does not require filling the bag.

Suppose a solution takes positive weight from a lower-density item while a higher-density item remains partly available. Transfer an equal amount of weight from the former to the latter. Feasibility is preserved and value cannot decrease. Repeating this exchange yields the density-ordered solution. With equal densities, several allocations can be optimal; deterministic tie breaking makes the returned witness reproducible.

For `(weight,value)` pairs `(10,60), (20,100), (30,120)` and capacity 50, take the first two and two thirds of the third: value 240. With indivisible items, density-first takes the first two for 160, while the second and third give 220. The exchange depended on the ability to transfer arbitrary amounts of weight. A whole-item decision does not allow that transfer; see the one-use knapsack recurrence in [[dynamic-programming]].

```python
from fractions import Fraction
from greedy_models import fractional_knapsack, minimum_jumps, can_jump

allocation = fractional_knapsack([(10, 60), (20, 100), (30, 120)], 50)
assert allocation.fractions == (1, 1, Fraction(2, 3))
assert allocation.value == 240
assert fractional_knapsack([(3, 1)], Fraction(1, 2)).value == Fraction(1, 6)
assert minimum_jumps([2, 3, 1, 1, 4]) == 2
assert minimum_jumps([0, 1]) is None
assert not can_jump([])
```

Python accepts exact integer or `Fraction` weights, values and capacity; floating inputs are rejected. Kotlin accepts integer units and returns normalized rational values using `BigInteger`. Comparing densities with cross products avoids rounding, and arbitrary-precision multiplication avoids fixed-width cross-product overflow. Sorting costs `O(n log n)` comparisons; the bit cost depends on the sizes of these integers and fractions. [Python documents rational arithmetic](https://docs.python.org/3/library/fractions.html), and [Java documents BigInteger semantics](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/math/BigInteger.html).

## Jump games: summarize a breadth-first frontier

At index `i`, a nonnegative integer `a[i]` permits landing at any index from `i+1` through `i+a[i]`, clipped to the last index. This “any smaller forward jump” rule matters: exact-length jumps, negative moves or landing costs define different problems. Reachability needs only the farthest index attainable so far. If the scan reaches an index beyond that frontier, no earlier reachable index can cross the gap.

Minimum jumps adds a layer boundary. All indices through `current_end` are reachable within the current jump count. While scanning that layer, accumulate the farthest endpoint obtainable with one more jump. On reaching `current_end`, advance the boundary once and increment the count. This compresses [[dfs-bfs-patterns]] layers because the reachable forward indices form a contiguous prefix. It does not choose one locally longest jump and discard the other landings.

```mermaid
flowchart LR
    A["Start 0: reach through 2"] --> B["One-jump layer: inspect indices 1 and 2"]
    B --> C["Index 1 extends the next frontier through 4"]
    C --> D["Last index reached in two jumps"]
    B --> E["No extension at a boundary means unreachable"]
```

For `[2,3,1,1,4]`, the first layer ends at 2; scanning indices 1 and 2 extends the second layer through 4. A singleton needs zero jumps. Empty input is declared unreachable, and an unreachable nonempty target returns `None` in Python or `null` in Kotlin. Nonnegative arbitrary-size jumps are validated and clipped before conversion to an array index. Both algorithms scan at most `n` positions with constant frontier state. Their input normalization and numeric representation costs are accounted for with the implementation details below.

## Circular gas: discard an entire failed block

Station `i` supplies `gas[i]` units before traveling to the next station at cost `cost[i]`. The arrays have equal length and nonnegative integer entries. Start with an empty tank, allow unlimited tank capacity, and seek any feasible starting station for one complete circuit. Empty input has no starting index. A finite tank or permission to borrow fuel would change the model.

Maintain the current candidate start `s`, its running balance, and the total net fuel. If the candidate first fails after station `j`, every candidate `k` between `s` and `j` also fails by that point. Write `P(k)` for the net balance from `s` up to, but excluding, `k`. All such earlier prefixes are nonnegative because `j` is the first failure. The balance from `k` through `j` is `P(j+1) − P(k)`, so every one of these starts is infeasible even though their deficits can differ.

```mermaid
flowchart LR
    A["Candidate s; all earlier balances nonnegative"] --> B["First negative balance after station j"]
    B --> C["Every start from s through j also fails"]
    C --> D["Reset candidate to j + 1 and balance to zero"]
    D --> E["Negative total: impossible; otherwise finish the circuit"]
```

To prove that a nonnegative total suffices, choose a boundary after a minimum cumulative net sum. All nonwrapped balances from that boundary onward are nonnegative because no later prefix is smaller. After wrapping, add the nonnegative total to the difference between an earlier prefix and that minimum; the balance remains nonnegative. The reset scan finds such a feasible boundary without trying every start. With gas `[1,2,3,4,5]` and cost `[3,4,5,1,2]`, start 3 gives successive balances `3,6,4,2,0`. The scan takes `O(n)` arithmetic operations and constant frontier state; it does not promise a unique feasible start.

## Partition labels: close a dependency interval

Partition a string into as many consecutive pieces as possible so that each label occurs in only one piece. Record the last position of every label. As the current piece grows, extend its required end to include the last occurrence of every label encountered. The first position equal to that end is the earliest legal cut. Cutting there leaves the largest possible suffix for further pieces; postponing it cannot increase the number of pieces.

The sample `😀a😀b` becomes `("😀a😀", "b")`. Python iterates Unicode code points, and Kotlin explicitly converts to code points before finding positions. A fixed 26-entry array would impose an alphabet restriction absent from this model. Code points are not necessarily human-perceived grapheme clusters: an application partitioning displayed characters must define and tokenize those clusters first. Last-position storage is `O(u)` for `u` distinct labels; scanning and constructing all returned pieces take `O(n)` code-point work and output space.

## Uniform cooldown: lower bounds with a matching construction

A collection of `N` unit-duration jobs has string labels, and one processor runs at most one job per integer slot. All jobs are ready at time zero, arbitrary reordering is allowed, and equal labels require at least `d ≥ 0` intervening slots. Let `f` be the largest label frequency and `m` the number of labels occurring `f` times. For nonempty input, the minimum schedule length is

`max(N, (f−1)(d+1) + m)`.

The first lower bound counts jobs. For the second, each of the `m` most frequent labels has its last occurrence at or after slot `(f−1)(d+1)`, when slots are numbered from zero. Their last occurrences occupy distinct slots, so the latest is at least that boundary plus `m−1`. The empty schedule is handled separately as length zero.

A construction proves these bounds attainable. If `f=1`, run every job once. Otherwise form `f` rows that each begin with the same ordered list of the `m` most frequent labels. The last row contains only that list. Place each other label’s copies into the first `f−1` rows. Fill additional columns **bottom to top** before opening the next column. Each such label has at most `f−1` copies, so it occupies distinct rows; when it crosses a column boundary, its column position increases as row time increases. Pad every row except the last to at least `d+1` slots, then concatenate.

Every repeated label is separated by at least the preceding row’s length. The first `f−1` unpadded row lengths differ by at most one. If their shortest length is already at least `d+1`, no idle slots are needed and the length is `N`. Otherwise padding makes all those rows length `d+1`, which attains the other bound. This constructs a valid optimum rather than assuming that a lower bound must be achievable. The Python reference exposes both the length and this witness; `None` denotes an idle slot.

```python
from collections import Counter
from greedy_models import cooldown_length, cooldown_schedule

jobs = tuple("AAABBB")
schedule = cooldown_schedule(jobs, 2)
assert schedule == ("A", "B", None, "A", "B", None, "A", "B")
assert len(schedule) == cooldown_length(jobs, 2) == 8
assert Counter(x for x in schedule if x is not None) == Counter(jobs)
last = {}
for time, label in enumerate(schedule):
    if label is not None:
        assert label not in last or time - last[label] >= 3
        last[label] = time
```

Frequency counting requires `O(N)` work and `O(u)` map storage. Materializing the witness additionally requires time and space proportional to its length, including idles. Large cooldowns can make that output much larger than `N`. Different job durations, deadlines, release times, precedences, multiple processors or label-specific cooldowns require another scheduling model. A production queue does not inherit this formula merely because it has a cooldown setting. [[os-processes-threads]] and [[concurrency-fundamentals]] connect the simplified model to real execution constraints.

## Huffman coding: merge the least frequent siblings

Given fixed positive integer symbol frequencies, construct a binary prefix-free code minimizing `Σ frequency(symbol) × code_length(symbol)`. Prefix-free means no codeword starts another codeword, so a decoder can emit a symbol when it reaches a leaf. Huffman’s rule repeatedly removes the two least frequent nodes from a min-heap, replaces them with a parent carrying their summed frequency, and finally labels left and right edges with bits.

In an optimal full binary code tree with at least two symbols, two deepest sibling leaves can carry the two least frequencies: exchanging a less frequent symbol into a deeper position cannot increase weighted length. Collapse those siblings into a single symbol of their combined frequency. Because every expansion adds exactly that combined weight to the objective, an optimal tree for the collapsed problem expands to an optimal tree for the original one. This establishes the recursive greedy step. Dasgupta, Papadimitriou and Vazirani develop this argument in their authored text; Princeton’s implementation illustrates the heap/tree organization. [Read the textbook chapter](https://people.eecs.berkeley.edu/~vazirani/algorithms/chap5.pdf) and [inspect the implementation](https://algs4.cs.princeton.edu/55compression/Huffman.java.html).

```mermaid
flowchart TB
    Root["100"] -->|0| F["F: 45 — code 0"]
    Root -->|1| N55["55"]
    N55 -->|0| N25["25"]
    N55 -->|1| N30["30"]
    N25 -->|0| C["C: 12 — code 100"]
    N25 -->|1| D["D: 13 — code 101"]
    N30 -->|0| N14["14"]
    N30 -->|1| E["E: 16 — code 111"]
    N14 -->|0| A["A: 5 — code 1100"]
    N14 -->|1| B["B: 9 — code 1101"]
```

For frequencies `5,9,12,13,16,45`, the merge weights `14,25,30,55,100` sum to 224 bits for one occurrence multiset. Different tie choices can produce different optimal codebooks. The references use a serial number to break heap ties, so tied priorities never require comparing tree objects. [Python’s heap documentation explains this priority-queue pattern](https://docs.python.org/3/library/heapq.html).

```python
from greedy_models import huffman, encode, decode

coding = huffman({"A": 5, "B": 9, "C": 12, "D": 13, "E": 16, "F": 45})
assert coding.weighted_bits == coding.merge_cost == 224
bits = encode("FACE", coding)
assert decode(bits, coding) == tuple("FACE")
assert huffman({"x": 7}).codes == (("x", "0"),)
```

An empty alphabet returns an empty codebook. For one symbol, this implementation deliberately uses the nonempty codeword `0`, enabling a raw bitstream round trip without a separately stored symbol count. Its weighted cost is the frequency, while the tree’s merge cost is zero. Equality of merge cost and weighted cost applies to alphabets with at least two symbols under this convention. The decoder rejects invalid branches, truncated final codewords and malformed prefix codebooks.

Heap construction and merging require `O(u log u)` operations for `u` symbols. Explicitly constructing all code strings can take `O(u²)` characters for a highly unbalanced tree, and intermediate prefix strings can also incur quadratic work; tree nodes alone use `O(u)` storage. Encoding and decoding additionally depend on the message and bitstream lengths. This is an optimal binary prefix code for the stated fixed frequencies, without a code-length limit or model/header cost. It does not establish optimality among all compression methods. DEFLATE combines LZ77 matching with Huffman coding and imposes format-specific code-length limits; the tutorial is not a DEFLATE encoder. [See RFC 1951](https://www.rfc-editor.org/rfc/rfc1951.html).

## Matroids explain a family of greedy guarantees

A finite matroid consists of a ground set `E` and independent subsets `I` satisfying three axioms: the empty set is independent; subsets of independent sets are independent; and whenever `A,B ∈ I` with `|A| < |B|`, some element of `B − A` can be added to `A` while preserving independence. The last axiom is augmentation. It rules out a small feasible set getting trapped while a larger feasible set exists.

For a finite hereditary system, processing elements by descending nonnegative weight and adding an element whenever independence is preserved gives a maximum-weight independent set for every such weight assignment exactly when the system is a matroid. Optional independent-set optimization can skip negative weights. A maximum-weight *basis* has a fixed required rank and may need negative-weight elements. Goemans’s authored notes derive the weighted guarantee and explain the graphic matroid. [Read the MIT notes](https://math.mit.edu/~goemans/18433S15/matroid-notes.pdf). These objective domains require different handling of negative weights. Edmonds’s 1971 paper is a foundational reference for this connection; its bibliographic identity is verified here without claiming a full-paper review. [See the paper metadata](https://api.crossref.org/works/10.1007/BF01584082).

Nonoverlapping activity sets are hereditary but **are not generally a matroid**. Take `A = {[0,3)}` and `B = {[0,1), [1,3)}`. Both sets are compatible internally and `|A| < |B|`, but neither member of `B` can augment `A`. Earliest-finish activity selection still has its cardinality exchange proof. A successful greedy algorithm need not arise from the generic weighted-matroid theorem.

Forests in an undirected graph form a graphic matroid. Kruskal’s algorithm sorts edges by increasing weight and accepts an edge joining two components. Avoiding a cycle establishes independence; the weight order and the cut/exchange property establish minimum total weight. Accepting an arbitrary acyclic edge is insufficient: in a triangle with edge weights `1,2,100`, selecting `100` first can force an expensive tree. See [[minimum-spanning-tree]] for disconnected forests, ties and the safe-cut proof, and [[union-find-pattern]] for efficient independence checks. Huffman coding has its own sibling exchange argument and contraction step; it is not justified by calling every greedy construction a matroid.

## Implement, verify, and extend the model

The complete [Python reference](../examples/greedy_models.py) includes all interval, packing, jump, gas, partition, scheduler and Huffman routines, along with the scheduler witness and Huffman codec. [Kotlin](../examples/GreedyAlgorithms.kt) retains all original algorithm families with exact numeric arithmetic; [Java](../examples/GreedyJava.java) retains activity selection. Kotlin uses `BigInteger` so the examples’ sums, density products and cooldown lengths do not silently wrap.

Space bounds for a scan must be separated from the adapters around it. Python snapshots the jump and gas iterables and validates a full job tuple for cooldown counting, adding linear storage in the respective input length. The Kotlin versions operate on supplied lists directly; output witnesses and arbitrary-precision numeric representations contribute their own storage in both languages.

```kotlin
import greedystudy.*
import java.math.BigInteger

fun main() {
    fun b(x: Long) = BigInteger.valueOf(x)
    val allocation = fractionalKnapsack(
        listOf(Item(b(10), b(60)), Item(b(20), b(100)), Item(b(30), b(120))), b(50))
    check(allocation.value == Rational.of(b(240)))
    check(minimumJumps(listOf(2L, 3L, 1L, 1L, 4L).map(::b)) == 2)
    check(minimumJumps(listOf(b(0), b(1))) == null)
    check(gasStart(listOf(b(2), b(0)), listOf(b(1), b(1))) == 0)
    check(partitionLabels("😀a😀b") == listOf("😀a😀", "b"))
    check(cooldownLength(listOf("A", "A"), b(2)) == b(4))
    check(huffman(mapOf("A" to b(1), "B" to b(2))).weightedBits == b(3))
}
```

Run the combined checks from the vault root with `python3 100-foundations/cs-fundamentals/examples/check_greedy.py`. They compare activity counts with all indexed subsets, stabbing with endpoint covers, fractional values with extreme-point candidates, jump counts with BFS, circular starts with every candidate, partitions with all cuts, and scheduling with an independent state-space BFS. Huffman costs are compared with all possible pair-merge orders for small alphabets. Kotlin and Java checks exercise native contracts; the complete chapter programs are compiled and run rather than treated as decorative snippets.

Practice by changing one assumption at a time. Give activities weights and derive the predecessor DP; change closed arrows to half-open intervals and explain why choosing a right endpoint is no longer a valid hit. Require exact jump lengths and locate the lost contiguous-frontier property. Add finite tank capacity and find a route with nonnegative total fuel that is nevertheless impossible. For Huffman, compare tree cost with the cost of transmitting its codebook, then investigate length-limited coding. These variations expose the boundary of each proof.

The original harder practice problems offer three further proof exercises. In Candy, require positive integer allocations and strictly more candy than each lower-rated adjacent neighbor; derive the necessary bounds from both directions before combining them. In Patching Array, assume sorted positive integers and track the consecutive sums already representable, then explain how adding the first missing value expands that prefix. In IPO, distinguish a project’s eligibility threshold from money spent: when profits are nonnegative and at most a fixed number of projects may be selected, compare the future eligible sets after two different currently affordable choices. Each exercise needs its own feasibility and objective argument.

Greedy, DP and [[backtracking]] trade different kinds of search work: a correct greedy proof removes alternatives permanently, whereas DP retains multiple sufficient states and reuses their results. Backtracking explores alternatives and can prune the search with bounds or constraints, so the appropriate method depends on the formulation and its structure. The useful question is which information can be discarded while preserving an optimal answer, and what invariant makes that discard safe.

For historical context, David Huffman’s *A Method for the Construction of Minimum-Redundancy Codes* appeared in 1952. [The primary bibliographic record verifies the title, author and date](https://api.crossref.org/works/10.1109/JRPROC.1952.273898). Continue with [[backtracking]] for explicit alternative exploration, [[dp-patterns]] for recurring state models, and [[dp-optimization]] for proofs that reduce a DP transition search after the state model is already correct.
