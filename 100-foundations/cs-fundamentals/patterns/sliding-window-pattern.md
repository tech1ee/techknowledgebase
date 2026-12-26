---
title: "Sliding Window Pattern"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - amortized-analysis
  - incremental-computation
  - deque-data-structure
  - space-time-tradeoff
  - invariant-maintenance
  - monotonic-optimization
prerequisites:
  - "[[arrays-strings]]"
  - "[[hash-tables]]"
  - "[[two-pointers-pattern]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[two-pointers-pattern]]"
  - "[[monotonic-stack-pattern]]"
reading_time: 80
---

# Sliding Window Pattern

A sliding window represents a contiguous part of an ordered sequence and maintains enough state to advance its boundaries without repeating all the work. Think of a conveyor: a new item arrives at one end and an old item may leave the other. What can be updated cheaply depends on the aggregate, while which boundaries may be discarded depends on the objective.

Read [[arrays-strings]], [[hash-tables]], [[two-pointers-pattern]] and [[big-o-complexity]] first. This chapter separates fixed-size aggregation, longest valid windows, shortest covering windows and monotonic candidate queues. Similar-looking loops have different correctness arguments; the word “substring” alone does not establish one.

## A fixed window can contain negative values

For `[2, 1, 5, 1, 3, 2]` at width 3, consecutive sums are 8, 7, 9 and 6. The update removes the outgoing value and adds the incoming value. No positivity premise is needed: `[-4, -1, -3]` has maximum width-two sum -4, which is a valid answer rather than an absence marker.

The other original example, `[1,4,2,10,2,3,1,0,20]` at width 3, has maximum 21 from its last window; 16 is only an intermediate best.

Using an accumulator initially set to zero, summing each complete window costs `k*(n-k+1)` additions. Rolling sums cost `k + 2*(n-k)` additions/subtractions under the same convention. Here those counts are 12 and 9; they are operation counts, not a universal percentage speedup. With 365 daily observations and width 7, the 359 full windows require 2,513 versus 723 such operations, before comparisons and loop overhead.

```mermaid
flowchart LR
  A["[2,1,5] sum 8"] -->|"remove 2; add 1"| B["[1,5,1] sum 7"]
  B -->|"remove 1; add 3"| C["[5,1,3] sum 9"]
  C -->|"remove 5; add 2"| D["[1,3,2] sum 6"]
```

These APIs require a positive width. If the width exceeds the input length, no full window exists: the maximum-sum function returns typed absence and the maximum-per-window function returns an empty sequence. Width zero is rejected before any allocation or index arithmetic because it cannot define a full nonempty window. Empty-pattern string matching has a separate contract discussed below.

For half-open coordinates `[left, end)`, length is `end-left`. The program loops often name an inclusive `right` index, so the corresponding end coordinate is `right+1`. Choose one interpretation for stored witnesses and convert deliberately instead of copying an isolated `+1` rule.

Run the Python examples from `100-foundations/cs-fundamentals/examples/`.

```python
from sliding_window_models import max_sum_subarray, RollingSum

assert max_sum_subarray([2,1,5,1,3,2],3) == 9
assert max_sum_subarray([-1],1) == -1
assert max_sum_subarray([],1) is None
rolling = RollingSum(3)
assert [rolling.add(x) for x in [2,1,5,1,3,2]] == [None,None,8,7,9,6]
assert len(rolling.queue) == 3
```

The random-access sum scan can read the outgoing value from the original array and uses constant extra cursor state, whereas a real forward-only stream must retain outgoing values, as `RollingSum` does with up to `k` entries. A moving average of fixed width is this sum divided by `k`; an exponential moving average instead has decaying historical influence and is not the same finite expiration policy.

## Shrink according to a proved objective

For a longest substring with no repeated symbols, adding a new symbol may create a duplicate. Repair the window before recording its length. If a symbol last occurred at position `j`, set `left = max(left, j+1)`; the maximum prevents an occurrence outside the current window from moving the boundary backward.

On `abba`, the second `b` advances `left` to 2, while the final `a` was previously at 0 and must not pull `left` back to 1. On `abcabcbb`, the maximum length is 3. Removing only one element on a duplicate is not generally enough, although it happens to repair the first repeated `a` in that example; the original text incorrectly called that particular successful repair a failure.

For the shortest covering window, validity points in the opposite direction. Maintain the required multiplicities, expand until covered, then record a candidate before each removal while coverage remains true. On `ADOBECODEBANC` with target `ABC`, this yields `BANC`. For target `AAB`, one `A` is insufficient even though its distinct-symbol set matches part of the target.

```mermaid
flowchart LR
  L["Longest unique window: append symbol"] --> R["While duplicated: remove left and update state"]
  R --> B["Record repaired valid length"]
  S["Shortest cover: append symbol"] --> T["While covered: record candidate"]
  T --> U["Remove left and update coverage; repeat while still covered"]
```

A covering implementation may count missing occurrences or the number of fully satisfied symbol types. These are different scalar definitions with equivalent validity tests when maintained correctly. On removal, update the departing frequency and cross the appropriate deficit threshold before advancing the boundary. The Python model stores counts only for required symbols, so irrelevant source symbols do not grow its frequency map.

```python
from sliding_window_models import Span, longest_unique_span, minimum_cover_span, min_window

assert longest_unique_span("abba") == Span(0,2)
assert longest_unique_span("😀a😀").length == 2
assert min_window("ADOBECODEBANC","ABC") == "BANC"
assert minimum_cover_span("a","aa") is None
assert minimum_cover_span("abc","") == Span(0,0)
```

An empty covering target is satisfied by the empty span at position zero. The string convenience method returns `""` for both that result and absence, whereas the span method keeps them distinct. When multiple optimal spans have equal length, the earliest start wins. Store coordinates during the scan and slice once afterward, since copying every candidate substring can turn a linear search into quadratic copying.

Each right endpoint advances once, and the left endpoint advances at most `n` times. This bounds state transitions, not arbitrary work inside each transition. Hash-map updates have their usual expected-cost assumptions; rescanning an unbounded alphabet or copying a diagnostic trace adds costs beyond the cursor proof. The authored [USACO window explanation](https://usaco.guide/silver/two-pointers) illustrates the forward-only aggregate argument.

### Nonnegative sums and signed sums are different problems

For a positive target and nonnegative values, removing the left value cannot increase the sum, and extending right cannot decrease it. Record every qualifying length while shrinking; `[2, 3, 1, 2, 4, 3]` at target 7 has minimum length 2. Zero values are allowed by this API, but the target must remain positive to keep the nonempty-window contract and shrink bounds consistent.

With signed values, `[1, -1, 3]` at target 3 exposes the failed rule. The full sum is 3, then removing 1 lowers it to 2 and stops ordinary shrinking, so that loop misses the single-element `[3]`. A hash map that counts exact sums does not solve this shortest-at-least objective, and arbitrary signed prefix sums are not sorted for ordinary binary search.

Define `P[0]=0` and `P[j]` as the sum before position `j`; then a candidate is valid when `P[j]-P[i] >= target`. A deque keeps increasing prefix values at increasing indices. Once a front candidate qualifies, record its span and remove it: any later end would give that same start a longer span. A newer index with an equal or smaller prefix dominates an older back candidate for every future end.

```mermaid
flowchart LR
  A["Signed values 1, -1, 3"] --> B["Prefixes 0, 1, 0, 3"]
  B --> C["New prefix index 2 dominates indices 0 and 1"]
  C --> D["End 3 minus prefix at 2 = 3; span [2,3) has length 1"]
```

This gives a linear signed-threshold scan with linear prefix/deque storage, whereas counting exact signed sums uses frequencies of `P[j]-target`, with `{0:1}` as the initial prefix occurrence. Query before inserting the current prefix so that an empty subarray is not counted. For `[0,0,0]` and exact target zero, six nonempty subarrays qualify.

```python
from sliding_window_models import Span, shortest_signed_span, count_exact_sum, num_subarray_product_less_than_k, find_anagrams

assert shortest_signed_span([1,-1,3],3) == Span(2,3)
assert count_exact_sum([0,0,0],0) == 6
assert num_subarray_product_less_than_k([10,5,2,6],100) == 8
assert find_anagrams("cbaebabacd","abc") == [0,6]
assert find_anagrams("ab","") == [0,1,2]
```

## A deque represents future candidates, not the entire window

For a width-`k` maximum, keep candidate indices in increasing position order and decreasing value order. Expire indices at or before `i-k`, then discard back candidates whose values are no larger than the incoming value. A newer equal value survives at least as long, so it dominates the older equal candidate when only maximum values are requested.

```mermaid
flowchart LR
  A["Values 1,3,-1,-3,5,3,6,7; width 3"] --> B["At i=3: indices [1,2,3], values [3,-1,-3]"]
  B --> C["Index 1 is still inside [1,4); maximum 3"]
  C --> D["At i=4: expire index 1; value 5 dominates indices 2 and 3"]
  D --> E["Deque [4]; maximum 5"]
```

The complete result is `[3,3,5,5,6,7]`. Both positions and the expiration test matter: index 1 remains valid at `i=3`, contrary to the old code-comment trace. With the chosen equal-value rule the values are strictly decreasing; retaining equal candidates with a strict-less pop rule instead gives nonincreasing values, which is also valid.

Storing values alone is not inherently wrong. A valid alternative retains duplicate occurrences, uses a strict-less back-pop rule, and removes the front only when it matches the known outgoing value. For `[5,5,1]` at width 2 it returns `[5,5]`. Discarding an older equal value and later expiring by value equality would confuse the remaining newer occurrence with the departed one; indices avoid that ambiguity directly.

Each index is appended once and removed at most once, either by expiration or dominance, so total deque mutations are linear even if one arrival removes many candidates. The [authored minimum-queue discussion](https://cp-algorithms.com/data_structures/stack_queue_modification.html) describes candidate queues and another useful design: two aggregate stacks. With correct operand order, an associative queue aggregate need not have a direct inverse at all.

Python’s [deque documentation](https://docs.python.org/3/library/collections.html) supports efficient endpoint operations, not cheap arbitrary middle indexing. The lab’s optional trace copies the candidate indices at each step and may use `O(nk)` diagnostic storage; the ordinary maximum scan stores only up to `k` candidates plus its output. Profiling or explanation machinery should not be silently included in the constant-state claim of the core.

## Replacement, products and anagrams need their own contracts

For uppercase ASCII replacement, a window of length `L` needs `L-currentMaxFrequency` replacements to become uniform. Recomputing the maximum of 26 counters after every removal keeps a genuine valid-window invariant and is still linear for that fixed alphabet. The original optimized method instead keeps a historical high-water frequency that may exceed the maximum in the current window.

On `AABABBA` with budget 1, the best length is 4, but a retained `ABAB` window can have actual maximum frequency 2 while the cached high-water value is 3. Its length is not proof that its current contents can be repaired with one replacement. The exact and lazy methods agree on the optimum length, but their current-window certificates differ.

```mermaid
flowchart LR
  A["Earlier window AABA: length 4; actual maximum 3; valid with 1 replacement"] --> B["Later retained ABAB: length 4; actual maximum 2"]
  B --> C["Cached high-water 3 gives same width, but current window needs 2 replacements"]
  C --> D["Length-only answer remains 4; do not return this cursor range as a valid witness"]
```

The lazy width never decreases, and once shrinkage has made the cached frequency stale, the width sits at its historical-frequency-plus-budget cap and cannot grow until an actual frequency establishes a new high. That new record supplies a genuinely valid larger window. Stale windows therefore preserve an earlier achievable length; they do not justify returning the present span as a witness.

For product counting, require positive integers. A valid ending position contributes `right-left+1` starts because deleting positive integer factors cannot increase the product. Zero would break division and change the threshold logic; negative values change ordering as well. Validate the domain before the `k <= 1` early return instead of accepting bad inputs accidentally.

Before native multiplication, compare the current product with `(k-1)/incoming`; shrink until the multiplication will fit below `k`. If the incoming value itself is at least `k`, reset after it. This preserves exact `Long` arithmetic even near its maximum threshold. Accumulate the number of matching subarrays in `Long`: 65,536 ones at threshold 2 produce 2,147,516,416 matches, beyond an `Int` result.

Fixed-width anagram search compares multiplicities because equal symbol sets can still have different duplicate counts. The native implementation explicitly accepts lowercase ASCII and compares 26 counters; Python accepts code points and compares dynamic maps, whose equality cost depends on the number of distinct keys. Empty patterns match all `n+1` boundary positions in these APIs. Counting exactly `k` distinct symbols can also be derived as `atMost(k)-atMost(k-1)`, with zero as the result for a negative at-most budget.

## Complete native programs and coordinate systems

The Kotlin program preserves all eight original families: fixed sums, deque maxima, unique substrings, minimum covers, minimum nonnegative threshold lengths, lazy replacement, product counts and anagrams. It adds exact replacement and a code-point length alternative. Save it as `SlidingWindows.kt`, compile with `kotlinc SlidingWindows.kt -include-runtime -d windows.jar`, and run `java -jar windows.jar`.

```kotlin
package slidingwindows

// Arrays must stay stable during scans. Width zero is not a full window.
fun maxSumSubarray(a: IntArray, k: Int): Long? {
    require(k > 0)
    if (k > a.size) return null
    var sum = 0L
    for (i in 0 until k) sum += a[i].toLong()
    var best = sum
    for (i in k until a.size) { sum -= a[i-k].toLong(); sum += a[i].toLong(); best = maxOf(best,sum) }
    return best
}
fun maxSlidingWindow(a: IntArray, k: Int): IntArray {
    require(k > 0)
    if (k > a.size) return intArrayOf()
    val result = IntArray(a.size-k+1); val q = ArrayDeque<Int>()
    for (i in a.indices) {
        while (q.isNotEmpty() && q.first() <= i-k) q.removeFirst()
        while (q.isNotEmpty() && a[q.last()] <= a[i]) q.removeLast()
        q.addLast(i)
        if (i >= k-1) result[i-k+1] = a[q.first()]
    }
    return result
}
fun lengthOfLongestSubstring(text: String): Int {
    val last = mutableMapOf<Char,Int>(); var left = 0; var best = 0
    for (right in text.indices) {
        val c = text[right]; left = maxOf(left,(last[c] ?: -1)+1); last[c] = right
        best = maxOf(best,right-left+1)
    }
    return best
}
fun lengthCodePoints(text: String): Int {
    val symbols = text.codePoints().toArray(); val last = mutableMapOf<Int,Int>()
    var left = 0; var best = 0
    for ((right,c) in symbols.withIndex()) {
        left = maxOf(left,(last[c] ?: -1)+1); last[c] = right; best = maxOf(best,right-left+1)
    }
    return best
}
fun minWindow(text: String, target: String): String {
    if (target.isEmpty()) return ""
    val need = mutableMapOf<Char,Int>()
    for (c in target) need[c] = (need[c] ?: 0)+1
    val counts = mutableMapOf<Char,Int>(); var have = 0; var left = 0
    var start = 0; var best: Int? = null
    for (right in text.indices) {
        val c = text[right]
        if (c in need) { counts[c] = (counts[c] ?: 0)+1; if (counts[c] == need[c]) have++ }
        while (have == need.size) {
            val size = right-left+1
            if (best == null || size < best) { best = size; start = left }
            val old = text[left]
            if (old in need) { val next = checkNotNull(counts[old])-1; counts[old] = next; if (next < checkNotNull(need[old])) have-- }
            left++
        }
    }
    return best?.let { text.substring(start,start+it) } ?: ""
}
fun minSubArrayLen(target: Long, a: IntArray): Int {
    require(target > 0 && a.all { it >= 0 })
    var left = 0; var sum = 0L; var best = 0
    for (right in a.indices) {
        sum += a[right].toLong()
        while (sum >= target) { val size = right-left+1; if (best == 0 || size < best) best = size; sum -= a[left].toLong(); left++ }
    }
    return best
}
fun characterReplacement(text: String, k: Int): Int {
    require(k >= 0 && text.all { it in 'A'..'Z' })
    val counts = IntArray(26); var left = 0; var high = 0; var best = 0
    for (right in text.indices) {
        val c = text[right]-'A'; counts[c]++; high = maxOf(high,counts[c])
        while (right-left+1-high > k) { counts[text[left]-'A']--; left++ }
        best = maxOf(best,right-left+1)
    }
    return best
}
fun characterReplacementExact(text: String, k: Int): Int {
    require(k >= 0 && text.all { it in 'A'..'Z' })
    val counts = IntArray(26); var left = 0; var best = 0
    for (right in text.indices) {
        counts[text[right]-'A']++
        while (right-left+1-counts.max() > k) { counts[text[left]-'A']--; left++ }
        best = maxOf(best,right-left+1)
    }
    return best
}
fun numSubarrayProductLessThanK(a: IntArray, k: Long): Long {
    require(a.all { it > 0 })
    if (k <= 1L) return 0L
    var left = 0; var product = 1L; var count = 0L
    for (right in a.indices) {
        val value = a[right].toLong()
        if (value >= k) { left = right+1; product = 1L; continue }
        while (product > (k-1)/value) { product /= a[left].toLong(); left++ }
        product *= value
        count += (right-left+1).toLong()
    }
    return count
}
fun findAnagrams(text: String, pattern: String): List<Int> {
    require(text.all { it in 'a'..'z' } && pattern.all { it in 'a'..'z' })
    if (pattern.isEmpty()) return (0..text.length).toList()
    val need = IntArray(26); val counts = IntArray(26); val result = mutableListOf<Int>()
    for (c in pattern) need[c-'a']++
    for (i in text.indices) {
        counts[text[i]-'a']++
        if (i >= pattern.length) counts[text[i-pattern.length]-'a']--
        if (i >= pattern.length-1 && counts.contentEquals(need)) result.add(i-pattern.length+1)
    }
    return result
}
fun main() {
    check(maxSumSubarray(intArrayOf(2,1,5,1,3,2),3)==9L)
    check(maxSlidingWindow(intArrayOf(1,3,-1,-3,5,3,6,7),3).contentEquals(intArrayOf(3,3,5,5,6,7)))
    check(lengthOfLongestSubstring("abba")==2)
    check(minWindow("ADOBECODEBANC","ABC")=="BANC")
    check(minSubArrayLen(7,intArrayOf(2,3,1,2,4,3))==2)
    check(characterReplacement("AABABBA",1)==4)
    check(numSubarrayProductLessThanK(intArrayOf(10,5,2,6),100)==8L)
    check(findAnagrams("cbaebabacd","abc")==listOf(0,6))
    println("8 Kotlin sliding-window main assertions passed")
}
```

The Java file supplies the original maximum, unique-substring and minimum-cover families as complete methods in `SlidingWindowJava.java`. After `javac -d out SlidingWindowJava.java`, invoke `java -cp out slidingwindows.SlidingWindowJava`.

```java
package slidingwindows;
import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Map;
import java.util.Arrays;
public final class SlidingWindowJava {
    private SlidingWindowJava() { }
    public static int[] maxSlidingWindow(int[] values, int k) {
        if (k <= 0) throw new IllegalArgumentException("positive width required");
        if (k > values.length) return new int[0];
        int[] result = new int[values.length-k+1];
        ArrayDeque<Integer> q = new ArrayDeque<>();
        for (int i=0;i<values.length;i++) {
            while (!q.isEmpty() && q.peekFirst() <= i-k) q.removeFirst();
            while (!q.isEmpty() && values[q.peekLast()] <= values[i]) q.removeLast();
            q.addLast(i);
            if (i>=k-1) result[i-k+1] = values[q.peekFirst()];
        }
        return result;
    }
    public static int lengthOfLongestSubstring(String text) {
        Map<Character,Integer> last = new HashMap<>(); int left=0,best=0;
        for (int right=0;right<text.length();right++) {
            char c=text.charAt(right); left=Math.max(left,last.getOrDefault(c,-1)+1);
            last.put(c,right); best=Math.max(best,right-left+1);
        }
        return best;
    }
    public static String minWindow(String text,String target) {
        if (target.isEmpty()) return "";
        Map<Character,Integer> need=new HashMap<>(), counts=new HashMap<>();
        for (char c:target.toCharArray()) need.put(c,need.getOrDefault(c,0)+1);
        int have=0,left=0,start=0; Integer best=null;
        for (int right=0;right<text.length();right++) {
            char c=text.charAt(right);
            if (need.containsKey(c)) { counts.put(c,counts.getOrDefault(c,0)+1); if (counts.get(c).equals(need.get(c))) have++; }
            while (have==need.size()) {
                int size=right-left+1;
                if (best==null || size<best) { best=size;start=left; }
                char old=text.charAt(left++);
                if (need.containsKey(old)) { int next=counts.get(old)-1; counts.put(old,next); if(next<need.get(old)) have--; }
            }
        }
        return best==null?"":text.substring(start,start+best);
    }
    public static void main(String[] args) {
        if(!Arrays.equals(maxSlidingWindow(new int[]{1,3,-1,-3,5,3,6,7},3),new int[]{3,3,5,5,6,7})) throw new AssertionError();
        if(lengthOfLongestSubstring("abba")!=2) throw new AssertionError();
        if(!minWindow("ADOBECODEBANC","ABC").equals("BANC")) throw new AssertionError();
        if(!minWindow("A".repeat(128),"A".repeat(128)).equals("A".repeat(128))) throw new AssertionError();
        System.out.println("4 Java sliding-window main assertions passed");
    }
}
```

Native `String` methods above preserve their UTF-16-unit coordinate contract. Kotlin’s [Char definition](https://kotlinlang.org/docs/characters.html) explains why `😀a😀` has a longest unique unit length of 3, while the code-point alternative and Python return 2. The Kotlin alternative materializes an integer array, so its extra storage is linear. Python’s [string contract](https://docs.python.org/3/library/stdtypes.html) uses code points; neither version implements grapheme segmentation or normalization.

Native sums widen before additions or subtractions, including the outgoing difference. `IntArray` length and element bounds keep these sums representable in `Long`; product multiplication uses its stronger precondition above. [Kotlin numeric semantics](https://kotlinlang.org/docs/numbers.html) describe why widening an already overflowed `Int` expression would be too late. In Java, compare boxed frequencies by numeric value, not reference identity; the [boxing rules](https://docs.oracle.com/javase/specs/jls/se25/html/jls-5.html) do not guarantee identical objects for every integer outside the small cached range.

## From a local scan to a real windowed system

A lazy heap is not automatically a bounded window structure. On increasing input, each new maximum sits at the root while expired smaller entries stay buried. Without indexed deletion, bounded rebuilding or another retention proof, the heap can grow to `O(n)` rather than `O(k)` and operations may cost `O(log n)`. A balanced multiset with actual deletion has a different state bound; [[two-heaps-pattern]] develops median maintenance.

```python
import heapq
from sliding_window_models import maximum_trace

values = list(range(20)); heap = []; k = 3
for i, value in enumerate(values):
    heapq.heappush(heap, (-value,i))
    while heap[0][1] <= i-k:
        heapq.heappop(heap)
assert len(heap) == 20  # every new root is live; expired smaller entries remain
out, events = maximum_trace([5,5,1],2)
assert out == [5,5]
assert sum(expired+dominated for _,_,expired,dominated in events) <= 3
```

| Objective | Appropriate state and main bound |
|---|---|
| One fixed-width sum pass | Constant scan state on stored input; streaming eviction retains `O(k)` values |
| Repeated arbitrary range sums | Linear prefix storage, then constant arithmetic operations per query |
| Fixed maximum | `O(n)` deque transitions, `O(k)` candidate state and output storage |
| Shortest nonnegative threshold | Forward sum window, linear transitions |
| Shortest signed threshold | Increasing prefix deque, linear transitions and storage |
| Exact signed sum count | Prefix-frequency map, expected linear lookup work |
| Dynamic alphabet or large integers | Include key comparisons, hash and bit-length costs |

Seven preceding rows are not necessarily seven days. In SQL, `ROWS`, `RANGE` and `GROUPS` define different frames, and peer rows can share ordering values; specify the intended frame and tie semantics. [PostgreSQL’s window-expression documentation](https://www.postgresql.org/docs/current/sql-expressions.html) defines these choices. Missing days, duplicate timestamps and late-arriving events can change the meaning of an otherwise correct array algorithm.

Distributed event-time windows additionally need timestamp assignment, watermarks, triggers and a late-data policy; see the [Flink window documentation](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/operators/windows/). Watermarks track progress, but late events can still arrive under the configured policy. Rate limiting likewise requires a boundary convention, a clock policy and atomic admission across competing callers. Merely storing timestamps in a deque does not establish those system properties.

TCP’s advertised receive window concerns sequence-space capacity and acknowledgment progress, rather than a rolling aggregate over the last `k` observations. Use the [current base TCP specification, RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html), instead of treating the older RFC 793 citation as the current specification. Shared vocabulary does not transfer the algorithm’s invariants to a protocol or a streaming engine.

For deeper study, follow Thomas Cormen’s [book and errata routes](https://www.cs.dartmouth.edu/~thc/) and Robert Sedgewick and Kevin Wayne’s [Algorithms site](https://algs4.cs.princeton.edu/home/). Practise fixed sums (643, 1343), deque maxima (239), unique strings (3), covering (76), positive-sum thresholds (209), replacement (424), products (713), anagrams/permutations (438, 567), distinct budgets (340, 904), zero flips (1004) and medians (480). The original [practice catalogue](https://leetcode.com/problem-list/sliding-window/) is a navigation route, not a guarantee that every problem shares one template.

> [!question]- Which fact makes the left boundary safe to discard?
> For uniqueness, move past a conflicting occurrence. For a minimum cover, record a valid candidate before breaking coverage. For signed threshold sums, discard a qualifying prefix only after recording its span, or discard a dominated prefix because a newer one is at least as useful for every future end. The aggregate alone does not supply these arguments.

The [[../examples/sliding_window_models.py|Python lab]] returns half-open witnesses and includes a bounded rolling-sum object. Run `python3 check_sliding_windows.py` from the examples directory for the model, complete chapter programs and fragments. Continue to [[monotonic-stack-pattern]] for related dominance proofs, then return to [[patterns-overview|the pattern map]].
