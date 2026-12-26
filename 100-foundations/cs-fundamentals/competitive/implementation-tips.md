---
title: "Implementation Tips for Competitive Programming"
created: 2026-02-09
modified: 2026-11-01
type: guide
status: published
tags:
  - topic/cs-fundamentals
  - type/guide
  - level/intermediate
related:
  - "[[competitive-programming-overview]]"
  - "[[contest-strategy]]"
prerequisites:
  - "[[arrays-strings]]"
  - "[[big-o-complexity]]"
reading_time: 24
difficulty: 5
---

# Implementation Tips for Competitive Programming

## What this chapter teaches

A sound algorithm is only a plan until the program parses the specified input and preserves values through every intermediate step. It must then emit exactly the required output. This chapter develops a repeatable implementation process. First make the contract explicit and choose representations from the constraints; then isolate risky arithmetic. Compare small cases with a simpler oracle before measuring and tuning.

After working through it, you should be able to:

- choose token-based input and buffered output without relying on made-up speed ratios;
- identify hazards involving numeric width or indexing, plus state that may leak between cases;
- state the preconditions of modular arithmetic and common data structures;
- find a failing case with assertions and differential testing, then minimize it;
- tell a correctness repair from a performance hypothesis.

**Prerequisites:** arrays and strings, plus asymptotic analysis. See [[arrays-strings]] and [[big-o-complexity]]. This chapter is the implementation companion to [[competitive-programming-overview]] and [[contest-strategy]].

## 1. Start with the problem's contract

Before choosing a template, translate the statement into a small list of facts:

1. **Input grammar:** the case count and token layout; also confirm whether physical line boundaries matter or a final newline is required.
2. **Domain and limits:** value ranges and per-case size limits, including totals aggregated over all test cases.
3. **Output contract:** the answer count and exact formatting; identify interactive protocols separately.
4. **Algorithmic invariant:** what a loop, recursive call, or state represents; explain why each update preserves that meaning.
5. **Resource budget:** time and memory ceilings, plus stack-depth considerations and the required language/runtime version.

These facts determine the code. For example, Line-oriented input is wrong when tokens may cross arbitrary whitespace boundaries. Recursive DFS may exhaust the stack on a very deep path, while an `Int` accumulator fails when the proven sum bound exceeds its range. The useful question is whether a template matches the problem’s stated input and output contract. The issue is whether its contract matches this input.

Tie the implementation checklist to the problem statement instead of using an alleged universal threshold such as “always switch at 10,000 items.” Cost depends on input size and token format. Runtime and algorithm also matter. If I/O might be the bottleneck, measure the actual program on representative input under the actual toolchain and limit.

## 2. Read tokens, not imagined lines

Buffered readers reduce repeated interaction with the underlying stream; tokenizers avoid constructing a list of every token in a line. Neither guarantees a particular speedup. Java documents `Scanner` as a token scanner that uses regular-expression patterns, while `BufferedReader` buffers character input. They trade convenience for parsing and buffering behavior; the API documentation does not promise a portable timing ratio ([Java `Scanner`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Scanner.html), [Java `BufferedReader`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/io/BufferedReader.html)). Kotlin’s standard library has its own input and numeric-conversion APIs ([Kotlin numbers](https://kotlinlang.org/docs/numbers.html)); use the platform and language versions the judge actually provides.

For ordinary batch input in Kotlin, a small byte-token reader avoids the common line assumption. It accepts the common ASCII whitespace separators, including LF and CRLF, and does not require a final newline. The companion source at [[../examples/ImplementationSafety.kt]] contains this reader, a complete example program, and tested data structures. The central loop is:

The byte reader in [[../examples/ImplementationSafety.kt]] is a complete, executable example. It handles ASCII whitespace and all signed `Long` values by accumulating negatively: this matters because `Long.MIN_VALUE` has no positive counterpart in the same type. It also rejects malformed and out-of-range tokens. The fixed input buffer uses 64 KiB; the scan takes linear time in the bytes read and constant auxiliary buffer space. Read the implementation together with its boundary tests rather than copying an unverified fragment.

This illustrative reader handles signed decimal values whose magnitude fits in `Long`; it rejects overflow rather than silently wrapping. It is not a parser for Unicode digits, comments, quoted fields, or arbitrary numeric syntax. For a different grammar, select a parser that implements it explicitly. A test should cover `Long.MIN_VALUE` too: the magnitude of that value does not fit in positive `Long`, so the simple magnitude parser above deliberately needs an additional special case before it can claim support for the full signed range. The companion implementation includes that case and its boundary tests; do not copy an excerpt without its stated contract.

For output, buffer a batch and flush at a deliberate boundary. Java’s `PrintWriter` exposes `flush`, and errors are reported through `checkError` rather than thrown by its print methods ([Java `PrintWriter`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/io/PrintWriter.html)). In an interactive problem, flush after each response the judge must see before it can send the next input. In a batch problem, one flush after all answers is usually sufficient; per-line flushing can defeat buffering. Do not close a wrapper if closing it would close a process-owned stream that later code still needs.

C++ contestants often call `std::ios::sync_with_stdio(false)` before using standard streams. It changes synchronization between the C++ standard streams and their corresponding C streams; it is not a generic “make all I/O fast” switch, and mixing C and C++ I/O after changing synchronization requires care. `std::cin.tie(nullptr)` also changes when the tied output stream is flushed. Keep the default behavior when an interactive protocol depends on prompt visibility, or explicitly flush at the protocol boundary. See the [C++ standard-library reference](https://en.cppreference.com/w/cpp/io/ios_base/sync_with_stdio.html).

```mermaid
flowchart LR
  A[Problem input grammar] --> B[Read bytes or buffered characters]
  B --> C[Tokenize according to that grammar]
  C --> D[Validate and convert]
  D --> E[Algorithm state]
  E --> F[Format required output]
  F --> G[Flush at protocol boundary]
```

The diagram is a data path, not a performance guarantee. A line-oriented input format may make line parsing clearer; whitespace-token input does not promise that a row occupies one physical line unless the statement says so.

## 3. Derive numeric types from bounds

Kotlin `Int` is a signed 32-bit integer and `Long` is signed 64-bit; the language documentation lists their exact ranges ([Kotlin number types](https://kotlinlang.org/docs/numbers.html)). Choosing `Long` “by default” is not a proof: it can overflow too, and it may consume more memory. Bound the largest intermediate expression.

If `n` values satisfy `|aᵢ| ≤ M`, then a sum has magnitude at most `nM`. A product can be as large as `M²`. A distance may add up to `n−1` edge weights. A count of subsets may be `2ⁿ`. Check the values of *intermediate* expressions, not just the final answer. For instance, assigning `a.toLong() * b` is too late if `a * b` is evaluated as `Int`; widen before multiplying.

Signed overflow is not a useful wraparound technique for ordinary numeric algorithms. The C++ reference documents signed overflow as undefined behavior; compiler optimizations may therefore assume that a valid program never relies on it ([C++ undefined behavior reference](https://en.cppreference.com/w/cpp/language/ub.html)). Kotlin/JVM primitive integer operations have fixed-width results; C++ signed overflow has language-level undefined behavior. Avoid depending on it. When a bound is close, use a checked operation, restructure the calculation, use a wider or arbitrary-precision type, or prove the input cannot reach the unsafe case. Java’s `Math.addExact` and `multiplyExact` are useful in tests because they report overflow instead of hiding it ([Java `Math`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/Math.html)).

```kotlin
// Widen before the multiplication; the bound still needs to fit in Long.
val area = width.toLong() * height.toLong()

// A diagnostic alternative when overflow must be detected:
val checkedArea = Math.multiplyExact(width.toLong(), height.toLong())
```

### Sentinels are part of the proof

A sentinel such as `INF = Long.MAX_VALUE / 4` is a convenient representation for “unreachable” only if every legitimate value and every addition used by the algorithm stays safely below it. Before evaluating `dist[u] + weight`, first establish that `dist[u]` is reachable and that the sum cannot overflow. An arbitrary constant can misclassify a valid but large answer as unreachable; raising it toward `MAX_VALUE` can make `INF + weight` overflow instead.

For an integer answer and a known bound, derive an `INF` greater than every valid result while leaving headroom for additions. Otherwise represent reachability separately (for example, a Boolean plus a distance) or use checked arithmetic. The same reasoning applies to negative sentinels in dynamic programming: a magic value is safe only when it cannot collide with a valid state.

### Division, ceiling, GCD, and LCM

`(a + b - 1) / b` computes ceiling division only under additional assumptions, commonly `a ≥ 0` and `b > 0`; the addition can overflow. For nonnegative `a` and positive `b`, use `a / b + if (a % b == 0L) 0 else 1`, or a checked equivalent. For signed values, define whether division rounds toward zero or toward negative infinity before writing a helper.

Likewise, `a / gcd(a,b) * b` reduces one overflow risk relative to multiplying first, but does not prove that the final LCM fits. Handle zero explicitly, and account for the fact that the absolute value of the minimum signed integer is not representable in the same signed type. Derive a precondition or use arbitrary precision.

## 4. Modular arithmetic has preconditions

A prime modulus is often chosen because nonzero residues have multiplicative inverses, not because every prime “fits in an integer” or because every multiplication is automatically safe. Modular multiplication still needs a product type wide enough for the intermediate result. If normalized residues are below `m`, then their product can approach `m²`.

Languages also differ in remainder conventions. Java’s `Math.floorMod` returns a floor modulus for a positive divisor; `%` in Java and Kotlin follows the signed remainder convention. A safe normalization for any signed `Long` and positive `m` is `r = a % m; if (r < 0) r + m else r`. This avoids the overflow risk in `((a % m) + m) % m` when `m` is large. In Java, `Math.floorMod(a, m)` provides the floor-mod operation; the divisor must be nonzero, and a positive modulus is the usual modular-arithmetic contract.

The familiar Fermat formula `a^(p−2) mod p` gives an inverse only when `p` is prime and `a` is not divisible by `p`. It is not a general modular-division routine. If `p` divides `a`, there is no inverse modulo prime `p`; for a composite modulus, an inverse exists only when `gcd(a,m)=1`. Binary exponentiation takes logarithmically many multiplications, but its multiplication routine must itself avoid overflow. See the companion examples for precondition-checked code and comparisons with a `BigInteger` oracle.

Factorial tables for `nCr mod p` also require `n < p` when using inverse factorials modulo prime `p`: once `n ≥ p`, `n!` is zero modulo `p` and cannot be inverted. Large `n` may call for a different method, such as Lucas’s theorem under its own constraints. “Take the modulus after every operation” is not sufficient if an intermediate product overflows *before* the modulus is applied.

## 5. Indexing and state are explicit invariants

Choose one internal indexing convention and convert at the input boundary. If vertices arrive as `1..n`, subtract one exactly once before using a zero-indexed array. If a Fenwick tree uses internal indices `1..n`, make that conversion inside its API; do not let some callers pass zero-based indices and others pass one-based indices.

Prefer half-open intervals `[l,r)`: the length is `r−l`, an empty interval has `l == r`, and adjacent ranges compose without overlap. A prefix array then answers a sum over `[l,r)` as `prefix[r]−prefix[l]`. Some established templates use closed intervals `[l,r]`; either is valid, but label it, test singleton and empty cases, and keep the conversion visible.

For multiple test cases, identify which state is local to one case. Allocate per case where feasible. If a global array or reusable object is retained, reset every element that the next case may observe. A stale edge list, visited flag, or DP value can make a solution fail only after the first test, so include a two-case test where the second case is smaller or structurally different.

In a custom comparator, express the ordering directly. `x.length - y.length` can overflow, and comparator contracts require a consistent strict weak ordering ([C++ sorting requirements](https://en.cppreference.com/w/cpp/algorithm/sort.html)). Prefer `compareValues(x.length, y.length)` or a comparison chain. When sorting by multiple fields, state tie-breaking explicitly; accidental ties can affect the answer even if the primary key is correct.

## 6. Bit masks encode a bounded set

A bit mask stores a subset of a small, fixed universe. It is compact and makes membership tests and set operations direct, but the width of the integer is a hard bound. A signed Kotlin `Int` can safely serve as a nonnegative subset mask using bits `0..30`; bit 31 is the sign bit. A “next power of two” helper also needs an overflow guard: rounding `Int.MAX_VALUE` upward does not fit in `Int`. Kotlin exposes bitwise operations and shifts through its integer APIs ([Kotlin `Int.and`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-int/and.html), [`Int.shl`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-int/shl.html)). For an `Int` shift, Kotlin uses only the low five bits of the shift count, so `1 shl 32` is `1`, not a wider integer. Always state the allowed mask width rather than silently assuming that `1 shl n` works for every `n`.

```kotlin
/** These mask helpers intentionally accept only nonnegative Int masks. */
fun hasNonnegativeBit(mask: Int, index: Int): Boolean {
    require(mask >= 0 && index in 0..30)
    return ((mask ushr index) and 1) != 0
}

fun clearLowestSetBit(mask: Int): Int {
    require(mask >= 0)
    return mask and (mask - 1)
}

fun isPositivePowerOfTwo(value: Int): Boolean = value > 0 && (value and (value - 1)) == 0

fun forEachNonemptySubset(mask: Int, action: (Int) -> Unit) {
    require(mask >= 0)
    var subset = mask
    while (subset != 0) {
        action(subset)
        subset = (subset - 1) and mask
    }
}
```

The subset loop visits every nonempty subset once, in descending mask order; for mask zero it visits none. Its total work is proportional to the number of subsets, `2^k−1` when the mask has `k` set bits. It is therefore suitable only when `k` is small enough for that exponential work. Guard shifts and loop limits before computing `1 shl n`; shifting by a width-sized or larger count does not create a wider integer. For branchless tricks, write a proof and a boundary test before using them. For example, a maximum formula based on `a−b` fails when the subtraction overflows; the readable built-in `maxOf(a, b)` avoids that unnecessary risk.

## 7. Data structures: copy the contract, not just the code

A code template is a cached implementation decision. It should record the invariant, supported operations, identity or sentinel, indexing and complexity, together with every operation’s preconditions. A snippet that omits those details is not “pretested boilerplate”; it is an unreviewed dependency.

- **Disjoint-set union (DSU):** supports merging components and asking whether two elements currently share a component. Path compression plus union by size or rank gives inverse-Ackermann amortized time over a sequence of operations, as described in the [DSU reference](https://cp-algorithms.com/data_structures/disjoint_set_union.html). Ordinary DSU does not support arbitrary deletion of an edge or general dynamic connectivity. The recursive `find` is concise, but an iterative implementation avoids recursion-depth concerns; the companion file includes one.
- **Fenwick tree:** stores prefix aggregates with point-delta updates, most naturally for an additive group such as integer sums. A range sum `[l,r)` is `prefix(r)−prefix(l)`. Point updates and prefix queries take `O(log n)` time, and the tree uses `O(n)` storage. The one-based internal low-bit representation is an implementation detail behind a zero-based public API. It does not directly support arbitrary point assignment for every aggregate; derive the delta and confirm the operation’s algebraic requirements. See the [Fenwick-tree reference](https://cp-algorithms.com/data_structures/fenwick.html).
- **Segment tree:** combines values over ranges using an associative operation and an identity element. For sums, the identity is `0`; for minimum, it is positive infinity (or an explicit empty result). A query over `[l,r)` returns the identity for an empty range. Point assignment and range queries take `O(log n)` time after `O(n)` storage is built. If the operation is not commutative, preserve left-to-right combination order. The recursive `4n` layout is a common bound for a nonempty array, not a complete empty-input contract. See the [segment-tree reference](https://cp-algorithms.com/data_structures/segment_tree.html).

Before reusing a template, test the smallest supported size, an empty range if supported, first and last indices, repeated updates and no-op merges, plus values near the aggregate type’s limits. The examples in [[../examples/ImplementationSafety.kt]] exercise these cases.

## 8. Reusable templates should reduce risk

A useful contest template is small enough to understand under pressure. Keep only components whose code you have read and compiled; test them under the language version in use. A template should make the problem-specific part obvious, not hide it behind macros, implicit globals, or clever control flow.

A sensible Kotlin batch skeleton is:

```kotlin
fun main() {
    val input = FastScanner()
    val tests = input.nextLongOrNull() ?: return
    require(tests in 0..Int.MAX_VALUE.toLong())
    val output = StringBuilder()
    repeat(tests.toInt()) {
        val n = input.nextInt()
        require(n >= 0)
        var sum = 0L
        repeat(n) { sum = Math.addExact(sum, input.nextLong()) }
        output.append(sum).append('\n')
    }
    require(input.nextLongOrNull() == null) { "Unexpected extra input token" }
    print(output)
}
```

This is only a skeleton: the statement must really contain a test-case count, the sum must fit in `Long`, and `FastScanner` is defined in the linked companion. `StringBuilder` retains the entire output in memory, so write through a `BufferedWriter` when output volume makes that storage significant; let its buffer handle ordinary batch writes and flush at the end. If output is interactive, buffering all responses until the end is incorrect. If the statement has one case without a leading count, reading `testCases` consumes the wrong token. Templates are valuable precisely because their preconditions are visible and easy to adapt.

C++ `#include <bits/stdc++.h>` is a common contest-environment convenience, but it is not a standard C++ header. Type aliases are usually easier to audit than a large set of token-replacing macros. If synchronization is disabled, do so before stream I/O and use one I/O family consistently. The selected compiler and standard library remain part of the problem contract. The following batch example is compiled and run by the companion checker; its noninteractive assumptions are explicit.

```cpp
#include <iostream>

int main() {
    // Batch input only: make the choice before touching either stream.
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int test_cases;
    if (!(std::cin >> test_cases)) return 0;
    while (test_cases-- > 0) {
        int n;
        std::cin >> n;  // The input contract guarantees n >= 0.
        long long sum = 0;
        for (int i = 0; i < n; ++i) {
            long long value;
            std::cin >> value;
            sum += value;  // The constraints guarantee the sum fits.
        }
        std::cout << sum << '\n';
    }
}
```

## 9. Debug by narrowing the first wrong state

Printing can expose a wrong parse, invariant, or transition, but dumping a million-element array can hide the signal and consume substantial time. Send diagnostics to the diagnostic stream, keep them behind a local-only switch, and remove or disable them before submission. A judge may capture or limit standard error; it is not a guaranteed private channel.

A productive sequence is:

1. Check the smallest valid case by hand.
2. Add assertions for bounds and invariants, such as `0 <= left && left <= right && right <= n`.
3. Print only the first few states around the suspected transition.
4. Compare the optimized result with a simple trusted implementation on the same small input.
5. Reduce a failing input until the smallest counterexample remains.
6. Turn the counterexample into a regression test.

When several edits were made at once, revert or disable half of the recent changes to locate the first region that changes the result. This is binary search over *changes*, not a substitute for understanding the state invariant. A debugger can be faster for inspecting nested state; print-debugging is a tool, not a contest law.

```mermaid
flowchart LR
  A[Reproduce failure] --> B[Check parsing and smallest cases]
  B --> C[Assert the invariant]
  C --> D[Compare with a simple oracle]
  D --> E[Minimize the counterexample]
  E --> F[Add a regression test]
  F --> G[Optimize only after correctness]
```

## 10. Differential and stress testing

Differential testing compares two implementations of the *same specified result*: a slow, simple oracle for small inputs and the optimized implementation. It is powerful when the two versions are structurally different. If both copy the same mistaken formula, agreement proves little.

Record a fixed random seed with each generated test so a failure can be replayed. Generate legal cases, compare parsed answers rather than irrelevant whitespace when the output format permits, and print the seed plus the complete failing input. Then minimize it: delete elements, reduce magnitudes, shrink graph size, or remove operations while preserving the mismatch. The minimal case often reveals the violated precondition.

A random test suite is evidence rather than proof. Derive boundary cases from the constraints: minimum and maximum sizes, values near numeric limits, duplicates, and sorted or all-equal inputs. If supported, include empty structures; for graph tasks, include disconnected cases. Use multiple test cases to reveal stale state, and keep a brute-force oracle within its own resource limits.

The Python standard library exposes standard input and output streams, including a byte-oriented interface. See the official [Python `sys` documentation](https://docs.python.org/3/library/sys.html#sys.stdin) when applying these ideas there. Python integers grow beyond fixed-width machine sizes. Conversion and allocation still cost time and memory, so the limits matter. A language’s convenient numeric behavior does not remove the need to analyze complexity and memory.

## 11. Optimize from a measurement, not a slogan

Correctness comes first; asymptotic complexity usually matters before instruction-level tuning. But the blanket statement “`O(n log n)` is always better than `O(n²)`” is false at small sizes, and operation counts alone do not determine elapsed time. Choose an algorithm from the limits, then profile or benchmark the suspected hot path with a representative workload and the actual runtime.

For a meaningful comparison, hold compiler flags constant along with the runtime and machine conditions. Warm up a JIT where relevant; repeat runs and report the distribution with the environment. Measure parsing independently when diagnosing a bottleneck. Then isolate algorithm time from output costs. A timing such as “Scanner takes 2.5 seconds per million integers” is not an API guarantee. Record the machine and JDK; report the input generator and warmup procedure with the exact command.

Prefer the simplest implementation that meets the measured limit with margin. Micro-optimizations can make the invariant harder to see; a less clever implementation is often easier to validate. This is a reliability choice, not an argument that abstractions or readable code are inherently slow.

## 12. A pre-submit review

### Contract and bounds

- Does token parsing match the input grammar, including the stated case count and value format?
- Do values and intermediate expressions fit the chosen type, with unreachable sentinels kept distinct from valid answers?
- Are the indexing and interval conventions consistent at the input boundary and inside each helper?
- Does every test case receive fresh state? Include per-case arrays and maps, then reset graph flags and DP values that are reused.

### Algorithm and structures

- What invariant does each loop maintain? For every state transition, explain why the invariant remains true.
- Have the prerequisites for the greedy choice, binary-search predicate, and modular operation been proved?
- Does each data structure support the exact updates and queries required by the task?
- Are empty or singleton inputs supported, and have duplicate and boundary values been checked?
- Could a deep input exceed the recursion or memory limits of the target runtime?

### Execution and output

- Does the code compile with the judge’s specified language version?
- Does batch output contain only the required text?
- Is output flushed before the judge must respond in an interactive task?
- Are local diagnostics disabled?
- Has the optimized code been checked against small examples and an independent oracle?

## 13. Worked failure: a correct idea with the wrong intermediate type

Suppose a task asks for the sum of `n` nonnegative values, each at most `1_000_000_000`, and allows `n = 200_000`. The maximum sum is `200_000_000_000_000`, which exceeds 32-bit `Int` but fits in signed 64-bit `Long`. The algorithm is `O(n)` and conceptually correct; an `Int` accumulator still returns a wrong result.

The repair is not merely to change the final variable:

```kotlin
var total = 0L
for (x in values) total = Math.addExact(total, x.toLong())
```

Then test the boundary: `n` copies of the maximum allowed value. In production contest code you may remove `addExact` after the proof and test, but the proof must include the sum bound. A second counterexample is multiplication: `val product = (a * b).toLong()` has already multiplied as `Int` if both operands are `Int`; write `(a.toLong() * b)` and verify the result fits `Long`.

The same method generalizes: derive the worst intermediate value; select or restructure the representation; test a value near the boundary; only then optimize the checked version if measurement says the check matters.

## 14. Connections and further reading

- [[competitive-programming-overview]] explains the contest environment and the wider learning path. This chapter focuses on the code-level contracts that make an algorithm executable.
- [[contest-strategy]] covers time allocation and deciding what to solve next. A compact, tested template reduces setup work, but no universal “minutes saved” claim follows without measuring an individual workflow.
- [[common-mistakes]] places boundary and overflow defects in the wider context of debugging. It also covers state reset and output errors.
- [[big-o-complexity]] explains why the algorithm’s growth rate matters, while profiling distinguishes asymptotic reasoning from actual runtime costs.

For data-structure derivations, see the [Fenwick-tree](https://cp-algorithms.com/data_structures/fenwick.html), [segment-tree](https://cp-algorithms.com/data_structures/segment_tree.html), and [DSU](https://cp-algorithms.com/data_structures/disjoint_set_union.html) references. For practical correctness work, Jon Bentley’s *Programming Pearls* develops small, testable problem-solving methods; read its examples as a source of techniques, not as benchmark measurements for a modern judge.

## Check your understanding

1) For `n` values bounded by `10⁹`, what maximum sum must you compare with `Int.MAX_VALUE`? Which operand must be widened before multiplication?
2) Why is `readLine().split(" ")` not a correct general parser for a whitespace-token input contract?
3) Under what conditions does Fermat’s formula produce a modular inverse? What fails when the denominator is divisible by the prime modulus?
4) Why can `((a % m) + m) % m` overflow for a large positive `Long` modulus, and how can you normalize without that addition?
5) How does a fixed seed make a failure reproducible, and how does a brute-force oracle detect disagreement? Explain how minimization then helps expose the violated assumption. Why is none alone a proof for all inputs?
6) How can a smaller or structurally different second test case expose stale state left behind by the first?
7) In an interactive task, at which protocol boundary must buffered output be flushed, and why is flushing every line of a batch task a different choice?
8) What must be true of the operation and identity used by a segment tree? Why does the order of combination matter for a noncommutative operation?

## Next steps

| Goal | Resource | Why it follows |
|---|---|---|
| Classify the underlying algorithm | [[competitive/problem-classification]] | Choose a method from structure and constraints |
| Plan contest time | [[competitive/contest-strategy]] | Allocate time to reading, implementation, and verification |
| Revisit the whole path | [[competitive-programming-overview]] | Connect technique to platforms and practice |
| Run the examples | [[../examples/ImplementationSafety.kt]], [[../examples/fast_io_cpp.cpp]], and [[../examples/check_implementation_safety.py]] | Compile, execute, and check bounded cases |

---

*Translation and technical review completed 2026-11-01. Performance figures are intentionally omitted unless reproduced with a named runtime and workload.*
