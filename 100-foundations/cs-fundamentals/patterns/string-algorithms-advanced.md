---
title: Advanced String Patterns
created: 2026-02-08
modified: 2026-11-01
type: deep-dive
status: published
difficulty: advanced
confidence: high
cs-foundations:
  - pattern-matching
  - finite-automata
  - suffix-structures
  - hash-functions
  - amortized-analysis
prerequisites:
  - "[[arrays-strings]]"
  - "[[hash-tables]]"
  - "[[tries]]"
related:
  - "[[string-algorithms]]"
  - "[[string-advanced]]"
  - "[[two-pointers-pattern]]"
  - "[[sliding-window-pattern]]"
aliases:
  - Продвинутые строковые алгоритмы
reading_time: 70
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
  - interview
---

# String Algorithms Advanced

Searching a text becomes easier when earlier comparisons leave useful evidence. A border records a prefix that already matches a suffix; a Z-box records a verified copy of the beginning; a rolling fingerprint records a window’s polynomial value. The important step is deciding which evidence remains valid after the next token arrives, because a plausible shortcut can otherwise skip real matches or report positions outside the text.

This chapter develops the original eight families: prefix functions, KMP, Z-functions, Rabin–Karp, Aho–Corasick, suffix arrays, LCP and Manacher. Read [[string-algorithms]] for the basic matching contract and [[string-advanced]] for frozen dictionary indexes, radix suffix construction and direct odd/even radii. Here the transitions explain why the comparison-sort and transformed-string variants work, while counterexamples show when another representation is needed.

Complete [Python pattern extensions](../examples/string_pattern_models.py) and [Kotlin extensions](../examples/StringPatterns.kt) accompany the explanations. They reuse the checked [matching companions](../examples/string_models.py) and [index companions](../examples/string_index_models.py); the native equivalents are [StringAlgorithms.kt](../examples/StringAlgorithms.kt) and [StringIndexes.kt](../examples/StringIndexes.kt). These shared implementations keep related chapters on the same empty-match and output conventions.

## Decide what a position measures

For a text of length `n` and a pattern of length `m`, an occurrence starts at `i` when `text[i:i+m]` equals the pattern. All-match APIs include overlapping starts: `AAA` occurs at `0,1,2` in `AAAAA`. An empty pattern matches all `n+1` boundaries, while a nonempty pattern longer than the text has no occurrence.

Python strings are [sequences of Unicode code points](https://docs.python.org/3/library/stdtypes.html#text-sequence-type-str). Kotlin/JVM [Char values](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-char/) and [String indexes](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/String.html) use UTF-16 units. Searching for `a` in `😀a😀a` therefore returns `1,3` in these Python examples and `2,5` in the Kotlin examples. Both results follow their declared coordinate system.

Neither coordinate system necessarily identifies a visible character. [Unicode UAX #29](https://www.unicode.org/reports/tr29/) defines extended grapheme clusters; canonical normalization is another operation, exposed by [unicodedata.normalize](https://docs.python.org/3/library/unicodedata.html). The same current documentation describes `iter_graphemes`, added in Python 3.15, whose items carry source boundaries. Examples here run on Python 3.14 and operate on code points; applications using that newer API must select the corresponding runtime.

If a search transforms text, preserve the route back to source positions. Normalizing a decomposed accent can change token counts, and case folding can expand one code point into several, so a highlight offset in transformed text cannot simply be applied to the original string. A code-unit palindrome can even end inside a surrogate pair; human-facing palindrome analysis should tokenize into code points or grapheme clusters before applying the equality algorithm.

```mermaid
flowchart LR
  A["Original text and source offsets"] --> B["Choose bytes, UTF-16 units, code points or graphemes"]
  B --> C["Optional normalization or folding with an offset map"]
  C --> D["Run exact token matching"]
  D --> E["Map reported spans back to the source"]
```

## A border lets KMP continue after a mismatch

The prefix value `pi[i]` is the length of the longest proper prefix of `s[0:i+1]` that is also its suffix. “Proper” excludes the entire prefix itself. For `abcabc`, the values are `[0,0,0,1,2,3]`; for `aabaaab`, they are `[0,1,0,1,2,2,3]`.

Suppose `j` tokens currently match and the next token disagrees. A shorter candidate must be a border of that matched prefix, so follow `j = pi[j-1]` until a candidate can extend or `j` reaches zero. Trying an arbitrary smaller length would forget the very equality that justifies reusing previous work.

The bound `pi[i+1] <= pi[i]+1` explains the amortization. An extension increases the retained length by one, while every fallback decreases it; across the scan, the total downward movement is bounded by earlier upward movement. A mismatch does not restart the text cursor.

```python
from string_models import prefix_function, kmp_search, KMPMatcher

assert prefix_function('abcabc') == (0, 0, 0, 1, 2, 3)
assert prefix_function('aabaaab') == (0, 1, 0, 1, 2, 2, 3)
assert kmp_search('abacabacaba', 'aba').positions == (0, 4, 8)
matcher = KMPMatcher('aba')
assert matcher.feed('ab') + matcher.feed('') + matcher.feed('aba') == (0, 2)
```

For `ABCDABD`, a mismatch after `ABCDAB` preserves its border `AB`. The next comparison continues after those two already matched tokens. After it reports a complete match, KMP follows the final border so that overlaps remain discoverable; resetting the retained length to zero would miss occurrences of `AAA` in `AAAAA`.

### Concatenation needs a separator outside both inputs

An alternative computes the prefix function of `pattern + separator + text`. A separator absent from both inputs prevents the prefix value in the text portion from extending beyond `m`; a value equal to `m` then marks a complete occurrence. The [authored prefix-function derivation](https://cp-algorithms.com/string/prefix-function.html) states that separator requirement explicitly.

A literal `#` is insufficient for arbitrary input. With text `a` and pattern `#a`, the unsafe construction can report `-1`; with text `aa#a` and pattern `a`, it can miss the final occurrence even though the pattern contains no hash character. A private object token solves that issue in Python because no string code point can equal it.

```python
from string_models import prefix_function

def kmp_concatenated(text, pattern):
    if not isinstance(text, str) or not isinstance(pattern, str):
        raise ValueError('string text and pattern required')
    if not pattern:
        return tuple(range(len(text) + 1))
    combined = list(pattern) + [object()] + list(text)
    pi = prefix_function(combined)
    m = len(pattern)
    return tuple(i - m - m for i in range(m + 1, len(combined)) if pi[i] == m)

assert kmp_concatenated('a', '#a') == ()
assert kmp_concatenated('aa#a', 'a') == (0, 1, 3)
assert kmp_concatenated('abc', '') == (0, 1, 2, 3)
```

The Kotlin extension uses integer token `-1` between nonnegative UTF-16 unit values. Concatenation stores `O(n+m)` tokens and prefix values; streaming KMP retains `O(m)` pattern state, while separately allocated output grows with the number of reported starts. Calling both variants “constant memory” or assigning the concatenated implementation the streaming bound would conceal their different representations.

```mermaid
flowchart LR
  A["Matched prefix length j"] --> B["Next token disagrees"]
  B --> C["Follow pi[j-1], a proven shorter border"]
  C --> D["Extend a matching border or reach zero"]
  D --> E["After a full match, retain its border for overlaps"]
```

## A Z-box reuses a verified prefix interval

`Z[i]` measures how many tokens from position `i` agree with the beginning. This companion sets `Z[0]=n`; zero is another common convention, provided formulas use it consistently. For `aabaabc`, the array is `[7,1,0,3,1,0,0]`: the suffix at position three begins `aab`, then its `c` disagrees with the prefix’s next `a`.

Maintain a half-open box `[left,right)` known to equal a prefix. Inside the box, initialize `Z[i]` with `min(right-i, Z[i-left])`. A copied match wholly inside the box is already settled; a match reaching the boundary can extend by direct comparison. Each successful extension beyond the known frontier moves `right` forward, which bounds total new comparisons because the scan never moves that frontier backward.

```python
from string_models import z_search

def z_function(s):
    n=len(s);z=[0]*n
    if n:z[0]=n
    left=right=0
    for i in range(1,n):
        if i<right:z[i]=min(right-i,z[i-left])
        while i+z[i]<n and s[z[i]]==s[i+z[i]]:z[i]+=1
        if i+z[i]>right:left,right=i,i+z[i]
    return tuple(z)

assert z_function('aabaabc') == (7, 1, 0, 3, 1, 0, 0)
assert z_search('aa#a', 'a') == (0, 1, 3)
assert z_search('abacabacaba', 'aba') == (0, 4, 8)
```

The [Z-function derivation](https://cp-algorithms.com/string/z-function.html) uses this exclusive right boundary. Mixing its code test `i < right` with an explanation that calls `right` inclusive introduces an off-by-one error into the proof, even when a memorized implementation happens to work. KMP retains suffix evidence; Z retains a prefix-aligned interval. Both avoid repeated comparisons, but their state variables express different equalities.

```mermaid
flowchart LR
  A["Known prefix copy [left,right)"] --> B["i lies inside the box"]
  B --> C["Seed min(right-i, Z[i-left])"]
  C --> D["Compare only beyond the reusable bound"]
  D --> E["Extend right when new equality is established"]
```

## Fingerprints filter candidates; verification establishes equality

For token value `v(c)`, use a polynomial `h = v(c0)b^(m-1) + ... + v(c[m-1])`, reduced modulo `q`. Removing the oldest token and appending the next gives

`next = ((current - old*b^(m-1))*b + fresh) mod q`.

The companions encode tokens as their numeric value plus one. The base need not be prime for this recurrence to be correct; collision behaviour depends on the parameter distribution and input model. A fixed polynomial fingerprint is not a cryptographic digest.

[Princeton’s Rabin–Karp source](https://algs4.cs.princeton.edu/53substring/RabinKarp.java.html) verifies a candidate character by character before accepting a first occurrence. For an all-occurrence search, let `H` be the number of equal-hash candidate windows. Verification costs up to `O(mH)` in addition to fingerprint updates, and genuine occurrences contribute to `H` just as collisions do.

In an all-`a` text, every width-`m` window is a real match, so direct verification performs exactly `m(n-m+1)` equality tests. Randomizing the fingerprint cannot remove those true candidates. KMP can still scan the same input in linear work because it reuses equality between overlapping occurrences.

![Counted equality tests for verified rolling hashes and KMP](../figures/string-pattern-verification-cost.png)

The figure counts comparisons in the actual companions for a synthetic text of 128 `a` tokens. It measures algorithm work, with preprocessing outside the plotted scan count; it does not measure elapsed time or establish a production throughput ranking.

### Prefix fingerprints support random substring queries

Precompute `h[i+1]=(h[i]*b+v(text[i])) mod q` and powers `p[k]=b^k mod q`. The half-open substring fingerprint is `(h[r]-h[l]*p[r-l]) mod q`. This takes a constant number of modular operations after linear preprocessing, while the arrays themselves occupy linear storage.

```python
from string_pattern_models import PrefixHashes
from string_models import rabin_karp, polynomial_hash

index = PrefixHashes('ababa')
assert index.substring_hash(0, 3) == polynomial_hash('aba')
assert index.equal_ranges(0, 3, 2, 5)
collision = PrefixHashes('abba', base=1, modulus=2)
assert collision.substring_hash(0, 2) == collision.substring_hash(2, 4)
assert not collision.equal_ranges(0, 2, 2, 4)
assert rabin_karp('xAb', 'Ab').positions == (1,)
assert rabin_karp('aaaa', 'aa').comparisons == 6
```

The collision is deliberate: `ab` and `ba` share the chosen fingerprint but are unequal. `equal_ranges` first checks length and fingerprint, then verifies tokens; equality therefore remains exact while its worst-case verification is linear in range length. Python integers and Kotlin `BigInteger` prevent accidental fixed-width overflow, but arithmetic costs depend on operand bit length when the modulus grows.

Under an independent uniform-hash idealization, `k` items have about `k(k-1)/(2q)` colliding pairs and collision probability approximately `1-exp(-k(k-1)/(2q))`. With `k=100,000` and `q=10^9`, those quantities are about five pairs and 99.3 percent. Double hashing can reduce random collisions under an appropriate independence model; it does not make a universal fixed-input error probability or eliminate exact verification cost.

```mermaid
flowchart LR
  A["Window fingerprint differs"] --> B["Skip token verification"]
  C["Window fingerprint equals target"] --> D["Check actual tokens"]
  D --> E["Report only equal sequences"]
  D --> F["Reject a collision"]
```

## Aho–Corasick retains dictionary-prefix state

When many fixed patterns must be scanned against incoming texts, build a trie and failure links for the dictionary. After consuming a text prefix, the current state denotes its longest suffix that is also a dictionary prefix. A failure transition changes that retained context without consuming another text token.

For `he`, `she`, `his`, `hers`, text `ushers` reports `she` at one, `he` at two and `hers` at two. At state `she`, the failure context `he` supplies an additional output and a route to `her` when `r` arrives. A local terminal flag alone would miss suffix-pattern matches.

The [authored Aho–Corasick treatment](https://cp-algorithms.com/string/aho_corasick.html) explains output links. Store each pattern ID at its own terminal state and follow exit links to other terminal failure ancestors; each reported terminal then pays for the reporting traversal. Copying every inherited output list can greatly increase retained state, and rerunning that append-based build can duplicate reports.

The shared companion freezes its dictionary at construction. Its compressed alphabet has size `sigma` and its trie has `S` states, so dense transition completion pays `O(M+S*sigma)` work after alphabet preparation, where `M` is total pattern length. Reporting takes `O(n+z)` expected scan work under its map-lookup model, and storing `z` results costs `O(z)` output space.

```python
from string_index_models import AhoCorasick

patterns = ['he', 'she', 'his', 'hers', 'he', '']
index = AhoCorasick(patterns)
matcher = index.matcher()
reports = matcher.feed('us') + matcher.feed('') + matcher.feed('hers')
assert {(m.pattern_id, m.start, m.end) for m in reports if patterns[m.pattern_id]} == {
    (1, 1, 4), (0, 2, 4), (4, 2, 4), (3, 2, 6)}
assert sum(m.pattern_id == 5 for m in reports) == 7
assert reports == index.search('ushers') == index.search('ushers')
assert sum(map(len, index.outputs)) == len(patterns)
```

Duplicate dictionary entries retain distinct IDs, empty patterns match boundaries, and each matcher owns its streaming state. These choices are useful for labelled rules; a dictionary keyed by pattern text may instead deliberately coalesce duplicates. [The official Rust aho-corasick documentation](https://docs.rs/aho-corasick/latest/aho_corasick/) also distinguishes overlapping, leftmost-first and leftmost-longest semantics, so select the report policy before assuming which matches an application receives.

```mermaid
flowchart LR
  A["Consume e at state sh"] --> B["State she reports she"]
  B -.->|"failure"| C["State he also reports he"]
  C -->|"r"| D["State her"]
  D -->|"s"| E["State hers reports hers"]
```

## Suffix order turns a fixed text into an index

A suffix array stores starting positions in lexicographic suffix order. For `banana`, it is `[5,3,1,0,4,2]`; with a least sentinel appended as `banana$`, it becomes `[6,5,3,1,0,4,2]`. A literal sentinel must actually satisfy its ordering and uniqueness assumptions. The comparison-doubling implementation avoids that input restriction by ranking missing second blocks below real ones.

When ranks already order prefixes of length `k`, their pairs `(rank[i], rank[i+k])` order length-`2k` prefixes because the first differing half determines the new order. Comparison sorting costs `O(n log n)` per round and there are `O(log n)` rounds, yielding `O(n log² n)`. Stable counting/radix passes reduce each round to linear work, as explained in the [suffix-array derivation](https://cp-algorithms.com/string/suffix-array.html) and implemented separately in [[string-advanced]].

```python
from string_pattern_models import ComparisonSuffixIndex, comparison_suffix_array

index = ComparisonSuffixIndex('banana')
assert comparison_suffix_array('banana$') == (6, 5, 3, 1, 0, 4, 2)
assert index.sa == (5, 3, 1, 0, 4, 2)
assert index.lcp == (0, 1, 3, 0, 0, 2)
assert index.interval('ana') == (1, 3)
assert index.find_all('ana') == (3, 1)
assert index.find_all('ana', text_order=True) == (1, 3)
assert index.find_any('ana') == 3
assert index.distinct_count() == 15 and index.longest_repeated() == 'ana'
assert ComparisonSuffixIndex('').longest_repeated() == ''
```

All suffixes starting with a given pattern form a contiguous rank interval. Two binary searches locate its half-open bounds, and each ordinary comparison inspects up to `m` tokens, so returning `z` matches costs `O(m log(n+1)+z)` work. Sorting matches into text order adds `O(z log(z+1))`, and an arbitrary suffix hit does not establish the earliest text occurrence.

### Kasai transfers a lower bound between neighbouring suffixes

Set `LCP[0]=0` and let `LCP[r]` compare suffixes at ranks `r-1` and `r`. Removing the first token of two suffixes sharing `h` tokens leaves tails sharing `h-1`; the new suffix’s lexicographic neighbour preserves that lower bound even if those two tails are no longer adjacent. Kasai scans text starts and extends from the reusable height rather than comparing each adjacent pair from zero.

The height decreases at most once per text step and increases only during successful extensions, so total comparison work is linear. This proof assumes a valid suffix order, so the companion constructs and owns that order instead of accepting an arbitrary caller array under an unexplained linear-time promise. Merely storing LCP values does not implement faster pattern search; LCP-accelerated binary search needs additional query machinery.

A suffix beginning at `SA[r]` contributes `n-SA[r]` candidate prefixes. Its first `LCP[r]` prefixes already occurred earlier in suffix order and are therefore duplicates, so `n(n+1)/2-sum(LCP)` counts the distinct nonempty substrings. The maximum LCP gives a longest repeated substring, with overlaps allowed. Native accumulation widens each term before summation; for 65,537 repeated `a` units, an `Int` sum would overflow even though the correct distinct count is only 65,537.

```mermaid
block-beta
  columns 4
  h0["Rank"] h1["Start"] h2["Suffix"] h3["LCP previous"]
  a0["0"] a1["5"] a2["a"] a3["0"]
  b0["1"] b1["3"] b2["ana"] b3["1"]
  c0["2"] c1["1"] c2["anana"] c3["3"]
  d0["3"] d1["0"] d2["banana"] d3["0"]
  e0["4"] e1["4"] e2["na"] e3["0"]
  f0["5"] f1["2"] f2["nana"] f3["2"]
```

## Manacher compresses palindrome occurrences around centres

A palindrome equals its reversal under the chosen token equality. Inserting separators converts even and odd centres into one representation: `abba` becomes `#a#b#b#a#`. The radius is the number of transformed positions reached on either side of the centre, and its value also gives the corresponding original palindrome length.

Maintain the centre and right boundary of the furthest-reaching known palindrome. A mirrored radius supplies a reusable lower bound inside that boundary, but clip it at the boundary before expanding; symmetry alone does not establish equality in previously unexamined text. As with Z, successful extensions advance a frontier, so all radii take linear aggregate work.

```python
def transformed_radii(text):
    if not isinstance(text, str):
        raise ValueError('string required')
    # Both compared positions have the same parity. Literal # is allowed in text.
    tokens = ['#']
    for c in text:
        tokens.extend((c, '#'))
    radii = [0] * len(tokens)
    centre = right = 0
    for i in range(len(tokens)):
        if i < right:
            radii[i] = min(right - i, radii[2 * centre - i])
        while (i - radii[i] - 1 >= 0 and i + radii[i] + 1 < len(tokens)
               and tokens[i - radii[i] - 1] == tokens[i + radii[i] + 1]):
            radii[i] += 1
        if i + radii[i] > right:
            centre, right = i, i + radii[i]
    return tuple(radii)

from string_pattern_models import longest_palindrome, count_palindromes

assert transformed_radii('') == (0,)
assert longest_palindrome('babad') == 'bab'
assert longest_palindrome('cbbd') == 'bb'
assert count_palindromes('aaa') == 6
assert longest_palindrome('#a#') == '#a#'
assert count_palindromes('##') == 3
```

Unlike a concatenated matching separator, the explicit-bounds Manacher separator may occur in the input. Every compared pair has the same transformed parity: separators compare with separators, and original tokens compare with original tokens. This parity argument explains why `#a#` is valid rather than merely hoping a punctuation choice never occurs.

For transformed centre `c` and radius `r`, the original start is `(c-r)//2`, and the length is `r`. Centre `c` contributes `(r+1)//2` nonempty palindrome occurrences. Radii therefore support longest-span and count queries in linear work, although an all-`a` string has `n(n+1)/2` actual palindrome occurrences and materializing their spans takes quadratic output.

The [Manacher derivation](https://cp-algorithms.com/string/manacher.html) also presents direct odd/even radii, implemented in the shared index companion. Neither representation is the only linear-time palindrome structure; a palindromic tree answers different questions about distinct palindromes and online extension.

```mermaid
flowchart LR
  A["Mirror radius inside known palindrome"] --> B["Clip at the known right boundary"]
  B --> C["Expand by actual equality tests"]
  C --> D["Update furthest-reaching centre"]
  D --> E["Radii encode occurrences without listing every span"]
```

## Turn the query contract into a practical choice

| Workload | Useful representation | Cost that must remain visible |
| --- | --- | --- |
| One pattern, streaming text | KMP borders | Pattern state plus emitted matches |
| Prefix equality across a sequence | Z-box | Whole processed sequence and Z array |
| Many equal-length fingerprint candidates | Verified Rabin–Karp | Every candidate verification, including true matches |
| Random substring fingerprints | Prefix hashes | Linear arrays; equality still needs verification |
| Fixed dictionary, arriving texts | Aho–Corasick | Alphabet representation, match semantics and output |
| Fixed text, many later queries | Suffix array and LCP | Builder variant, pattern comparisons and result order |
| Longest/count of palindrome occurrences | Manacher radii | Token choice and compressed versus materialized output |

There is no universal pattern-count threshold at which Aho–Corasick becomes mandatory. Pattern lengths, text reuse, output density, alphabet size, allocation overhead and an existing library’s optimized search all affect the decision. [Princeton’s search overview](https://algs4.cs.princeton.edu/53substring/) and [suffix-array implementation](https://algs4.cs.princeton.edu/63suffix/SuffixArray.java.html) expose concrete algorithms and contracts; they do not replace a measurement on the application’s workload.

Grid word search adds a different constraint. On a two-cell board `a,b`, a walk can spell `aba` only by revisiting the first cell; a no-reuse word-search task must reject it. Use trie-guided [[dfs-bfs-patterns]] with path-local visited state. A failure automaton over a linear token stream does not enforce board adjacency or cell ownership.

Similarly, plain exact matching does not interpret `?` as a wildcard or decide semantic similarity. An anchored wildcard method needs separate candidate verification and a cost analysis. In [[400-ai-ml/02-core-skills/retrieval-and-rag-foundations]], these indexes can support exact terminology detection or source-span lookup, while semantic retrieval uses a different representation and relevance objective.

```mermaid
flowchart TB
  Q["What remains fixed?"] -->|"Pattern"| K["KMP or Z for exact equality"]
  Q -->|"Dictionary"| A["Aho with explicit report semantics"]
  Q -->|"Text"| S["Suffix index for later pattern queries"]
  P["Palindrome occurrence queries"] --> M["Manacher radii and span/count formulas"]
```

## Practice by proving a boundary case

```python
from string_pattern_models import repeated_substring_pattern, ComparisonSuffixIndex, longest_palindrome
from string_models import kmp_search

assert kmp_search('banana', 'ana').positions[0] == 1
assert repeated_substring_pattern('abab')
assert not repeated_substring_pattern('ababa')
assert not repeated_substring_pattern('')
assert ComparisonSuffixIndex('aaaa').longest_repeated() == 'aaa'
assert ComparisonSuffixIndex('banana').distinct_count() == 15
assert longest_palindrome('abba') == 'abba'
```

A nonempty string repeats a shorter block exactly when some positive shift `i<n` divides `n` and satisfies `i+Z[i]=n`. A long border alone is insufficient: `ababa` has border `aba` but is not an exact repetition of a shorter block. For duplicate substrings, decide whether overlaps count before reusing the maximum-LCP formula.

| Exercise | Derive or check |
| --- | --- |
| [First occurrence](https://leetcode.com/problems/find-the-index-of-the-first-occurrence-in-a-string/) | Empty needle, first text position and KMP fallback |
| [Longest palindrome](https://leetcode.com/problems/longest-palindromic-substring/) | Even centre, ties and token units |
| [Repeated substring pattern](https://leetcode.com/problems/repeated-substring-pattern/) | Divisibility as well as a border |
| [Shortest palindrome](https://leetcode.com/problems/shortest-palindrome/) | Reversed text and a genuinely safe matching separator |
| [Repeated string match](https://leetcode.com/problems/repeated-string-match/) | Repetition bounds before choosing a matcher |
| [Longest duplicate substring](https://leetcode.com/problems/longest-duplicate-substring/) | Overlap policy, LCP and actual builder cost |
| [Distinct echo substrings](https://leetcode.com/problems/distinct-echo-substrings/) | Fingerprint candidates versus exact distinctness |
| [Word search II](https://leetcode.com/problems/word-search-ii/) | Trie prefixes plus grid-path constraints |
| [Palindromic substrings](https://leetcode.com/problems/palindromic-substrings/) | Occurrence count rather than distinct strings |
| [Longest happy prefix](https://leetcode.com/problems/longest-happy-prefix/) | Proper borders rather than the entire string |

## A complete native companion

The native program below retains comparison doubling and Kasai together with substring fingerprints, transformed radii and practice wrappers. Its imports use the shared native matching and frozen-dictionary implementations; compile it with both linked companions. Positions remain UTF-16 units, and `BigInteger` modular arithmetic has its actual bit cost.

```kotlin
package stringpatternstudy

import java.math.BigInteger
import stringstudy.prefixFunction
import stringstudy.zFunction
import stringstudy.kmpSearch
import stringstudy.rabinKarp
import stringindexstudy.AhoCorasick

private fun prefixTokens(s: IntArray): IntArray {
    val pi = IntArray(s.size)
    for (i in 1 until s.size) {
        var j = pi[i - 1]
        while (j > 0 && s[i] != s[j]) j = pi[j - 1]
        if (s[i] == s[j]) j++
        pi[i] = j
    }
    return pi
}

fun kmpConcatenated(text: String, pattern: String): List<Int> {
    if (pattern.isEmpty()) return (0..text.length).toList()
    val size = Math.addExact(Math.addExact(pattern.length, 1), text.length)
    val tokens = IntArray(size) { i ->
        when {
            i < pattern.length -> pattern[i].code
            i == pattern.length -> -1
            else -> text[i - pattern.length - 1].code
        }
    }
    val pi = prefixTokens(tokens)
    return (pattern.length + 1 until size).filter { pi[it] == pattern.length }
        .map { it - pattern.length - pattern.length }
}

class PrefixHashes(
    private val text: String,
    private val base: BigInteger = BigInteger.valueOf(31),
    private val modulus: BigInteger = BigInteger.valueOf(1_000_000_007)
) {
    private val hashes: Array<BigInteger>
    private val powers: Array<BigInteger>
    init {
        require(modulus >= BigInteger.TWO && base > BigInteger.ZERO && base < modulus)
        val size = Math.addExact(text.length, 1)
        hashes = Array(size) { BigInteger.ZERO }
        powers = Array(size) { BigInteger.ONE }
        for (i in text.indices) {
            hashes[i + 1] = (hashes[i] * base + BigInteger.valueOf(text[i].code.toLong() + 1)).mod(modulus)
            powers[i + 1] = (powers[i] * base).mod(modulus)
        }
    }
    private fun range(start: Int, end: Int) { require(start >= 0 && start <= end && end <= text.length) }
    fun substringHash(start: Int, end: Int): BigInteger {
        range(start, end)
        return (hashes[end] - hashes[start] * powers[end - start]).mod(modulus)
    }
    fun equalRanges(a: Int, b: Int, c: Int, d: Int): Boolean {
        range(a, b); range(c, d)
        if (b - a != d - c || substringHash(a, b) != substringHash(c, d)) return false
        for (i in 0 until b - a) if (text[a + i] != text[c + i]) return false
        return true
    }
}

private fun comparisonSuffixArray(text: String): IntArray {
    val n = text.length
    var sa = (0 until n).toList()
    var rank = IntArray(n) { text[it].code }
    var width = 1
    while (width < n) {
        fun second(i: Int) = if (i < n - width) rank[i + width] else -1
        val order = Comparator<Int> { a, b ->
            val first = rank[a].compareTo(rank[b])
            if (first != 0) first else second(a).compareTo(second(b))
        }
        sa = sa.sortedWith(order)
        val fresh = IntArray(n)
        for (r in 1 until n) fresh[sa[r]] = fresh[sa[r - 1]] + if (order.compare(sa[r - 1], sa[r]) != 0) 1 else 0
        rank = fresh
        if (rank[sa.last()] == n - 1) break
        width = Math.multiplyExact(width, 2)
    }
    return sa.toIntArray()
}

class ComparisonSuffixIndex(private val text: String) {
    private val sa = comparisonSuffixArray(text)
    private val lcp = IntArray(text.length)
    val suffixes: IntArray get() = sa.copyOf()
    val prefixes: IntArray get() = lcp.copyOf()
    init {
        val rank = IntArray(text.length)
        for (r in sa.indices) rank[sa[r]] = r
        var height = 0
        for (i in text.indices) {
            if (rank[i] == 0) { height = 0; continue }
            val j = sa[rank[i] - 1]
            while (height < text.length - maxOf(i, j) && text[i + height] == text[j + height]) height++
            lcp[rank[i]] = height
            if (height > 0) height--
        }
    }
    fun interval(pattern: String): Pair<Int, Int> {
        fun compare(start: Int): Int {
            for (j in pattern.indices) {
                if (j == text.length - start) return -1
                val c = text[start + j].compareTo(pattern[j])
                if (c != 0) return c
            }
            return 0
        }
        fun bound(upper: Boolean): Int {
            var lo = 0; var hi = sa.size
            while (lo < hi) {
                val mid = lo + (hi - lo) / 2
                val c = compare(sa[mid])
                if (c < 0 || upper && c == 0) lo = mid + 1 else hi = mid
            }
            return lo
        }
        return bound(false) to bound(true)
    }
    fun findAll(pattern: String, textOrder: Boolean = false): List<Int> {
        if (pattern.isEmpty()) return (0..text.length).toList()
        val (lo, hi) = interval(pattern)
        val result = (lo until hi).map { sa[it] }
        return if (textOrder) result.sorted() else result
    }
    fun findAny(pattern: String): Int {
        if (pattern.isEmpty()) return 0
        val (lo, hi) = interval(pattern)
        return if (lo < hi) sa[lo] else -1
    }
    fun distinctCount(): Long = text.length.toLong() * (text.length.toLong() + 1) / 2 - lcp.sumOf { it.toLong() }
    fun longestRepeated(): String {
        val r = lcp.indices.maxByOrNull { lcp[it] } ?: return ""
        return text.substring(sa[r], sa[r] + lcp[r])
    }
}

fun transformedRadii(text: String): IntArray {
    val n = Math.addExact(Math.multiplyExact(text.length, 2), 1)
    val tokens = CharArray(n) { i -> if (i % 2 == 0) '#' else text[i / 2] }
    val radii = IntArray(n)
    var centre = 0; var right = 0
    for (i in 0 until n) {
        if (i < right) radii[i] = minOf(right - i, radii[(2L * centre - i).toInt()])
        while (i - radii[i] - 1 >= 0 && radii[i] < n - i - 1 && tokens[i - radii[i] - 1] == tokens[i + radii[i] + 1]) radii[i]++
        if (i + radii[i] > right) { centre = i; right = i + radii[i] }
    }
    return radii
}
fun longestPalindrome(text: String): String {
    val radii = transformedRadii(text)
    val centre = radii.indices.maxByOrNull { radii[it] }!!
    val start = (centre - radii[centre]) / 2
    return text.substring(start, start + radii[centre])
}
fun countPalindromes(text: String): Long = transformedRadii(text).sumOf { (it.toLong() + 1) / 2 }
fun repeatedSubstringPattern(text: String): Boolean {
    val z = zFunction(text)
    return (1 until text.length).any { text.length % it == 0 && z[it] == text.length - it }
}
fun strStr(text: String, pattern: String): Int {
    if (pattern.isEmpty()) return 0
    val pi = prefixFunction(pattern); var j = 0
    for (i in text.indices) {
        while (j > 0 && text[i] != pattern[j]) j = pi[j - 1]
        if (text[i] == pattern[j]) j++
        if (j == pattern.length) return i - j + 1
    }
    return -1
}
fun longestPalindromeSubstring(text: String) = longestPalindrome(text)
fun longestDupSubstring(text: String) = ComparisonSuffixIndex(text).longestRepeated()
fun countDistinctSubstrings(text: String) = ComparisonSuffixIndex(text).distinctCount()

fun main() {
    check(kmpConcatenated("aa#a", "a") == listOf(0, 1, 3))
    check(kmpConcatenated("a", "#a").isEmpty())
    check(kmpSearch("aaaa", "aa").positions == listOf(0, 1, 2))
    check(rabinKarp("xAb", "Ab").positions == listOf(1))
    val h = PrefixHashes("abba", BigInteger.ONE, BigInteger.TWO)
    check(h.substringHash(0, 2) == h.substringHash(2, 4) && !h.equalRanges(0, 2, 2, 4))
    val index = ComparisonSuffixIndex("banana")
    check(index.suffixes.toList() == listOf(5, 3, 1, 0, 4, 2))
    check(index.prefixes.toList() == listOf(0, 1, 3, 0, 0, 2))
    check(index.findAll("ana", true) == listOf(1, 3))
    check(ComparisonSuffixIndex("").longestRepeated() == "")
    check(countPalindromes("aaa") == 6L && longestPalindrome("cbbd") == "bb")
    check(strStr("banana", "ana") == 1 && repeatedSubstringPattern("abab"))
    check(AhoCorasick(listOf("he", "she")).search("she").size == 2)
    println("12 Kotlin string-pattern main assertions passed")
}
```

## Check the invariant before memorizing the name

> [!question]- Why must the concatenated KMP separator be absent from both inputs?
> It caps a text-side prefix value at the pattern length. A repeated separator can extend that match across the boundary, corrupting the occurrence formula. A private object or an out-of-alphabet integer restores the proof.

> [!question]- Why can the explicit-bounds Manacher separator appear in the input?
> Its compared positions always have the same parity. That is a different invariant from the concatenated matcher’s boundary barrier.

> [!question]- Why can verified rolling hashes be slow without a single false collision?
> Every genuine all-occurrence candidate is also verified. Repeated text can produce `n-m+1` complete comparisons of length `m`.

> [!question]- Why is a suffix-array hit insufficient for a first-occurrence task?
> Suffix order is lexicographic order, not text order. Find the interval and minimize its starts, or use a first-match scanner.

> [!question]- Which parts of Aho–Corasick are shared between independent streams?
> The frozen dictionary index is shared. Each stream owns its current state and consumed-token offset; output IDs and empty-boundary rules belong to the API contract.

## Roots and further study

[Dan Gusfield’s 1997 book](https://api.crossref.org/works/10.1017/CBO9780511574931), *Algorithms on Strings, Trees and Sequences*, develops the surrounding theory. [Maxime Crochemore and Wojciech Rytter’s *Jewels of Stringology*](https://api.crossref.org/works/10.1142/4838) was published in 2002. Those records establish bibliography; the derivations and executable variants in this chapter are identified separately. [Cormen’s author page](https://www.cs.dartmouth.edu/~thc/) provides the CLRS book and errata route; its third edition’s string-matching chapter supplies another route into automata, KMP and hashing.

The original supplementary navigation remains useful for comparison: [USACO’s searching guide](https://usaco.guide/adv/string-search), [community hashing notes](https://codeforces.com/blog/entry/100027), [Brilliant’s KMP exposition](https://brilliant.org/wiki/knuth-morris-pratt-algorithm/), [suffix-array background](https://en.wikipedia.org/wiki/Suffix_array) and [a Manacher walkthrough](https://www.geeksforgeeks.org/manachers-algorithm-linear-time-longest-palindromic-substring-part-1/). Follow the primary implementation and proof links when assessing a specific guarantee.

Continue to [[code-explained-advanced]] for implementation analysis, [[competitive/competitive-programming-overview]] for contest application, or [[patterns/patterns-overview]] to compare this family with other patterns. [[two-pointers-pattern]] supplies direct palindrome checks, [[sliding-window-pattern]] explains fingerprint window movement, and [[tries]] supplies the dictionary-prefix representation.
