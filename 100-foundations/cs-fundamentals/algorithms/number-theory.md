---
title: Number Theory for Algorithms
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
related:
  - "[[combinatorics]]"
  - "[[dynamic-programming]]"
  - "[[string-algorithms]]"
prerequisites:
  - "[[recursion-fundamentals]]"
  - "[[big-o-complexity]]"
  - "[[arrays-strings]]"
aliases:
  - Теория чисел для алгоритмов
reading_time: 45
difficulty: 7
---

# Number Theory for Algorithms

Integer algorithms become reliable when the mathematical domain and the machine representation agree. A remainder is not ordinary division, a modular inverse may not exist, and reducing operands does not guarantee that their product fits a machine word. Number theory supplies the proofs that tell us which transformations preserve the answer.

Read [[big-o-complexity]] for operation counts and [[arrays-strings]] for indexed tables; [[recursion-fundamentals]] explains recursive formulations, although the implementations here are iterative. Complete [Python](../examples/number_models.py) and [Kotlin](../examples/NumberAlgorithms.kt) companions implement signed GCD and Bézout coefficients, exact modular arithmetic, compatible congruence systems, primality, factorization, totients, prime factorial tables and Lucas queries.

## Euclid preserves the set of common divisors

A common divisor of `a` and `b` also divides `a-qb` for every integer `q`. Conversely, a divisor of `b` and `a-qb` divides `a`. Taking `q` as the integer quotient proves `gcd(a,b)=gcd(b,a mod b)`, so replacing the pair by the divisor and remainder preserves exactly the information needed.

Work with magnitudes and return a nonnegative GCD. The companions define `gcd(0,0)=0`, `gcd(a,0)=abs(a)`, and zero LCM whenever either argument is zero. For nonzero inputs, `lcm(a,b)=abs((a/gcd(a,b))*b)`. Dividing before multiplying avoids an unnecessary intermediate product, but the final LCM can still exceed a fixed integer type.

```mermaid
flowchart LR
  A["48,18"] -->|"48 = 2 times 18 + 12"| B["18,12"]
  B -->|"18 = 1 times 12 + 6"| C["12,6"]
  C -->|"12 = 2 times 6 + 0"| D["6,0: GCD 6"]
```

Remainders shrink the positive problem until one value is zero. Consecutive Fibonacci inputs explain the classical worst-case remainder count, which is logarithmic in the smaller positive operand. Zero inputs need a direct convention rather than evaluating `log(0)`. These step bounds count divisions; a division between large integers still has a bit-operation cost. The [authored Euclidean analysis](https://cp-algorithms.com/algebra/euclid-algorithm.html) separates the invariant from its complexity argument.

### Extended Euclid keeps a certificate of the GCD

Bézout’s identity asks for `x,y` such that `ax+by=gcd(a,b)`. Extended Euclid carries coefficient pairs alongside the current remainders. If the remainder update is `new = old-q*current`, apply that same linear combination to the coefficient pairs, preserving the identity at every iteration.

For `48,18`, one result is `x=-1,y=3`, because `48*(-1)+18*3=6`. The pair `1,-2` would give twelve and is not a valid certificate. Valid coefficients need not be unique; checking the identity and nonnegative GCD is more useful than demanding one arbitrary coefficient choice.

The iterative companion computes on absolute inputs, then restores coefficient signs for the original signed values. This also handles the minimum signed `Long`, whose positive magnitude cannot fit in `Long`. Python integers and Kotlin `BigInteger` represent that magnitude and larger coefficients exactly. The [extended-Euclid derivation](https://cp-algorithms.com/algebra/extended-euclid-algorithm.html) explains the coefficient recurrence.

```python
from number_models import gcd, lcm, extended_gcd, mod_mul, mod_pow

certificate = extended_gcd(48, 18)
assert certificate.gcd == 6 and 48*certificate.x + 18*certificate.y == 6
assert gcd(-2**63, 0) == 2**63
assert gcd(0, 0) == lcm(0, 0) == 0
assert mod_mul(2**63-2, 2**63-2, 2**63-1) == 1
assert mod_pow(3, 13, 1000) == 323
```

## A residue class preserves congruence, not every operation

For positive modulus `m`, integers `a` and `b` are congruent when `m` divides `a-b`. Choose the canonical representative in `0..m-1`. Addition, subtraction and multiplication respect congruence, so reducing operands preserves the final mathematical residue.

That algebra does not prevent machine overflow before reduction. The value `10^18` fits signed 64-bit arithmetic, contrary to a tempting overflow example. A real counterexample uses `m=2^63-1` and `a=b=m-1`: the exact product has residue one, but multiplying the already reduced operands in signed `Long` overflows.

The companions use exact multiplication followed by reduction. `BigInteger` is arbitrary precision, not a fixed 128-bit type; its [official Java contract](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/math/BigInteger.html) documents arithmetic, modular operations and exceptions. A wider machine type, proven operand bounds or carefully overflow-safe modular multiplication are other valid implementation choices, each with its own domain.

Kotlin/Java `%` is a remainder and may be negative for negative dividends. Python’s remainder with positive modulus is already nonnegative. [Java `floorMod`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/Math.html#floorMod(long,long)) and `BigInteger.mod` provide useful positive-modulus conventions, but normalizing a result after an earlier overflowing subtraction cannot recover the lost value.

The arithmetic helpers permit modulus one, whose only canonical residue is zero. This matters for exponent zero: the multiplicative identity represented modulo one is `1 mod 1=0`. Inverse APIs require modulus at least two, making the ordinary unit/inverse contract explicit.

### Binary exponentiation preserves the remaining product

Write the exponent in binary. Maintain `result * base^remaining ≡ originalBase^originalExponent (mod m)`. An odd remaining exponent contributes one factor of the current base to the result; squaring the base and halving the remaining exponent preserve the invariant.

For `3^13 mod 1000`, the remaining exponents are `13,6,3,1`. The corresponding bases are `3,9,81,561`, and the result after each bit is `3,3,243,323`. The companion skips the unused square after the final bit. For a positive exponent it performs `bitLength-1` squarings and `popcount` accumulator multiplications, rather than claiming exactly one multiplication per exponent bit.

The algorithm uses `O(log exponent)` modular multiplications, with an explicit nonnegative exponent contract and `result=1 mod m` initially. It defines the zero-exponent empty product even when the base is zero. Negative powers are a different inverse operation; the [Python three-argument pow contract](https://docs.python.org/3/library/functions.html#pow) supports some negative exponents when the base is invertible, while this tutorial’s `mod_pow` deliberately keeps that operation separate.

The [authored binary-exponentiation treatment](https://cp-algorithms.com/algebra/binary-exp.html) connects this invariant to matrices and other associative operations. Logarithmically many multiplications are not constant-duration big-integer work: operand bit lengths and the multiplication/reduction algorithms still contribute to runtime.

## Modular division first asks whether the divisor is a unit

An inverse `b^-1 mod m` satisfies `b*b^-1 ≡ 1`. Bézout’s identity proves that it exists exactly when `gcd(b,m)=1`: if the GCD is one, its coefficient supplies the inverse; if the GCD is larger, it divides every linear combination and cannot divide one.

Thus `10/3 mod 7` means `10*5 mod 7=1`, because `3*5 ≡ 1`. Integer quotient division would instead compute `10//3=3` and answer a different question. The [authored inverse treatment](https://cp-algorithms.com/algebra/module-inverse.html) develops both the Euclidean method and prime-modulus shortcuts.

For prime `p` and a nonzero residue `a`, Fermat gives `a^(p-1) ≡ 1`, so `a^(p-2)` is an inverse. Both conditions matter. With composite modulus ten, `3^8 mod 10=1`, but the inverse of three is seven. A modulus being a popular constant does not justify applying a prime theorem without establishing its assumptions.

### A nonunit can still give a solvable equation

Failure of a unique inverse does not mean every division-like congruence is impossible. To solve `b*x ≡ a (mod m)`, let `g=gcd(b,m)`. A solution exists exactly when `g` divides `a`; dividing the entire equation by `g` then gives one class modulo `m/g`.

For `6x ≡ 8 mod 14`, the GCD is two and the reduced equation is `3x ≡ 4 mod 7`, so `x ≡ 6 mod 7`. This describes two residues modulo fourteen, six and thirteen. By contrast, `6x ≡ 7 mod 14` is impossible because its right side is not divisible by two.

```mermaid
block-beta
  columns 8
  h0["x"] x0["0"] x1["1"] x2["2"] x3["3"] x4["4"] x5["5"] x6["6"]
  r0["6x mod 14"] a0["0"] a1["6"] a2["12"] a3["4"] a4["10"] a5["2"] a6["8: solution"]
  h1["x"] x7["7"] x8["8"] x9["9"] x10["10"] x11["11"] x12["12"] x13["13"]
  r1["6x mod 14"] a7["0"] a8["6"] a9["12"] a10["4"] a11["10"] a12["2"] a13["8: solution"]
  style a6 fill:#dbeafe,stroke:#1d4ed8
  style a13 fill:#dbeafe,stroke:#1d4ed8
```

The companion returns a canonical `Congruence(residue,period)` for all solutions, or `None`/`null` for inconsistency. A zero coefficient is handled too: `0*x ≡ 0` permits every integer, while a noncongruent right side permits none. Exceptions are reserved for invalid domains or a requested inverse that does not exist.

```python
from number_models import inverse, mod_divide, linear_congruence, Congruence

assert inverse(3, 10) == 7
assert mod_divide(10, 3, 7) == 1
solution = linear_congruence(8, 6, 14)  # Solve 6*x == 8 modulo 14.
assert solution == Congruence(6, 7)
assert [x for x in range(14) if solution.contains(x)] == [6,13]
assert linear_congruence(7, 6, 14) is None
```

```kotlin
import numberstudy.*
import java.math.BigInteger

fun main() {
    fun b(value: Long) = BigInteger.valueOf(value)
    val certificate = extendedGcd(b(48), b(18))
    check(b(48)*certificate.x + b(18)*certificate.y == b(6))
    check(inverse(b(3), b(10)) == b(7))
    check(linearCongruence(b(8), b(6), b(14)) == Congruence(b(6), b(7)))
}
```

## Generalized CRT merges compatible residue classes

Suppose the current result is `x ≡ r mod M` and the next condition is `x ≡ a mod m`. Write `x=r+Mk`; the new condition becomes `M*k ≡ a-r mod m`. It is solvable exactly when `gcd(M,m)` divides `a-r`.

After division by that GCD, invert the reduced `M` modulo the reduced `m`, solve for `k`, and normalize the combined residue modulo `lcm(M,m)`. The companion repeatedly performs this merge. It accepts negative input residues and positive moduli, treats modulus one as unconstraining, and returns all integers `(0 mod 1)` for the empty system.

For `x ≡ 2 mod 6` and `x ≡ 8 mod 14`, the difference is six and the shared GCD is two. Reducing gives `3k ≡ 3 mod 7`, so `k=1 mod 7` and `x=8 mod 42`. A pair such as `x ≡ 1 mod 2` and `x ≡ 0 mod 4` has no solution because the residues disagree modulo the shared factor two.

```mermaid
flowchart LR
  A["Current: r=2, M=6; next: a=8, m=14"] --> B["g=2; difference=6 is divisible by g"]
  B --> C["3k = 3 modulo 7; k=1 modulo 7"]
  C --> D["x=2+6=8 modulo lcm(6,14)=42"]
```

Pairwise coprime moduli are a useful sufficient condition: every residue system is then compatible, and the final period is their product. For non-coprime inputs, compatibility is conditional and the period is the LCM, not generally the product. The [authored CRT treatment](https://cp-algorithms.com/algebra/chinese-remainder-theorem.html) explains this distinction and reconstruction methods.

```python
from number_models import crt, Congruence

assert crt([(2,3), (3,5), (2,7)]) == Congruence(23,105)
assert crt([(2,6), (8,14)]) == Congruence(8,42)
assert crt([(1,2), (0,4)]) is None
assert crt([(-1,5), (4,5), (99,1)]) == Congruence(4,5)
assert crt([]) == Congruence(0,1)
```

```kotlin
import numberstudy.*
import java.math.BigInteger

fun main() {
    fun b(value: Long) = BigInteger.valueOf(value)
    check(crt(listOf(b(2) to b(3), b(3) to b(5), b(2) to b(7))) == Congruence(b(23),b(105)))
    check(crt(listOf(b(2) to b(6), b(8) to b(14))) == Congruence(b(8),b(42)))
    check(crt(listOf(b(1) to b(2), b(0) to b(4))) == null)
}
```

Exact integer arithmetic also protects the reconstructed period and intermediate products when several individually small moduli combine beyond `Long`. CRT does not recover an arbitrary original integer uniquely without a range assumption; it identifies a residue class, with infinitely many integer members.

## Primality, sieving and factorization answer different questions

A prime is an integer greater than one with no positive divisors other than one and itself. A composite has a factor no larger than its square root, so trial division can stop once `d>n/d`. That comparison avoids overflowing `d*d` in a fixed-width implementation.

Trial division is simple and useful for small inputs, but `O(sqrt(n))` divisor work is exponential in the number of bits of `n`. The [authored primality reference](https://cp-algorithms.com/algebra/primality_tests.html) discusses stronger tests, including Miller–Rabin and its bounded deterministic witness sets.

The companion’s `prime64` uses the first twelve prime bases `2,3,5,7,11,13,17,19,23,29,31,37` over the explicit domain `0<=n<2^64`. This witness set gives a deterministic answer in that domain. The unsigned range is represented by exact integers, so values above signed `Long.MAX_VALUE` are still expressible. Inputs outside that domain are rejected rather than silently claiming the same theorem for arbitrary integers.

Miller–Rabin decomposes `n-1=2^s*d` with odd `d`, then checks powers starting at `a^d mod n` for the strong-prime conditions. A witness can prove compositeness. Passing an arbitrary fixed set of bases does not establish primality outside its proved range; Java `isProbablePrime` has a different probabilistic API contract. Even Fermat’s necessary condition has composite counterexamples, such as `2^560 ≡ 1 mod 561`.

### Sieve all primes in a bounded interval

To find every prime through a nonnegative limit `N`, mark composites beginning at `p²` for each still-unmarked prime `p<=sqrt(N)`. Smaller multiples already have a smaller prime factor. The companion handles limits zero and one directly, then returns primes in increasing order.

The [authored sieve analysis](https://cp-algorithms.com/algebra/sieve-of-eratosthenes.html) gives `O(N log log N)` marking work and `O(N)` storage. The Kotlin implementation uses a wide marking index so advancing the last multiple cannot wrap an `Int`; the array length is checked before allocation. A segmented sieve changes storage by processing blocks and keeping base primes, but it is a different implementation from this full-interval table.

### Factorization supplies the primes needed by a totient

Trial factorization repeatedly removes a candidate divisor, recording its exponent and shrinking the remaining positive integer. Once the candidate exceeds the remaining square root, any remaining value greater than one is prime. For `360`, the factors are `2^3 * 3^2 * 5`.

The API accepts positive inputs, defines the factorization of one as the empty list, and rejects zero and negatives. This prevents the zero-input loop in which dividing zero by two never changes it. The [authored factorization overview](https://cp-algorithms.com/algebra/factorization.html) explains trial division and faster approaches such as Pollard’s rho; a fast primality test alone does not factor the integer.

Euler’s totient counts residues coprime to `n`, with `phi(1)=1`. Removing the multiples of each distinct prime factor gives

`phi(n) = n * product(1-1/p)`.

The companion evaluates the integer-safe update `result -= result/p` once per distinct prime. Totient is multiplicative when its arguments are coprime; for non-coprime inputs that product rule can fail. Euler’s theorem `a^phi(m) ≡ 1 mod m` also requires `gcd(a,m)=1`, as developed in the [authored totient treatment](https://cp-algorithms.com/algebra/phi-function.html).

Multiplication by a unit permutes the invertible residue classes: if `a*u ≡ a*v`, cancellation by the inverse of `a` gives `u ≡ v`. Multiply every member of that finite permutation before and after applying `a`; the two products differ by `a^phi(m)`, and the product of units can itself be cancelled. This proves Euler’s theorem and explains why dropping the unit condition breaks the argument.

```python
from number_models import prime64, sieve, factorize, totient, mod_pow

assert sieve(20) == (2,3,5,7,11,13,17,19)
assert factorize(360) == ((2,3),(3,2),(5,1))
assert totient(36) == 12 and totient(1) == 1
assert mod_pow(2,560,561) == 1 and not prime64(561)
assert prime64(18446744073709551557)
```

## Factorial tables work only while every required inverse exists

For prime `p` and a precomputation limit strictly below `p`, each factorial is nonzero modulo `p`. Compute factorials forward, invert the final factorial once using Fermat, and obtain earlier inverse factorials backward via `invFact[i-1]=invFact[i]*i mod p`.

Then `C(n,r)=fact[n]*invFact[r]*invFact[n-r] mod p`, and ordered selection uses `P(n,r)=fact[n]*invFact[n-r] mod p`. After preprocessing, these use a constant number of modular operations per query. Preprocessing includes table work, one exponentiation and the companion’s bounded-domain primality validation; it is not merely an unexplained collection of three arrays.

The immutable Python table and private Kotlin arrays enforce `0<=limit<p` and a prime modulus verified in the supported 64-bit domain. Queries reject `n` outside the precomputed range. For a valid `n`, an out-of-range selection size returns zero. [The authored binomial treatment](https://cp-algorithms.com/combinatorics/binomial-coefficients.html) distinguishes prime factorial tables, Lucas digits and composite-modulus methods.

For `C(10,3) mod 7`, the exact answer is `120 mod 7=1`. However, `10! mod 7` and `7! mod 7` are both zero, so the factorial-inverse expression has no defined inverse denominator. Replacing that denominator by a power does not repair division by a nonunit.

### Lucas reduces a large query to base-prime digits

Write `n` and `r` in base prime `p`. Lucas gives `C(n,r) ≡ product(C(n_i,r_i)) mod p`; if any digit `r_i>n_i`, the answer is zero. Every digit factorial needed lies below `p`, so a complete table through `p-1` provides valid inverses.

The digit rule comes from `(1+x)^p ≡ 1+x^p mod p`: the intermediate binomial coefficients are divisible by prime `p`. Expanding the base-`p` digits of `n` therefore factors `(1+x)^n` into digit-sized polynomials. Comparing the coefficient of `x^r` yields the product of digit binomials, with a zero contribution when a required digit exceeds the available one.

For `10=1*7+3` and `3=0*7+3`, the two factors are `C(3,3)=1` and `C(1,0)=1`. Their product gives the required answer one, without ever attempting to invert `7!`.

```mermaid
block-beta
  columns 4
  h0["Base-7 digit"] h1["n = 10"] h2["r = 3"] h3["Digit binomial"]
  d0["Units"] n0["3"] r0["3"] c0["C(3,3) = 1"]
  d1["Sevens"] n1["1"] r1["0"] c1["C(1,0) = 1"]
  product["Lucas result: 1 times 1 = 1 modulo 7"]:4
```

The implementation processes digits iteratively and supports exact large `n,r`. It requires a complete digit table; a partial factorial table cannot answer arbitrary Lucas digits. Building that table costs `O(p)` storage and table work, so an enormous prime does not make table-based Lucas inexpensive merely because the number of digits is small.

```python
from number_models import PrimeBinomial

small = PrimeBinomial(6,7)
assert small.choose(6,3) == 6
assert small.lucas(10,3) == 1
assert small.lucas(7,1) == 0
huge = 7**100 + 7**50 + 3
assert small.lucas(huge,1) == 3 and small.lucas(huge,huge) == 1
large_prime = PrimeBinomial(100,1_000_000_007)
assert large_prime.choose(10,3) == 120
```

```kotlin
import numberstudy.*
import java.math.BigInteger

fun main() {
    fun b(value: Long) = BigInteger.valueOf(value)
    val table = PrimeBinomial(6,b(7))
    check(table.lucas(b(10),b(3)) == BigInteger.ONE)
    check(table.lucas(b(7),BigInteger.ONE) == BigInteger.ZERO)
    val huge = b(7).pow(100) + b(7).pow(50) + b(3)
    check(table.lucas(huge,BigInteger.ONE) == b(3))
    check(prime64(BigInteger("18446744073709551557")))
}
```

Composite moduli require additional reasoning. Binomial coefficients modulo prime powers track prime valuations and the remaining invertible parts; coprime prime-power results can then be combined by CRT. This chapter does not disguise a prime-only factorial formula as a composite-modulus implementation; [[combinatorics]] develops the counting perspective further.

## Choose the arithmetic model along with the algorithm

| Need | Implemented starting point | Essential condition or cost |
| --- | --- | --- |
| Common divisors and coefficients | Iterative Euclid / extended Euclid | Nonnegative GCD, exact signed coefficients, explicit zero conventions |
| Large exponent modulo `m` | Binary exponentiation | Nonnegative exponent, positive modulus, bit costs beyond multiplication count |
| Unique modular division | Extended-Euclid inverse | Divisor coprime to modulus; inverse API uses `m>=2` |
| A possibly nonunique modular equation | Linear congruence | Right side divisible by the shared GCD |
| Several residue conditions | Generalized CRT merge | Compatibility modulo shared factors; final period is LCM |
| One candidate primality | Trial division / deterministic 64-bit Miller–Rabin | Numerical range and witness theorem stated |
| Every prime through a limit | Full sieve | Linear interval storage |
| Totient and prime powers | Positive trial factorization | Primality checking and factoring are separate tasks |
| Repeated binomial queries | Prime factorial table / Lucas | Table bounds, prime modulus and complete digit preprocessing |

Popular moduli serve different purposes. `998244353 = 119*2^23+1` supports particular power-of-two transform lengths, while “prime” alone does not give every convolution length. The [AtCoder convolution contract](https://atcoder.github.io/ac-library/production/document_en/convolution.html) requires a prime modulus and a sufficient power of two dividing `modulus-1`; it does not promise arbitrary transform sizes for a popular constant.

For library use, check the operation’s domain rather than inferring it from a familiar name. [Python math](https://docs.python.org/3/library/math.html) documents GCD/LCM and exact binomial helpers, while `BigInteger` separates modular inversion, exponentiation and probabilistic primality. The companions’ independent tests use exact library arithmetic, residue enumeration and Pascal recurrence as references, with no claim that educational trial factorization is a cryptographic key-generation pipeline.

## Roots, practice and cross-topic connections

[Euclid’s Book VII, Proposition 2](https://mathcs.clarku.edu/~djoyce/java/elements/bookVII/propVII2.html) presents the greatest-common-measure problem in a historical formulation. [The Euler Archive’s record](https://scholarlycommons.pacific.edu/euler-works/271/) identifies *Theoremata arithmetica nova methodo demonstrata* with a 1763 publication date. Historical text and archive metadata establish roots; they are not evidence that the old texts contain these exact APIs or modern operation-count analyses.

For a broader mathematical treatment, use Hardy and Wright’s *An Introduction to the Theory of Numbers* alongside the authored algorithm references. [[string-algorithms]] shows why hash arithmetic needs exact reduction and an explicit collision model; [[combinatorics]] connects inverses to counting, and [[dynamic-programming]] uses modular counts without changing the recurrence’s meaning.

Start by checking a Bézout certificate and normalizing negative residues. Then distinguish an absent inverse from an inconsistent linear congruence, merge both compatible and incompatible CRT systems, and factor one before considering zero. Compare a prime-test verdict with a supplied factorization, and explain why a Fermat success is not a proof of primality.

Finally derive factorial-query assumptions and reproduce the base-seven Lucas example. Run `python3 100-foundations/cs-fundamentals/examples/check_number.py` from the vault root for the [complete checks](../examples/check_number.py). They execute all chapter fragments and compare signed identities, exhaustive small residue systems, prime/factor reconstruction, coprime totient counts and binomial/Lucas results with independent references. Native Kotlin exercises the same public arithmetic contracts, including values beyond `Long` and huge Lucas digit sequences.
