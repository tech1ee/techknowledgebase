---
title: Recursion from Data Structure to Execution
created: 2025-12-29
modified: 2026-10-31
type: guide
status: published
difficulty: beginner
confidence: high
prerequisites:
  - "[[stacks-queues]]"
  - "[[code-explained-from-zero]]"
teaches:
  - recursive-data-and-function-contracts
  - base-cases-and-well-founded-progress
  - pending-work-and-call-frames
  - induction-and-counterexamples
  - memoization-and-explicit-stack-conversion
related:
  - "[[divide-and-conquer]]"
  - "[[dynamic-programming]]"
  - "[[backtracking]]"
  - "[[trees-binary]]"
tags:
  - topic/cs-fundamentals
  - type/guide
  - level/beginner
reading_time: 40
---

# Recursion from Data Structure to Execution

A folder can contain folders. A mathematical expression can contain smaller expressions. A tree node can contain subtrees. A recursive function handles such a structure by solving one part directly and applying the same operation to its contained parts.

The difficult step is separating two questions: **what does one call promise to return, and what must its caller still do afterward?** The first question guides the algorithm; the second explains execution order and memory use. You do not need to mentally execute thousands of calls to justify a solution, but a small trace helps reveal a missing return, wrong base case or unfinished operation.

Read [[stacks-queues]] for last-in, first-out behavior and [[code-explained-from-zero]] for functions and input contracts. This guide moves from nested data to a short call trace, then to termination, repeated subproblems and runtime choices. The [companion modules](../examples/recursion_models.py) contain the complete functions used below.

## Start with a structure that contains smaller structures

Suppose a value is either an integer or a list of values of the same kind. Examples include `7`, `[]`, and `[1,[2,[],[3]],4]`. To total its integers, return an integer leaf directly; for a list, total each child and add the results. An empty list contributes zero.

```mermaid
flowchart TB
    R["List: total children"] --> A["Integer 1: return 1"]
    R --> G["Nested list: total children"]
    R --> D["Integer 4: return 4"]
    G --> B["Integer 2: return 2"]
    G --> E["Empty list: return 0"]
    G --> H["Nested list"]
    H --> C["Integer 3: return 3"]
```

The data definition supplies the cases of the function. This is more useful than memorizing a template that happens to contain a self-call. Shriram Krishnamurthi’s [*How Not to Teach Recursion*](https://parentheticallyspeaking.org/articles/how-not-to-teach-recursion/) argues for teaching from self-referential data instead of depending entirely on factorial and Fibonacci examples. Those numerical examples can still explain mechanisms once the motivation is clear.

```python
from recursion_models import nested_total, nested_total_iterative

value = [1, [2, [], [3]], 4]
assert nested_total(value) == 10
assert nested_total_iterative(value) == 10
shared = [1, 2]
assert nested_total([shared, shared]) == 6
```

The Python example accepts only exact integer leaves and lists. Booleans, floats and other containers are outside its contract. It counts a shared list each time it occurs: two references to `[1,2]` contribute six, rather than being deduplicated as graph vertices. Its active-path identity set detects cycles such as a list containing itself. A global “already visited” set would change this occurrence-counting contract by suppressing a later legitimate alias.

For a finite acyclic nested value, each descent follows a child toward a leaf or empty list. Cycles violate that reasoning even if each individual object is small. Filesystem links, cyclic object graphs and shared subtrees are why “the input looks like a tree” needs a precise meaning.

## Give one call a promise

Consider `sum_to_n(n)`, whose contract is the sum of the integers from one through a **nonnegative integer** `n`. Its smallest input is zero, with result zero. For a positive input, the sum is `n` plus the sum through `n-1`.

The contract lets you reason locally: assuming the smaller call returns the sum through `n-1`, adding `n` produces the required result. You must also establish that the smaller input is valid and that repeated descent reaches zero. “Trust the recursive call” is a reasoning aid under these conditions, not permission to skip termination or test only the final value.

```python
from recursion_models import sum_to_n, sum_trace, factorial, sum_sequence

assert sum_to_n(4) == 10
answer, events = sum_trace(3)
assert answer == 6
assert events == [
    ("call", 3), ("call", 2), ("call", 1), ("call", 0),
    ("return", 0, 0), ("return", 1, 1),
    ("return", 2, 3), ("return", 3, 6),
]
assert factorial(0) == 1
assert factorial(6) == 720
assert sum_sequence([1, 2, 3]) == 6
```

The functions reject negative values and non-integer numeric inputs. A factorial base case of `n<=1` must not silently define negative factorials as one. Factorial zero is one because the empty product has multiplicative identity one; this also makes the recurrence `1! = 1*0!` and binomial boundary cases consistent.

A sequence sum uses an index into one copied input sequence rather than repeatedly creating `values[1:]`. Both versions can be mathematically correct, but slicing copies a total of `(n-1)+(n-2)+…+1` elements across a linear-depth call chain. Retaining those slices in active calls can also use quadratic element storage. Representation costs belong in the explanation, not just the number of self-calls.

## A call waits for its smaller result

In `return n + visit(n-1)`, addition remains unfinished while the smaller call runs. Each active invocation needs its own `n` and a place to resume. After the base case returns, the suspended additions complete in reverse call order.

```mermaid
sequenceDiagram
    participant C as Caller
    participant S3 as sum(3)
    participant S2 as sum(2)
    participant S1 as sum(1)
    participant S0 as sum(0)
    C->>+S3: Request sum through 3
    S3->>+S2: Wait for smaller result
    S2->>+S1: Wait for smaller result
    S1->>+S0: Wait for smaller result
    S0-->>-S1: Return 0
    S1-->>-S2: Return 1 + 0 = 1
    S2-->>-S3: Return 2 + 1 = 3
    S3-->>-C: Return 3 + 3 = 6
```

This pending work is often called a **continuation**: what remains to happen after a result arrives. A call frame is one runtime representation of the state needed to continue. The [JVM specification](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-2.html#jvms-2.6) describes frames, local variables, operand stacks and method completion. Physical representation and optimization depend on the implementation; a universal “32–64 bytes per frame” rule is unjustified.

Code following a recursive call waits for that call to finish, just as it waits for an ordinary synchronous function. This explains tree traversal order. Doing work before the child calls yields preorder, doing it between binary children yields inorder, and doing it afterward yields postorder. The same structure can therefore support different result orders without changing which nodes exist. See [[trees-binary]] for complete traversal and identity contracts.

Returning a result is also different from merely making a call. If a sequence-sum function calls its helper but discards the returned subtotal, then returns only the current element, it has done the recursive work without using the answer. The companion counterexample returns one for `[1,2,3]`; the correct result is six.

## Base cases and progress establish total correctness

A terminating recursive algorithm needs stopping cases for its valid input domain and a reason every recursive chain reaches one. For a countdown on natural numbers, the measure is `n`; for an interval search, it may be `right-left`; for finite tree descent, it may be remaining subtree size. The measure must decrease in a well-founded domain, where an infinite descending chain is impossible.

Decreasing an arbitrary integer is not enough: `5,4,…,0,-1,…` can continue forever if zero is not handled. A base case that exists but is unreachable is equally ineffective. Calling `sum(n)` again with unchanged `n` never advances toward `sum(0)`.

Mathematical induction and recursion are closely connected, but they are not identical activities. Induction proves a statement; recursion describes a computation. For total correctness, combine a proof of the base answers, a proof that the recursive combination preserves the contract, and a termination argument. Structural induction fits a recursive data definition, while numerical or well-founded induction fits other decreasing measures.

A recursive function need not always represent a terminating algorithm: an interpreter or reactive computation can deliberately recurse indefinitely under a different specification. This guide focuses on computations expected to return for every accepted finite input. Errors and cancellation are additional exits, rather than mathematical answers for invalid inputs.

## Practical traversal needs a link and error policy

Finding `.txt` files under a directory follows the same recursive structure: classify each entry, collect matching regular files, and recurse into real directories. Treating every non-file as a directory is wrong because a directory can also contain links, sockets and other special entries.

The companion walker uses [`os.scandir`](https://docs.python.org/3/library/os.html#os.scandir), closes each iterator before descending, skips symlinks, and tests directory/file status with `follow_symlinks=False`. The root must be a real directory rather than a symlink. The result is sorted and the suffix check is case-sensitive. I/O failures propagate instead of being quietly reported as “no files found.”

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from recursion_models import find_txt_files, find_txt_files_iterative

with TemporaryDirectory(prefix="recursion-example-") as directory:
    root = Path(directory)
    (root / "archive").mkdir()
    (root / "notes.txt").write_text("current", encoding="utf-8")
    (root / "archive" / "old.txt").write_text("archived", encoding="utf-8")
    (root / "skip.bin").write_bytes(b"other")
    expected = sorted([root / "notes.txt", root / "archive" / "old.txt"])
    assert find_txt_files(root) == expected
    assert find_txt_files_iterative(root) == expected
```

The tests additionally create an ancestor-link cycle, a file link and a broken link inside an owned temporary directory. Both walkers skip them. This policy prevents ordinary link-following loops in that fixture, but it is not a security boundary against a concurrently changing hostile filesystem. Directory sorting and final output sorting also add work beyond merely visiting entries.

An explicit directory stack is a reasonable alternative to recursion, and [`Path.walk`](https://docs.python.org/3/library/pathlib.html#pathlib.Path.walk) offers a library traversal with its own error and symlink rules. Recursion is not the only sensible solution. Choose the policy and resource behavior before choosing the spelling of the traversal.

## Repeated calls and active depth are different quantities

Naive Fibonacci returns `n` for zero or one and otherwise adds `F(n-1)` and `F(n-2)`. Many subproblems repeat. If `C(n)` counts all function entries, including base cases, then `C(n)=1+C(n-1)+C(n-2)` and `C(0)=C(1)=1`. Hence `C(n)=2F(n+1)-1`.

For input ten, that is 177 calls; for twenty, 21,891; for forty, 331,160,281. These are counts under a specified recurrence, not observed time predictions. With constant-cost arithmetic the call count is `Theta(phi^n)`, where `phi=(1+sqrt(5))/2`; `O(2^n)` is a looser upper bound. The maximum simultaneously active chain is only linear in `n`, so exponential total calls do not imply exponential call-stack depth.

Memoization stores the result of each distinct subproblem. On a cold call with `n>=2`, the instrumented implementation enters the helper `2n-1` times, computes `n+1` distinct states, and still reaches `n` simultaneously active helper calls. Counting cache hits as recomputations would hide the distinction the cache is meant to demonstrate.

```mermaid
flowchart TB
    F5["F(5)"] --> F4["F(4)"]
    F5 --> F3["F(3)"]
    F4 --> F3
    F4 --> F2["F(2)"]
    F3 --> F2
    F3 --> F1["F(1)"]
    F2 --> F1
    F2 --> F0["F(0)"]
```

This diagram shares each subproblem node rather than drawing every invocation. It describes a dependency graph, not simultaneous execution. Memoization computes a node once in this single-call model; later entries reuse its value.

```python
from recursion_models import fibonacci_naive, fibonacci_memo, fibonacci_iterative

assert fibonacci_naive(10) == (55, 177, 10)
value, stats = fibonacci_memo(10)
assert value == 55
assert stats == {"entries": 19, "misses": 11, "cached_states": 11, "max_active_calls": 10}
assert fibonacci_iterative(100) == 354224848179261915075
```

The naive executable is deliberately capped at 25 for demonstration; the larger counts above are derived from the formula, not claims of an enormous benchmark run. Memoization reduces repeated work, but a first recursive call can still exhaust the runtime’s recursion capacity. Bottom-up iteration computes Fibonacci with two evolving values and avoids the recursive chain.

Python’s [`functools.cache`](https://docs.python.org/3/library/functools.html#functools.cache) is convenient when arguments are hashable and the result truly depends on them. Cache state and payload lifetime matter; a shared unbounded cache retains results. Changing external state can make cached values stale. A coherent thread-safe cache also does not guarantee that competing callers compute a missing value only once. The companion function uses a new cache for each public invocation so the measured cold-call statistics remain reproducible.

For arbitrary-precision Fibonacci, “linear time and constant space” needs qualification. The algorithm performs linearly many additions, but the numbers grow to linear bit length. With linear-time addition, the cumulative bit work is quadratic. Retaining all exact prefix values takes quadratic total payload bits, while the iterative pair takes linear payload bits. State count, call depth, machine-word operation count and bit complexity answer different questions.

## Tail position removes pending work only when the runtime supports it

In `return n + recurse(n-1)`, the recursive call is not in tail position because addition remains. An accumulator moves the work before the call so the recursive result becomes the caller’s entire answer. This changes the continuation structure without changing the intended sum.

The [Kotlin tail-recursion contract](https://kotlinlang.org/docs/functions.html#tail-recursive-functions) requires an eligible self-call in final position and the `tailrec` modifier. Calls inside `try/catch/finally`, additional work after the call, and open functions have restrictions. The supplied compiler check verifies that the eligible sum worker becomes a loop, and rejects a pending-addition example under warnings-as-errors. Adding the keyword alone does not remove unfinished work.

```kotlin
import recursions.sumTail
import recursions.power
import java.math.BigInteger

fun main() {
    check(sumTail(1_000_000) == 500000500000L)
    check(power(BigInteger.valueOf(-3), 5) == BigInteger.valueOf(-243))
    check(power(BigInteger.ZERO, 0) == BigInteger.ONE)
}
```

The zero-exponent result follows the empty-product convention, including `0^0` under this API. Exponentiation here recursively halves a nonnegative exponent, reuses the one computed half-result, and performs logarithmically many multiplications. An iterative repeated-squaring algorithm has the same asymptotic multiplication count; comparing recursive squaring only with a naive linear loop would be an unfair comparison. Growing output and multiplication costs remain additional work.

Tail-call behavior is a language and implementation contract. [Scheme’s standard](https://standards.scheme.org/corrected-r7rs/r7rs-Z-H-5.html) requires proper tail recursion. [ECMAScript specifies tail-position calls](https://tc39.es/ecma262/multipage/ecmascript-language-functions-and-classes.html#sec-tail-position-calls), but a specification rule is not evidence that an arbitrary deployed JavaScript engine implements it. This chapter does not infer a browser-support matrix from the standard. Nor should a Java/JVM or Python program assume that a tail-shaped source function guarantees constant stack use.

The adapted [SICP discussion of recursive and iterative processes](https://sicp.sourceacademy.org/chapters/1.2.1.html), by Abelson, Sussman and Sussman, distinguishes recursive syntax from the resource behavior of the resulting process. A tail-transformed loop can use constant control space while its accumulator grows. It does not make an arbitrary-precision factorial occupy constant total memory.

## Explicit frames make the continuation visible

To convert a traversal to iteration, preserve the work that recursive callers would otherwise remember. A plain node stack suffices for many preorder traversals; a postorder fold may need a phase, child position or accumulated subtotal. Merely moving nodes into a stack without preserving this information can change result order or combine children too soon.

The nested-total iterator keeps a stack of child iterators. Each frame remembers which child comes next, while an active-path set tracks cycle detection. It therefore avoids pushing all children of a wide list at once. Control state grows with nesting depth, though active iterators still reference the original containers and the output integer has its own size.

The complete Kotlin variant uses a sealed nested-value type and iterator frames. It assumes a finite acyclic input and counts shared occurrences, while checking `Long` accumulation for overflow. That contract differs from the Python model’s exact integers and explicit cycle rejection; those differences are intentional and tested rather than silently equated.

```kotlin
import recursions.fibonacciMemo
import recursions.fibonacciIterative

fun main() {
    val result = fibonacciMemo(20)
    check(result.value == fibonacciIterative(20))
    check(result.entries == 39 && result.misses == 21 && result.maxActive == 20)
}
```

Python exposes its recursion limit through [`sys`](https://docs.python.org/3/library/sys.html#sys.setrecursionlimit). The usable depth depends on the runtime, current stack and call pattern; one universal 1,000-level threshold is misleading. Raising the configured limit is not an algorithmic fix and can endanger the process. The check suite triggers `RecursionError` in a short-lived child interpreter with a low private limit. The parent keeps its original setting.

For potentially deep untrusted nesting, prefer an explicit traversal and validate the input policy. For a shallow balanced divide-and-conquer decomposition, recursion may remain clear and appropriate. Measure relevant workloads rather than assume every recursive program is slower, every iteration is constant-space, or every memoized function becomes shallow.

## Practice in dependency order

Run `python3 check_recursion.py` from the [examples directory](../examples/check_recursion.py). The [verification receipt](../../../900-system/_audits/recursion-checks-2026-10-31.json) distinguishes model cases, native Kotlin conditions, complete chapter snippets, the expected compiler refusal, bytecode inspection and rendered diagrams.

For sum of digits, occurrence count and palindrome checks, state the input domain and progress measure before implementation. String reversal by repeated slicing has different copying costs from an index-based or iterative approach. Tree depth, equality and traversal exercises add another obligation: distinguish null children from legitimate values and cycles from shared subtrees.

Move to [[divide-and-conquer]] for balanced interval decomposition and [[sorting-algorithms]] for merge and partition examples. Study [[backtracking]] for choice exploration, restoration of mutable state and pruning; the search can also be implemented with explicit frames. Finally connect repeated subproblem graphs to [[dynamic-programming]], where top-down memoization and bottom-up scheduling are alternative strategies with different reachable-state and storage behavior.

For each exercise, explain the smaller-call contract, why progress is well-founded, what remains after a call returns, and which resource the complexity bound counts. Compare optimized code with a simple independent reference on bounded inputs. A proof and executable counterexamples complement each other; neither a working small example nor a familiar recursion pattern establishes all of correctness, termination and resource safety.
