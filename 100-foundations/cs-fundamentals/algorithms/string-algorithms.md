---
title: String Algorithms
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - interview
related:
  - "[[arrays-strings]]"
  - "[[string-advanced]]"
  - "[[hash-tables]]"
  - "[[tries]]"
  - "[[dynamic-programming]]"
prerequisites:
  - "[[arrays-strings]]"
  - "[[hash-tables]]"
aliases:
  - Строковые алгоритмы
reading_time: 40
difficulty: 6
---

# String Algorithms

Exact string matching asks where one sequence occurs inside another. The interesting algorithms preserve information after a failed comparison: KMP retains a matched border, the Z-function reuses a known prefix interval, and Rabin–Karp updates a window fingerprint. Their guarantees depend on what counts as a symbol, what an occurrence means, and whether a fingerprint is verified.

Read [[arrays-strings]] for sequence indexing and [[hash-tables]] for hash collisions. Complete [Python](../examples/string_models.py) and [Kotlin](../examples/StringAlgorithms.kt) companions implement naive matching, prefix and Z functions, streaming KMP, verified single/multiple-pattern Rabin–Karp, border enumeration and exact repetition periods. These are executable algorithms with stated contracts rather than pseudocode that silently excludes empty strings or punctuation.

## Define symbols, positions and empty matches first

Let text length be `n` and pattern length be `m`, measured in the algorithm’s chosen tokens. An occurrence at zero-based position `i` means `text[i:i+m] == pattern`. Return every start, including overlapping occurrences: searching `AAA` in `AAAAA` gives `0,1,2`. If `m>n`, the result is empty.

The batch APIs define an empty pattern to match all `n+1` boundaries, including the boundary after the final token. Empty text therefore contains one empty-pattern occurrence at zero. This convention makes the mathematical contract explicit; it does not imply that every library’s all-matches iterator uses identical empty-match rules.

Token choice changes positions. Python `str` indexes Unicode code points, as described by the [official text-sequence documentation](https://docs.python.org/3/library/stdtypes.html#text-sequence-type-str). Kotlin/JVM string indexing exposes UTF-16 `Char` units: see [string indexing](https://kotlinlang.org/docs/strings.html) and the [Char contract](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-char/). In `😀a😀a`, Python reports `a` at code-point offsets `1,3`, while the Kotlin companion reports UTF-16 offsets `2,5`.

Neither unit is necessarily a user-perceived character. An emoji sequence or a letter plus combining mark may span several code points; [Unicode text segmentation](https://www.unicode.org/reports/tr29/) defines grapheme-cluster boundaries. Raw `é` and `e` followed by a combining acute accent are different token sequences even when they look alike. [Unicode normalization](https://www.unicode.org/reports/tr15/) supplies canonical forms when an application requires that equivalence.

Normalization, case folding or tokenization can change lengths and offsets. If the application must highlight the original text, retain a mapping from transformed tokens to source positions. A byte-stream decoder must also retain incomplete encoded characters between chunks; the KMP matcher accepts already decoded strings and does not substitute for that decoder.

## Naive matching is a useful independent reference

The direct method checks the pattern from the beginning at every legal start. It needs no preprocessing and provides a clear correctness oracle for small inputs. Its worst-case work is `O((n-m+1)m)` when `m<=n`, plus output; empty patterns require boundary output instead of character comparisons.

Repeated prefixes expose its weakness. For text `AAAAAB` and pattern `AAAB`, starts zero and one each perform three successful comparisons and one failed comparison; start two performs four successes. The total is **twelve**, because failed equality tests count too.

That count does not establish a universal runtime ratio. An input with early mismatches, a short pattern, a vectorized library search or a different memory representation can behave differently. Use the naive implementation as a baseline and oracle, then explain precisely which repeated comparisons an optimized method avoids.

## A prefix function records all fallback borders

A **border** of a sequence is a proper prefix that is also a suffix. The prefix function `pi[i]` gives the longest such border of `s[0:i+1]`. “Proper” excludes the entire prefix itself, while length zero represents the empty border.

For `AABAAAB`, the values are `0,1,0,1,2,2,3`. At index five, the prefix is `AABAAA`: its longest border is `AA`, not `A` or `AAA`. This concrete comparison resolves the tempting but inconsistent trace that can arise from guessing rather than checking both ends.

```mermaid
block-beta
  columns 8
  h["Index"] i0["0"] i1["1"] i2["2"] i3["3"] i4["4"] i5["5"] i6["6"]
  chars["Token"] a0["A"] a1["A"] a2["B"] a3["A"] a4["A"] a5["A"] a6["B"]
  prefix["pi"] p0["0"] p1["1"] p2["0"] p3["1"] p4["2"] p5["2"] p6["3"]
  zrow["Z"] z0["7"] z1["1"] z2["0"] z3["2"] z4["3"] z5["1"] z6["0"]
  style p5 fill:#dbeafe,stroke:#1d4ed8
```

To extend the previous prefix, begin with `j=pi[i-1]`. If `s[i] != s[j]`, the next possible border length is `pi[j-1]`, because a shorter surviving prefix must also be a border of the already matched prefix. Repeating these links visits only structurally valid candidates. Once the next token matches, extend by one.

Decrementing `j` by one is not equivalent. In `ababaa`, that approach can invent length three, although prefix `aba` differs from suffix `baa`; the real longest border has length one. The [authored prefix-function treatment](https://cp-algorithms.com/string/prefix-function.html) develops this fallback recurrence and its applications.

The running candidate length increases by at most one per outer iteration, and each fallback decreases it. Therefore total decreases are bounded by total increases, so preprocessing takes `O(m)` time despite the nested loop. This is an aggregate argument; it does not say that every individual text token is compared at most twice.

```python
from string_models import prefix_function, naive_search, kmp_search

assert prefix_function('AABAAAB') == (0,1,0,1,2,2,3)
assert prefix_function('ababaa')[-1] == 1
slow = naive_search('AAAAAB', 'AAAB')
fast = kmp_search('AAAAAB', 'AAAB')
assert slow.positions == fast.positions == (2,)
assert (slow.comparisons, fast.comparisons) == (12, 8)
```

## KMP preserves a matched suffix while advancing the text

Before consuming the next text token, keep `j` equal to the length of the pattern prefix matching a suffix of the consumed text. On mismatch, follow pattern border links while reconsidering the **same** text token. The text position never moves backward; only the candidate pattern length changes, because each border link preserves exactly the suffix information that can still support a match ending at this same position, while discarded candidates cannot become valid merely by restarting their comparisons.

For `AAAB`, suppose three `A` tokens have matched and the next text token is another `A`. The expected `B` fails, so `j` falls from three to `pi[2]=2`. The same text `A` then matches pattern position two, restoring `j=3` without restarting the text scan.

```mermaid
flowchart LR
  X["Next text token: A; text index stays 3"] --> F["j=3 expects B: mismatch"]
  F -->|"j = pi[2] = 2"| B["j=2 expects A: match"]
  B --> N["j becomes 3; consume token and advance text"]
```

When `j=m`, report the occurrence ending at the current token, then set `j=pi[m-1]`. Retaining that final border allows overlaps. Resetting unconditionally to zero would miss starts one and two when matching `AAA` in `AAAAA`.

The companion counts only search-phase token equality tests in its comparison metric; prefix preprocessing is separate. Each consumed token can raise the candidate length once, while fallback comparisons consume accumulated increases, giving aggregate `O(n)` search work. The total algorithm is `O(n+m+z)` including `z` returned starts, with `O(m)` matcher state beyond output.

A real streaming API keeps the pattern table, current matched length and absolute consumed-token offset across calls. It need not retain the full text. The companion’s streaming matcher requires a nonempty pattern; its batch wrapper handles the empty-pattern boundary contract separately. Empty chunks consume nothing and produce no duplicate boundary results.

```python
from string_models import KMPMatcher

matcher = KMPMatcher('ababa')
hits = matcher.feed('ab') + matcher.feed('') + matcher.feed('abab') + matcher.feed('aba')
assert hits == (0,2,4)
assert matcher.offset == 9
```

```kotlin
import stringstudy.*

fun main() {
    val matcher = KmpMatcher("ababa")
    val hits = matcher.feed("ab") + matcher.feed("") + matcher.feed("abab") + matcher.feed("aba")
    check(hits == listOf(0L, 2L, 4L) && matcher.offset == 9L)
    check(kmpSearch("\uD83D\uDE00a\uD83D\uDE00a", "a").positions == listOf(2, 5))
}
```

Kotlin’s stream offsets and counters use checked `Long` increments; ordinary batch positions are valid `Int` string indices. The matcher can span a UTF-16 surrogate pair split between string chunks because its token contract is code units. This does not make a half-surrogate a complete Unicode character.

[Princeton’s KMP source](https://algs4.cs.princeton.edu/53substring/KMP.java.html) demonstrates a DFA formulation. Its string constructor uses an alphabet bound of 256, which is not a general Unicode indexing contract. The border-table companion here uses token equality without that alphabet-sized transition table. Both implement KMP ideas, but their storage, alphabet and first-versus-all occurrence APIs differ.

## The Z-function reuses a known prefix interval

`Z[i]` is the longest common prefix of the full sequence and its suffix beginning at `i`. The companion chooses `Z[0]=n` for nonempty input and returns an empty array for empty input. Other references choose zero at index zero; this is a convention, not a theorem that one value is inherently invalid.

Maintain a half-open interval `[left,right)` that matches the sequence prefix and reaches furthest right among processed positions. If `i<right`, reuse `Z[i-left]`, capped at `right-i`. That cap matters: known equality inside the box says nothing about tokens beyond its right boundary.

After the reused part, compare further tokens and extend the right boundary if possible. Every successful comparison beyond existing knowledge advances the rightmost boundary, which can advance only `n` times; each iteration adds only constant failed/boundary work. The [authored Z-function proof](https://cp-algorithms.com/string/z-function.html) gives the resulting `O(n)` bound.

```mermaid
block-beta
  columns 3
  full["Sequence: A A B X A A B"]:3
  box["Known box [4,7): A A B"]:3
  query["i=5; i-left=1"] reused["Z[1]=1; right-i=2"] answer["Reuse 1; next comparison fails; Z[5]=1"]
```

To search a pattern, compute Z on `pattern + separator + text`, then inspect positions in the text portion. No ordinary character is universally absent: `#`, `$` and NUL can all occur in valid input. Python therefore inserts a fresh object token between code-point lists; Kotlin converts UTF-16 units to nonnegative integers and inserts `-1`.

At a text start, `Z>=m` means a full pattern match. The tagged separator prevents an accidental boundary continuation from corrupting the intended construction. Direct streaming KMP avoids concatenation altogether, while the combined Z approach retains `O(n+m)` sequence and Z storage.

```python
from string_models import z_function, z_search

assert z_function('AABAAAB') == (7,1,0,2,3,1,0)
assert z_function('') == ()
assert z_search('#\0$#', '#') == (0,3)
assert z_search('AAAAA', 'AAA') == (0,1,2)
assert z_search('ab', '') == (0,1,2)
```

## Rabin–Karp treats equal hashes as candidates

Encode each token as a positive integer and use the polynomial

`H(s) = sum(code(s[j]) * base^(m-1-j)) mod modulus`.

The companions use token ordinal plus one. Python’s ordinal refers to a code point; Kotlin’s refers to a UTF-16 unit. Corresponding ASCII/BMP sequences therefore share this hash convention, while supplementary-character strings need not have the same token sequence or hash across the two languages.

If `power = base^(m-1) mod modulus`, shifting a nonempty window removes its leading contribution, multiplies the remaining polynomial by the base and adds the incoming token:

`next = ((old - outgoing*power)*base + incoming) mod modulus`.

For base 31 and the stated encoding, `H(CAT)=67479`. Removing encoded `C=68` leaves `2131`; multiplying by 31 and adding encoded `S=84` gives `H(ATS)=66145`. These numbers come from the actual encoding rather than invented illustrative fingerprints.

```mermaid
flowchart LR
  H["CAT: hash 67479"] -->|"subtract 68 times 31 squared"| R["Remainder 2131"]
  R -->|"multiply by 31; add S=84"| N["ATS: hash 66145"]
```

A modulus after multiplication does not retroactively prevent machine overflow. The Kotlin companion uses `BigInteger`, and Python uses arbitrary-precision integers, so custom large bases and moduli retain exact arithmetic. Both require integer `0<base<modulus`, with `modulus>=2`. Canonical nonnegative modulo also avoids language-specific negative remainder surprises.

A prime modulus can support useful randomized analyses, but a fixed prime does not eliminate collisions or by itself define their probability. With fixed base and modulus, a particular pair either collides or does not. Two hash values reduce risk only under an appropriate model; they do not prove equality, independence or a universal `1/modulus²` failure rate.

One precise random-base argument illustrates the missing assumptions. Fix two different equal-length token sequences before choosing a base, choose a prime modulus larger than every encoded token, and sample the base uniformly from the nonzero field elements. Their hash difference is a nonzero polynomial of degree at most `m-1`; over a field it has at most `m-1` roots, so the single-pair collision probability is at most `(m-1)/(modulus-1)`. That statement depends on the fixed inputs, sampling rule and field assumptions, rather than promising the same risk for adaptive adversarial input or for any two hard-coded hash functions.

The exact companion verifies every equal-hash window token by token. It is deterministic and correct even under deliberately terrible parameters. For base one and modulus two, `ab` and `ba` collide, yet searching `ab` in `aba` still returns only position zero.

[Princeton’s Rabin–Karp implementation](https://algs4.cs.princeton.edu/53substring/RabinKarp.java.html) distinguishes character-verified search from a probabilistic hash-only alternative and uses a randomized prime choice. Our fixed-parameter all-occurrences API has a different runtime contract. The [authored hashing reference](https://cp-algorithms.com/string/string-hashing.html) motivates collision accounting; its probability heuristics are not substituted for explicit verification here.

### Verification work includes genuine repeated matches

Rolling hashes use a constant number of modular operations per window after initialization. If `C` windows pass the hash test, direct verification can add `O(Cm)` token comparisons. This is quadratic in the worst case even **without false collisions**: a text of 100 `a` tokens and a pattern of 50 `a` tokens has 51 genuine matches, each requiring 50 verification comparisons.

Expected near-linear claims need a stated random model, a false-candidate bound and accounting for true-match verification. The familiar “Rabin–Karp is linear on average” slogan omits these obligations. Returning every occurrence makes dense genuine matches especially relevant, while first-match APIs stop earlier and solve a different output task.

For multiple patterns, group distinct patterns by both length and hash. Each distinct length gets its own rolling-window scan; equal hashes select a bucket whose members are then verified. Duplicate input patterns are one result-map key, so repeated copies do not append duplicate hits.

```python
from string_models import polynomial_hash, rabin_karp, multi_rabin_karp

assert polynomial_hash('CAT') == 67479
assert polynomial_hash('ATS') == 66145
assert polynomial_hash('ab', 1, 2) == polynomial_hash('ba', 1, 2)
result = rabin_karp('aba', 'ab', 1, 2)
assert result.positions == (0,) and result.candidates == 2
assert multi_rabin_karp('aaa', ['a','a','aa',''], 1, 2) == {
    'a': (0,1,2), 'aa': (0,1), '': (0,1,2,3)
}
assert rabin_karp('a'*100, 'a'*50).comparisons == 2550
```

```kotlin
import stringstudy.*
import java.math.BigInteger

fun main() {
    val result = rabinKarp("aba", "ab", BigInteger.ONE, BigInteger.TWO)
    check(result.positions == listOf(0) && result.candidates == 2L)
    check(multiRabinKarp("aaa", listOf("a", "a", "aa", ""))["aa"] == listOf(0, 1))
    check(rabinKarp("a".repeat(100), "a".repeat(50)).comparisons == 2550L)
}
```

With `L` distinct pattern lengths, one pass per length is roughly `O(Ln)` window work, plus preprocessing, bucket checks, verification and output. It is not automatically one pass for arbitrary mixed lengths. Calling a rolling update constant-time means a constant number of arithmetic operations for fixed parameters; if the modulus grows with the input, the operands grow too, so the bit-operation cost must be included rather than treating every arbitrary-precision multiplication as one fixed-duration machine instruction.

## Borders connect matching to exact repetition

For nonempty text, following `pi[n-1]`, then `pi[j-1]`, enumerates its proper borders from longest to shortest. The companion reverses that chain for increasing output. In `aaaa`, proper border lengths are `1,2,3`.

The candidate `p=n-pi[n-1]` is a period in the overlap sense: symbols separated by `p` agree wherever both positions exist. To represent the **entire string as exact repetitions of one shorter block**, also require `n%p==0`. For `ababa`, the candidate is two, but a length-two block cannot tile five tokens; the companion’s exact repetition period is therefore five.

```python
from string_models import borders, repetition_period

assert borders('aaaa') == (1,2,3)
assert repetition_period('ababab') == 2
assert repetition_period('ababa') == 5
assert repetition_period('') == 0  # Explicit empty-input convention.
```

This distinction matters when solving “repeated substring” tasks. A longest happy prefix is a border question; it does not require divisibility. Counting distinct substrings or finding longest palindromes needs further structure, and computing one Z array does not automatically solve every substring problem in linear time.

## Choose an algorithm with its actual output costs

| Task | Starting point | Work and state beyond the input |
| --- | --- | --- |
| Small exact reference | Naive comparison | Worst-case `O(nm+z)` work; constant scan state plus output |
| One pattern, all starts | KMP | `O(n+m+z)` work; `O(m)` matcher state plus output |
| Prefix similarity at every position | Z-function | Linear token work and linear Z storage |
| Batch matching through combined Z | Tagged pattern/separator/text | `O(n+m+z)` work and `O(n+m)` auxiliary storage |
| One verified hashed pattern | Rabin–Karp | Modular scan plus up to `O(Cm)` verification and output |
| Many distinct lengths | Bucketed Rabin–Karp or an automaton | Account for length scans, transition representation and reported matches |

The verified rolling scan itself uses constant arithmetic state once a window is initialized. The published Python/Kotlin helpers copy the first window, so their actual peak temporary storage includes `O(m)` tokens, in addition to returned positions and arbitrary-precision integer sizes. Streaming KMP emits a list per chunk; output storage scales with that chunk’s reported starts.

For many patterns of varying lengths, [[string-advanced]] develops Aho–Corasick, suffix arrays and related structures; [[tries]] provides the prefix-tree prerequisite. Automaton bounds depend on transition representation and total pattern length, and every method still pays for the matches it reports. Boyer–Moore’s skipping behavior belongs to a separate family with variant-dependent worst cases, rather than a blanket promise that every text is searched sublinearly.

## Practice through adversarial examples and independent checks

Derive prefix and Z arrays by direct comparison for `AABAAAB`. Then use `ababaa` to explain why decrementing a fallback length can invent a border. Trace the same text token through multiple KMP fallbacks and verify overlapping matches across every chunk boundary.

Search strings containing `#`, `$` and NUL. Compare empty-pattern boundaries with a pattern longer than the text, then check the documented code-point versus UTF-16 offsets for supplementary characters. Decide whether raw equality, normalization, case folding or grapheme tokens match the application before interpreting the offsets.

Force collisions with base one and modulus two. Compare each rolling hash with a directly evaluated polynomial, verify every returned start, and repeat with many genuine matches to measure verification work. For multiple patterns, add duplicates, mixed lengths and empty patterns; for periods, test both divisible and incomplete repetitions.

Run `python3 100-foundations/cs-fundamentals/examples/check_string.py` from the vault root for the [complete checks](../examples/check_string.py). They execute the chapter fragments and native Kotlin mains, exhaustive direct-match/prefix/Z references, all chunk partitions for an overlapping example, forced collisions and values beyond `Long`. These checks validate exact token algorithms; they do not implement a Unicode segmenter, byte decoder, production search engine or all advanced string structures.

For foundations, study Cormen, Leiserson, Rivest and Stein’s *Introduction to Algorithms* and Gusfield’s *Algorithms on Strings, Trees, and Sequences*. Records identify [Knuth, Morris and Pratt’s 1977 paper](https://api.crossref.org/works/10.1137/0206024), [Karp and Rabin’s 1987 paper](https://api.crossref.org/works/10.1147/rd.312.0249), [Boyer and Moore’s 1977 paper](https://api.crossref.org/works/10.1145/359842.359859), and [Aho and Corasick’s 1975 paper](https://api.crossref.org/works/10.1145/360825.360855). Those records establish author/title/print-date identity, not full-paper reading. Continue with [[string-advanced]] or [[dynamic-programming]] for edit distance and subsequence problems.
