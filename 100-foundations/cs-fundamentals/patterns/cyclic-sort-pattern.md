---
title: "Cyclic Sort and Dense-Key Placement"
created: 2026-02-08
modified: 2026-11-01
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - in-place-algorithms
  - index-value-mapping
  - permutation-cycles
  - array-manipulation
  - constant-space
prerequisites:
  - "[[arrays-strings]]"
  - "[[sorting-algorithms]]"
  - "[[big-o-complexity]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[sorting-algorithms]]"
  - "[[arrays-strings]]"
  - "[[hash-tables]]"
reading_time: 56
---

# Cyclic Sort Pattern

A small integer can describe both a value and the array position reserved for it. For values `1..n`, reserve index `value-1`; for values `0..n-1`, reserve index `value`. Repeatedly exchanging an eligible value with the occupant of its home builds a useful placement without allocating a separate membership table. What the placement proves depends on the input domain and the query, so the same loop does not unconditionally sort every bounded array.

Begin with [[arrays-strings]], [[sorting-algorithms]] and [[big-o-complexity]]. The chapter develops full permutation sorting, one missing value, all missing values, one duplicate, duplicate reports, the first missing positive and a duplicate/missing pair. [[fast-slow-pointers-pattern]] supplies a read-only alternative for the bounded duplicate problem, while [[hash-tables]] supplies more general membership and frequency representations.

## A home address is a domain contract

An array of length `n` containing each value `1..n` exactly once is a permutation. Its home mapping is bijective, so following destinations decomposes the positions into disjoint cycles. Merely saying that every value lies in `1..n` does not establish a permutation because repetitions can leave some homes absent.

For a multiset, the useful postcondition is that every present value has one representative at its home. Extra occurrences remain elsewhere, and the whole array need not be sorted. For `[3,3,1,1]`, the supplied placement yields `[1,3,3,1]`: values 1 and 3 have homes, while positions for 2 and 4 remain mismatched. An earlier skipped mismatch can also be filled later, so the general invariant is about permanently settled homes rather than an entirely correct processed prefix.

| Query | Input and home rule | Meaning of a mismatch |
|---|---|---|
| Permutation sorting | Each `1..n` exactly once; home `v-1` | Invalid permutation if any remain. |
| All missing values | Length `n`, values in `1..n`; home `v-1` | The index’s expected value is absent. |
| One missing value | `n` distinct values from `0..n`; place only `v<n` at `v` | The index is missing; `n` has no physical home. |
| First missing positive | Arbitrary integers; place only `1<=v<=n` | The first expected positive value is absent. |

Dense intervals can also be translated by a known offset, but compressing arbitrary sparse keys requires its own work and storage. UUIDs or huge scattered identifiers do not become constant-size array addresses merely because they are identifiers. The query can nevertheless justify ignoring large values, as the first-missing-positive proof below demonstrates.

## A successful swap settles a home permanently

Read the current value at cursor i again. Check its range before computing a home index, then swap only when that home does not already hold the same value. Keep `i` unchanged after a swap because the displaced occupant still needs examination. Advance only when the current value is outside this query’s range or its home already holds an equal representative.

```mermaid
flowchart LR
 A["One iteration with i < n: read current value"] --> B{"Eligible for a physical home?"}
 B -- No --> C["Advance i"]
 B -- Yes --> D["Cache home index"] --> E{"Home already holds the value?"}
 E -- Yes --> C
 E -- No --> F["Swap; re-examine the same i"] --> A
```

Let `F` count positions already containing their expected home value. A successful swap sends value `v` to its home, whose old occupant was different. It cannot evict an already correct value, because a correct occupant there would also be `v` and the equality guard would prevent the swap. The source position was not correct either; if it were, its home would be itself. Thus `F` increases by at least one and never decreases.

This potential argument bounds successful swaps by n, while the cursor advances exactly n times. That proves linear work under constant-cost integer access without assuming each occurrence moves only once. The optional diagnostic trace copies whole arrays and can instead retain quadratic data; those snapshots are not part of the ordinary constant-workspace scan.

```python
from cyclic_placement_models import place
values = [3, 1, 5, 4, 2]
report = place(values, trace=True)
assert report.swaps == 3 and report.advances == 5
assert [event[3] for event in report.events] == [
    (5, 1, 3, 4, 2), (2, 1, 3, 4, 5), (1, 2, 3, 4, 5)
]
assert values == [1, 2, 3, 4, 5]
```

```mermaid
flowchart LR
 A["[3,1,5,4,2]; F = 1"] --> B["[5,1,3,4,2]; F = 2"] --> C["[2,1,3,4,5]; F = 3"] --> D["[1,2,3,4,5]; F = 5"]
```

In this trace, the occurrence of 5 moves from index 2 to index 0 and then to index 4. It therefore moves twice before it becomes permanent. The final swap settles two homes, so neither “every occurrence moves once” nor “every swap fixes exactly one position” is the correct proof.

Python’s [assignment rules](https://docs.python.org/3/reference/simple_stmts.html#assignment-statements) also explain why caching the destination matters. In `a[i], a[a[i]-1] = a[a[i]-1], a[i]`, right-hand values are evaluated first but targets are assigned left to right. Assigning `a[i]` changes the expression used for the second target. On `[2,3,1]` with `i=0`, that shortcut produces `[3,3,2]` and loses a value. Caching `j=a[i]-1` before `a[i],a[j]=a[j],a[i]` is safe; the examples cache that index before assignment.

## Permutation cycles count swaps, not every kind of write

For a genuine permutation, a cycle of length `L` needs exactly `L-1` swaps in this placement algorithm. If the permutation has `c` cycles including fixed points, the total is `n-c`, not always `n-1`. A swap can increase a permutation’s cycle count by at most one, while the identity permutation has n cycles, so n-c is also a lower bound on unrestricted swaps. The reversed five-element input `[5,4,3,2,1]` has two two-cycles and one fixed point, so it needs two swaps. The original `[3,1,5,2,4]` example is a five-cycle and needs four.

Fewest unrestricted swaps and fewest array assignments are different objectives. On `[2,3,1]`, two swaps perform four logical array stores, while holding one displaced value allows a three-store rotation. This counts source-level stores rather than physical flash writes or measured runtime, because representation and execution can change the actual hardware cost.

```mermaid
flowchart TB
 subgraph cycle["Permutation [2,3,1]: one cycle of length 3"]
  direction LR
  X["Index 0: value 2"] --> Y["Index 1: value 3"] --> Z["Index 2: value 1"] --> X
 end
 cycle --> B["Swap placement: L-1 = 2 swaps; four array stores"]
 subgraph rotation["Hold one displaced value"]
  direction LR
  C["Hold 2; write index 1 = 2; hold 3"] --> D["Write index 2 = 3; hold 1"] --> E["Write index 0 = 1; three stores"]
 end
 cycle --> rotation
```

The linear bound relies on direct integer addressing, even though the code still performs equality and range comparisons. It therefore does not contradict the comparison-only sorting lower bound. MIT’s [linear-time sorting route](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/resources/mit6_006f11_lec07/) and [lecture notes](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/bf7d79105762bf79bbc0925438e1468a_MIT6_006F11_lec07.pdf) derive that distinction. Sedgewick–Wayne’s [key-indexed counting material](https://algs4.cs.princeton.edu/51radix/) develops a different integer-key algorithm that accumulates frequencies and supports stable redistribution with extra storage.

Key-only counting sort for a range of K keys uses K counters and O(n+K) work; stable redistribution of records commonly also materializes n output records. Dense home placement instead uses the input slots as membership state, so it trades ownership and domain restrictions for those counters.

A full permutation has distinct keys, so equal-key stability is vacuous there. Extending home placement to labelled duplicate records does not establish stable ordering: `[2A,2B,1C]` can become `[1C,2B,2A]`. Choose a sorting algorithm and storage policy that actually preserve equal-key order when the payloads make it meaningful.

## One missing value has one more candidate than slots

For `n` array positions and distinct values from `0..n`, the candidate universe contains `n+1` values but only `n` physical homes. Value n has no physical home. It remains valid input, so the placement leaves it as a sentinel while putting every smaller present value at its own index. Afterward, the first position not containing its own index is the missing value; if all positions match, the missing value is `n`.

```mermaid
flowchart LR
 A["Input [3,0,1]; n = 3; values 0..3"] --> B["Skip 3; place 0: [0,3,1]"] --> C["Skip 3; place 1: [0,1,3]"] --> D["Index 2 mismatches; missing 2; index 3 does not exist"]
```

The checked function validates the range before mutation and verifies distinctness after placement. On a valid input, every mismatch must contain sentinel `n`, and there can be at most one such position. Another value at a mismatch proves a repeated key, while multiple sentinel positions prove repeated `n`. This gives a complete linear check without allocating a set, although a shape error can be discovered after the array was rearranged.

The example `[4,3,2,6,1]` illustrates why declaring the universe matters. It is invalid for the length-five `0..5` single-missing contract, but its first missing positive is legitimately 5. It also has one missing value in the different universe `1..6`; that interpretation needs an explicitly shifted mapping rather than silently changing the range.

## Missing homes and duplicate reports answer different questions

For length `n` with values in `1..n`, every mismatch `a[i] != i+1` proves that `i+1` is absent. The value occupying that mismatch is an extra occurrence, because its own home already holds the same value. A value occurring `r` times therefore appears `r-1` times in this excess-occurrence report.

On the original `[4,3,2,7,8,2,3,1]`, placement gives `[1,2,3,4,3,2,7,8]`. The missing values are `[5,6]`, while the mismatch scan emits duplicate values `[3,2]`. A problem allowing arbitrary result order accepts that output; a sorted displayed answer must not be mistaken for the scan’s actual order.

```mermaid
flowchart LR
 A["[1,1,1,1]: one canonical home and three extras"] --> B["Missing homes: 2,3,4"]
 A --> C["Excess occurrences: 1,1,1"]
 A --> D["Unique repeated values: 1"]
```

Under an at-most-twice promise, excess occurrences already list each repeated value once. For arbitrary multiplicities, the supplied unique-report variant temporarily negates a repeated value’s canonical home when it is first reported. A negative home means that value was already emitted, while taking the magnitude lets the scan recognize marked canonical positions correctly. Its [finally cleanup](https://docs.python.org/3/reference/compound_stmts.html#finally) restores positive keys even if reporting exits exceptionally, while retaining the placement rather than restoring the original order.

The input keys are positive and bounded. Negating one therefore cannot create `Int.MIN_VALUE`, and cleanup can restore its magnitude without losing an original negative sign. It is a separate technique from ignoring arbitrary negatives in first-missing-positive search. A k-value result uses O(k) output slots. A single accumulation pass also avoids the hidden intermediate index list that chaining `filter().map()` would retain.

```python
from cyclic_placement_models import disappeared, excess_duplicates, find_duplicates, corrupt_pair
assert disappeared([4, 3, 2, 7, 8, 2, 3, 1]) == [5, 6]
assert excess_duplicates([1, 1, 1, 1]) == [1, 1, 1]
assert find_duplicates([1, 1, 1, 1]) == [1]
assert find_duplicates([4, 3, 2, 7, 8, 2, 3, 1]) == [3, 2]
assert corrupt_pair([3, 1, 2, 5, 2]) == (2, 4)
assert corrupt_pair([1, 2, 3]) is None
```

A single duplicate/missing pair is exactly one mismatched position after bounded placement. The checked function returns `(duplicate,missing)`, returns no pair on a full permutation and rejects multiple missing homes. The Kotlin adapter preserves the original `[-1,-1]` no-corruption convention, while Python uses `None`. These are explicit absence contracts rather than candidate keys.

## First missing positive ignores keys for a reason

For any `n` integers, the smallest absent positive lies in `1..n+1`: if all first `n` positives are present, the next one is absent. Only values `1..n` need physical homes, so zero, negatives and larger values can be left as displaced occupants. The [MEX exposition](https://cp-algorithms.com/sequences/mex.html) gives the related zero-based smallest-absent-value bound.

```mermaid
flowchart LR
 A["3,4,-1,1"] --> B["-1,4,3,1"] --> C["-1,1,3,4"] --> D["1,-1,3,4"] --> E["First mismatch at index 1; answer 2"]
```

Check eligibility before indexing, then recompute the home after every swap. A skipped negative occupant does not imply a duplicate positive value, so the bounded-multiset interpretation of every mismatch cannot be reused blindly. The examples `[3,4,-1,1]` and `[7,8,9,11,12]` return 2 and 1, respectively; empty input returns 1.

The native program checks the range before subtracting an index and returns `Long` so the possible `n+1` answer is widened before addition. Kotlin’s [numeric rules](https://kotlinlang.org/docs/numbers.html) explain why widening after an overflow is too late. An old implementation that computed an unused wrapped index but guarded its dereference can still be correct; checking before subtraction states the indexing proof more directly.

## Mutation, validation and alternative representations

The in-place permutation API validates types and ranges before writes, but verifies the stronger permutation shape after rearrangement. It can therefore reject `[2,2,1]` after changing it to `[1,2,2]`. A copy adapter provides caller-preserving success and failure with corresponding linear storage. Read-only access and constant auxiliary words are different requirements, so caller choice should make both visible.

```mermaid
flowchart LR
 A["Range/type phase"] --> B["Invalid [2,1,0]: reject before writes"]
 A --> C["Valid range: [2,2,1]"] --> D["Place [1,2,2]; reject non-permutation shape"]
 E["Copy adapter"] --> F["Run the same checks on owned copy; original stays unchanged"]
```

The caller must own the mutable array exclusively during placement or sign marking, because aliases can observe intermediate homes and negative markers.

The early-return duplicate finder uses `n+1` positions containing `1..n`. The duplicate can be returned immediately. Placement of the remaining values is then unfinished, because the equality test already supplies the promised witness. Floyd’s alternative follows a stable implicit successor relation without modifying that input. In-place placement sends v to index v-1, whereas the read-only reduction uses a[i] as its next index; their input promises overlap but their transitions and mutation contracts differ.

XOR-based methods also have more scope than “one missing number only”: suitable promises allow partitioning checksums to recover several anomaly candidates. They still need a multiplicity and disambiguation proof, and a checksum alone is not a general missing-value or frequency report. See [[bit-manipulation]] for those contracts rather than assuming every placement query has an interchangeable XOR solution.

Backend identifiers need a semantic universe before any batch gap report is meaningful. [PostgreSQL sequences](https://www.postgresql.org/docs/current/functions-sequence.html) can legitimately leave gaps after aborted or conflicting inserts, so an absent identifier is not by itself evidence of a missing committed record. [TCP sequence arithmetic](https://www.rfc-editor.org/rfc/rfc9293.html) wraps modulo its sequence space and uses receive-window rules; dense-key array placement does not implement that protocol ordering. Snapshot ownership and application meaning remain separate from a local integer permutation.

## Complete native program and further study

Save the following as `CyclicPlacement.kt`, compile with `kotlinc CyclicPlacement.kt -include-runtime -d placement.jar`, then run `java -jar placement.jar`. The complete program defines every helper and includes the seven core families, a copy adapter and unique/excess duplicate reports. Kotlin’s [array documentation](https://kotlinlang.org/docs/arrays.html) explains content comparison and mutation, which the checks use explicitly.

```kotlin
package cyclicplacement

private fun IntArray.swap(i: Int, j: Int) {
    val held = this[i]
    this[i] = this[j]
    this[j] = held
}

private fun bounded(a: IntArray, low: Int, high: Int) {
    require(a.all { it in low..high }) { "key outside declared range" }
}

// A swap fills a new home; only a non-swap advances the scan cursor.
private fun place(a: IntArray, base: Int = 1) {
    var i = 0
    while (i < a.size) {
        val value = a[i]
        val inside = if (base == 1) value >= 1 && value <= a.size
                     else value >= 0 && value < a.size
        if (inside) {
            val target = value - base
            if (a[target] != value) {
                a.swap(i, target)
                continue
            }
        }
        i++
    }
}

fun cyclicSort(a: IntArray) {
    bounded(a, 1, a.size)
    place(a)
    require(a.indices.all { a[it] == it + 1 }) {
        "not a permutation; input may already be rearranged"
    }
}

fun sortedPermutationCopy(a: IntArray): IntArray = a.copyOf().also { cyclicSort(it) }

fun missingNumber(a: IntArray): Int {
    val n = a.size
    bounded(a, 0, n)
    place(a, base = 0)
    var missing = -1
    for (i in a.indices) {
        if (a[i] != i) {
            require(a[i] == n && missing == -1) {
                "keys are not distinct; input may be rearranged"
            }
            missing = i
        }
    }
    return if (missing == -1) n else missing
}

fun findDisappearedNumbers(a: IntArray): List<Int> {
    bounded(a, 1, a.size)
    place(a)
    val result = mutableListOf<Int>()
    for (i in a.indices) if (a[i] != i + 1) result.add(i + 1)
    return result
}

fun findDuplicate(a: IntArray): Int {
    require(a.size >= 2)
    bounded(a, 1, a.size - 1)
    var i = 0
    while (i < a.size) {
        val value = a[i]
        if (value == i + 1) i++
        else {
            val target = value - 1
            if (a[target] == value) return value
            a.swap(i, target)
        }
    }
    error("pigeonhole invariant violated")
}

fun excessDuplicates(a: IntArray): List<Int> {
    bounded(a, 1, a.size)
    place(a)
    val result = mutableListOf<Int>()
    for (i in a.indices) if (a[i] != i + 1) result.add(a[i])
    return result
}

// Home-slot signs deduplicate reports, then finally restores positive keys.
fun findDuplicates(a: IntArray): List<Int> {
    bounded(a, 1, a.size)
    place(a)
    val result = mutableListOf<Int>()
    try {
        for (i in a.indices) {
            val value = if (a[i] < 0) -a[i] else a[i]
            if (value != i + 1) {
                val home = value - 1
                if (a[home] > 0) {
                    result.add(value)
                    a[home] = -a[home]
                }
            }
        }
        return result
    } finally {
        for (i in a.indices) if (a[i] < 0) a[i] = -a[i]
    }
}

// Long represents the n+1 answer without relying on practical array-size limits.
fun firstMissingPositive(a: IntArray): Long {
    place(a)
    for (i in a.indices) if (a[i] != i + 1) return i.toLong() + 1
    return a.size.toLong() + 1
}

fun findCorruptPair(a: IntArray): IntArray {
    bounded(a, 1, a.size)
    place(a)
    var duplicate = -1
    var missing = -1
    for (i in a.indices) {
        if (a[i] != i + 1) {
            require(missing == -1) { "multiple missing keys; input may be rearranged" }
            duplicate = a[i]
            missing = i + 1
        }
    }
    return intArrayOf(duplicate, missing)
}

fun main() {
    val a = intArrayOf(3, 1, 5, 4, 2)
    cyclicSort(a)
    check(a.contentEquals(intArrayOf(1, 2, 3, 4, 5)))
    check(missingNumber(intArrayOf(3, 0, 1)) == 2)
    check(findDisappearedNumbers(intArrayOf(4, 3, 2, 7, 8, 2, 3, 1)) == listOf(5, 6))
    check(findDuplicate(intArrayOf(1, 3, 4, 2, 2)) == 2)
    check(findDuplicates(intArrayOf(4, 3, 2, 7, 8, 2, 3, 1)).toSet() == setOf(2, 3))
    check(firstMissingPositive(intArrayOf(3, 4, -1, 1)) == 2L)
    check(findCorruptPair(intArrayOf(3, 1, 2, 5, 2)).contentEquals(intArrayOf(2, 4)))
    val original = intArrayOf(3, 1, 2)
    check(sortedPermutationCopy(original).contentEquals(intArrayOf(1, 2, 3)) && original[0] == 3)
    println("8 Kotlin cyclic-placement main assertions passed")
}
```

```python
from cyclic_placement_models import first_missing_positive, missing_number, find_duplicate_in_place
assert missing_number([3, 0, 1]) == 2
assert first_missing_positive([3, 4, -1, 1]) == 2
assert first_missing_positive([]) == 1
assert find_duplicate_in_place([1, 3, 4, 2, 2]) == 2
```

```python
from cyclic_placement_models import place, permutation_copy
values = [2, 3, 1]
assert 2 * place(values).swaps == 4  # Logical stores in guarded two-slot swaps.
rotation = [2, 3, 1]
held = rotation[0]
held, rotation[1] = rotation[1], held
held, rotation[2] = rotation[2], held
rotation[0] = held
assert rotation == [1, 2, 3]  # Three array stores; held is a scalar local.
original = [3, 1, 2]
assert permutation_copy(original) == [1, 2, 3]
assert original == [3, 1, 2]
```

Use Thomas Cormen’s [book and errata route](https://www.cs.dartmouth.edu/~thc/) and Steven Skiena’s [Algorithm Design Manual site](https://www.algorist.com/) to connect permutation cycles, integer sorting and representation choices to broader algorithm design. The runnable [[../examples/cyclic_placement_models.py|Python models]] provide all families and optional placement certificates; run `python3 check_cyclic_placement.py` from the examples directory for the model suite, four fragments and complete Kotlin program.

These practice links provide learning routes when their input promises are read carefully: [268: Missing Number](https://leetcode.com/problems/missing-number/), [448: All Disappeared Numbers](https://leetcode.com/problems/find-all-numbers-disappeared-in-an-array/), [287: Duplicate Number](https://leetcode.com/problems/find-the-duplicate-number/), [442: All Duplicates](https://leetcode.com/problems/find-all-duplicates-in-an-array/), [645: Set Mismatch](https://leetcode.com/problems/set-mismatch/), [41: First Missing Positive](https://leetcode.com/problems/first-missing-positive/) and [765: Couples Holding Hands](https://leetcode.com/problems/couples-holding-hands/). The couples problem minimizes swaps until each assigned pair sits together; that goal differs from sorting every identifier.

> [!question]- Why does a repeated value stop a swap rather than force another one?
> Its home already holds a representative, so another equal-value swap would not increase the settled-home potential. Advance the cursor and interpret the remaining mismatch according to the query’s input and output contract.

Continue to [[top-k-elements-pattern]] for a different objective: select a ranked subset rather than place every eligible key at a predetermined address. Return to [[patterns-overview|the pattern map]] when comparing the required ownership, domain and result-size assumptions.
