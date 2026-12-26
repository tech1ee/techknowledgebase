---
title: "Arrays and strings: representations, boundaries and sequence algorithms"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
confidence: high
cs-foundations:
  - contiguous-memory
  - cache-locality
  - pointer-arithmetic
  - random-access
  - immutability
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/beginner
  - interview
related:
  - "[[big-o-complexity]]"
  - "[[problem-solving-framework]]"
  - "[[two-pointers-pattern]]"
  - "[[sliding-window-pattern]]"
reading_time: 50
difficulty: 3
---

# Arrays and strings: representations, boundaries and sequence algorithms

An index tells you **where** an element is; a value tells you **what** is stored there. In `[10,20,30]`, position two contains thirty. Asking for the position of thirty requires a search unless an index has already been built. Confusing these questions turns a simple expression such as `values[2]` into a mistaken claim that any value can be found in constant time.

Start with the loops, values and functions in [[code-explained-from-zero]], then use [[problem-solving-framework]] to state the result and mutation contract. [[big-o-complexity]] explains the cost models used below. This chapter follows the representations into concrete algorithms: compaction, merging, windows, reversal, rotation, three-way partition, prefix totals, substring matching and anagrams. The complete implementations include the helpers and contracts needed to run them, so the reader can compare each explanation with an actual execution.

## Distinguish an indexed sequence from its storage

Think of an indexed sequence as numbered slots. Given a slot number, retrieve its contents; given an unknown value, inspect slots until it is found. The familiar flat-array model stores equal-sized slots consecutively, so the address of slot `i` is `base+i*stride`. For a hypothetical four-byte slot array beginning at `0x1000`, slot three begins at `0x100C`.

That calculation is a model, not a report of a JVM object's address. Managed arrays can have headers, alignment and moving collectors. An array of object references stores references in its slots; the referenced objects need not be adjacent. Likewise, a Python list can contain values of different Python types because its backing slots refer to objects. Contiguous slots do not imply contiguous payloads or equal payload sizes.

[Kotlin arrays](https://kotlinlang.org/docs/arrays.html) have fixed length and mutable elements. `IntArray` holds primitive integer values without the boxing required by a generic `Array<Int>` representation on the JVM. A `List<Int>` describes a collection interface and does not promise the same concrete layout. The [Java language specification](https://docs.oracle.com/javase/specs/jls/se17/html/jls-10.html) separately defines arrays, component types, bounds and arrays whose components refer to subarrays.

| Representation | What its contract tells you | What still needs checking |
|---|---|---|
| `IntArray` on Kotlin/JVM | Fixed length, indexed mutable primitive elements | Physical header, alignment and observed memory costs |
| `Array<T>` on Kotlin/JVM | Fixed number of slots for the declared reference-compatible type | Boxing, shared referents and nested copies |
| `List<T>` | Ordered elements accessed through a read-only interface | Concrete representation and whether another owner can mutate it |
| `MutableList<T>` | A list interface with mutation operations | Growth policy, indexing and insertion costs of the implementation |
| Python `list` | A mutable indexed sequence of object references | Referent sharing, copying and implementation-specific allocation |
| Linked list | Nodes connected by links | Traversal needed to locate a position or predecessor |

A dynamic array distinguishes **size**, the number of logical elements, from **capacity**, the available backing slots. Appending while capacity remains can be cheap; growth may allocate and copy. [[big-o-complexity]] proves amortized constant-time append for an explicit doubling model. That proof does not mean Java, Python or every Kotlin target doubles its storage. Read the concrete container's contract instead of inferring it from the word “list.”

For a contiguous representation, an insertion near the beginning shifts the tail, while deletion shifts it back. A linked-list splice can change a few links after the location is known, but finding that location can take a traversal. Neither representation is always faster for a real workload. Element size, allocation, traversal order, mutation frequency and required operations decide the comparison.

### Locality helps under a concrete machine model

Sequential access to neighboring slots often uses cache lines and prefetching effectively. Access through scattered node references can involve more dependent loads. These are mechanisms to investigate, not a guarantee that all adjacent elements hit cache or that one container is a fixed number of times faster. The result depends on the machine and workload, because cache-line size and working-set size interact with associativity and traversal order.

The checked cache models in [[cpu-architecture-basics]] explain why a traversal can behave differently when its working set fits or exceeds the declared cache. For arrays of references, distinguish walking the slot array from then dereferencing every payload. A constant number of address calculations also does not imply identical nanosecond latency for every memory access; asymptotic random access and measured memory latency answer different questions.

## Boundaries are part of the representation

For a length-`n` Java or Kotlin array, valid element indices satisfy `0≤i<n`. The value `n` is a useful **boundary** after the last element, but it is not an element index. An empty array has no valid element index. Python additionally allows negative sequence indices, so `values[-1]` selects the last element of a nonempty list; do not import that rule into JVM array code.

Use half-open intervals `[from,until)` when practical. Their length is `until-from`, adjacent intervals meet at a shared boundary, and `[i,i)` is naturally empty. [Dijkstra's essay on numbering](https://www.cs.utexas.edu/~EWD/transcriptions/EWD08xx/EWD831.html) develops these interval arguments. It does not establish that zero-based indexing was invented in that essay or is inherently faster than every alternative indexing convention.

An off-by-one error often arises because a boundary is used as an element position. A loop over `0 until values.size` is valid for every array length; a loop that reads through `values.size` inclusive is not. A different loop may legitimately use `i<=n` when it works on a prefix array of length `n+1`. Review the object being indexed and the meaning of each endpoint rather than memorizing “always use `<`.”

When an index has two dimensions, it needs another contract because the row and column must map to actual storage. In a rectangular flat row-major buffer with `columns` entries per row, offset `(row,column)` is `row*columns+column`. That formula assumes a rectangular layout and valid, overflow-safe dimensions. An array of row arrays can instead be ragged, with a different length for each row, so `matrix[row][column]` first chooses a row and then a position within it. Rectangular syntax does not prove a single flat allocation.

## Assignment, copying and ownership are different operations

Assignment can create another reference to the same mutable object. A shallow copy creates new outer storage while retaining references to nested mutable objects. A deep-enough copy for one contract may require copying rows or elements too; “deep copy” has no useful meaning until the shared objects and required independence are specified.

```kotlin
fun main() {
    val original = intArrayOf(10, 20)
    val alias = original
    alias[0] = 99
    check(original[0] == 99)

    val separate = original.copyOf()
    separate[0] = 7
    check(original[0] == 99 && separate[0] == 7)

    val rows = arrayOf(intArrayOf(1, 2))
    val outerCopy = rows.copyOf()
    outerCopy[0][0] = 8
    check(rows[0][0] == 8)
}
```

The `val` bindings in that example cannot be reassigned, but their arrays remain mutable. [Kotlin's collection interfaces](https://kotlinlang.org/docs/collections-overview.html) also distinguish read-only access from mutation operations. A `List` view of a mutable owner can observe later owner changes. Read-only access is not a guarantee that the referenced object is an immutable snapshot.

```mermaid
flowchart LR
  A["rows"] --> OuterA["Original outer array"]
  B["outerCopy"] --> OuterB["Copied outer array"]
  OuterA --> Shared["Same mutable row: initially 1, 2"]
  OuterB --> Shared
  Shared --> Change["Changing row element 0 to 8 is visible through both"]
```

Python has the same nested-aliasing trap when repetition copies references. Its [programming FAQ](https://docs.python.org/3/faq/programming.html#how-do-i-create-a-multidimensional-list) explains why independently created rows are needed:

```python
bad = [[0] * 2] * 3
bad[0][0] = 9
assert [row[0] for row in bad] == [9, 9, 9]

good = [[0] * 2 for _ in range(3)]
good[0][0] = 9
assert [row[0] for row in good] == [9, 0, 0]
```

Because a copy creates independent storage, that independence has a cost. Copying `n` slots takes linear work in that slot model, and copying nested payloads can take more. Returning a live view avoids some copying, but it changes ownership and lifetime expectations because later mutations may be visible through both references. [[memory-safety-ownership]] and [[memory-layout-marshalling]] extend this distinction to foreign interfaces, buffers and resource lifetimes.

## A string's logical units are not its physical backing layout

Java, Kotlin and Python strings are immutable at their public string interface. Rebinding a variable after concatenation creates or selects a new value; it does not mutate the original string through every alias. [MIT's treatment of mutability](https://web.mit.edu/6.005/www/fa16/classes/09-immutability/) explains the distinction between references and objects. Immutability can simplify sharing, but a mutable object that contains a string or an unsynchronized owner of a variable does not thereby become thread-safe.

Do not infer a universal character-array backing store from that logical behavior. [Java `String`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/String.html) exposes UTF-16 indices; [Kotlin `Char`](https://kotlinlang.org/docs/characters.html) represents one UTF-16 code unit. Python [text sequences](https://docs.python.org/3/library/stdtypes.html#sequence-types-list-tuple-range) expose code points. Neither an API's unit nor its immutability alone specifies physical allocation, compression or garbage-collection timing.

For `😀a😀`, the JVM string length is five UTF-16 units, while Python's length is three code points. Reversing units can break surrogate pairs. Reversing code points preserves those pairs as characters in the decoded sequence, but can still split a user-perceived character composed of multiple code points. [Unicode grapheme segmentation](https://www.unicode.org/reports/tr29/) supplies a further layer when an editor or product contract needs visible-character boundaries.

Case, punctuation, whitespace and normalization are also policy decisions. A case-sensitive exact palindrome treats `Aa` differently from `aa`. Precomposed `é` and `e` followed by a combining acute accent are different code-point sequences; [Unicode normalization](https://www.unicode.org/reports/tr15/) defines transformations that can make canonically equivalent sequences comparable. A function should declare whether it transforms input and whether returned offsets refer to the original or transformed text, because normalization or tokenization can change the sequence that an offset names.

### Equality and interning need language-specific operators

In Java, `==` on string references tests identity, whereas `.equals` tests string contents. The [Java specification on literals](https://docs.oracle.com/javase/specs/jls/se17/html/jls-3.html#jls-3.10.5) defines interning for literals and string-valued constant expressions. `new String("hello")` is a distinct object with equal contents; invoking `intern()` returns its canonical pooled representative. Runtime-built equal strings are not a reason to use identity for content comparison.

[Kotlin equality](https://kotlinlang.org/docs/equality.html) uses `==` for structural equality through `equals`, and `===` for reference identity. Arrays are a special practical case: use `contentEquals` or the appropriate deep-content operation instead of expecting `==` to compare their elements. Python likewise uses `==` for value equality and `is` for identity; incidental string interning must not become an application-level equality rule.

Interning does not make a string a compile-time constant, nor does immutability guarantee that a discarded value is reclaimed immediately. An interned literal or another alias may keep a value reachable. Separate the language's equality contract from an observed allocation or pool optimization.

### Construct output without repeatedly rebuilding every prefix

If each append constructs and copies a complete immutable result, the work to build lengths one through `n` is `1+2+…+n` copied units. A growable builder or collection of pieces followed by one join avoids that repeated-prefix model. Compilers can optimize particular expressions, so this is a reasoned construction strategy rather than a benchmark claim about every `+=` expression.

The [Kotlin builder fixture](../examples/ComplexityLab.kt) and [Java counterpart](../examples/ArrayStringJava.java) provide complete examples. Python uses `"".join(parts)` after collecting string pieces. Include the total output length in the cost: joining ten very large pieces is not constant work merely because the piece count is ten. A builder also does not remove the storage needed for the finished output.

## Two boundaries become an algorithm only with an invariant

The phrase “two pointers” often means two integer indices rather than raw memory pointers. Moving them in opposite directions can compare mirrored positions; moving a read and write position forwards can compact an array; maintaining an interval can support a sliding window. Their correctness comes from what each movement safely discards or preserves, not from the number of variables.

### Compare mirrored symbols for a palindrome

Maintain `left` and `right` at the two unverified ends. If their symbols differ, the sequence is not an exact palindrome. Otherwise both positions are verified and the boundaries move inward. When the boundaries meet or cross, every mirrored pair has matched. Empty and single-symbol sequences satisfy this exact definition without a special read from the first element.

The [Kotlin implementation](../examples/ArrayStrings.kt) supplies both `isPalindromeUnits` and `isPalindromeCodePoints`. The unit version returns false for `😀a😀` because its mirrored surrogate units differ, while the code-point version returns true. The code-point adapter materializes an integer array, so it uses linear extra storage. The [Python counterpart](../examples/array_strings.py) operates directly on code points, and the [Java example](../examples/ArrayStringJava.java) intentionally names its unit semantics.

With constant-time unit indexing, the inward scan takes linear worst-case work and constant extra indices. A normalized or grapheme-based variant must include preprocessing and mapping costs. “Ignore everything except letters and numbers” is another specification, not a silent improvement to the exact algorithm.

### Compact a sorted array into a valid prefix

For `[1,1,2,2,3,4,4]`, require a sorted input and retain one representative of each run. Compaction returns a logical length four with valid prefix `[1,2,3,4]`; the original backing array still has seven slots. Its remaining suffix is unspecified. A caller must use the returned length rather than treating the entire physical array as the answer.

Maintain the invariant that positions `[0,write)` hold the distinct values of the already-read prefix in order. When the next value differs from the last written value, copy it to position `write` and advance `write`; otherwise skip it. Because `write` never exceeds the read position, the algorithm never overwrites an unread element. This is assignment, not swapping the duplicate somewhere useful.

The implementation validates sortedness before mutation. That adds a linear read pass without changing the overall linear bound, and it gives invalid inputs a clear failure policy. On `[1,2,1]`, merely removing adjacent duplicates would not produce one representative per value. The sort precondition is what connects local run detection to global uniqueness.

```kotlin
import arraysstrings.*

fun main() {
    val values = intArrayOf(1, 1, 2, 2, 3, 4, 4)
    val length = compactSorted(values)
    check(length == 4)
    check(values.take(length) == listOf(1, 2, 3, 4))
    check(values.size == 7)

    val destination = intArrayOf(1, 3, 5, 0, 0, 0)
    mergeInto(destination, 3, intArrayOf(2, 4, 6), 3)
    check(destination.contentEquals(intArrayOf(1, 2, 3, 4, 5, 6)))
}
```

### Merge sorted inputs without overwriting unread values

A forward merge into fresh output selects the smaller current value, then advances that input's index. The output prefix is sorted and contains exactly the consumed values. It takes linear work in the two lengths and output storage proportional to their sum.

When the first array already has spare destination slots, merge **backwards**, because a forward write could overwrite a value that has not yet been read. Let its first `m` elements and the source's first `n` elements be sorted. Compare their largest remaining values and write the larger at the last unfilled destination position. The filled suffix is final; writing there preserves the unread first-array prefix. Any unconsumed source values must be copied, while an unconsumed first-array prefix is already in place.

The checked `mergeInto` validates lengths, sorted prefixes and destination capacity before changing values. It rejects a source that is the same array as the destination, because the simple argument assumes distinct storage. Elements after the logical output interval are preserved. The bound includes validation and remains `O(m+n)` time with constant auxiliary indices. Stability for tagged records would need a declared equality rule; indistinguishable integer values alone cannot demonstrate it.

## Sliding windows update a maintained interval

A fixed-width sum can subtract the outgoing value and add the incoming value. For `[1,4,2,10,2,3,1,0,20]` and width four, the first sums are 17, 18 and 17; the maximum is 24 for `[3,1,0,20]`. Require the highlighted result to contain exactly four entries, not a vaguely highlighted longer region.

`maxFixedSum` requires `1≤width≤size`. It initializes the best value from the first real window, so all-negative inputs work; zero is not a safe default maximum. It returns a `Long` and widens operands **before** subtracting them. An `Int` subtraction can overflow before a later conversion to `Long` has any opportunity to help.

A variable-width minimum-sum window needs a stronger assumption. Require a positive target and nonnegative values. Extend right to add available sum; whenever the sum reaches the target, record the current length and shrink from the left to look for a shorter valid interval. For `[2,3,1,2,4,3]` and target seven, the shortest length is two from `[4,3]`. Return zero when no nonempty interval qualifies.

Nonnegativity makes the movement safe: removing values cannot increase the sum, so removing more cannot restore validity after an ending position's window drops below target. Increasing right is the useful next move. Negative values break that argument. For `[1,-1,5]` and target five, the ordinary nonnegative algorithm can stop shrinking at sum four after removing the first one, so it misses the single-element `[5]`. The implementation rejects negative inputs instead of pretending the template covers them.

A window's maintained aggregate also matters. Subtracting an outgoing value updates a sum, but not a maximum whose unique largest value just left the window. [[sliding-window-pattern|Monotonic deques for window extrema]] develops a candidate structure for window extrema. A template that expands and shrinks boundaries is an organizational aid; it needs an invariant and appropriate aggregate operations for the actual problem.

The sum of any possible JVM `IntArray` fits within `Long`: its length is at most `Int.MAX_VALUE`, each within the signed Int range. The examples therefore use Long for window and prefix totals under this specific input type, not as a promise that every collection of arbitrary Long values has a safe Long sum. Python counterparts use exact integer arithmetic and retain the same nonnegative-window contract.

## Reversal and rotation preserve elements while changing positions

Swapping two valid positions with a temporary variable is easy to trace and also works when both positions are equal. XOR tricks obscure the invariant and can destroy a value when the locations alias. The checked helper validates both positions before writing; reversal then swaps mirrored positions inside a half-open range until they meet.

For a right rotation by distance `k`, reduce the distance modulo the nonempty length using a nonnegative remainder. This chapter accepts any signed Int distance: negative distances mean rotation in the opposite direction. Empty input is a no-op, so it never evaluates a remainder with divisor zero. `Int.MIN_VALUE` also needs care; negating it in Int would overflow, so the implementation uses `Math.floorMod(k,n)` directly.

If the input is split as `A B`, where `B` has the final `shift` entries, the target is `B A`. Reversing everything produces `reverse(B) reverse(A)`; reversing each of those two regions then produces `B A`. This proves the three-reversal method while keeping constant auxiliary slots and linear work. No extra rotated output is required.

```kotlin
import arraysstrings.*

fun main() {
    val values = IntArray(7) { it + 1 }
    rotateRight(values, 3)
    check(values.contentEquals(intArrayOf(5, 6, 7, 1, 2, 3, 4)))
    rotateRight(intArrayOf(), Int.MIN_VALUE)

    val colors = intArrayOf(2, 0, 2, 1, 1, 0)
    sortThree(colors)
    check(colors.contentEquals(intArrayOf(0, 0, 1, 1, 2, 2)))
}
```

“In-place” here means modifying the supplied array with constant auxiliary storage. It does not mean no work, no temporary variable or safe concurrent mutation through every alias. A copying API can be preferable when the caller needs the original ordering; that is a different ownership contract and requires output storage.

### Partition three values with four regions

The Dutch national flag algorithm sorts values restricted to zero, one and two. Maintain `[0,low)` as zeros, `[low,mid)` as ones, `[mid,high]` as unknown and `(high,n)` as twos. At each step inspect `values[mid]` and reduce the unknown region.

If it is zero, exchange it with `low`, then advance both low and mid. If it is one, advance mid. If it is two, exchange it with high and decrement high, **without advancing mid**, because the value moved in from the high end is still unclassified. Advancing mid in that branch can skip an unknown value and leave the array incorrectly partitioned.

```mermaid
flowchart TB
  Start["Initialize low and mid to 0; high to n minus 1"] --> Regions["Maintain zeros | ones | unknown | twos"]
  Regions -->|mid is at most high| Inspect["Inspect the first unknown value at mid"]
  Regions -->|mid is greater than high| Done["Partition complete"]
  Inspect --> Zero["0: swap with low; advance low and mid"]
  Inspect --> One["1: advance mid"]
  Inspect --> Two["2: swap with high; decrease high"]
  Zero --> Regions
  One --> Regions
  Two --> Regions

```

The unknown region shrinks by one each iteration, so the loop terminates after linear classification work. The supplied function validates the alphabet before mutation; an unexpected seven is rejected while leaving input unchanged. A missing default branch in an unchecked version could otherwise leave all indices unchanged forever. Although it sorts this restricted alphabet, it does not preserve the relative order of arbitrary tagged records with equal keys and does not extend directly to every integer value.

## Prefix totals convert interval sums into subtraction

Define a prefix array with one extra boundary: `P[0]=0` and `P[i+1]=P[i]+values[i]`. Then the half-open interval sum is `P[until]-P[from]`. Both prefixes contain the same earlier entries; subtracting cancels them and leaves exactly the requested interval. Empty intervals work automatically because their endpoints select the same prefix total.

For `[1,2,3,4,5]`, prefixes are `[0,1,3,6,10,15]`. The interval `[1,4)` contains two, three and four, so its sum is `10-1=9`. This convention avoids a special `from==0` subtraction and permits an empty input with one stored zero.

```kotlin
import arraysstrings.*

fun main() {
    val source = intArrayOf(1, 2, 3, 4, 5)
    val totals = PrefixTotals(source)
    check(totals.sum(1, 4) == 9L)
    check(totals.sum(2, 2) == 0L)
    source[0] = 99
    check(totals.sum(0, 5) == 15L)
    check(countTargetSubarrays(intArrayOf(0, 0, 0), 0) == 6L)
}
```

`PrefixTotals` creates a private Long prefix snapshot, validates range boundaries and does not expose its backing array. Changing the source later does not update the snapshot. Building takes linear work and storage; each valid query takes constant arithmetic work under the Long model. Frequent updates change the tradeoff: [[fenwick-tree]] or [[segment-tree]] can support suitable dynamic queries, while [[code-explained-from-zero|The beginner prefix-sum examples]] develops more static uses.

### Count target-sum subarrays using earlier prefixes

A nonempty interval ending at the current position has sum `target` exactly when its earlier prefix equals `currentPrefix-target`. Store the **number** of occurrences of each earlier prefix. Add that frequency to the answer, then record the current prefix. Checking before recording prevents the current boundary from matching itself as an empty interval when the target is zero.

Initialize frequency zero to one for the boundary before the first element. Without that seed, intervals beginning at index zero disappear from the count. A set is insufficient because equal prefixes can occur at multiple distinct boundaries. Three zeros have six nonempty zero-sum intervals, not one and not three. Unlike the simple minimum-sum window, this prefix-frequency argument permits negative input values.

The implementation returns Long counts as well as using Long totals. For 100,000 zeros, the answer is `100000*100001/2=5,000,050,000`, beyond Int. The maximum possible number of intervals in a JVM IntArray also fits Long. Expected linear dictionary work assumes suitable key hashing; the complete correctness argument concerns frequency multiplicity and boundary order.

## Search for a substring with an explicit empty-pattern rule

A naive matcher tries each possible start and compares the pattern until a mismatch or complete match. Its worst-case comparison work is `O((n-m+1)m)` for a nonempty pattern with `m≤n`, often summarized as `O(nm)`. A long repeated prefix followed by a mismatch can force much of that work at successive starts. A longer-than-text pattern returns minus one immediately in the supplied implementation.

Define the empty pattern to match at zero even when the text is empty. Both naive and KMP versions follow that rule before reading a pattern element. The earlier unguarded KMP fragment could index `pattern[0]` for an empty pattern. A standard boundary convention removes that bug and makes differential comparison with the JVM `indexOf` contract meaningful.

### KMP reuses a matched border

Suppose a matched pattern prefix has length `j`, but the next symbol mismatches. Restarting from scratch forgets what was already matched. KMP instead asks for the longest proper prefix of that matched region that is also its suffix. Such a **border** can remain matched after the failure; any longer candidate has already been ruled out by the prefix table.

Let `lps[i]` be the longest proper border length of `pattern[0..i]`. For `ababaca`, the table is `[0,0,1,2,3,0,1]`. After matching `ababa`, a mismatch can fall from length five to length three, then to length one if necessary. These are border lengths, not arbitrary guesses or text positions.

The supplied `prefixFunction` constructs that table. When extending a border fails, it follows the border of the current border with `matched=lps[matched-1]`; if an extension succeeds, it increases matched by one. During text search, the same fallback preserves the already-proved suffix match without moving the text index backwards. On a full match, return the start of the first occurrence.

```kotlin
import arraysstrings.*

fun main() {
    check(prefixFunction("ababaca").contentEquals(intArrayOf(0, 0, 1, 2, 3, 0, 1)))
    check(kmpSearchUnits("abababaca", "ababaca") == 2)
    check(kmpSearchUnits("abc", "") == 0)
    check(kmpSearchUnits("😀a", "a") == 2)
    check(!isPalindromeUnits("😀a😀"))
    check(isPalindromeCodePoints("😀a😀"))
}
```

For table construction and search, successful advances increase the matched length only a bounded number of times, while each fallback strictly decreases it. Charging decreases to earlier increases gives total `O(n+m)` work with `O(m)` prefix storage. The argument does not claim that every individual text position triggers only one comparison; one position can cause several fallbacks.

These functions return **UTF-16-unit offsets** because that is the chosen JVM string representation. The `a` after one emoji starts at offset two, although it is the second code point. A matcher for code-point or grapheme positions needs tokenization and possibly an offset map. An arbitrary unit-pattern can also describe an isolated surrogate; restricting to well-formed user text is a separate input policy.

[Sedgewick and Wayne's substring-search chapter](https://algs4.cs.princeton.edu/53substring/) compares naive search, KMP, Rabin–Karp and Boyer–Moore variants. Their linked [DFA-based KMP implementation](https://algs4.cs.princeton.edu/53substring/KMP.java.html) uses a radix-sized transition table whose default radix is 256. This chapter's prefix-function implementation has different storage and accepts general JVM code units; do not copy one variant's alphabet limit or complexity statement onto the other.

Rabin–Karp uses rolling fingerprints to identify candidate matches. A hash collision does not prove string equality, so a verified matcher compares candidate contents; many collisions can worsen its runtime. The [authored implementation](https://algs4.cs.princeton.edu/53substring/RabinKarp.java.html) distinguishes that check explicitly. Boyer–Moore variants use mismatch information to skip candidates. These are further study topics, not a ranking in which one method wins every input or library workload.

## Anagrams count units after the text policy is fixed

Two strings are exact anagrams when the chosen token sequences contain the same multiplicities, regardless of order. Sorting and comparing tokens takes `O(n log n)` comparison work for bounded-cost tokens, with storage depending on the sorting implementation. A frequency map can take expected linear token work with storage proportional to distinct tokens.

For lowercase ASCII `a..z`, a 26-entry counter is sufficient. The supplied `anagramLowercase` validates that alphabet **before** subtracting `'a'` to form an index. Without that restriction, uppercase letters or accented characters can access an invalid slot. Equal length alone does not establish equal multiplicities, while an alphabet-sized array is not a generic Unicode solution.

The Kotlin code-point version counts decoded JVM code points; Python [the checked counterpart](../examples/array_strings.py) counts its string iteration units. By default, `é` and `e` plus combining acute are not equal-token anagrams. The Python API offers an explicit `normalize_nfc=True` policy that normalizes both inputs first. It does not silently case-fold, strip spaces or segment graphemes. Normalization can change code-point count, so validate length only after the transformations required by the contract.

An anagram predicate and a palindrome predicate also ask different questions. Every permutation preserves anagram counts, but most permutations destroy mirrored order. Tests should distinguish them: `ab` and `ba` are anagrams, while neither is an exact palindrome. Naming the required relation is more useful than recognizing that both examples involve strings.

## Practice by changing one assumption at a time

Before coding, decide whether input is sorted, mutable, aliased, empty, rectangular or restricted to an alphabet. Decide whether the output is a physical collection, a valid prefix length, an interval, a count or an offset into a particular text representation. Those choices produce meaningful tests: empty arrays, a single element, repeated values, negative sums, all-negative fixed windows, invalid widths, shared rows, empty patterns, supplementary characters and combining marks.

A useful progression is to derive a mirrored comparison, then prefix compaction, backward merge, fixed sums, a nonnegative minimum window, rotation, three-region partition, prefix queries, prefix-frequency counting and KMP. For each, write the region invariant, explain why indices progress, and predict a failure when an assumption is removed. These are transfer exercises, not a fixed schedule or a claim that a certain percentage of interviews uses arrays.

Additional problems extend the same reasoning: stock profit maintains a best earlier purchase; product-except-self combines prefix and suffix products under an overflow contract; Kadane's algorithm defines the best interval ending at each position; merge intervals needs an ordering and endpoint policy; 3Sum adds duplicate handling to sorted pair elimination; container-with-most-water needs a proof that a discarded side cannot improve the optimum. Minimum-window substring needs required symbol frequencies rather than the unique-symbol condition. These deserve their own derivations rather than being labeled universally linear because they use two indices.

For deeper study, [Thomas Cormen's author page](https://www.cs.dartmouth.edu/~thc/) identifies the fourth edition and authors of *Introduction to Algorithms*, with errata and teaching material. The authored Princeton booksite supplies runnable source and variant-specific explanations. Use textbooks for sustained proofs and documentation for actual language semantics. An accessible source link is a starting point for reading, not certification that every claim in an associated chapter was checked.

## Run and inspect the examples

The [Kotlin module](../examples/ArrayStrings.kt) includes every algorithm developed here. Its [66 named conditions](../examples/ArrayStringChecks.kt) compare results with independently structured bounded references: ordinary sorting, modular position mapping, exhaustive direct intervals, JVM `indexOf` and proper-prefix border enumeration. They check refusal-before-mutation contracts and counts beyond Int as well as ordinary answers. Many samples inside an oracle remain one named condition.

The [Python suite](../examples/test_array_strings.py) has 25 named cases that connect index rules and aliasing to row construction, immutability and code-point behavior, then check compaction, minimum windows and anagrams. The [Java fixture](../examples/ArrayStringJava.java) checks twelve conditions that include interning and the original language counterparts. The [combined runner](../examples/check_array_strings.py) binds the chapter fragments and final source hashes to completed executions. The [evidence record](../../../900-system/_audits/arrays-strings-checks-2026-10-31.json) retains exact scope, source receipts and visual checks.

```bash
cd 100-foundations/cs-fundamentals/examples
python3 -m unittest -v test_array_strings.py
python3 array_strings.py
```

The native runner uses the local read-only Kotlin compiler cache; it does not install a compiler or change the default Java configuration. The examples execute on Kotlin/JVM and Java 17. Their numeric and text-unit reasoning is explicit, while no physical array layout, mobile runtime, other Kotlin target, benchmark or grapheme segmenter is inferred from those runs.

> [!question]- Why does copying the outer matrix not isolate its rows?
> Both outer arrays retain references to the same row objects. Copy the rows needed by the independence contract, and consider deeper referents if row elements are themselves mutable objects.

> [!question]- Why does compaction return a length instead of a shorter array?
> It writes a valid prefix into existing storage. Fixed array length does not change, and the remaining suffix is outside the result contract.

> [!question]- Why does the Dutch flag algorithm keep mid unchanged after swapping with high?
> The incoming value was unknown. It must be classified before mid can advance, while decreasing high has already made progress.

> [!question]- Why do prefix-frequency counts handle negative values when the simple sum window does not?
> The equality of two prefix totals is algebraic and does not require monotone sums. The window's safe movement rule relies on nonnegative values.

> [!question]- Why does an empty-pattern test matter even after a KMP proof?
> The search proof assumes a valid pattern position. The empty case needs its own contract before indexing, and this implementation returns zero before constructing or accessing pattern state.

Continue with [[linked-lists]] for node-based sequences, [[hash-tables]] for lookup assumptions, [[two-pointers-pattern]] and [[sliding-window-pattern]] for more region proofs, and [[string-algorithms]] for deeper text-search methods. [[cs-fundamentals-overview]] connects these topics to the wider learning route.

[[big-o-complexity|← Complexity analysis]] | [[linked-lists|Linked lists →]]
