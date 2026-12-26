---
title: Combinatorics for Competitive Programming
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
related:
  - "[[number-theory]]"
  - "[[dynamic-programming]]"
  - "[[backtracking]]"
prerequisites:
  - "[[recursion-fundamentals]]"
  - "[[number-theory]]"
aliases:
  - Комбинаторика для соревновательного программирования
reading_time: 50
difficulty: 7
---

# Combinatorics for Competitive Programming

A counting formula is a claim about which objects are considered different. Choosing a team, assigning prizes, partitioning people into groups and identifying necklaces under rotation have different identity rules even when the same integers appear in their inputs. Start with those rules, then build a bijection, a disjoint decomposition or a correction for overcounting.

Read [[number-theory]] for exact arithmetic, inverses and prime-modulus conditions. This chapter develops its recurrences directly; [[dynamic-programming]] and [[backtracking]] provide further study of computation and enumeration. Complete [Python](../examples/counting_models.py) and [Kotlin](../examples/CountingAlgorithms.kt) companions support exact counts, optional positive composite moduli, Catalan and Stirling numbers, derangements, inclusion–exclusion and rotation-only Burnside counting. Checked prime factorial/Lucas operations reuse the reviewed number-theory module.

## Specify order, repetition and labels before choosing a formula

The sum rule applies to disjoint alternatives. If two categories overlap, adding their sizes counts some objects more than once. The product rule applies when every first-stage outcome has the same number of allowed continuations; otherwise sum the continuation counts separately.

For `n` distinct objects, choosing `k` without replacement and with order gives `P(n,k)=n(n-1)...(n-k+1)`. Ignoring order gives `C(n,k)=P(n,k)/k!`, because each unordered choice has exactly `k!` orderings. That constant multiplicity is the proof of the division, not a consequence of the word “choose.”

```mermaid
flowchart LR
  AB["Unordered team: A,B"] --> X["Ordered assignment: A then B"]
  AB --> Y["Ordered assignment: B then A"]
  X --> C["Two assignments per team: divide by 2 factorial"]
  Y --> C
```

Choosing five people from thirty gives `C(30,5)=142506`; assigning five distinct ranked roles gives `P(30,5)=17100720`. The ratio is `5!=120`. If people can fill several roles or some roles are identical, those formulas need a different object model.

Library enumeration has its own identity contract. [Python itertools](https://docs.python.org/3/library/itertools.html) treats iterable elements as distinct by position in permutations and combinations, even when their values are equal. For distinct rearrangements of a word with repeated letters, that iterator can therefore produce repeated value sequences unless the application handles multiplicities.

The companions require nonnegative population sizes. For a valid population, a negative selection size or a selection larger than the population has count zero. Empty selections, empty permutations and empty partitions have one realization; those base cases keep decompositions and recurrences consistent.

## Binomial coefficients count subsets and monotone paths

Pascal’s identity partitions `k`-subsets according to whether they include one distinguished element:

`C(n,k)=C(n-1,k-1)+C(n-1,k)`.

The two cases are disjoint and exhaustive. This proves the recurrence and connects it to the coefficient of `x^k` in `(1+x)^n`. The row sum is `2^n`, because summing over all possible subset sizes counts every subset. The [NIST binomial reference](https://dlmf.nist.gov/26.3) connects these coefficients to lattice paths.

A monotone path taking `r` right moves and `u` up moves is determined by the positions of its right moves, giving `C(r+u,r)`. For four right and three up moves, the count is 35. If a problem specifies grid **vertices** rather than move counts, convert dimensions first: an `R`-by-`C` vertex grid needs `R-1` and `C-1` moves. Obstacles and direction constraints can destroy this unrestricted bijection.

### Exact arithmetic and modular arithmetic answer different questions

The exact multiplicative companion builds `C(n,k)` with `k=min(k,n-k)` and the update `value=value*(n-k+i)/i`. At stage `i`, the value is an integer binomial coefficient, so division is exact. It avoids constructing three factorials, although the resulting integer can still be very large.

A Pascal row needs only additions and can be updated right to left in `O(n²)` arithmetic operations and `O(n)` slots. Right-to-left order preserves the previous row’s value at `j-1`; going left to right would reuse an already changed value. This recurrence works modulo any positive integer because it never divides.

Pascal’s recurrence does not keep exact integers small. For example, `C(67,33)` exceeds signed `Long`, even though it can be produced without a factorial. Python integers and Kotlin `BigInteger` preserve exact answers; optional reduction computes a different, explicitly requested residue. [Python math](https://docs.python.org/3/library/math.html) documents exact binomial and permutation operations used as independent references.

```python
from counting_models import choose, permutations, pascal_row, choose_prime_small_k

assert choose(30,5) == 142506 and permutations(30,5) == 17100720
assert choose(7,4) == 35
assert pascal_row(5) == (1,5,10,10,5,1)
assert pascal_row(5,8) == (1,5,2,2,5,1)
assert choose_prime_small_k(10**9,3,1_000_000_007) == choose(10**9,3) % 1_000_000_007
```

### Prime factorial tables and Lucas need valid preprocessing

When a prime modulus `p` and all required indices lie below `p`, factorial/inverse-factorial tables provide a constant number of modular operations per query after preprocessing. The reused `PrimeBinomial` rejects a table reaching `p!`, since that factorial is zero modulo `p` and has no inverse.

Lucas handles large indices by multiplying digit binomials in base `p`. A full digit table ends at `p-1`, not `p`. Its preprocessing needs `O(p)` entries and table work, while a later query visits logarithmically many digits. A billion-sized prime does not make that table cheap just because the index fits in one digit.

For `n<p` and small `min(k,n-k)`, the companion instead multiplies numerator and denominator terms modulo `p`, then takes one denominator inverse. This uses `O(min(k,n-k))` modular products plus inversion, without a table through `n` or `p`. The [authored binomial guide](https://cp-algorithms.com/combinatorics/binomial-coefficients.html) distinguishes these algorithmic regimes. The earlier motivating `C(10^9,10^6) mod (10^9+7)` is therefore a million-term arithmetic problem for this approach, not an automatic logarithmic Lucas computation.

```kotlin
import countingstudy.*
import numberstudy.PrimeBinomial
import java.math.BigInteger

fun main() {
    fun b(n: Long) = BigInteger.valueOf(n)
    check(choose(b(30),b(5)) == b(142506))
    check(choosePrimeSmallK(b(1_000_000_000),b(3),b(1_000_000_007)) ==
        choose(b(1_000_000_000),b(3)).mod(b(1_000_000_007)))
    check(PrimeBinomial(6,b(7)).lucas(b(10),b(3)) == BigInteger.ONE)
}
```

## Stars and bars count multiplicities in labelled boxes

To distribute `N` indistinguishable objects among `B` labelled boxes with empty boxes allowed, encode the counts by `N` stars and `B-1` separators. Choosing separator positions gives `C(N+B-1,B-1)`. If every box must be nonempty, first put one object in each box and distribute the remainder, so the count is `C(N-1,B-1)` when `N>=B`.

Choosing `K` objects from `T` types with repetition is the same nonnegative multiplicity-vector problem, giving `C(T+K-1,K)`. Choosing five sweets from three types gives 21. These formulas do not count allocations of distinct objects, nor do they make the boxes interchangeable. The [authored stars-and-bars derivation](https://cp-algorithms.com/combinatorics/stars_and_bars.html) explains the encoding and positive shift.

The companion handles zero types or boxes before applying a formula with a negative index. Zero objects in zero boxes has one empty allocation; positive objects in zero boxes has none. Likewise, choosing zero items from zero types has one result, while choosing a positive number has none.

### Multinomial coefficients remove equal-value reorderings

If a word has multiplicities `c1,...,ct` and total length `N`, its distinct value rearrangements number `N!/(c1!...ct!)`. One derivation chooses positions for each category successively: `C(N,c1)C(N-c1,c2)...`. The companion uses successive exact binomials, so it does not require modular factorial inverses for a composite modulus.

For `MISSISSIPPI`, the multiplicities are `4,4,2,1` and the resulting count is 34650 distinct words. The [NIST multinomial reference](https://dlmf.nist.gov/26.4) relates these coefficients to labelled allocations and set partitions. Equal category names should be merged before treating their multiplicities as separate categories.

```python
from counting_models import multiset, distributions, multinomial

assert multiset(3,5) == 21
assert distributions(5,3) == 21
assert distributions(5,3,positive=True) == 6
assert distributions(0,0) == 1 and distributions(1,0) == 0
assert multinomial([4,4,2,1]) == 34650
```

## Catalan counts a constraint, not every square-grid path

A balanced bracket word with `n` pairs starts with an opening bracket. Its uniquely matching closing bracket splits the word into an inside part and a remainder. If the inside has `i` pairs, their counts multiply to `C_i*C_(n-1-i)`; summing the disjoint choices gives

`C_0=1`, and `C_n=sum(C_i*C_(n-1-i), i=0..n-1)`.

```mermaid
block-beta
  columns 4
  h0["Inside pairs i"] h1["Inside count"] h2["Remaining count"] h3["Contribution to C3"]
  i0["0"] a0["C0=1"] b0["C2=2"] c0["2"]
  i1["1"] a1["C1=1"] b1["C1=1"] c1["1"]
  i2["2"] a2["C2=2"] b2["C0=1"] c2["2"]
  sum["C3 = 2 + 1 + 2 = 5"]:4
```

Unrestricted paths with three right and three up moves number `C(6,3)=20`. Requiring every prefix to have at least as many right as up moves reduces that count to five, because the path must stay on or below the diagonal. Reflection maps the bad paths to an adjacent-endpoint path family, so subtracting their count gives

`C_n=C(2n,n)-C(2n,n+1)=C(2n,n)/(n+1)`.

The [authored Catalan derivation](https://cp-algorithms.com/combinatorics/catalan-numbers.html) and [NIST Catalan reference](https://dlmf.nist.gov/26.5) connect the recurrence, lattice constraint and formula. The difference form remains an integer identity after reduction modulo any positive modulus; the division form cannot be implemented as modular inversion when `n+1` is a nonunit.

For `n=3` modulo four, the exact Catalan count is `5 mod 4=1`, while `C(6,3) mod 4=0` and four has no inverse modulo four. The companion computes the exact binomial difference before optional reduction or uses the addition/multiplication recurrence directly. The recurrence takes `O(n²)` arithmetic operations and linear table storage; the formula is not automatically constant-time unless its binomials are already available under valid assumptions.

Other Catalan families require precise size conventions. BST **shapes** on a fixed set of `n` ordered distinct keys number `C_n`; arbitrary node labellings add choices. Ordered full binary trees with `n` internal nodes have `n+1` leaves and count `C_n`. Triangulations of a **convex** polygon with `V>=3` vertices count `C_(V-2)`. Full parenthesizations of `n+1` ordered factors and noncrossing perfect matchings of `2n` ordered circle points give further bijections.

One useful way to avoid a size-offset mistake is to write down the smallest allowed object before choosing a sequence index: the empty bracket word corresponds to `C0`, a single full-tree leaf corresponds to `C0`, and a triangle corresponds to `C1`, because these descriptions use different notions of size.

```python
from counting_models import catalan, catalan_table, choose
from number_models import PrimeBinomial

assert catalan_table(6) == (1,1,2,5,14,42,132)
assert choose(6,3) == 20 and catalan(3) == 5
assert catalan(3,4) == 1
# Difference remains valid when a prime divides n+1.
digits = PrimeBinomial(4,5)
assert (digits.lucas(8,4)-digits.lucas(8,5)) % 5 == catalan(4,5) == 4
```

## Inclusion–exclusion charges each union member exactly once

For finite sets, add singleton sizes, subtract pairwise intersections, add triple intersections, and continue with alternating signs. An element lying in exactly `r` sets receives coefficient

`C(r,1)-C(r,2)+...+(-1)^(r+1)C(r,r)=1`,

because `(1-1)^r=0`. This proves the correction element by element. It does not require independent sets or pairwise-disjoint intersections. The [authored inclusion–exclusion treatment](https://cp-algorithms.com/combinatorics/inclusion-exclusion.html) develops this argument and applications such as fixed-point exclusion.

The generic companion accepts true intersection cardinalities indexed by arbitrary-precision subset masks. A zero intersection permits pruning all supersets, because adding conditions cannot make an empty intersection nonempty. The callback must describe actual intersection sizes; arbitrary unrelated numbers do not acquire a set interpretation merely by entering this API.

Worst-case subset work is exponential in the number of sets, plus callback cost. An `Int` expression such as `1 shl count` silently changes meaning at large widths on the JVM, so the Kotlin helper uses `BigInteger` masks and an explicit work stack. This removes the mask-width error without pretending that enumerating exponentially many nonempty intersections becomes inexpensive.

### Divisibility intersections require LCMs

Among integers `1..N`, the number divisible by `d` is `floor(N/d)`. Being divisible by both `a` and `b` means divisibility by `lcm(a,b)`, not generally by their product. For divisors four and six through twenty, the count is `5+3-1=7`, since their intersection is the multiples of twelve. Using the product 24 would subtract zero through twenty and count the shared value twelve twice.

```mermaid
block-beta
  columns 3
  A["Multiples of 4: 4,8,12,16,20; count 5"] I["Shared value: 12; LCM(4,6)=12; count 1"] B["Multiples of 6: 6,12,18; count 3"]
  result["Union: 4,6,8,12,16,18,20; count 5+3-1=7"]:3
  style I fill:#dbeafe,stroke:#1d4ed8
```

The companion accepts arbitrary positive divisors, removes duplicate or redundant multiples, and carries exact LCMs through subsets. If an LCM already exceeds `N`, every superset contributes zero and can be pruned. Zero and negative divisors are invalid inputs. Distinct primes are one special case where products equal LCMs, not a condition silently assumed for every call.

```python
from counting_models import union_count, inclusion_exclusion, count_divisible

assert union_count([{1,2},{2,3},{1,3}]) == 3
sizes = {1:20,2:15,4:18,3:5,5:7,6:6,7:3}
assert inclusion_exclusion(3, sizes.__getitem__) == 38
assert count_divisible(20,[4,6]) == 7
assert count_divisible(100,[2,3,5]) == 74
assert count_divisible(100,[2,4,2,8]) == 50
```

```kotlin
import countingstudy.*
import java.math.BigInteger

fun main() {
    fun b(n: Long) = BigInteger.valueOf(n)
    check(countDivisible(b(20),listOf(b(4),b(6))) == b(7))
    check(countDivisible(b(100),listOf(b(2),b(3),b(5))) == b(74))
    check(unionCount(listOf(setOf(1,2),setOf(2,3),setOf(1,3))) == b(3))
}
```

## Derangements exclude every fixed point

A derangement is a permutation with no position retaining its own element. The empty permutation contributes `D_0=1`, and `D_1=0`. Fix the image of element one to some `j!=1`, giving `n-1` choices.

If `j` maps back to one, those two elements form a two-cycle and the remainder is a derangement on `n-2` elements. Otherwise remove one from its cycle and connect its predecessor directly to `j`; because the predecessor is not `j`, this creates no fixed point and gives a derangement on the other `n-1` elements. The reversible split proves

`D_n=(n-1)(D_(n-1)+D_(n-2))`.

Inclusion–exclusion gives the equivalent exact sum `sum((-1)^k*C(n,k)*(n-k)!, k=0..n)`. The ratio `D_n/n!` tends to `1/e`, but floating-point evaluation and rounding are unnecessary for an exact answer. The companion’s recurrence uses only integer addition and multiplication and can therefore be reduced modulo a composite modulus too.

Exactly `k` fixed points are counted by choosing their positions, then deranging the remaining elements: `C(n,k)*D_(n-k)`. Validate the selection size before constructing a table of length `n-k`; the count is zero when `k` lies outside `0..n`. For four elements and one fixed point, the answer is eight.

## Stirling and Bell numbers distinguish blocks from cycles

`S(n,k)` counts partitions of `n` distinct elements into `k` nonempty **unlabelled** blocks. Add the newest element either to one of `k` existing blocks or as a new singleton block. Those disjoint cases give `S(n,k)=k*S(n-1,k)+S(n-1,k-1)`.

The unsigned first-kind number `c(n,k)` counts permutations with `k` cycles. The newest element either becomes a singleton cycle or is inserted after one of the `n-1` existing elements in cycle notation, giving `c(n,k)=(n-1)c(n-1,k)+c(n-1,k-1)`. Signed first-kind conventions introduce a sign; the companion’s `kind=1` always means the unsigned cycle count.

Both use value one at `(0,0)` and zero for impossible nonempty partitions. The [NIST Stirling reference](https://dlmf.nist.gov/26.8) distinguishes the two families and conventions. For four elements, `S(4,2)=7`, whereas `c(4,2)=11`; the same indices answer different counting questions.

The Bell number `B_n=sum_k S(n,k)` allows every number of blocks, as defined by the [NIST Bell reference](https://dlmf.nist.gov/26.7). Labelling the `k` blocks multiplies by `k!`, so onto functions into `k` labelled boxes number `k!*S(n,k)`. Confusing labelled boxes with unlabelled blocks can therefore change the count by a factorial.

The implementation maintains one row and updates from right to left, so it requires `O(n²)` arithmetic operations and `O(n)` slots for the full row. Exact coefficients still grow; modular reduction is optional and needs no inverses. The Bell and unsigned first-kind row sums provide useful independent checks against partition enumeration and factorial counts.

```python
from counting_models import derangements, fixed_points, stirling_row, bell

assert derangements(6) == (1,0,1,2,9,44,265)
assert fixed_points(4,1) == 8
assert stirling_row(4) == (0,1,7,6,1)
assert stirling_row(4,1) == (0,6,11,6,1)
assert bell(4) == 15
```

## Symmetry requires orbit counting, not blind division

Suppose a finite group acts on a finite set of configurations. Burnside’s lemma counts distinct orbits as the average number of configurations fixed by each group element. Counting pairs `(transformation, fixed configuration)` in two ways proves it. If an orbit has `t` configurations, every one is fixed by `|G|/t` transformations, so that orbit contributes `t*(|G|/t)=|G|` pairs; this is why the average weights a periodic colouring correctly even though dividing the total number of colourings by `|G|` does not.

For a length-`n` necklace with `q` colours and **rotations only**, rotation by `r` positions has `gcd(n,r)` cycles. A fixed colouring must be constant on each cycle, so it has `q^gcd(n,r)` choices. For `n>0`, the orbit count is `sum(q^gcd(n,r), r=0..n-1)/n`.

```mermaid
block-beta
  columns 3
  h0["Rotation r"] h1["Cycles for n=4"] h2["Fixed binary colourings"]
  r0["0"] c0["4"] f0["16"]
  r1["1"] c1["1"] f1["2"]
  r2["2"] c2["2"] f2["4"]
  r3["3"] c3["1"] f3["2"]
  answer["Burnside: (16+2+4+2) / 4 = 6"]:3
```

Blindly dividing `2^4` by four gives four, but Burnside counts six binary rotational necklaces because periodic colourings have smaller orbits. The [authored Burnside/Pólya treatment](https://cp-algorithms.com/combinatorics/burnside.html) develops fixed configurations and permutation cycles. Including reflections would use a different group; the companion does not silently identify a necklace with its mirror image.

Burnside’s average is an exact integer division. Reduce only after that division unless a valid alternative modular argument is supplied. The companion therefore also works modulo four for the length-four example, where the group size has no modular inverse. It defines one empty necklace for length zero and counts zero positive-length colourings with zero colours.

```kotlin
import countingstudy.*
import java.math.BigInteger

fun main() {
    val two = BigInteger.TWO
    check(rotationNecklaces(4,two) == BigInteger.valueOf(6))
    check(rotationNecklaces(4,two,BigInteger.valueOf(4)) == two)
    check(fixedPoints(4,1) == BigInteger.valueOf(8))
    check(stirlingRow(4)[2] == BigInteger.valueOf(7))
    check(stirlingRow(4,1)[2] == BigInteger.valueOf(11))
}
```

## Choose a proof and a computational strategy together

| Object or query | Appropriate model | Cost or assumption to retain |
| --- | --- | --- |
| Unordered distinct selection | Exact binomial / Pascal / checked prime table | Order removed by constant `k!` multiplicity; arithmetic and table domains differ |
| Repeated types or box counts | Stars and bars | Indistinguishable items and labelled boxes; handle empty categories explicitly |
| Repeated-value rearrangements | Multinomial | Distinct category labels and fixed multiplicities |
| Balanced nested structures | Catalan recurrence or binomial difference | Diagonal/prefix constraint and the correct size offset |
| Union of constraints | Inclusion–exclusion | True intersection sizes; exponential subsets in the worst case |
| Permutations with exact fixed points | Binomial times derangement | Guard impossible fixed-point counts before allocation |
| Unlabelled set blocks / permutation cycles | Second / unsigned first-kind Stirling | These are different object families |
| Configurations under rotations | Burnside fixed-point average | Specify the symmetry group and perform justified division |

The pigeonhole principle supplies an existence bound rather than a new enumeration formula. Putting `N` objects into `B>0` boxes forces some box to contain at least `ceil(N/B)` objects. In particular, `B+1` objects force a repeated box. The bound is tight when counts are distributed as evenly as possible; it does not identify which box is full.

For deeper study, consult [Stanley’s author-maintained Enumerative Combinatorics page](https://math.mit.edu/~rstan/ec/) for volume/edition and errata information, and his [Catalan Numbers book page](https://math.mit.edu/~rstan/catalan/) for that subject’s many bijections. Graham, Knuth and Patashnik’s *Concrete Mathematics* is another route into recurrence and summation techniques. These references identify study resources rather than claiming full-book reading or assigning one publication year to both Stanley volumes.

Start by enumerating objects for small inputs and grouping them according to the proposed identity rule. Verify balanced words, fixed-point classes, set partitions, cycle counts and rotational orbits directly; then explain why the formula counts exactly those objects once. Run `python3 100-foundations/cs-fundamentals/examples/check_counting.py` from the vault root for the [complete checks](../examples/check_counting.py). They execute the chapter fragments and compare exact/modular outputs with independent enumeration, including composite moduli, non-coprime divisors, empty cases and large exact operands. The reused prime/Lucas module receives no repeated chapter credit. Continue with [[computational-geometry]] or return to [[cs-fundamentals-overview]] to choose another branch.
