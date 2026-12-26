---
title: "Problem solving: contracts, invariants and the UMPIRE framework"
created: 2025-12-29
modified: 2026-10-31
type: guide
status: published
confidence: high
tags:
  - topic/cs-fundamentals
  - type/guide
  - level/beginner
  - interview
related:
  - "[[code-explained-from-zero]]"
  - "[[big-o-complexity]]"
  - "[[coding-challenges]]"
  - "[[technical-interview]]"
reading_time: 30
difficulty: 3
---

# Problem solving: contracts, invariants and the UMPIRE framework

A program can execute successfully and still solve the wrong problem. If the caller needs indices but receives values, the result violates the interface. The same problem arises when a substring is treated as a subsequence or bytes are counted where the interface promises characters. Before choosing an algorithm, make those requirements concrete enough that a small example can distinguish a correct answer from an incorrect one.

This chapter develops that habit through two complete problems: finding two positions whose values have a given sum, and finding the longest substring without repeated symbols. Start with [[code-explained-from-zero]] if loops, collections or function calls are unfamiliar. [[big-o-complexity]] develops the analysis used here; the immediate goal is to connect a contract, an implementation and a reason to trust its result.

## A framework organizes reasoning; it does not replace it

[CodePath's UMPIRE guide](https://guides.codepath.org/compsci/UMPIRE-Interview-Strategy) names six activities: **Understand, Match, Plan, Implement, Review and Evaluate**. Understand establishes the requirement; Match proposes relevant approaches; Plan explains the state and transitions; Implement expresses them in code; Review checks concrete executions; Evaluate examines correctness, costs and tradeoffs. These are prompts for thought, not a guarantee of an interview outcome.

A related mathematical tradition is [George Pólya's *How to Solve It*](https://math.hawaii.edu/home/pdf/putnam/PolyaHowToSolveIt.pdf): understand the problem, devise a plan, carry it out and look back. The useful connection is the repeated movement between a question, a proposed method and a checked result. Similarity between these structures does not establish that every later framework descends from one book. Nor does following either mnemonic make code correct on its first attempt.

```mermaid
flowchart TB
  U["Understand: inputs, outputs and assumptions"] --> M["Match: propose an approach"]
  M --> P["Plan: state, invariant and progress"]
  P --> I["Implement the plan"]
  I --> R["Review: trace and compare with a reference"]
  R --> E["Evaluate: correctness, costs and workload"]
  R -->|Counterexample to the algorithm| P
  R -->|Ambiguous expected answer| U
  E -->|Required workload is too expensive| M
```

The return arrows matter. A failed test might reveal a coding error, a false invariant or an ambiguous requirement. Revising the correct layer is more useful than restarting with a different memorized template. In production, this same cycle connects to specifications, API contracts, regression tests and workload measurements; interview speed is only one application.

## Understand: turn the request into a contract

Consider “find two numbers that add to the target.” Does the result contain values or positions? Can a position be used twice? Are duplicate values allowed? What happens if no pair exists? If several pairs work, may the implementation return any of them? These are not ceremonial questions: each answer changes the implementation or its tests.

For the worked example, use a finite, indexable sequence of integers and an integer target. Return two **distinct positions** `i < j` whose values sum to the target, or `None` if no pair exists. Leave the input unchanged. To make comparisons deterministic, choose the smallest possible closing index `j`, then the smallest matching `i`. This is an explicit teaching policy, not a universal Two Sum requirement.

| Input and target | Required result | What it distinguishes |
|---|---|---|
| `[2,7,11,15]`, `9` | `(0,1)` | Positions rather than values |
| `[3,3]`, `6` | `(0,1)` | Equal values at different positions are allowed |
| `[3]`, `6` | `None` | One position cannot be reused |
| `[]`, `5` | `None` | Empty input is valid |
| `[-1,-2,-3]`, `-4` | `(0,2)` | Negative values follow ordinary addition |
| `[1,2,3,4]`, `5` | `(1,2)` | Earliest closing index, rather than lexicographically first pair |
| `[1,1,4]`, `5` | `(0,2)` | Earliest occurrence of a repeated complement |

The negative example is worth calculating: `-1 + -3 = -4`; positions `(1,2)` would sum to `-5`. An expected-output table is executable reasoning and needs the same review as code. A plausible-looking answer can otherwise teach an error that every later test repeats.

Specify numeric and text domains as well. Python integer arithmetic is exact with dynamically growing storage; fixed-width Kotlin or Java integer operations need a range argument, wider arithmetic or checked operations. Invalid input also needs a policy. A function that rejects `null` is different from one that treats it as an empty sequence; adding a silent fallback is not automatically a repair.

A contract is ready when another reader can decide whether an output is acceptable without guessing your intention. That is the first checkpoint. Ask questions that resolve uncertainty, rather than aiming for a fixed number of questions or test cases. In an interview, state a reasonable assumption if the prompt leaves a detail open and let the interviewer correct it. In an API, document the decision and enforce the boundary where appropriate.

## Match and plan: begin with a reference you can explain

A direct solution examines pairs until it finds the earliest allowed answer. The order of the loops follows the result policy: increase `j` first, then examine earlier positions `i`. For no answer, the nested loops inspect `n(n-1)/2` pairs. That is quadratic work under a model where indexing, addition and comparison have bounded cost.

```python
def two_sum_reference(values, target):
    for j in range(len(values)):
        for i in range(j):
            if values[i] + values[j] == target:
                return i, j
    return None
```

This is a **reference implementation** because its correspondence to the specification is easy to inspect. “Brute force” describes its search strategy, not a proof that it is correct. The reference can still contain a wrong loop bound, arithmetic assumption or return policy. Check it independently on hand-calculated examples before using it to assess an optimized version.

The repeated work suggests a better question: when processing `values[j]`, have we already seen `target-values[j]`? A dictionary can record the earliest position of each earlier value. The invariant before iteration `j` is precise: for every distinct value in positions `[0,j)`, the dictionary stores its smallest position, and it contains no later position.

```python
def two_sum(values, target):
    earliest = {}
    for j, value in enumerate(values):
        i = earliest.get(target - value)
        if i is not None:
            return i, j
        earliest.setdefault(value, j)
    return None
```

The test occurs **before insertion**. If insertion comes first, `[3]` with target `6` could let the current position match itself and return `(0,0)`. The `is not None` test matters too: index zero is a valid match and is false in a Boolean context. `setdefault` preserves the first position of a duplicate instead of overwriting it with a later one.

Correctness follows from the invariant. Every returned position `i` precedes `j`, and its stored value is the required complement. If a valid earlier pair closes at `j`, its complement is already present, so the algorithm finds it. Increasing `j` selects the earliest closing pair; preserving the earliest index selects the stated tie-breaker. Exhausting the sequence without a match therefore means no valid pair exists.

The invariant explains the choice. Pattern selection should follow the missing operation, because the missing operation identifies the information that the program must retain. “Find a pair” suggests several approaches, but the unsorted input and original-index requirement make a dictionary convenient here. Sorting and two pointers can also work if original positions are retained and the return policy is implemented deliberately. Sorting plain values first loses information the contract needs.

Under expected constant-time dictionary operations and bounded-word integer work, the optimized algorithm takes expected `O(n)` time and `O(n)` extra entries. That statement is conditional: hashing and equality have costs, collisions affect lookup behavior, and Python's large integers require work proportional to their representation. A single pass is evidence about visits, not a universal bound on machine instructions or milliseconds.

### What must be true at a loop boundary?

An invariant needs an initial state, a preservation argument and an exit argument. Before the first dictionary iteration, the earlier prefix is empty and the dictionary is empty, so the stated relationship holds. If no answer is returned, inserting the current value only when absent extends that relationship to the next prefix. At exit, every possible closing index has been considered, which connects the final state back to the contract.

Termination is a separate obligation. Here `j` advances through a finite sequence; in the window below, `left` advances only towards `right`, and removing an existing occurrence eventually resolves a duplicate. A condition that remains true forever would invalidate the program even if every completed iteration preserved a useful property. This distinction becomes especially important with recursive calls, retries and graph traversals.

These obligations also guide debugging. When a dictionary entry unexpectedly points to a later duplicate, inspect the update that overwrote it. When a returned pair reuses one position, inspect the order of lookup and insertion. The failure suggests a violated relationship, and the relationship identifies which transition needs examination. Adding an unrelated special case for the failing input would hide that cause instead of explaining it.

## Work through a second problem: the unique-symbol window

Now require the length of the longest **contiguous substring** with no repeated symbol. A subsequence can skip intervening positions; a substring cannot. For `abcabcbb`, the answer is three, represented by `abc`, `bca` or `cab`. Returning the length avoids an additional tie-breaking decision about which substring to return.

First choose what a symbol means. In the Python version below, it is one Unicode code point as exposed by `str` iteration. [Python documents strings as code-point sequences](https://docs.python.org/3/library/stdtypes.html#text-sequence-type-str). This makes the input/output unit explicit, but it does not mean every code point is a complete visible character.

Maintain a window from `left` through `right`, inclusive, and a set containing exactly its symbols. Before adding the next symbol, remove symbols from the left until that next symbol is absent. Then extend the window and update the best length. Both boundaries move forwards; neither needs to restart at the beginning.

```python
def longest_unique(text):
    seen = set()
    left = best = 0
    for right, character in enumerate(text):
        while character in seen:
            seen.remove(text[left])
            left += 1
        seen.add(character)
        best = max(best, right - left + 1)
    return best
```

After each transition, the set and boundaries must agree: after iteration `right`, the window `text[left:right+1]` has no duplicate, and `seen` is exactly its contents. Merely tracking a set of all symbols encountered so far would not represent the current window. The `while` is necessary because one removal may not eliminate the conflict. The trace below makes that failure visible.

Trace `abba`, which reveals that distinction better than an all-distinct input:

| `right` | Incoming symbol | Removed before insertion | `left` | Window after insertion | Best |
|---|---|---|---|---|---|
| 0 | `a` | None | 0 | `a` | 1 |
| 1 | `b` | None | 0 | `ab` | 2 |
| 2 | `b` | `a`, then `b` | 2 | `b` | 2 |
| 3 | `a` | None | 2 | `ba` | 2 |

When the second `b` arrives, removing only `a` would leave the first `b` in the window. Shrinking again removes the conflict. The earlier windows already contributed their lengths to `best`, so discarding their leftmost symbols does not forget an unrecorded answer.

For each ending position, the algorithm keeps the longest valid suffix. Before extension, a start earlier than `left` was already invalid; adding a symbol cannot repair an existing duplicate. If the new symbol conflicts with an existing occurrence, every start at or before that occurrence is invalid, and the loop removes exactly through it. The resulting window is valid and no earlier start could work. Taking the maximum over all ending positions therefore finds the global answer.

The right boundary advances `n` times, while the left boundary advances at most `n` times. A nested `while` does not imply quadratic work when its total progress is bounded across the whole run. Under expected constant-time set operations, this version takes expected `O(n)` time and stores `O(min(n,A))` symbols, where `A` is the number of possible symbols in the declared alphabet. An ASCII-only array is an alternative only when that alphabet restriction is part of the contract.

### Jumping the left boundary requires another invariant

Because the set version removes symbols one at a time, a last-seen dictionary suggests another way to advance the boundary: jump past the previous occurrence. The update must be `left = max(left, last_seen + 1)`: a historical occurrence outside the current window must not move the boundary backwards. The [complete implementation](examples/problem_solving.py) contains this variant beside the set version and the exhaustive reference.

In `abba`, the earlier `a` is at zero when the final `a` arrives. Setting `left` directly to one would move it backwards from two and incorrectly admit `bba`, whose two `b` symbols conflict. The guarded update leaves `left` at two and returns two. The dictionary describes historical positions, whereas the set implementation describes current membership. Their invariants differ even though their answers agree.

## Implement in the language's actual text model

The same-looking loop can measure different objects across languages. [Java's `String` API](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/String.html) defines indexed access in UTF-16 code units; supplementary code points occupy two positions. [Kotlin character documentation](https://kotlinlang.org/docs/characters.html) likewise distinguishes `Char` code units from complete Unicode characters. The following Kotlin/JVM function intentionally measures units:

```kotlin
fun longestUniqueUnits(text: String): Int {
    val seen = mutableSetOf<Char>()
    var left = 0
    var best = 0
    for (right in text.indices) {
        while (text[right] in seen) {
            seen.remove(text[left])
            left++
        }
        seen.add(text[right])
        best = maxOf(best, right - left + 1)
    }
    return best
}
```

For the well-formed text `😀a😀`, Python's code-point algorithm returns two, while this UTF-16-unit version returns three. The string has three code points but five UTF-16 units; a unit window can even start within a surrogate pair. Neither result can be interpreted correctly without its unit contract.

The [complete Kotlin/JVM example](examples/ProblemSolving.kt) provides a second function using `text.codePoints().toArray()` and an `Int` set. The [Java example](examples/ProblemSolving.java) supplies both versions too. Their code-point results agree with Python on the checked well-formed samples. Materializing that array adds linear storage, so the adapter uses `O(n)` additional space even when the window itself is small. It is a JVM API choice, not a claim about Kotlin/Native, JS or Wasm execution.

Code points still differ from user-perceived characters. The sequence `e` followed by a combining acute accent has two code points, although a reader may perceive one accented letter. Precomposed `é` and the decomposed sequence are also different code-point sequences. [Unicode Standard Annex #29](https://www.unicode.org/reports/tr29/) defines grapheme segmentation. A product requirement about visible characters needs a declared segmentation and, if desired, normalization policy before this window can operate on the resulting tokens.

Keep implementation names honest about those semantics. An English phrase such as “longest substring without repeated characters” is not enough to choose between bytes, code units, code points and grapheme clusters. Return positions in the same representation the caller expects, or supply an explicit mapping back to original offsets. The length-only exercise here avoids that mapping but does not solve it for an editor or search UI.

## Review: distinguish examples, oracles and proofs

A hand trace exposes state transitions; an automated test repeats a check; a proof explains why the stated property holds for all allowed inputs. Use them together. A trace on `abc` cannot establish behavior on `abba`, and a thousand examples cannot repair a false invariant. Conversely, a sound algorithmic argument does not prevent a transcription or boundary error in the implementation.

The [Python tests](examples/test_problem_solving.py) contain **24 named cases**. They verify contracts, empty input, duplicates, negative values, tie-breaking, arbitrary-precision arithmetic, input preservation, window traces and text units. Bounded exhaustive cases compare the optimized algorithms with independently structured references. All pair arrays of length zero through five over `[-2,2]` and targets `[-4,4]` are checked; all strings of length zero through six over `a`, `b` and `😀` are checked. Those samples remain two named cases, not thousands of extra cases.

Two tests intentionally implement broken variants: insert-before-lookup produces `(0,0)` for a one-element pair input, and an unguarded last-seen jump returns three for `abba`. A test that distinguishes the intended program from a plausible bug is more informative than one that merely repeats a line of the implementation. The exhaustive substring reference enumerates substrings and checks uniqueness, so it does not share the window transition under test.

```bash
cd 100-foundations/cs-fundamentals/examples
python3 -m unittest -v test_problem_solving.py
python3 problem_solving.py
```

The [verification runner](examples/check_problem_solving.py) also compiles and executes the actual Java and Kotlin examples, checks the chapter's extracted Python and Kotlin fragments, and records source hashes before and after execution. The [chapter evidence](../../900-system/_audits/problem-solving-checks-2026-10-31.json) separates native conditions, repeated example assertions and Python test cases. Testing is bounded evidence, not a claim that every Unicode sequence or every possible input was enumerated.

When a check fails, first reproduce the smallest input that still fails. Record expected output, actual output and the first state where the invariant stops holding. Logging `left`, `right`, the current symbol and the set explains this window better than printing an entire application state. Explaining each transition aloud—the practice often called rubber-duck debugging—can reveal the missing argument, but the explanation still needs checking.

Bisect execution only when a checkpoint has a meaningful expected state. Finding that the final answer is wrong does not identify which half of an arbitrary function is responsible. For recursion, inspect the base case and measure that decreases; for loops, inspect bounds and progress; for arithmetic, inspect intermediate ranges as well as final values. Correct the cause, retain the failing example as a regression and rerun the affected checks.

## Evaluate: prove a bound under a stated model

An upper bound describes work an algorithm does; a lower bound describes work every algorithm in a stated model must sometimes do. Use `O` for an asymptotic upper bound, `Ω` for a lower bound and `Θ` when both match. A phrase such as “best theoretical time complexity” cannot substitute for naming the problem, allowed operations and preprocessing assumptions.

For exact search in an unindexed, unstructured array, a deterministic algorithm may have to inspect every position to establish absence: an unseen position could contain the target. This gives a worst-case `Ω(n)` inspection lower bound. It does not forbid faster queries after building an index, or binary search after establishing sorted order; those change the assumptions and may move work into preprocessing.

Comparison sorting has a worst-case `Ω(n log n)` comparison lower bound for arbitrary distinct keys. The `n!` possible orders must be distinguished, while a binary comparison decision tree of height `h` distinguishes at most `2^h` outcomes, so some path requires at least `log2(n!)` comparisons. This argument concerns the comparison model. It does not rule out counting or radix approaches that exploit restricted key representations. [Sedgewick and Wayne's sorting material](https://algs4.cs.princeton.edu/22mergesort/) connects efficient comparison sorting to this model.

Evaluate the workload as well as the algorithm name. Count the work to build an index and keep it current, together with the storage it needs and the cost to return outputs. An algorithm that emits every subset has an exponential output count; eliminating repeated work cannot make writing that output constant-time. When moving from counted operations to a measured runtime, include allocation and locality as well as the libraries and the machine, because two implementations can perform the same asymptotic work with very different constant costs. Big O is not a table converting an input size into a fixed number of milliseconds.

## Select a pattern by the property it needs

Patterns are useful compressed explanations once their assumptions are understood. The question is not whether a prompt contains a keyword, but which property makes a transition safe. [Yangshun Tay's interview techniques](https://www.techinterviewhandbook.org/coding-interview-techniques/) provide practical ways to simplify a problem and investigate repeated work; a candidate method still needs its own correctness argument.

| Candidate | Property to establish | Counterexample to keyword-only selection |
|---|---|---|
| Binary search | A sorted search space or monotone decision predicate | The data need not be a sorted array; searching an answer range can work through a monotone feasibility test |
| Two pointers | Each pointer move safely eliminates candidates | Moving pair pointers in unsorted values can discard the only answer |
| Sliding window | A maintained state and safe rule for moving boundaries | “Subarray” alone is insufficient; negative values can invalidate a sum-based shrink rule |
| BFS | Queue layers correspond to the chosen distance | Ordinary BFS minimizes edge count, not arbitrary weighted path cost |
| DFS | Reachability, recursive structure or an exploration order is useful | DFS's first discovered path need not be shortest |
| Dynamic programming | States capture all relevant history and dependencies can be evaluated | DP can solve counting and decision problems, not only minimization or maximization |
| Greedy choice | A local choice can be justified by exchange or another proof | Overlapping intervals do not alone establish which greedy rule is safe |
| Backtracking | Partial candidates can be extended and invalid branches rejected | Enumerating all answers may itself require exponential output |
| Monotonic stack | Popped candidates can never be needed again under the query rule | “Next greater” and “greater or equal” need different equality handling |
| Fast/slow pointers | Repeated successor steps in a suitable functional structure | Arbitrary graph branching is not a linked-list cycle problem |

For a sum-window counterexample, `[4,-3,2]` has total three. A rule that immediately discards the initial four when it exceeds limit three can miss the later valid full range. The unique-symbol window above is safe because deleting a prefix cannot introduce a new duplicate. The [authored Princeton graph material](https://algs4.cs.princeton.edu/41graph/) provides the corresponding layer-based explanation for unweighted BFS. Follow [[patterns-overview]] and the individual algorithm chapters for deeper proofs.

Data structures follow the operation contract too. Arrays support indexed access; linked-list insertion can be constant-time **after the insertion location is known**, while finding that location can be linear. A hash map serves key lookup; a balanced search tree can support ordered queries. A heap exposes an extremal element without sorting all elements; a deque supports operations at both ends. A trie can serve prefix queries, but its space and alphabet representation need analysis. Insertion order, sorted order and priority order are different requirements.

## Communicate and practice with evidence

In an interview, communicate the choices that let another person follow the reasoning: “The result contains distinct indices; I will check the complement before inserting the current value.” Then explain why the invariant holds and trace the input most likely to break it. Narrating every keystroke adds less than explaining the transition that matters. Interview formats and evaluation criteria vary; no single rubric, hint policy or timetable applies everywhere.

For a scheduled session, reserve time to clarify the contract, implement a complete solution and review it. Use checkpoints based on remaining time and progress rather than treating a fixed minute allocation as a law. If the optimized approach is uncertain, preserve a correct reference and describe the unresolved step. Asking for a hint can move the discussion forward; whether that affects assessment depends on the setting.

For competitive practice, first understand the scoring and submission rules. Choose a solvable task, monitor time spent without progress and return to harder tasks when useful. After the contest, **upsolve** an unfinished problem: identify the missing idea, derive why the editorial's method works, implement it independently and test it. Reading the final code alone does not show that the reasoning transferred.

Choose practice by the skill that failed: contracts with Two Sum, elimination with palindrome pointers, invariants with unique substrings, monotone decisions with binary search, state definitions with coin change, traversal with islands, rollback with word search, and candidate elimination with daily temperatures. Labels such as “easy” and “medium” are platform conventions. Neither a fixed problem count nor a prescribed success percentage establishes mastery.

A useful practice record contains the contract, the first failed assumption, a minimal counterexample, the corrected invariant and a transfer problem. Revisit it after enough time to require reconstructing the argument. For professional work, extend the same reasoning to malformed input, bounded resources, error propagation, observability and the real client workload. A short algorithmic exercise is preparation for those decisions, not a complete production specification.

> [!question]- Why does checking the complement before insertion matter?
> The dictionary then contains only earlier positions. Inserting first permits a value to match itself, as `[3]` with target six demonstrates.

> [!question]- Why is the unique-symbol window linear despite its nested loop?
> Each boundary advances at most `n` times. With expected constant-time set operations, the total window work is expected linear; the proof concerns total progress, not loop nesting alone.

> [!question]- Why does the last-seen version need `max(left, previous+1)`?
> A previous occurrence may already lie outside the current window. Moving left backwards can reintroduce duplicates; `abba` is a minimal illustrative counterexample.

> [!question]- When can two correctly implemented language versions return different lengths?
> When they measure different units. `😀a😀` has a longest unique code-point substring of length two, while a UTF-16-unit window can have length three. Grapheme segmentation is another contract again.

> [!question]- What makes a reference useful without making it infallible?
> Its direct correspondence to the contract and different implementation structure make comparison informative. Independent hand calculations and invariants still check the reference itself.

## Continue the learning route

[[big-o-complexity]] develops cost models and asymptotic arguments. [[arrays-strings]] connects text and sequence representations to common operations; [[recursion-fundamentals]] introduces smaller subproblems and termination measures. Use [[patterns-overview]] for deeper candidate methods and [[mock-interview-guide]] to practice communicating a complete argument. [[cs-fundamentals-overview]] places these skills in the broader route from elementary code to algorithms and systems.

[[big-o-complexity|← Complexity analysis]] | [[recursion-fundamentals|Recursion fundamentals →]]
