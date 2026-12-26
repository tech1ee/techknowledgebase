---
title: Sorting Algorithms and Ordering Contracts
created: 2025-12-30
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
prerequisites:
  - "[[arrays-strings]]"
  - "[[recursion-fundamentals]]"
  - "[[heaps-priority-queues]]"
  - "[[big-o-complexity]]"
  - "[[divide-and-conquer]]"
teaches:
  - sorted-permutation-and-comparator-contracts
  - stability-and-multiple-keys
  - comparison-sorting-lower-bound
  - insertion-selection-bubble-merge-quick-and-heap
  - stable-counting-and-signed-radix
  - adaptive-runs-and-introspective-fallback
  - external-sorting-and-library-guarantees
related:
  - "[[searching-algorithms]]"
  - "[[two-pointers-pattern]]"
  - "[[intervals-pattern]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
reading_time: 55
---

# Sorting Algorithms and Ordering Contracts

Sorting should return the same observations in a specified order. That sounds simple until records have several keys, equal priorities must retain their arrival order, integer comparisons overflow, or the data no longer fits in memory. An algorithm name alone does not settle those questions.

A useful sorting contract says what “before” means, whether the input changes, how equal keys are treated, and which resource bounds matter. The fastest measured method for one distribution or representation need not be the right method for another. Prefer a suitable library operation in application code, while studying implementations to understand their guarantees and failure modes.

This chapter builds on [[divide-and-conquer]] and [[heaps-priority-queues]]. Complete teaching implementations are available in [Kotlin](../examples/SortingAlgorithms.kt), [Python](../examples/sorting_models.py) and [Java](../examples/SortingJava.java). The merge and three-way quicksort implementations in the preceding chapter remain useful references; their existing verification is not counted again as new implementation work here.

## Correctness needs both order and preservation

A sorting result must be a **permutation of the input**, with adjacent outputs in nondecreasing order under the chosen comparison. Sortedness alone is insufficient: replacing `[1,2,3]` with `[1,1,1]` produces a sorted sequence but loses observations and creates duplicates.

For records, compare keys without confusing them with full object equality. Two payments can have the same amount but different IDs. A stable sort preserves their input order whenever the comparison treats their keys as equal. A sort by amount is not obliged to arrange those IDs alphabetically unless that is an additional key.

A comparator must be consistent: reversing arguments reverses the sign, greater-than relationships are transitive, and observations that compare equal must behave consistently against other observations. The [Java comparator contract](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/Comparator.html) spells out these requirements and distinguishes comparison equality from `equals`. A cyclic “rock beats scissors” relation is unsuitable for ordinary sorting.

Do not compare arbitrary `Int` values with `a-b`; the subtraction can wrap and reverse the sign. Use `compareTo`, `Integer.compare` or a key-composition API. Expensive or stateful comparisons introduce another cost or correctness issue. In particular, a comparator that consults changing external state may disagree with itself during one sort.

### Stability preserves information from an earlier order

Consider records `2:a, 1:b, 2:c, 1:d`, where the number is the key and the letter identifies the original observation. Sorting stably by the number gives `1:b, 1:d, 2:a, 2:c`. The pairs of letters retain their arrival order inside each key group.

```mermaid
block-beta
    columns 4
    Title["Stable ordering uses key equality, not whole-record equality"]:4
    A["2:a"] B["1:b"] C["2:c"] D["1:d"]
    Note["Sort by number; preserve arrival order within each key"]:4
    O1["1:b"] O2["1:d"] O3["2:a"] O4["2:c"]
```

This supports multiple passes. To obtain age ascending and name descending, stably sort by the secondary name key first, then by age. Sorting just the first character of the name is not an equivalent recipe: “Amy” and “Ann” need a full-name comparison. A tuple key with one global `reverse=True` reverses both components rather than selecting independent directions.

```python
rows = [(20, "Amy"), (20, "Ann"), (19, "Zoe"), (20, "Bob")]
by_name = sorted(rows, key=lambda row: row[1], reverse=True)
result = sorted(by_name, key=lambda row: row[0])
assert result == [(19, "Zoe"), (20, "Bob"), (20, "Ann"), (20, "Amy")]
values = [3, 1, 2]
assert values.sort() is None
assert values == [1, 2, 3]
```

Python’s [sorting guide](https://docs.python.org/3/howto/sorting.html) guarantees stable ascending and descending sorts and documents key-based sorting. Reversing an already sorted list is different: it also reverses equal-key observations. Python evaluates a supplied key once per input observation, so keys can avoid repeated expensive extraction; other APIs need their own contract checked.

Stable ordering does not automatically make a distributed result deterministic. If the input order of equal-key rows can vary, add a meaningful tie-breaker such as a unique ID when repeatable pagination or output is required. PostgreSQL’s [ordering documentation](https://www.postgresql.org/docs/current/queries-order.html) explains why an unspecified query order must not be relied on. A particular application sort does not provide database ordering guarantees elsewhere in a pipeline.

## What the comparison lower bound actually says

For `n` distinguishable observations with distinct keys, a comparison sort must distinguish `n!` possible input orders. A binary decision tree with height `h` has at most `2^h` leaves, so its worst-case height is at least `ceil(log2(n!))`, which is `Omega(n log n)`.

This is a worst-case bound for the comparison model. It does not say every input must take `n log n` comparisons, nor that an adaptive sort cannot recognize one already ordered run in linear work. Repeated keys can reduce the information that needs distinguishing. Integer digit extraction or direct indexing uses information beyond the comparison-only model, so counting and radix sorts do not contradict the bound.

Sorting is also not always the required operation. Finding one maximum takes linear work; maintaining a small top-k heap or using selection can avoid ordering every observation. A search service may rank a candidate set or select its best few results rather than sort every indexed document for each request. See [[heaps-priority-queues]] for these distinctions.

## Elementary sorts explain different invariants

Insertion sort keeps a sorted prefix and inserts the next observation into it. Move preceding values only while they are **strictly greater** than the new key; equal keys stay before the new observation. Its movement count depends on inversions, so a useful scalar-model bound is `O(n+I)` for `I` inversions. A vague phrase such as “nearly sorted” is less informative than naming this measure.

For `[5,2,4]`, insert two into `[5]` to obtain `[2,5]`, then insert four to obtain `[2,4,5]`. The implementation shifts values through a single gap rather than repeatedly sorting the whole prefix. Small subarrays often favor this simple control flow, but a universal cutoff such as fifty elements is not a theorem; library thresholds are implementation choices.

Selection sort instead scans the remaining suffix for its minimum and swaps it into the next output position. The usual version performs `n(n-1)/2` comparisons regardless of input order, with few swaps, and is unstable. A front swap on `2:a, 2:b, 1:c` produces `1:c, 2:b, 2:a` and reverses the equal-key pair.

Bubble sort exchanges out-of-order neighbors and settles a boundary after each pass. Swapping only strict inversions preserves stability. An early-exit flag makes an already sorted input linear, while its worst case remains quadratic. [Princeton’s elementary-sort chapter](https://algs4.cs.princeton.edu/21elementary/) develops the sorted-prefix and minimum-selection viewpoints. These algorithms are teaching tools and useful components of hybrids, not universal size-based recommendations.

```kotlin
import sortings.insertionSort
import sortings.selectionSort
import sortings.naturalMergeSort

data class Record(val key: Int, val id: String)
fun main() {
    val rows = listOf(Record(2, "a"), Record(2, "b"), Record(1, "c"))
    val order = compareBy<Record> { it.key }
    check(insertionSort(rows, order).map { it.id } == listOf("c", "a", "b"))
    check(selectionSort(rows, order).map { it.id } == listOf("c", "b", "a"))
    check(naturalMergeSort(rows, order).map { it.id } == listOf("c", "a", "b"))
}
```

## Merge, quick and heap sorting trade different resources

A stable merge sort recursively sorts two halves and merges them. When keys compare equal, it takes the candidate from the left half. A reusable scratch array reduces repeated allocation but still occupies `O(n)` element storage. Calling that implementation “in-place” in the strict constant-auxiliary-space sense is wrong. It may mutate the supplied array while also needing a large buffer; mutation and space are separate properties.

[Princeton’s merge-sort treatment](https://algs4.cs.princeton.edu/22mergesort/) explains the sorted-half invariant and variants. Skipping a merge when the largest left value is already no greater than the smallest right value can make fully sorted input linear for an appropriate implementation. It does not make every informal category of “almost sorted” linear. Recursive slicing also has cumulative allocation costs even when peak live storage remains linear.

Quicksort does most ordering work during partitioning. Lomuto places a pivot occurrence at a final position, whereas Hoare returns a split boundary and need not fix the pivot’s final position. Their recursive intervals differ. For half-open input `[left,right)`, the companion Hoare partition returns a boundary `split` for children `[left,split)` and `[split,right)`; its selected first pivot guarantees progress for valid intervals of length at least two.

For `[8,3,1,7,0,10,2]`, last-element Lomuto chooses two. One valid resulting arrangement is `[1,0,2,7,3,10,8]`: the pivot is at index two, its prefix is no greater than two, and its suffix is greater. Neither side is fully sorted yet. Check these region postconditions and the unchanged multiset before choosing the next recursive intervals.

Randomization supports expected quicksort analysis under a specified random model. It is not amortized analysis, and it does not eliminate all bad executions. Equal-key handling and recursion strategy matter separately. The earlier [[divide-and-conquer]] implementation uses three-way partitioning and recursion only on the smaller unresolved side to control stack depth even when partition work is poor. [Princeton’s quicksort discussion](https://algs4.cs.princeton.edu/23quicksort/) distinguishes these variants; fixed swap-ratio or “always fastest” claims need an actual workload and measurement.

Heapsort builds a max-heap in linear work, then repeatedly exchanges its root with the final active position and repairs the smaller heap. The suffix is sorted while the prefix remains a heap. An **iterative** sift uses constant auxiliary control space; a recursive sift uses logarithmic call depth. The complete heap is shallow even for large feasible arrays, so “heapify will overflow on a very deep arbitrary tree” is the wrong motivation.

The companion range heap uses relative indices and computes child positions only after confirming a node is an internal parent. This avoids a signed index overflow from blindly evaluating `2*i+1` for a large leaf. [Princeton’s heap chapter](https://algs4.cs.princeton.edu/24pq/) and [[heaps-priority-queues]] explain bottom-up construction and sortdown. Standard heapsort is unstable, even though equal primitive numbers alone cannot reveal the lost identity order.

## Counting sort needs a feasible key span

For integer keys between `minimum` and `maximum`, let `K=maximum-minimum+1`. Counting sort allocates a count for each possible key, then places observations into their assigned key ranges. Its time is `O(n+K)`. A stable record-sorting version also needs output storage, so its auxiliary space is `O(n+K)`. Merely rebuilding integer values from frequencies has a different stability question.

Cumulative counts identify the end of each key’s output range. Walking the input backward and decrementing that key’s end position places later equal-key records later. Alternatively, prefix start positions with a forward walk can also be stable. The traversal direction must match the position convention rather than become a memorized rule without an invariant.

```python
from sorting_models import counting_sort, radix_int32

records = [(-2, "a"), (1, "b"), (-2, "c")]
assert counting_sort(records, key=lambda row: row[0]) == [(-2, "a"), (-2, "c"), (1, "b")]
values = [-(2**31), 2**31 - 1, 0, -1]
assert radix_int32(values) == [-(2**31), -1, 0, 2**31 - 1]
```

In native code, compute the span in a wider type **before subtracting**. The full signed-32-bit domain has `2^32` possible keys; an `Int` expression can overflow before the program even decides whether allocation is feasible. The supplied counting APIs reject spans beyond an explicit configurable allocation budget before allocating. A huge absolute key is not itself a problem if the span is tiny, but a sparse enormous span is a poor counting-array choice.

This does not imply that every small-range workload should abandon a tuned comparison sort. Key extraction, record movement, memory traffic and repeated allocations still matter. Choose counting when its range assumptions and storage fit the application, then measure if performance is the deciding factor.

## LSD radix sorting depends on stable passes

Least-significant-digit radix sorting processes digits from low significance to high significance. After processing the next digit, stability preserves the ordering already established by lower digits inside each equal current-digit group. If a digit pass reverses ties, even `[11,12]` can become `[12,11]` when their shared tens digit is processed.

For `d` digits and radix `B`, a stable counting pass yields `O(d(n+B))` time with `O(n+B)` auxiliary storage. The familiar linear bound assumes digit count and radix are bounded appropriately. Variable-length strings introduce total examined length, alphabet representation and end-of-key handling; MSD and string-specific variants use different progress rules. [Princeton’s radix chapter](https://algs4.cs.princeton.edu/51radix/) includes fixed-width string and 32-bit integer methods.

The supplied integer implementation uses **four byte passes over signed 32-bit keys**. Flip the sign bit, then interpret the transformed key as unsigned for digit extraction. This maps signed order monotonically onto unsigned order, including the smallest integer, without taking an unrepresentable positive absolute value.

```mermaid
block-beta
    columns 4
    H1["Signed key"] H2["Original bits"] H3["Bits after sign flip"] H4["Unsigned position"]
    A1["-2^31"] A2["80000000"] A3["00000000"] A4["First"]
    B1["-1"] B2["FFFFFFFF"] B3["7FFFFFFF"] B4["Before zero"]
    C1["0"] C2["00000000"] C3["80000000"] C4["After negatives"]
    D1["2^31-1"] D2["7FFFFFFF"] D3["FFFFFFFF"] D4["Last"]
```

The Python API rejects values outside this declared key domain, even though Python integers themselves are unbounded. Kotlin’s key type is already `Int`; it extracts bytes with unsigned shifts. This replaces an unsafe decimal loop whose signed `exp*=10` could overflow and whose digit indexing did not support negative values.

```kotlin
import sortings.countingSort
import sortings.radixInt32

fun main() {
    val tagged = listOf(-1 to "a", 256 to "b", -1 to "c", 256 to "d")
    check(radixInt32(tagged) { it.first } == listOf(-1 to "a", -1 to "c", 256 to "b", 256 to "d"))
    check(countingSort(listOf(Int.MIN_VALUE, Int.MIN_VALUE + 1), 2) { it } == listOf(Int.MIN_VALUE, Int.MIN_VALUE + 1))
}
```

### Bucket sorting has a distribution assumption

Bucket sorting maps values into ordered groups, sorts within each group, and concatenates the groups. For uniformly distributed independent values in `[0,1)` with a suitable number of equal-width buckets, expected bucket sizes can make total insertion work linear. In general, local work depends on the bucket occupancies, approximately through `sum(size_i²)` for insertion-sorted buckets.

If almost all values fall into one bucket, that method can take quadratic work. The complete Python example validates finite values in `[0,1)` and a positive bucket count; NaN, infinity and the excluded endpoint one are rejected. A bucket count much larger than the input also costs storage and initialization. “Bucket sort is linear for floats” without these conditions is misleading.

## Adaptive merging is more than fixed-size blocks

A natural merge sort detects already ordered runs and merges them. The teaching implementation accepts nondecreasing ascending runs and reverses **strictly decreasing** runs. A naive reversal of `3:a, 2:b, 2:c, 1:d` would reverse the equal-key pair, so its descending run stops at equality. Stable merges then preserve identity order.

The implementation merges adjacent runs in balanced rounds. One already sorted or strictly reverse-sorted run needs linear detection work; arbitrary inputs retain an `O(n log n)` bound and linear peak element storage. It is a real adaptive natural merge sort, but it is **not a reimplementation of production TimSort or Powersort**. It has no claim to their detailed run-extension, galloping or merge-scheduling policies.

```python
from sorting_models import natural_merge_sort, intro_sort

rows = [(3, "a"), (2, "b"), (2, "c"), (1, "d")]
assert natural_merge_sort(rows, key=lambda row: row[0]) == sorted(rows, key=lambda row: row[0])
result, stats = intro_sort(list(range(100, 0, -1)), depth_limit=0)
assert result == list(range(1, 101))
assert stats["heap_fallbacks"] == 1 and stats["partitions"] == 0
```

The [CPython 3.14.4 design text](https://raw.githubusercontent.com/python/cpython/v3.14.4/Objects/listsort.txt) describes stable binary insertion for short runs and a **Powersort merge strategy**. It also documents more sophisticated handling of equal sub-runs inside descending runs, so the teaching simplification must not be presented as a current CPython restriction. The retrieved [current development text](https://raw.githubusercontent.com/python/cpython/main/Objects/listsort.txt) likewise describes Powersort; it is a source snapshot, not the runtime executed in this audit.

Sorting fixed blocks of thirty-two with insertion sort and repeatedly merging them is a possible hybrid. Calling it TimSort while omitting natural-run detection and the production merge policy is inaccurate. Allocating a full-length scratch array for every individual merge also wastes work that a reusable buffer avoids.

## Introspection supplies a real worst-case fallback

An introspective sort begins with quicksort-like partitioning but limits the partition depth along a path. If the budget expires, it sorts that unresolved interval with heapsort. Small intervals use insertion sort. With a fixed small cutoff and a logarithmic initial depth budget, the combination bounds worst-case work by `O(n log n)` while retaining useful partition behavior.

```mermaid
flowchart LR
    N["Current unresolved interval"] --> Small{"Small fixed cutoff?"}
    Small -->|Yes| I["Insertion sort this interval"]
    Small -->|No| Budget{"Partition budget exhausted?"}
    Budget -->|Yes| H["Heap-sort this interval"]
    Budget -->|No| P["Partition into less, equal and greater; reduce budget"]
    P --> Next["Recurse on smaller unresolved side; iterate over larger side"]
    Next --> N
```

The companion’s fallback calls a complete range-heapsort function rather than an undefined helper. A forced-zero-budget check verifies that the heap branch actually executes and sorts the whole unresolved interval. A negative budget is rejected instead of being decremented forever, and empty input never computes a floating logarithm of zero. The cutoff is a parameter for experiments, but the complexity statement assumes it stays a fixed constant rather than growing with `n`.

David Musser’s 1997 *Introspective Sorting and Selection Algorithms* is identified by its [bibliographic record](https://api.crossref.org/works?query.title=Introspective%20sorting%20and%20selection%20algorithms&rows=1). The original PostScript was retrieved but not rendered into readable paper text locally; no full-paper reading is claimed. Microsoft’s [Array.Sort documentation](https://learn.microsoft.com/en-us/dotnet/api/system.array.sort?view=net-10.0) provides an inspectable production introsort description. This audit does not execute .NET.

## Treat library contracts and implementations separately

Kotlin’s [`sortedBy`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/sorted-by.html) explicitly promises stability. An extra timestamp key is not required merely to preserve input order. Adding one defines another ordering, which can deliberately differ from stable arrival order. [`sortedWith`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/sorted-with.html) supports an explicit comparator, including independently chosen directions.

```kotlin
fun main() {
    data class Person(val age: Int, val name: String)
    val people = listOf(Person(20, "Amy"), Person(20, "Ann"), Person(19, "Zoe"), Person(20, "Bob"))
    val result = people.sortedWith(compareBy<Person> { it.age }.thenByDescending { it.name })
    check(result.map { it.name } == listOf("Zoe", "Bob", "Ann", "Amy"))
    val numbers = intArrayOf(3, 1, 2)
    val copy = numbers.sorted()
    check(numbers.contentEquals(intArrayOf(3, 1, 2)) && copy == listOf(1, 2, 3))
    numbers.sort()
    check(numbers.contentEquals(intArrayOf(1, 2, 3)))
}
```

Java’s [Arrays documentation](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/Arrays.html) distinguishes primitive overloads and stable object sorting. Its implementation notes name dual-pivot quicksort for primitive cases, but the retrieved [OpenJDK implementation](https://raw.githubusercontent.com/openjdk/jdk/master/src/java.base/share/classes/java/util/DualPivotQuicksort.java) also contains insertion sorting, run merging, counting for particular primitive types and a depth-triggered heap fallback. “Every primitive input runs a plain quicksort” is not an accurate description.

```java
import java.util.Arrays;
import java.util.Comparator;

public class SortingExample {
    record Item(int amount, String id) {}
    public static void main(String[] args) {
        Item[] items = { new Item(2, "a"), new Item(1, "b"), new Item(2, "c") };
        Arrays.sort(items, Comparator.comparingInt(Item::amount));
        if (!items[0].id().equals("b") || !items[1].id().equals("a") || !items[2].id().equals("c")) {
            throw new AssertionError("equal amount order changed");
        }
    }
}
```

The executed Kotlin and Java checks use JVM 17, while the cited Java API is version 27 and the source is a current development snapshot. Those are different evidence classes. Primitive equality alone carries no record identity with which to demonstrate stability, and floating-point overloads have their own NaN and signed-zero ordering. The actual Java checks cover those numeric cases.

C++’s [`sort` and `stable_sort` specification](https://eel.is/c++draft/alg.sort) gives observable guarantees and complexity requirements. It does not require every library to use one named introsort implementation. Likewise, Kotlin common API guarantees should not be generalized into one implementation story for JVM, JavaScript and native targets.

## Missing values, collation and special numbers need a policy

Python comparisons involving NaN do not define the ordinary numeric total ordering that a sorting explanation may assume. Decide whether to reject, remove or place such values in an explicit category. For example, a key `(is_nan, numeric_value_or_zero)` puts NaNs last without asking NaN comparisons to order them. `None`, mixed incomparable types and locale-aware strings also need deliberate handling.

```python
import math

values = [float("nan"), 3.0, -1.0, float("nan")]
ordered = sorted(values, key=lambda x: (math.isnan(x), 0 if math.isnan(x) else x))
assert ordered[:2] == [-1.0, 3.0]
assert all(math.isnan(x) for x in ordered[2:])
```

A lexical string order is not automatically a person-name collation. Case folding, normalization and locale rules can change equivalence classes and tie behavior. Keep a raw ID as a final tie-breaker if reproducibility requires it; do not silently transform the original display value. Long string comparisons can cost much more than one machine-word operation.

## Large data changes the operation being optimized

External sorting forms in-memory sorted runs that fit a working budget, writes them to storage, then merges streams in bounded fan-in rounds. Memory budgets must include decoded records and buffers, not only the source file’s byte size. File-descriptor limits constrain fan-in, and stable equal-key merging needs a consistent tie policy across runs.

Python’s [`heapq.merge`](https://docs.python.org/3/library/heapq.html#heapq.merge) lazily merges already sorted input streams; it does not sort arbitrary streams first. A global original sequence number can make equal-key record order explicit across run files. The companion check exercises this merge on small sorted streams, not a production disk sorter or a claim about database spill performance.

A linked-list merge sort can rearrange node links without array-style random access, but ownership and aliasing still matter. A top-k heap, quickselect or ordered index may avoid full sorting when only a small boundary is needed. Parallel merge strategies change scheduling and span, while synchronization, copying and I/O can dominate measured latency. None of these possibilities justifies an invented universal CPU-share or speed-ratio statistic.

## Compare the implementation that meets the contract

| Method in the stated scalar model | Typical useful bound | Auxiliary storage and caveats |
|---|---|---|
| Stable insertion sort | `O(n+I)` for inversion count `I`; quadratic worst case | Constant working cells when mutating an array |
| Selection sort | Quadratic comparisons | Constant working cells; usual swap version unstable |
| Early-exit bubble sort | Linear best, quadratic worst | Constant working cells; strict swaps preserve stability |
| Buffered stable merge sort | `O(n log n)` worst | Linear buffer plus control stack; variants can exploit existing order |
| Plain quicksort | Expected `O(n log n)` under the random model; quadratic worst | Stack depends on recursion strategy; common partitions unstable |
| Iterative heapsort | `O(n log n)` worst | Constant working cells; usual version unstable |
| Natural adaptive merging | Linear on one detected run, `O(n log n)` worst | Linear peak element storage; merge policy matters |
| Introspective sort with fixed cutoff | `O(n log n)` worst | Logarithmic control depth in this implementation; unstable |
| Stable counting | `O(n+K)` | Linear output plus key-span counts |
| Fixed-width LSD radix | `O(d(n+B))` | Linear output plus radix counts; stable passes required |
| Insertion-sorted buckets | Distribution-dependent expected work | Concentrated buckets can be quadratic |

The public teaching wrappers generally return fresh outer sequences. Their copy cost is additional to the working-storage entry in the table; the native range heap itself mutates its supplied array. Even an empty or singleton returned sequence must honor the documented alias policy. Record payloads are not deeply copied merely because the outer sequence is new.

Start with the appropriate built-in sort. Choose alternatives for a concrete requirement: a feasible integer range, an external-memory requirement, a required stability policy, bounded auxiliary space, or a selection problem rather than full ordering. Measure relevant distributions and key-extraction costs if speed determines the choice.

## Verify preservation, identity and fallback behavior

Run `python3 check_sorting.py` from the [examples directory](../examples/check_sorting.py). The [verification receipt](../../../900-system/_audits/sorting-checks-2026-10-31.json) separates model cases, Kotlin and Java conditions, complete chapter mains and inspected diagrams.

For small arrays, compare every algorithm with an independent sorted reference and verify the multiset. Use tagged records to expose stability, test extreme signed values and duplicate-heavy data, and confirm that copied results leave their sources unchanged. Force the introsort fallback rather than assuming a branch exists, and verify that range heapsort leaves sentinel values outside its interval untouched.

For radix sorting, include the smallest and largest signed key and repeated tagged keys across byte boundaries. For counting, reject an enormous span before allocation and also accept a narrow span near a numeric extreme. For natural merging, place equal keys inside a descending-looking sequence so a naive reversal would fail. Finally test the library recipes for full-name mixed directions and special-number policy.

For deeper study, Robert Sedgewick and Kevin Wayne’s *Algorithms* booksite supplies the implementation analyses linked above. Donald Knuth’s [author-maintained TAOCP page](https://www-cs-faculty.stanford.edu/~knuth/taocp.html) identifies *Volume 3: Sorting and Searching* and its editions; the book is a deeper mathematical reference, not a source claimed to have been read in full during this audit. Continue with [[searching-algorithms]] and the sorted-data applications in [[two-pointers-pattern]] and [[intervals-pattern]].
