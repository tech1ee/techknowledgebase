---
title: "Two Pointers Pattern"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - pointer-arithmetic
  - sorted-data-property
  - linear-scan-optimization
  - space-time-tradeoff
  - invariant-maintenance
  - cycle-detection-floyd
prerequisites:
  - "[[arrays-strings]]"
  - "[[linked-lists]]"
  - "[[sorting-algorithms]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[sliding-window-pattern]]"
  - "[[binary-search-pattern]]"
reading_time: 76
---

# Two Pointers Pattern

A cursor here is an array index or a linked-node object reference. Two cursors are useful when their movement carries a proof: a group of candidates can be discarded, an output prefix is complete, or two traversals reveal a repeated state. The number of cursor variables does not establish correctness or complexity. A nested scan that repeatedly resets one cursor may still take quadratic time.

Begin with [[arrays-strings]], [[linked-lists]], [[sorting-algorithms]] and [[big-o-complexity]]. This chapter develops sorted-pair exclusion, stable compaction, water bounds and identity-based traversal before connecting them to [[sliding-window-pattern]] and [[binary-search-pattern]]. The detailed implementations preserve the original Kotlin, Java and Python problem families.

## Why moving an endpoint can discard many pairs

Suppose sorted ages are `[18, 22, 25, 30, 35, 40, 45]` and two distinct people must total 60. The endpoint probes examine sums 63, 58, 62, 57 and 60; the final pair has values 25 and 35 at zero-based positions 2 and 4. These are five probes among 21 possible unordered position pairs, not a measured wall-clock speedup.

The useful invariant is that every still-possible solution has both positions in the surviving interval. If `a[left] + a[right] < target`, then pairing that left value with any earlier surviving right value is also too small. Discard the entire row of pairs using `left`. If the sum is too large, every surviving pair using `right` is too large, so discard that column.

```mermaid
flowchart LR
  A{"left < right?"} -->|yes| B{"Compare a[left] + a[right] with target"}
  A -->|no| N["No remaining distinct-position pair"]
  B -->|smaller| C["All surviving pairs using left are too small; increment left"]
  B -->|larger| D["All surviving pairs using right are too large; decrement right"]
  B -->|equal| E["Return one positional witness"]
  C --> A
  D --> A
```

Each exclusion preserves existence, and `right - left` strictly decreases. A scan with `n` elements therefore makes at most `n - 1` pair probes before finding a pair or exhausting the interval. It does not inspect every possible pair, and it does not need to preserve every solution after returning one witness. The authored [USACO explanation](https://usaco.guide/silver/two-pointers) presents this ordered exclusion and the cost of sorting first.

For `[2, 7, 11, 15]` and target 9, the endpoint sums are 17, 13 and 9. The internal witness is `(0, 1)`; the original Two Sum II interface returns `[1, 2]`. Keep that one-based adapter separate from the search. A singleton `[2]` cannot satisfy target 4 by using itself twice, which is why this scan requires `left < right`.

The order premise belongs to this sum proof. It does not imply that palindrome checks, container bounds, subsequence scans or every other two-cursor algorithm require sorted data. For unsorted Two Sum, either retain `(value, originalIndex)` while sorting or use a hash map with expected linear lookup work. Looking up the complement before inserting the current position prevents self-matching. On `[3, 2, 4]` with target 6, the sorted-array rule discards 4 after seeing 7 and misses the valid pair 2 and 4.

Run the Python examples from `100-foundations/cs-fundamentals/examples/`.

```python
from two_pointer_models import pair_sorted, pair_unsorted, two_sum, count_pairs

assert pair_sorted([18, 22, 25, 30, 35, 40, 45], 60) == (2, 4)
assert two_sum([2, 7, 11, 15], 9) == [1, 2]
assert pair_unsorted([7, 2], 9) == (0, 1)
assert pair_unsorted([2], 4) is None
assert count_pairs([0, 0, 0, 0], 0) == 6
```

A witness, a count and an enumeration are different outputs. To count matching pairs, equal endpoint runs of sizes `p` and `q` contribute `p*q`; if all remaining values are equal, the contribution is `m*(m-1)/2`. Counting can stay linear, whereas listing all matching positions needs additional work proportional to output size, possibly quadratic. Duplicates are occurrences, not one indistinguishable value to discard indiscriminately.

### Difference search changes the movement rule

For sorted `a`, seek distinct positions with `a[j] - a[i] = gap`, where `gap ≥ 0`. Use two forward cursors with `i < j`: advance `j` when the difference is too small, and advance `i` when it is too large. When they coincide, advance `j` before comparing again. Each cursor advances at most `n` times.

Reusing the opposite-end sum rule is wrong. In `[1, 3, 4, 8]` with gap 5, discarding the right endpoint because `8 - 1 > 5` destroys the valid pair `(3, 8)`. The problem is not simply “move toward a nicer number”; it is whether every candidate removed by that move has been ruled out.

```mermaid
flowchart LR
  A["Values 1, 3, 4, 8; gap 5"] --> B["Opposite-end shortcut discards 8 after seeing 8 - 1 = 7"]
  B --> C["Loses the valid pair 3 and 8"]
  A --> D["Forward cursors: (1,3), (1,4), (1,8), (3,8)"]
  D --> E["Increase right for small differences; increase left for large ones"]
```

### Three Sum adds an outer scan and an output contract

Sort a copy, fix one value, and run the pair scan on the suffix. For `[-1, 0, 1, 2, -1, -4]`, the sorted values are `[-4, -1, -1, 0, 1, 2]`. The `-1` anchor finds both `(-1, -1, 2)` and `(-1, 0, 1)`. The original walkthrough omitted the first of these solutions.

Skip a repeated anchor after its first occurrence, and after a match advance past both equal endpoint runs. This returns unique value triples, not all original-position triples. The scan uses `O(n²)` work after sorting; retaining `K` output triples adds `O(K)` space, and copying the input adds `O(n)` space before sorting workspace. Two pointers do not establish a universal quadratic lower bound for every model of 3SUM.

The Python `closest_three` variant retains the best sum while applying the same ordered exclusion. It returns absence for fewer than three values and resolves equal-distance ties toward the smaller sum. An optimum value and every achieving position tuple would again be different outputs. Princeton’s authored [ThreeSumFast source](https://algs4.cs.princeton.edu/14analysis/ThreeSumFast.java.html) offers a useful contrast: its documented method uses binary search, rejects duplicates and explicitly ignores integer overflow; those assumptions are not imported into this implementation.

## Read and write cursors preserve an output prefix

Compaction resembles sorting a pile of cards while keeping selected cards in their original order. Let `write` be the length of the completed output, not the index of its last element. Before reading position `read`, the prefix `[0, write)` is exactly the retained result from the original prefix `[0, read)`, and the unread suffix has not been overwritten.

For sorted deduplication, retain a value if it differs from the last retained value. Because `write ≤ read`, writing to `a[write]` cannot destroy a future unread element. At the end, return the valid prefix length; the rest of the allocated array is unspecified. Empty input returns 0. An adjacent-original-value comparison can also be correct under a suitable invariant; it is not automatically an aliasing bug.

```mermaid
flowchart LR
  A["Original 1, 1, 2, 2, 3; next read index 2"] --> B["Completed prefix: 1; write index 1"]
  B --> C["Read value 2; write it at index 1"]
  C --> D["Prefix 1, 2 is valid; unread indices 3 and 4 are unchanged"]
```

To retain at most `copies` equal values in sorted input, accept the next value when fewer than `copies` values have been written or it differs from `a[write - copies]`. Zero copies returns an empty prefix. The sortedness premise makes each equal-value run contiguous; applying this recipe to arbitrary input would only suppress particular repetitions, not perform general deduplication.

Moving zeroes does not need sorted input. The fill variant copies nonzero values into a stable prefix and fills the remaining suffix with zeroes. The swap variant exchanges each nonzero with the earliest output slot; before that slot is reached, the gap contains only zeroes. Both retain nonzero occurrences in their original relative order, even when several values are equal.

```python
from two_pointer_models import compact_sorted, move_zeroes, sort_colors, is_subsequence

values = [1, 1, 1, 2, 2, 3]
k = compact_sorted(values, copies=2)
assert values[:k] == [1, 1, 2, 2, 3]
values = [0, 1, 0, 3, 12]
move_zeroes(values, swap=True)
assert values == [1, 3, 12, 0, 0]
colors = [2, 0, 2, 1, 1, 0]
sort_colors(colors)
assert colors == [0, 0, 1, 1, 2, 2]
assert is_subsequence("ace", "abcde")
```

Dutch National Flag uses three cursors because it maintains more regions: zeroes `[0, low)`, ones `[low, middle)`, unknown values `[middle, high)`, and twos `[high, n)`. On a zero, exchange with `low` and advance both low cursors; on a one, advance `middle`; on a two, decrease `high` and exchange without advancing `middle`, because the incoming value is still unknown.

```mermaid
flowchart LR
  Z["Zeroes: [0, low)"] --> O["Ones: [low, middle)"]
  O --> U["Unknown: [middle, high)"]
  U --> T["Twos: [high, n)"]
  U --> P["Every iteration reduces high - middle; incoming high-end value must be examined"]
```

The unknown-region length decreases once per iteration, proving linear work even though a position may receive multiple values. The implementation validates the three-category domain before changing anything, so invalid input does not leave a partially rearranged array. This partition is not generally stable for records carrying extra identity or payload.

A subsequence scan is another valid two-cursor application. Move through the source once and advance the query cursor only on a match. The earliest possible match for each query symbol cannot reduce the remaining suffix available for later symbols. Subsequence matching is therefore not excluded merely because its result is noncontiguous; a sliding window, by contrast, represents a contiguous segment.

## Two water problems, two different proofs

For a container bounded by positions `left` and `right`, area is `(right-left) * min(height[left], height[right])`. If the left wall is no higher, keeping it while moving the right wall inward cannot beat the current area: width shrinks and the limiting height cannot increase. After recording the current area, discard the shorter wall. Either side may be discarded on equal heights.

The original heights `[1, 8, 6, 2, 5, 4, 8, 3, 7]` produce area 49 between zero-based positions 1 and 8. This argument needs nonnegative heights, not sorted heights. It is a dominance proof for an optimum, rather than the target-sum exclusion proof.

Trapped water asks for a sum over positions, not the best pair of walls. At position `i`, water is `min(prefixMax(i), suffixMax(i)) - height[i]`. The two-cursor implementation keeps the maxima already observed from both ends. When the left observed maximum is no larger, the right side supplies a known barrier at least that high, so the current left contribution is settled; process the right side symmetrically otherwise.

```mermaid
flowchart LR
  A["Update observed leftMax and rightMax"] --> B{"leftMax ≤ rightMax?"}
  B -->|yes| C["Known right barrier reaches leftMax; add leftMax - height[left]"]
  B -->|no| D["Known left barrier reaches rightMax; add rightMax - height[right]"]
  C --> E["Advance left; position is final"]
  D --> F["Decrease right; position is final"]
```

For `[0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]`, the total is 6. The chapter uses the observed-maxima decision to expose its certificate directly. A current-height decision can also be valid with its corresponding history invariant; replacing it is not evidence that the original approach was conceptually wrong.

Native arithmetic must preserve these comparisons. Widen before adding two or three `Int` values, before negating an extreme value, and before multiplying width by height. Two maximum `Int` values do not sum to -2, and `[Int.MIN_VALUE, Int.MIN_VALUE, 0]` is not a zero-sum triple. Areas and accumulated volumes use `Long`; the mathematical bounds from an `IntArray` length and nonnegative `Int` heights fit that type. See [Kotlin numeric semantics](https://kotlinlang.org/docs/numbers.html) and [Java expression semantics](https://docs.oracle.com/javase/specs/jls/se25/html/jls-15.html).

## Fast and slow follow object identities

In a finite, stable successor structure, each node has one next node or an end marker. If traversal repeats an object identity, its future repeats too. Repeated payload values do not establish a cycle: two different nodes may both contain 7. In Kotlin use `===` for node references, in Java use reference `==`, and in Python use `is`; [Kotlin’s equality documentation](https://kotlinlang.org/docs/equality.html) distinguishes structural and referential equality.

Advance slow once and fast twice before comparing identities. Both start at the head, so their initial equality proves nothing. Check both fast and its next link before taking two steps. In an acyclic chain, fast reaches the end; in a cycle of length `λ`, the relative position advances by one modulo `λ` and must reach zero after at most `λ` more slow steps once both are inside.

Let `μ` be the tail length and `t` the number of slow steps at a meeting. The two traversals have covered `t` and `2t`, so `t` is a multiple of `λ`; the meeting offset is `(t-μ) mod λ`. Reset one cursor to the head and move both once per step. After `μ` steps they meet at the entry, since the cycle cursor’s new offset is `t mod λ = 0`. The distance equality is modular, not necessarily equality to the shortest remaining arc.

```mermaid
flowchart LR
  N0["Node 0: payload 7"] --> N1["Node 1: payload 7"]
  N1 --> N2["Node 2: cycle entry; payload 7"]
  N2 --> N3["Node 3: meeting after 3 slow steps"]
  N3 --> N4["Node 4: payload 7"]
  N4 --> N2
```

This example has `μ = 2` and `λ = 3`; after resetting, the cursor pairs are `(0,3)`, `(1,4)` and `(2,2)`. Detection and entry search take `O(μ+λ)` successor accesses and constant auxiliary references. The authored [cycle-detection exposition](https://cp-algorithms.com/others/tortoise_and_hare.html) supplies a fuller modular argument. General branching graphs need a graph traversal algorithm rather than an arbitrary choice of one outgoing edge.

On an acyclic list, fast advances twice per slow step and yields the second middle on even lengths. The guarded implementation first rejects cycles, then runs the middle pass; it is still linear but is not literally one pass. A linked palindrome check splits after the first half, reverses the second half, compares it against the first, and restores every successor link in `finally`, including on a mismatch.

This temporary rewiring requires exclusive access to the list during the call. Restoring the final shape does not make intermediate observations safe for concurrent readers. The Python tests also inject a failing payload comparison and certify restoration after that exception. A cycle is rejected before any rewiring, so reversal never starts on cyclic input.

```python
from two_pointer_models import Node, cycle_entry, palindrome_list, middle_node

first = Node(1, Node(2, Node(1)))
second, third = first.next, first.next.next
assert palindrome_list(first)
assert first.next is second and second.next is third and third.next is None
assert middle_node(first) is second
loop = Node(7)
loop.next = loop
assert cycle_entry(loop) is loop
```

## Complete programs and text semantics

The Kotlin program implements the original pair, Three Sum, container, deduplication, both zero-moving variants, cycle entry/detection, middle, linked palindrome and trapped-water families. Sortedness and stable input are explicit preconditions for its sorted scans. Save it as `TwoPointers.kt`, compile with `kotlinc TwoPointers.kt -include-runtime -d pointers.jar`, and run `java -jar pointers.jar`.

```kotlin
package pointerpatterns

// Inputs must remain stable during each read-only scan; sortedness is a precondition.
fun pairSorted(a: IntArray, target: Long): IntArray? {
    var left = 0; var right = a.lastIndex
    while (left < right) {
        val sum = a[left].toLong() + a[right].toLong()
        when { sum == target -> return intArrayOf(left, right); sum < target -> left++; else -> right-- }
    }
    return null
}
fun twoSum(a: IntArray, target: Long): IntArray =
    pairSorted(a, target)?.let { intArrayOf(it[0] + 1, it[1] + 1) } ?: intArrayOf(-1, -1)

fun pairUnsorted(a: IntArray, target: Long): IntArray? {
    if (target < 2L * Int.MIN_VALUE || target > 2L * Int.MAX_VALUE) return null
    val seen = mutableMapOf<Long, Int>()
    for ((j, value) in a.withIndex()) {
        val i = seen[target - value.toLong()]
        if (i != null) return intArrayOf(i, j)
        seen.putIfAbsent(value.toLong(), j)
    }
    return null
}
fun threeSum(input: IntArray): List<List<Int>> {
    val a = input.sortedArray()
    val result = mutableListOf<List<Int>>()
    for (i in 0 until a.size - 2) {
        if (i > 0 && a[i] == a[i - 1]) continue
        if (a[i] > 0) break
        var left = i + 1; var right = a.lastIndex
        while (left < right) {
            val sum = a[i].toLong() + a[left].toLong() + a[right].toLong()
            when {
                sum < 0L -> left++
                sum > 0L -> right--
                else -> {
                    result.add(listOf(a[i], a[left], a[right]))
                    val low = a[left]; val high = a[right]
                    while (left < right && a[left] == low) left++
                    while (left < right && a[right] == high) right--
                }
            }
        }
    }
    return result
}
fun maxArea(a: IntArray): Long {
    require(a.all { it >= 0 })
    var left = 0; var right = a.lastIndex; var best = 0L
    while (left < right) {
        best = maxOf(best, (right - left).toLong() * minOf(a[left], a[right]).toLong())
        if (a[left] <= a[right]) left++ else right--
    }
    return best
}
fun trap(a: IntArray): Long {
    require(a.all { it >= 0 })
    var left = 0; var right = a.lastIndex
    var leftMax = 0; var rightMax = 0; var total = 0L
    while (left <= right) {
        leftMax = maxOf(leftMax, a[left]); rightMax = maxOf(rightMax, a[right])
        if (leftMax <= rightMax) { total += leftMax.toLong() - a[left]; left++ }
        else { total += rightMax.toLong() - a[right]; right-- }
    }
    return total
}
fun removeDuplicates(a: IntArray, copies: Int = 1): Int {
    require(copies >= 0)
    if (copies == 0) return 0
    var write = 0
    for (read in a.indices) {
        if (write < copies || a[read] != a[write - copies]) { a[write] = a[read]; write++ }
    }
    return write
}
fun moveZeroes(a: IntArray) {
    var write = 0
    for (read in a.indices) if (a[read] != 0) { a[write] = a[read]; write++ }
    while (write < a.size) { a[write] = 0; write++ }
}
fun moveZeroesOnePass(a: IntArray) {
    var write = 0
    for (read in a.indices) if (a[read] != 0) {
        val saved = a[write]; a[write] = a[read]; a[read] = saved; write++
    }
}
fun asciiPalindrome(text: String): Boolean {
    fun kept(c: Char): Boolean = c in 'a'..'z' || c in 'A'..'Z' || c in '0'..'9'
    var left = 0; var right = text.lastIndex
    while (left < right) {
        while (left < right && !kept(text[left])) left++
        while (left < right && !kept(text[right])) right--
        if (text[left].lowercaseChar() != text[right].lowercaseChar()) return false
        left++; right--
    }
    return true
}
class Node(val value: Int, var next: Node? = null)
fun cycleEntry(head: Node?): Node? {
    var slow = head; var fast = head
    while (fast?.next != null) {
        slow = slow?.next; fast = fast.next?.next
        if (slow === fast) {
            var first = head
            while (first !== slow) { first = first?.next; slow = slow?.next }
            return first
        }
    }
    return null
}
fun hasCycle(head: Node?): Boolean = cycleEntry(head) != null
fun middleNode(head: Node?): Node? {
    require(!hasCycle(head)) { "Acyclic input required" }
    var slow = head; var fast = head
    while (fast?.next != null) { slow = slow?.next; fast = fast.next?.next }
    return slow
}
private fun reverse(head: Node?): Node? {
    var previous: Node? = null; var current = head
    while (current != null) { val following = current.next; current.next = previous; previous = current; current = following }
    return previous
}
fun palindromeList(head: Node?): Boolean {
    require(!hasCycle(head)) { "Acyclic owned input required" }
    if (head?.next == null) return true
    var split: Node = head; var fast: Node? = head
    while (fast?.next?.next != null) { split = checkNotNull(split.next); fast = fast.next?.next }
    val second = reverse(split.next)
    split.next = second
    try {
        var first: Node? = head; var other = second
        while (other != null) {
            if (first?.value != other.value) return false
            first = first.next; other = other.next
        }
        return true
    } finally { split.next = reverse(second) }
}
fun main() {
    check(twoSum(intArrayOf(2, 7, 11, 15), 9).contentEquals(intArrayOf(1, 2)))
    check(pairUnsorted(intArrayOf(7, 2), 9)?.contentEquals(intArrayOf(0, 1)) == true)
    check(threeSum(intArrayOf(-1, 0, 1, 2, -1, -4)) == listOf(listOf(-1, -1, 2), listOf(-1, 0, 1)))
    check(maxArea(intArrayOf(1, 8, 6, 2, 5, 4, 8, 3, 7)) == 49L)
    check(trap(intArrayOf(0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1)) == 6L)
    val a = intArrayOf(1, 1, 2, 2, 3); check(removeDuplicates(a) == 3 && a.take(3) == listOf(1, 2, 3))
    val first = Node(1, Node(2, Node(1))); val next = first.next
    check(palindromeList(first) && first.next === next && next?.next?.value == 1)
    check(asciiPalindrome("A man, a plan, a canal: Panama"))
    println("8 Kotlin two-pointer main assertions passed")
}
```

The Java program preserves its pair, Three Sum and cycle families with defined node types, imports and an executable main. Its pair result remains one-based, and Three Sum sorts a copy. After saving `TwoPointerJava.java` and compiling with `javac -d out TwoPointerJava.java`, invoke `java -cp out pointerpatterns.TwoPointerJava`.

```java
package pointerpatterns;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public final class TwoPointerJava {
    private TwoPointerJava() { }
    public static int[] twoSum(int[] values, long target) {
        int left = 0, right = values.length - 1;
        while (left < right) {
            long sum = (long) values[left] + values[right];
            if (sum == target) return new int[] {left + 1, right + 1};
            if (sum < target) left++; else right--;
        }
        return new int[] {-1, -1};
    }
    public static List<List<Integer>> threeSum(int[] input) {
        int[] values = input.clone();
        Arrays.sort(values);
        List<List<Integer>> result = new ArrayList<>();
        for (int i = 0; i < values.length - 2; i++) {
            if (i > 0 && values[i] == values[i - 1]) continue;
            if (values[i] > 0) break;
            int left = i + 1, right = values.length - 1;
            while (left < right) {
                long sum = (long) values[i] + values[left] + values[right];
                if (sum < 0) left++;
                else if (sum > 0) right--;
                else {
                    result.add(List.of(values[i], values[left], values[right]));
                    int low = values[left], high = values[right];
                    while (left < right && values[left] == low) left++;
                    while (left < right && values[right] == high) right--;
                }
            }
        }
        return result;
    }
    public static final class Node {
        public final int value;
        public Node next;
        public Node(int value) { this.value = value; }
    }
    public static boolean hasCycle(Node head) {
        Node slow = head, fast = head;
        while (fast != null && fast.next != null) {
            slow = slow.next;
            fast = fast.next.next;
            if (slow == fast) return true;
        }
        return false;
    }
    public static void main(String[] args) {
        if (!Arrays.equals(twoSum(new int[] {2, 7, 11, 15}, 9L), new int[] {1, 2})) throw new AssertionError();
        if (!Arrays.equals(twoSum(new int[] {Integer.MAX_VALUE, Integer.MAX_VALUE}, -2L), new int[] {-1, -1})) throw new AssertionError();
        if (!threeSum(new int[] {-1, 0, 1, 2, -1, -4}).equals(List.of(List.of(-1, -1, 2), List.of(-1, 0, 1)))) throw new AssertionError();
        Node self = new Node(7); self.next = self;
        if (!hasCycle(self)) throw new AssertionError();
        if (hasCycle(new Node(7))) throw new AssertionError();
        System.out.println("5 Java two-pointer main assertions passed");
    }
}
```

String palindrome rules need their own contract. The portable native example keeps only ASCII letters and digits, ignores every other character, and compares without ASCII case distinctions. It uses constant extra space. Broadly calling that “Unicode case-insensitive” would be wrong: [JVM `Char` positions](https://kotlinlang.org/docs/characters.html) are UTF-16 units, while Python strings expose Unicode code points, and full case folding can change length.

The separate Python `unicode_palindrome` pipeline applies [NFC normalization](https://docs.python.org/3/library/unicodedata.html), full case folding, NFC again, then retains alphanumeric code points and compares the resulting sequence. Under this defined pipeline, `ßaSS` becomes `ssass` and is a palindrome, whereas the ASCII filter produces `ass`. The materialized transformed text costs linear auxiliary space. Python’s [casefold documentation](https://docs.python.org/3/library/stdtypes.html) explains expansion such as `ß` to `ss`; it is not equivalent to lowercasing one character at a time.

```python
from two_pointer_models import ascii_palindrome, unicode_palindrome

assert ascii_palindrome("A man, a plan, a canal: Panama")
assert unicode_palindrome("ßaSS") and not ascii_palindrome("ßaSS")
assert unicode_palindrome("e\u0301xé")
assert not unicode_palindrome("éa")
```

That Unicode pipeline is still a code-point contract, not an implementation of user-perceived-character palindrome semantics. Combining sequences and emoji clusters may need segmentation under [Unicode UAX #29](https://www.unicode.org/reports/tr29/) and an explicitly chosen comparison policy. Normalization alone does not turn code-point indexing into grapheme indexing.

## Whole-operation costs and connections

| Operation | Scan work under its premises | Additional storage in this lab |
|---|---|---|
| One sorted pair or pair count | `O(n)` | Native scan constant; Python input snapshot linear |
| Unique-value Three Sum / closest sum | `O(n²)` after sorting | Input copy, sort workspace and returned triples |
| Compaction, zero movement, three-category partition | `O(n)` | Constant auxiliary state; input mutated |
| Container / trapped water | `O(n)` | Native constant; Python snapshot linear |
| Cycle/entry search | `O(μ+λ)` | Constant references; stable successor graph |
| Linked palindrome | `O(n)` including guards and restoration | Constant references; temporarily mutates links |
| Duplicate-preserving merge join | `O(n+m+K)` | Snapshots and `K` returned index pairs |

The Python read-only APIs intentionally snapshot and validate their input, so their constant-cursor cores do not imply constant total auxiliary space. Native Three Sum also copies before sorting; output storage remains real even if cursor state is constant. Python’s [sorting guide](https://docs.python.org/3/howto/sorting.html) distinguishes in-place sorting, new sorted results and stable key ordering. Integer operation counts additionally depend on bit length for arbitrary Python integers.

Merging two sorted streams chooses the smaller head and advances that stream; each input item is consumed once. A merge join additionally matches equal-key runs. Two left occurrences and three right occurrences yield six joined position pairs, not one output. The lab’s `merge_join` preserves that multiplicity, while the [PostgreSQL explanation](https://www.postgresql.org/docs/current/using-explain.html) shows that database merge joins also need correctly ordered inputs. Real query costs include obtaining that order and producing the rows.

[[binary-search-pattern]] halves an ordered candidate range, while the pair scan removes an endpoint group. [[sliding-window-pattern]] maintains a contiguous interval and extra state; its update proof must say whether shrinking actually repairs the violated condition. Negative numbers can invalidate a positive-sum shrinking rule, although other window predicates remain valid on signed data. [[fast-slow-pointers-pattern]] develops functional-graph applications further, and [[intervals-pattern]] combines sorted order with another retained-state invariant.

To practise, progress from Two Sum II (167), reverse-string scanning (344), valid palindrome (125), zero movement (283) and cycle detection (141) to Three Sum (15), closest Three Sum (16), cycle entry (142), second middle (876), retaining two duplicates (80), container area (11), trapped water (42) and three-category partitioning (75). Boats to Save People (881) adds a distinct greedy pairing proof. Use the original [two-pointer practice catalogue](https://leetcode.com/tag/two-pointers/) as navigation rather than assuming every tagged problem has the same premise or loop.

Robert Sedgewick and Kevin Wayne’s [Algorithms, fourth-edition site](https://algs4.cs.princeton.edu/home/) supplies the original textbook and code route. Thomas Cormen’s [author page](https://www.cs.dartmouth.edu/~thc/) supplies the current *Introduction to Algorithms* edition and errata routes. These are stronger starting points than interview-frequency percentages or unlabeled benchmark anecdotes.

> [!question]- What justifies removing a cursor position?
> In sorted Two Sum, every remaining pair using the discarded endpoint fails. In a container, every remaining pair using the shorter discarded wall cannot improve the recorded area. In compaction, the completed output and unread suffix are preserved. These are different arguments even though each implementation advances cursors.

The complete [[../examples/two_pointer_models.py|Python model]] and [[../examples/TwoPointers.kt|Kotlin lab]] are beside this chapter’s [[../examples/TwoPointerJava.java|Java lab]]. Run `python3 check_two_pointers.py` in that examples directory for the models, chapter snippets and native checks. Return to [[patterns-overview|the pattern map]] when you can state each invariant and explain an input that violates it.
