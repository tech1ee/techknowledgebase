---
title: "Backtracking"
created: 2025-12-30
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - depth-first-search
  - state-space-tree
  - constraint-satisfaction
  - pruning-optimization
  - recursive-enumeration
  - implicit-tree-traversal
prerequisites:
  - "[[recursion-fundamentals]]"
  - "[[trees-binary]]"
  - "[[dfs-bfs-patterns]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - interview
related:
  - "[[dynamic-programming]]"
  - "[[greedy-algorithms]]"
  - "[[graphs]]"

reading_time: 40
---

# Backtracking

Backtracking explores a space of partial decisions. It chooses one extension, searches the resulting subproblem, and restores the earlier state before trying the next extension. Constraints can eliminate a whole subtree when no completion below it is possible. The method can find one solution, enumerate every solution, count solutions, or optimize an objective; the stopping rule and the validity of each pruning decision determine what it returns.

Start with [[recursion-fundamentals]], [[trees-binary]] and [[dfs-bfs-patterns]]. Here the search tree is usually implicit: a node represents a partial assignment rather than an allocated tree object. Subsets and permutations introduce the choice rules; N-Queens, Sudoku and word search show how constraints and state ownership change the implementation. Read [[combinatorics]] alongside the output-size analysis, then connect repeated subproblems to [[dynamic-programming]] and irreversible choice proofs to [[greedy-algorithms]].

## The search state is a contract

A partial state must identify the decisions already made, the legal next choices and the condition for a complete answer. For subsets, an increasing next index prevents selecting an earlier position again. For permutations, every unused position remains eligible, because order distinguishes answers. For Sudoku, the state is a partial assignment satisfying all givens and the row, column and box constraints.

Completeness means that every required solution appears below some explored branch. Soundness means that every emitted answer satisfies the problem. Termination needs a decreasing measure: unused positions, unfilled cells, or a positive remaining target that decreases at each recursive step. “Call recursively” alone proves none of these properties. Erickson’s authored backtracking chapter develops the implicit search-tree view through N-Queens and related problems. [Read the chapter](https://jeffe.cs.illinois.edu/teaching/algorithms/book/02-backtracking.pdf).

Consider all subsets of two distinct values `A` and `B`. A binary decision tree asks once per position whether to include it. Its four leaves are the answers, while its seven total nodes also include the intermediate decisions. For domains of sizes `d₁,…,dₙ`, a full unpruned assignment tree has `∏dᵢ` leaves and `1 + Σₖ₌₁ⁿ ∏ᵢ₌₁ᵏ dᵢ` total nodes. Confusing those quantities makes a search-cost estimate incorrect even before constraint checks and output copying are counted.

```mermaid
flowchart TB
    Root["Decide A; path empty"] -->|include A| A["Decide B; path A"]
    Root -->|exclude A| Empty["Decide B; path empty"]
    A -->|include B| AB["Emit A, B"]
    A -->|exclude B| AOnly["Emit A"]
    Empty -->|include B| BOnly["Emit B"]
    Empty -->|exclude B| None["Emit empty subset"]
```

## Restore the parent state, including on early return

With mutable working state, a recursive call should leave the parent’s state as it found it. An append needs a matching removal; a visited mark needs removal; a swap needs a reverse swap. Put restoration in `finally` when exploration can return early or raise an exception. The answer must be copied before restoration, otherwise stored answers can all refer to one later-empty buffer. [Python’s exception tutorial](https://docs.python.org/3/tutorial/errors.html) and [Kotlin’s exception documentation](https://kotlinlang.org/docs/exceptions.html) describe `finally` execution, including returns from the protected block.

```python
from backtracking_models import subsets

# This complete miniature version exposes the restoration invariant.
def subset_trace(values):
    answers, path = [], []
    def search(start):
        answers.append(tuple(path))  # Freeze this answer before path changes.
        for i in range(start, len(values)):
            path.append(values[i])
            try:
                search(i + 1)
            finally:
                path.pop()
    search(0)
    assert path == []
    return tuple(answers)

assert subset_trace([1, 2]) == ((), (1,), (1, 2), (2,))
assert set(subsets([1, 2, 3])) == set(subset_trace([1, 2, 3]))
```

Copying the entire state into each child is another valid ownership strategy. In that case there may be no parent mutation to undo, although the copies add work and storage. An explicit stack can also implement backtracking; it must remember the next alternative and the restoration action represented by each recursive frame. Recursion is an implementation mechanism, whereas backtracking is the search and state-management strategy. Runtime stack limits still apply to the recursive examples; depth depends on the formulation rather than a universal safe input size.

The references snapshot caller inputs and keep their working buffers private. Python returns tuples of answers, Kotlin copies the current path into each returned list, and Java returns immutable copies. These snapshots contain integers or strings, so copying the outer path is sufficient for the example values. A path of mutable domain objects would need an explicit policy for copying or sharing those objects.

## Subsets, combinations and permutations have different choice rules

For a distinct list of `n` integers, the loop-based subset search emits the current path, then tries each next index from `start` onward. Its increasing index sequence represents each subset exactly once. The empty input has one subset, the empty set. The basic subset and permutation functions reject duplicate values so that their identity convention stays explicit; a duplicate-aware subset function is introduced below.

To enumerate exactly `k` values from `1..n`, emit only paths of length `k`. If `needed = k − len(path)`, the next value cannot exceed `n − needed + 1`: choosing anything larger leaves too few positions to complete the answer. This is a safe capacity prune. With `k=0`, the answer is one empty combination; with `k>n`, no answers exist. Negative sizes are invalid.

A permutation chooses from all unused input positions at each depth. For `[1,2]`, the branch starting with 1 must still allow 2, while the branch starting with 2 must allow 1. Restarting a subset loop at zero would permit reuse and duplicate arrangements; retaining an increasing start in a permutation would lose valid orders. The `used` implementation tracks selected positions, while the swap implementation fixes a prefix and permutes the remaining suffix. Both still copy each completed permutation. Swapping saves the separate used array but leaves recursion and output costs. [The official itertools documentation](https://docs.python.org/3/library/itertools.html) provides independently specified combinations and permutations, and explicitly discusses positional identity.

```kotlin
import backtrackstudy.*

fun main() {
    val values = mutableListOf(3, 1, 2)
    val before = values.toList()
    check(subsets(values).size == 8)
    check(permutations(values).toSet() == permutationsSwap(values).toSet())
    check(values == before)
    check(combinations(4, 2).size == 6)
    check(combinations(2, 3).isEmpty())
    check(combinations(0, 0) == listOf(emptyList<Int>()))
}
```

The original Java subset example remains a complete executable module with the same distinct-value contract and snapshot behavior.

```java
import java.util.List;
import backtrackstudy.BacktrackingJava;

public class SubsetExample {
    public static void main(String[] args) {
        var answers = BacktrackingJava.subsets(List.of(1, 2));
        if (answers.size() != 4 || !answers.contains(List.of(1, 2)))
            throw new AssertionError("Every subset must appear once");
        if (!BacktrackingJava.subsets(List.of()).equals(List.of(List.of())))
            throw new AssertionError("The empty set is a subset");
    }
}
```

## Reuse and duplicate symmetry are separate decisions

For repeated-use combination sum, candidates are positive integer values and the target is a nonnegative integer. Sort and deduplicate candidate values, then recurse with the chosen index `i`, rather than `i+1`, to allow another copy. Increasing or equal indices give each unordered multiset one representation. Stop at remaining target zero. Because every candidate is positive, the remaining target decreases, and a candidate larger than the remainder cannot participate; after sorting, all later candidates can also be skipped.

For values `[1,2,5]` and target 5, the unordered answers are `(1,1,1,1,1)`, `(1,1,1,2)`, `(1,2,2)` and `(5,)`. Treating `(2,2,1)` as another answer would change the task to ordered sequences. A zero candidate can recurse forever without decreasing the target, while negative candidates invalidate the monotone overshoot prune and can create infinitely many representations. The implementation rejects both. Target zero has one empty representation, including with an empty candidate list; a positive target with no candidates has none.

When each occurrence may be used at most once but values repeat, sort a copy and skip equal **sibling** choices with `i > start and values[i] == values[i−1]`. The condition does not skip an equal value at the first choice of a deeper call. For `[1,1,2]`, choosing the first 1 at the root can still choose the second 1 below it, so `(1,1)` survives. Starting a second root branch with the second 1 would generate value-identical answers already explored by the first branch. That is symmetry elimination, not a claim that the skipped assignments violate a constraint.

```mermaid
flowchart TB
    Root["Sorted values: 1a, 1b, 2"] --> A["Root chooses 1a"]
    Root -.-> Skip["Root choice 1b skipped: same-value sibling"]
    Root --> Two["Root chooses 2"]
    A --> Pair["Deeper call may choose 1b: answer 1, 1"]
    A --> Mixed["Deeper call may choose 2: answer 1, 2"]
```

```python
from backtracking_models import combination_sum, unique_subsets

assert combination_sum([2, 3, 6, 7], 7) == ((2, 2, 3), (7,))
assert combination_sum([2, 2, 3], 7) == ((2, 2, 3),)
assert combination_sum([], 0) == ((),)
values = [2, 1, 1]
answer = unique_subsets(values)
assert len(answer) == 6 and (1, 1) in answer
assert values == [2, 1, 1]  # Sorting did not change caller ownership.
```

## N-Queens: constraints prune placements, not the output cost

Place exactly one queen in each row of an `n×n` board. A candidate column is legal when no earlier queen uses that column or either diagonal. Cells on one diagonal share `row−column`; cells on the other share `row+column`. Maintaining three sets makes each membership check an expected constant-time operation under the usual hash-table model. It avoids scanning every prior queen for every trial.

For `n=4`, shifted down-diagonal indices `row−column+3` are as follows. Moving down and right preserves the value; moving right within one row decreases it.

| Row / column | 0 | 1 | 2 | 3 |
|---|---:|---:|---:|---:|
| 0 | 3 | 2 | 1 | 0 |
| 1 | 4 | 3 | 2 | 1 |
| 2 | 5 | 4 | 3 | 2 |
| 3 | 6 | 5 | 4 | 3 |

One four-queen solution has columns `(1,3,0,2)`. Its board is shown below; each queen has a distinct column and distinct values of both diagonal expressions.

```text
.Q..
...Q
Q...
..Q.
```

The empty board has one empty placement by the combinatorial convention used here. Sizes 2 and 3 have no solutions. The reference returns full board strings, so writing each answer costs `Θ(n²)` characters. Removing repeated columns bounds partial placements by a factorial-scale tree, but this implementation still loops over all `n` columns at every nonterminal node. A safe bound is `O(n·n! + n²Q)` under unit-cost set operations, where `Q` is the number of solutions, plus `O(n)` working sets/path and `Θ(n²Q)` output storage.

Actual counters are more useful than invented speedup percentages. For this exact row-by-row implementation at `n=8`, checks obtain 92 boards, 2,057 recursive calls including the root and completed placements, and 15,720 column trials. Calls and trials count different events. They are not elapsed times, and another ordering, bit-mask representation or symmetry convention would produce different counts.

## Sudoku: validate givens before searching

The solver accepts nine strings of nine ASCII digits or dots. Filled digits are immutable givens; a completion must contain digits 1 through 9 exactly once in each row, column and 3×3 box. Validate shape, alphabet and contradictory givens first. A fully filled board is not automatically a solution: duplicated givens must be rejected even when a full board bypasses every empty-cell check.

The implementation maintains row, column and box bit masks. For a blank cell, its legal values are the nine digit bits minus the union of those masks. At each call, choose a cell with the fewest legal values, the *minimum remaining values* heuristic. A blank with no values proves the current branch impossible. On trying a digit, update its three masks and the private board, recurse, then undo all four changes in `finally`. At success, copy the completed rows before restoration; early return does not contaminate the next branch or the caller’s puzzle.

```mermaid
flowchart LR
    A["Validate shape and all givens"] --> B["Compute domains; choose a smallest blank domain"]
    B -->|empty domain| Fail["No completion for this branch"]
    B -->|no blanks| Save["Snapshot a complete valid board"]
    B -->|candidate digit| C["Set cell and three masks"]
    C --> D["Search deeper"]
    D --> E["Finally restore cell and masks"]
```

The solver returns a first completion, `None`/`null` for a well-formed puzzle with no completion, and an input error for malformed or directly contradictory givens. Finding one completion does not prove uniqueness. To test uniqueness, continue until a second distinct completion is found or the remaining tree is exhausted. Norvig’s authored Sudoku article explains the combination of constraint propagation and search; its historical Python implementation is a conceptual source rather than code copied into these current examples. [Read the article](https://norvig.com/sudoku.html).

```python
from backtracking_models import solve_sudoku

complete = ("534678912", "672195348", "198342567", "859761423", "426853791",
            "713924856", "961537284", "287419635", "345286179")
puzzle = list(complete)
puzzle[0] = ".34678912"
assert solve_sudoku(puzzle) == complete
assert puzzle[0] == ".34678912"
# The first row requires 9 in its final cell, but that column already has 9.
impossible = ["12345678.", "........9"] + ["........."] * 7
assert solve_sudoku(impossible) is None
```

MRV changes exploration order and can expose contradictions sooner; it does not guarantee a particular speedup. The masks are a representation of assigned-value constraints, and recomputing blank domains detects immediate failures. They do not implement every form of Sudoku deduction. With `m` initially blank cells, a coarse search bound is exponential in `m`; each call here also scans the fixed 81 cells. Calling a fixed 9×9 board constant-size is mathematically possible but hides the comparison being taught. Puzzle structure and implementation choices determine the actual explored work; a generic millisecond or node-count promise has no basis.

## Word search: visited belongs to the current path

The grid is rectangular, its rows are strings, and movement is orthogonal by one cell. Each cell represents one Unicode code point and may appear at most once in a candidate path. The target is also a code-point sequence. An empty target succeeds even on an empty grid; a nonempty target on a grid with no cells fails. Ragged rows are rejected before either result, and code points are distinguished from display grapheme clusters.

Mark a cell only while exploring the continuation that currently uses it, then remove that mark on return. A global visited set shared permanently across starting positions would discard legal alternatives. Replacing cells with `#` is also unsafe when `#` belongs to the input alphabet: `#A#` must not be found in the row `#AB` by revisiting the first cell. A separate path-local visited set avoids sentinel collisions and caller mutation.

```mermaid
flowchart LR
    A["Match a new cell to the next target code point"] --> B["Reject if already in this path"]
    B --> C["Add coordinate to visited"]
    C --> D["Explore up, down, left, right"]
    D --> E["Finally remove the coordinate"]
    E --> F["Other paths may use it again"]
```

For a word of length `L≥1` on an `R×C` grid, the first move has at most four neighbors and later moves at most three because the previous cell cannot be reused. This gives the loose upper bound `O(RC·3ᴸ)` under constant-time cell/set operations; finite boundaries, repeated visits and mismatches reduce actual work. The visited set and recursion depth are `O(L)`. Kotlin additionally materializes a code-point grid in `O(RC)` storage. Python snapshots row references in `O(R)` storage and indexes the existing immutable strings without copying their characters. Both return a Boolean and preserve the caller’s rows on success and failure.

## Balanced parentheses and a finite product of alphabets

For `n` pairs of parentheses, track `opened` and `closed`. Add `(` only while `opened<n`; add `)` only while `closed<opened`. Every retained prefix has nonnegative balance and uses at most `n` opening parentheses, so it can still be completed. Emit when both counts equal `n`. For zero pairs, the only answer is the empty string. The number of answers is the Catalan number `Cₙ = binomial(2n,n)/(n+1)`, and materializing them requires `Θ(nCₙ)` characters for `n≥1`. See [[combinatorics]] for the counting argument.

The phone-letter exercise uses an explicit mapping: `2:abc`, `3:def`, `4:ghi`, `5:jkl`, `6:mno`, `7:pqrs`, `8:tuv`, `9:wxyz`. Choose one letter for each digit position. If position `i` offers `aᵢ` letters, the product `P=∏aᵢ` counts answers of length `d`, with `Θ(dP)` output work for nonempty input. Inputs containing 0, 1 or other symbols are rejected. This exercise deliberately returns no words for an empty digit string, whereas an abstract empty Cartesian product has one empty tuple; an API convention must not be mistaken for a counting theorem.

```kotlin
import backtrackstudy.*

fun main() {
    check(combinationSum(listOf(2, 3, 6, 7), 7) == listOf(listOf(2, 2, 3), listOf(7)))
    check(uniqueSubsets(listOf(1, 1, 2)).size == 6)
    check(nQueens(4).boards.size == 2)
    check(nQueens(0).boards == listOf(emptyList<String>()))
    check(wordExists(listOf("😀#"), "😀#"))
    check(!wordExists(listOf("#AB"), "#A#"))
    check(parentheses(2) == listOf("(())", "()()"))
    check(phoneWords("79").size == 16)
}
```

## Constraint propagation and optimization bounds

A constraint satisfaction problem specifies variables, a domain for each variable, and constraints relating assignments. Sudoku cells, queen columns, graph colors and Boolean variables fit this view. Forward checking removes values incompatible with the latest assignment from neighboring unassigned domains. Arc consistency for a binary constraint requires that each retained value at one endpoint have some compatible support at the other. AC-3 repeatedly revises affected arcs until no further removal is needed or a domain becomes empty. It is a local consistency condition, not a proof that the whole CSP is satisfiable. A triangle whose three vertices must use two colors is arc-consistent with domains `{red,blue}`, yet has no valid coloring. [Berkeley’s filtering material](https://inst.eecs.berkeley.edu/~cs188/textbook/csp/filtering.html) explains the distinction and propagation process.

MRV chooses a variable whose current domain is smallest; least-constraining-value ordering tries a value that removes fewer options from its neighbors. These heuristics reorder search without deleting valid answers. Domain pruning does delete choices, so every removed value needs a constraint-based justification and its previous domain must be restored on backtrack, or supplied through a copied state. [Berkeley’s ordering material](https://inst.eecs.berkeley.edu/~cs188/textbook/csp/ordering.html) develops both heuristics. Mackworth’s 1977 *Consistency in networks of relations* is a primary historical reference for network consistency; the [bibliographic record](https://api.crossref.org/works/10.1016/0004-3702(77)90007-8) verifies its identity rather than serving as a full-paper review.

For optimization, branch and bound compares a bound on every completion below a partial state with the best complete solution already found. In minimization, a proven lower bound at least as large as the incumbent permits pruning when only one optimum is needed. In maximization, use an upper bound no greater than the incumbent. If every tied optimal solution must be enumerated, equality generally cannot be pruned. A heuristic score without the required bound direction can delete the true optimum.

Backtracking and DP are not divided into “all solutions” and “one optimum.” Either can count, decide feasibility or optimize, and DP can retain reconstruction information. A memoized search must key on everything affecting future feasibility. Caching word search only by `(row,column,index)` forgets the current used-cell set; caching Sudoku only by its next blank forgets the assignments that constrain it. Conversely, repeated-use sum counting can merge equivalent remaining-target/index states; see [[dp-patterns]]. Search-tree DFS and graph DFS also have different reasons for revisiting states, so their visited policies are not interchangeable.

## Estimate search work without pretending it is predictable

Knuth’s 1975 *Estimating the efficiency of backtrack programs* studies sampled estimates of backtracking effort. Its [primary bibliographic record and abstract](https://api.crossref.org/works/10.1090/S0025-5718-1975-0373371-6) establish the attribution and general estimation topic. The following finite-tree estimator is derived explicitly here: sample one root-to-leaf path, selecting each child uniformly. If the encountered branching counts are `b₀,b₁,…`, return `1 + b₀ + b₀b₁ + …`, stopping at the sampled leaf.

A node at depth `k` is reached with probability equal to the reciprocal of the product of its ancestral branching counts. When reached, its depth term has exactly that product. Its expected contribution is therefore one, and summing over all nodes proves the estimator unbiased for the finite tree’s node count. Uniformity matters; a value-ordering heuristic that samples some children more often needs corresponding probability weights. A cyclic graph or a changing tree is outside this contract.

```mermaid
flowchart TB
    Root["Root: two children"] -->|probability 1/2| A["Leaf A: sample 1 + 2 = 3"]
    Root -->|probability 1/2| B["Node B: two children"]
    B -->|probability 1/2| C["Leaf C: sample 1 + 2 + 4 = 7"]
    B -->|probability 1/2| D["Leaf D: sample 1 + 2 + 4 = 7"]
```

This tree has five nodes. A sampled path through A yields 3; either path through B yields 7. The expectation is `½·3 + ¼·7 + ¼·7 = 5`, but an individual sample is neither a bound nor the exact count. Repeated independent samples can reduce variance without eliminating uncertainty. Sampling still performs partial exploration and generates candidate lists along the sampled path; it is not a cost-free prediction of runtime. The Kotlin implementation uses `BigInteger` for the products and total.

```python
from backtracking_models import estimate_tree

tree = {"r": ("a", "b"), "a": (), "b": ("c", "d"), "c": (), "d": ()}
left_sample = estimate_tree("r", tree.__getitem__, lambda count: 0)
right_sample = estimate_tree("r", tree.__getitem__, lambda count: count - 1)
assert (left_sample, right_sample) == (3, 7)
assert (left_sample + right_sample) / 2 == len(tree)
```

## Count work, storage and required answers separately

| Search | Materialized answers | Work that must be accounted for |
|---|---|---|
| Subsets of n distinct values | `2ⁿ` tuples | `Θ(n2ⁿ)` copied elements for n≥1 |
| Permutations of n distinct values | `n!` tuples | `Θ(n·n!)` output elements; used-array scans also contribute |
| k-combinations | `binomial(n,k)` tuples | Output size `Θ(k·binomial(n,k))` for 1≤k≤n; zero-choice handling is separate |
| Repeated-use positive sum | Depends on values and target | Depth at most `target/min(candidate)` when candidates exist; target is numeric, not its bit length |
| N-Queens | `Q` complete boards | Search calls, all-column trials and `Θ(n²Q)` output characters |
| Sudoku | First completion or none | Candidate-domain work at each explored assignment; not a universal fixed node count |

Pruning removes search nodes when its justification applies, but it does not universally change an exponent from `d` to `d/2`. An instance with many valid outputs still requires writing them. Streaming can avoid retaining every answer at once, although each emitted answer and the live search path still need space. The complete examples materialize results for inspection, so their output memory is deliberately included in the discussion. They do not change global recursion limits or start background solvers.

## Run, inspect and extend the examples

The complete [Python module](../examples/backtracking_models.py) and [Kotlin module](../examples/BacktrackingAlgorithms.kt) implement every original family: subsets, both permutation strategies, combinations, repeated-use sum, duplicate-aware subsets, N-Queens, Sudoku, word search, balanced parentheses and phone letters. The [Java subset module](../examples/BacktrackingJava.java) remains available, and the finite-tree estimator adds a runnable connection to search analysis.

Run `python3 100-foundations/cs-fundamentals/examples/check_backtracking.py` from the vault root. The checks compare subsets with masks, permutations and combinations with independently specified library enumerators, sum answers with multiplicity vectors, queens with column permutations, words with an explicit stack of immutable used-cell sets, and parentheses with every short binary candidate string. Sudoku answers are checked against givens and all row, column and box constraints; malformed filled boards and well-formed impossible givens have different expected outcomes. Exact sample-path probabilities verify the estimator’s expectation. Native conditions and complete chapter mains are executed separately from Python suites.

Extend one model at a time. In Combination Sum II, restrict each input occurrence to one use while retaining sibling duplicate elimination. For Permutations II, break symmetry among equal unused values without suppressing a second copy later in the path. Palindrome partitioning needs a valid cut plus a palindromic segment predicate. N-Queens II changes emitted boards to a count, while Word Search II combines a [[tries|trie]] prefix with the same path-local visited rule. Explain the state, completeness, safe pruning and output convention before reusing code.

Golomb and Baumert’s 1965 *Backtrack Programming* is an early general treatment; [the exact bibliographic record](https://api.crossref.org/works/10.1145/321296.321300) verifies the authors, title and date. For a deeper book route, Knuth’s author catalogue lists *The Art of Computer Programming*, Volume 4B, and Fascicle 5’s introduction to backtracking and dancing links. [Use the author’s catalogue and corrections](https://www-cs-faculty.stanford.edu/~knuth/taocp.html). Continue with [[graph-advanced]] for state-space and path structure, [[dp-optimization]] for justified reductions of repeated transition work, and [[cs-fundamentals-overview]] to place these methods in the broader prerequisite route.
