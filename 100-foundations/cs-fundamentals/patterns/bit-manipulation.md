---
title: "Bit Manipulation Pattern"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - binary-representation
  - bitwise-operations
  - xor-properties
  - bitmask-subsets
  - twos-complement
prerequisites:
  - "[[big-o-complexity]]"
  - "[[arrays-strings]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[dp-patterns]]"
reading_time: 45
---

# Bit Manipulation Pattern

A bit pattern can encode an integer, a collection of flags or a subset of positions. The same AND operation then answers different questions: intersect flags, select a field or test whether a position belongs to a set. The technique becomes useful when the representation and the requested answer agree. It does not automatically turn a scan, a large integer or an exponentially large result into constant work. A small representation can describe a large computation.

Start with [[arrays-strings]] and [[big-o-complexity]]. This chapter develops binary place values, fixed-width signed words and useful identities before applying them to singleton recovery, population counts, subset enumeration and travelling-salesman dynamic programming. [[dp-patterns]] explains why the last application needs a state invariant rather than just a clever mask.

## Define the word before manipulating its bits

Bit position 0 has place value 1; position i has value `2^i`. Write the most significant displayed bit on the left, even though indices increase from the right. Thus `1101₂ = 8+4+1 = 13` has set positions 3, 2 and 0. For a fixed unsigned width w, the all-ones mask is `M=2^w−1`, and the stored word of integer x is its residue `x mod 2^w`, equivalently `x & M`.

A signed two's-complement word uses the same w bits. Decode unsigned value u as u when its sign bit is 0, or as `u−2^w` when that bit is 1. In eight bits, unsigned 255 and signed −1 describe the same all-ones pattern. Negation is complement plus 1 modulo `2^w`; the most negative signed value has no positive counterpart in the same signed type. Its negated bit pattern therefore equals itself under wrapping arithmetic.

| Operation | Per-bit result | Example with 5=`0101`, 3=`0011` |
|---|---|---|
| AND | 1 only when both bits are 1 |`0101 & 0011 = 0001` |
| OR | 1 when either bit is 1 |`0101 OR 0011 = 0111` |
| XOR | 1 when the bits differ |`0101 XOR 0011 = 0110` |
| Complement |Flip every bit in the declared word |Four-bit complement of`0101` is`1010` |

At the full word level, AND intersects sets of enabled positions, OR takes their union and XOR keeps positions present in exactly one operand. XOR is associative and commutative, has identity 0 and satisfies `a XOR a=0`. It tracks parity rather than a frequency count or a list of which values occurred.

### The languages do not share every integer rule

Kotlin [integer bit operations](https://kotlinlang.org/docs/numbers.html) use `and`, `or`, `xor`, `inv()`, `shl`, `shr` and `ushr` on `Int` or `Long`. Java uses `&`, `|`, `^`, `~`, `<<`, `>>` and `>>>`. Python uses the Java-style spellings except that it has no `>>>`; its `and` and `or` are logical operand-selecting operators, not integer field operations.

Python's [integer model](https://docs.python.org/3/library/stdtypes.html) has arbitrary precision and behaves as if negative operands had infinitely many sign bits. Consequently `~5 == -6`; an eight-bit complement is `(~5) & 255 == 250`. Also `(-1).bit_count()==1` counts the absolute value's binary ones, whereas a declared 32-bit representation of −1 has 32 ones. A Python loop that repeatedly clears the lowest bit of an unmasked negative integer need not terminate: −1 becomes −2, then −4, and so on.

```python
from bit_pattern_models import word, signed, popcount, logical_right
assert word(-1,8)==255 and signed(255,8)==-1
assert (~5)&255==250
assert (-1).bit_count()==1 and popcount(-1,32)==32
assert logical_right(-8,1,32)==2147483644
assert (0b1010 and 0b0110)==0b0110  # Selects the second truthy operand.
assert (0b1010 & 0b0110)==0b0010
assert -3 >> 1 == -2
```

Arithmetic right shift copies the sign bit and rounds a negative quotient downward: −3 shifted right once is −2. Java/Kotlin signed integer division instead truncates toward zero, so −3/2 is −1 there. Python integer floor division agrees with its right shift. Left shift on a fixed-width word discards high bits; it equals multiplication by a power of two only modulo the word width when overflow occurs. A shift is not an interchangeable signed division or an automatically faster substitute for multiplication.

Java's [shift rules](https://docs.oracle.com/javase/specs/jls/se25/html/jls-15.html) and Kotlin's [`Int.shl`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-int/shl.html) use only the low five bits of the distance for 32-bit operands. The corresponding 64-bit rule uses six. Thus `1 shl 32` equals 1 because the effective distance is 0, while `1 shl 31` produces the sign-bit pattern. These are different effects: distance masking versus a result that no longer represents the intended positive value. In particular, `(1 shl 32)-1` is 0, not an all-ones mask. Python has no such distance masking and rejects negative shift counts.

Kotlin's [`ushr`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-int/ushr.html) fills high positions with zeros, but still returns an `Int` and still masks its distance. Shifting −1 by 32 using the raw operation therefore leaves −1. The safe helper below deliberately defines a mathematical shift by the whole width as 0 and rejects distances outside 0..32. Bit positions accept only 0..31, so an accidental position 32 cannot silently target position 0.

Precedence also belongs to the language contract. Java `n & 1 == 0` attempts an integer AND with a Boolean comparison and fails to compile; write `(n & 1)==0`. Kotlin has no integer `&` spelling, and its [named infix calls](https://kotlinlang.org/docs/functions.html) bind differently: `n and 1 == 0` compiles as the desired comparison. Python [bitwise operations bind above comparisons](https://docs.python.org/3/reference/expressions.html), so `n & 1 == 0` also works. Explicit parentheses make the intended grouping easier to review across languages.

## Masks select fields and expose useful arithmetic

For a valid position p, `1<<p` selects one bit. Read it with `(word>>p)&1`, set it with OR, clear it with AND-complement and toggle it with XOR. Setting or clearing twice is idempotent; toggling twice restores the original word. The Kotlin examples target the JVM, including the exact-cost BigInteger type used later. The core program retains all these operations, plus evenness, power-of-two detection, low-bit isolation and population counting. Its diagnostic examples include the sign bit rather than testing only small positive values.

```kotlin
object BitOps {
    private fun position(pos:Int) {require(pos in 0..31){"bit position outside Int word"}}
    fun isEven(n:Int):Boolean=(n and 1)==0
    fun isPowerOfTwo(n:Int):Boolean=n>0&&(n and(n-1))==0
    fun lowestSetBit(n:Int):Int=n and -n
    fun clearLowestSetBit(n:Int):Int=n and(n-1)
    fun countSetBits(n:Int):Int {
        var value=n;var count=0
        while(value!=0){value=value and(value-1);count++}
        return count
    }
    fun getBit(n:Int,pos:Int):Int {position(pos);return(n ushr pos)and 1}
    fun setBit(n:Int,pos:Int):Int {position(pos);return n or(1 shl pos)}
    fun clearBit(n:Int,pos:Int):Int {position(pos);return n and(1 shl pos).inv()}
    fun toggleBit(n:Int,pos:Int):Int {position(pos);return n xor(1 shl pos)}
    fun fullMask(bits:Int):Int {require(bits in 0..32);return if(bits==32)-1 else(1 shl bits)-1}
    fun logicalRight(n:Int,bits:Int):Int {require(bits in 0..32);return if(bits==32)0 else n ushr bits}
}
fun main() {
    check(BitOps.isEven(-8)&&!BitOps.isEven(-3))
    check(BitOps.countSetBits(-1)==32)
    check(BitOps.lowestSetBit(12)==4&&BitOps.clearLowestSetBit(12)==8)
    check(BitOps.fullMask(32)==-1&&BitOps.logicalRight(-1,32)==0)
    check((1 shl 32)==1&&((1 shl 32)-1)==0)
    check(6 and 1==0) // Kotlin infix parsing; parentheses remain clearer.
}
```

Here `fullMask(k)` means the lowest k positions of the fixed 32-bit container, so both k=0 and k=32 are meaningful. By contrast, the Python reference's `word(x,width)` declares a positive word width and returns its unsigned residue; `signed` explicitly decodes that residue. This keeps signed interpretation separate from the mask's set of positions. Complete reusable implementations and checks live in [the Kotlin module](../examples/BitPatternAlgorithms.kt) and [the Python reference](../examples/bit_pattern_models.py).

### Clearing and isolating the lowest one

For positive unsigned word u, subtracting 1 clears its lowest set bit and changes all lower zero bits to ones. AND with the original keeps the higher positions and removes that one bit. With u=12, `1100 & 1011 = 1000`: the isolated difference is 4. Negation uses the same borrow boundary, so `u & -u` isolates that lowest one instead of removing it. Both operations return0 when u is 0 under the fixed-word interpretation.

```mermaid
flowchart TB
  a[Original word 1100: decimal 12] --> b[Subtract one: 1011]
  a --> c[AND original with decremented word]
  b --> c
  c --> d[1000: decimal 8, lowest one cleared]
  a --> e[AND original with its negation]
  e --> f[0100: decimal 4, lowest one isolated]
```

A positive integer is a power of two exactly when it has one set bit, giving `n>0 && (n & (n-1))==0`. The positivity guard excludes0 and the signed minimum, which also has a single one in its fixed-width representation but is negative. Isolating the sign bit of `Int.MIN_VALUE` returns a negative `Int` mask; test a masked result for nonzero, not for positivity.

Brian Kernighan's population-count loop repeatedly applies the clearing identity. For13, the unsigned states are `1101→1100→1000→0000`, exactly three iterations. At width w it takes `O(popcount(u))` fixed-word operations, at mostw. With a fixed 32-bit type, both that loop and a 32-step scan have constant asymptotic bounds; counting fewer iterations does not prove which is faster on a particular machine. Java's [Integer API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/Integer.html) specifies population count and reversal results, not a universal guarantee of one hardware instruction on every runtime.

The low-bit identities also explain [[fenwick-tree]] navigation. They select or remove a place-value contribution; the surrounding data structure supplies the prefix-sum invariant. The bit expression alone does not establish that larger algorithm's correctness.

## XOR recovers values only under a frequency promise

### One singleton among pairs

For `[2,3,2,4,4]`, a running XOR has unsigned small-value states `0→2→1→3→7→3`. Regrouping equal values cancels the two 2s and two 4s, leaving 3. The intermediate state 1 need not be an input value. Initialize the accumulator once before the loop; resetting it inside the loop discards the earlier parity information.

The guarantee is about the input multiset: exactly one value occurs once and every other value occurs twice. Without it, `[1,2,3]` XORs to 0 even though 0 never occurred. A fold is therefore not a multiplicity validator. Validating arbitrary frequencies usually needs additional storage or a separately chosen sorting approach. The array-based reference validates signed32 element types/ranges without copying the array, preserving constant auxiliary word storage for the promised problem.

### One singleton among triples

Count each bit column modulo 3. Two state words, `ones` and `twos`, encode residues 1 and 2 independently for every position. For an incoming bit 1, the states `(ones,twos)` cycle `(0,0)→(1,0)→(0,1)→(0,0)`; input 0 leaves the state unchanged. The update computes the new `ones` first and then uses that **new value** to compute `twos`. Replacing both with simultaneous formulas that use old values changes the machine.

```mermaid
stateDiagram-v2
  direction LR
  [*] --> zero
  state "Residue 0: ones 0, twos 0" as zero
  state "Residue 1: ones 1, twos 0" as one
  state "Residue 2: ones 0, twos 1" as two
  zero --> one: input 1
  one --> two: input 1
  two --> zero: input 1
  zero --> zero: input 0
  one --> one: input 0
  two --> two: input 0
```

For the original `[2,2,3,2]`, the two-bit states after each input are `(10,00)`, `(00,10)`, `(01,00)`, `(11,00)`. The bit of value 2 appears in all four inputs, so its final count is 1 modulo 3, not 0. Both final one-bits remain and the answer is 3. The invariant `ones & twos == 0` holds after every update. Python masks the state words to 32 bits and explicitly decodes the final signed value; Kotlin's `Int` operations already use that finite width.

### Two distinct singletons among pairs

XOR all entries to obtain `a XOR b`. Distinct singletons imply a nonzero result, so choose one differing bit with `diff & -diff`. Both copies of any repeated value enter the same partition and cancel; the two singletons enter different partitions. The example `[1,2,1,3,2,5]` has diff 6 and distinguishing mask 2, producing 3 and 5. If the two singletons are 0 and `Int.MIN_VALUE`, the distinguishing mask is negative as a signed `Int`; the partition predicate must still be `(value and bit)!=0`.

```kotlin
import bitpatterns.singleNumber
import bitpatterns.singleNumber2
import bitpatterns.singleNumber3
import bitpatterns.subsets
fun main() {
    check(singleNumber(intArrayOf(2,3,2,4,4))==3)
    check(singleNumber2(intArrayOf(2,2,3,2))==3)
    check(singleNumber3(intArrayOf(1,2,1,3,2,5)).contentEquals(intArrayOf(3,5)))
    check(singleNumber3(intArrayOf(Int.MIN_VALUE,0,7,7)).contentEquals(intArrayOf(Int.MIN_VALUE,0)))
    check(subsets(intArrayOf(10,20),4)==listOf(emptyList(),listOf(10),listOf(20),listOf(10,20)))
}
```

These singleton functions scan N values in `O(N)` fixed-word time and use constant auxiliary word storage. The two-singleton result is sorted to define its output order. An empty array is rejected; a valid singleton may itself be 0 or negative. A zero distinguishing XOR detects some invalid two-singleton inputs, but a nonzero XOR is not a complete validation of that promise either.

### A missing value and an inclusive XOR prefix

For distinct input elements from 0..N with one missing, XOR the array with every index 0..N. Starting with N and folding `index XOR value ` cancels the shared values without a potentially overflowing triangular sum in a fixed-width type. Range checks do not detect duplicate inputs, so distinctness remains part of the contract.

For a separate useful identity, the XOR of 0..n depends on `n mod 4`: the results are `n,1,n+1,0` for residues 0, 1, 2, 3. Each complete group of four consecutive integers beginning at a multiple of four cancels, leaving the final partial group. This is constant many integer operations; arbitrary-precision operands still have bit-length costs.

```python
from bit_pattern_models import single_number, missing_number, xor_through
assert single_number([1,2,3])==0  # Counterexample to treating XOR as validation.
assert missing_number([3,0,1])==2
assert missing_number([])==0
assert [xor_through(n) for n in range(8)]==[0,1,3,0,4,1,7,0]
```

## Subsets are compact states, not small outputs

Fix one mapping: bit0 means the first item A, bit 1 means B and bit2 means C. The displayed string reads the other way around, so `001` is `{A}`, `010` is `{B}` and `100` is `{C}`. Enumerating masks 0..7 visits all eight positional subsets. The diagram shows single-position additions in the subset lattice; its arrows are not a claim that every adjacent integer mask differs in only one bit.

```mermaid
flowchart TB
  z[000: empty] --> a[001: A]
  z --> b[010: B]
  z --> c[100: C]
  a --> ab[011: A B]
  a --> ac[101: A C]
  b --> ab
  b --> bc[110: B C]
  c --> ac
  c --> bc
  ab --> all[111: A B C]
  ac --> all
  bc --> all
```

A mask iterator has `2^n` outputs, and can retain one current mask when n fits a machine word. Materializing every subset as a list is different: under the word-sized-mask model, the simple implementation probes n positions for each mask, takes `O(n2^n)` time and returns `n2^(n−1)` member references for n≥1, plus the `2^n` list objects. The empty input has one empty subset. Equal values at different input positions still produce distinct positional choices, even when two returned value lists look equal.

The Kotlin `subsets` function checks its mask range and compares a widened count with the explicit `maxSubsets` budget **before** constructing the `Int` result range. It does not promise that a large caller-supplied budget will fit the heap. The Python reference applies the same output-count policy without assuming a 32-bit mask. [[backtracking]] describes another way to traverse the choices; storing all results still has the same output-size lower bound.

### Submasks, including the empty set

To enumerate only subsets of a given mask, start at that mask and repeatedly compute `(sub-1)&mask`. Subtracting1 moves to the next smaller candidate pattern, and AND removes positions outside the allowed set. Stop explicitly after emitting 0; continuing from 0 would produce the original mask again and cycle.

```python
def submasks(mask):
    if type(mask) is not int or mask<0:
        raise ValueError("nonnegative set mask required")
    sub=mask
    while True:
        yield sub
        if sub==0:
            return
        sub=(sub-1)&mask

assert list(submasks(5))==[5,4,1,0]
assert list(submasks(0))==[0]
assert sum(len(list(submasks(mask))) for mask in range(32))==3**5
```

A mask with k enabled positions has `2^k` submasks including 0. Across all n-bit masks, every position has three possibilities: absent from the outer mask, present only in the outer mask, or present in both masks. The total pair count is exactly `3^n`; excluding the zero submask reduces it to `3^n−2^n`. The authored [submask derivation](https://cp-algorithms.com/algebra/all-submasks.html) gives both the update and this counting argument. A DP transition that scans all submasks can therefore cost more than a plain `2^n` state loop.

## Counting and reversing bits have different invariants

For all population counts 0..n, remove the last bit of i to get `dp[i]=dp[i>>1]+(i&1)`. Since `i>>1<i` for positive i, increasing iteration order has already computed the dependency. With n=5, the result is `[0,1,1,2,1,2]`. The Java program checks `n+1` in widened arithmetic before allocating and accepts a caller-selected output-entry budget.

```java
public final class ChapterCountingBits {
    private ChapterCountingBits() {}
    public static int[] countBits(int n,int maxEntries) {
        if(n<0||maxEntries<0||(long)n+1>maxEntries)
            throw new IllegalArgumentException("output exceeds entry budget or invalid size");
        int[] result=new int[n+1];
        for(int i=1;i<=n;i++)result[i]=result[i>>>1]+(i&1);
        return result;
    }
    public static void main(String[] args) {
        if(!java.util.Arrays.equals(countBits(5,6),new int[]{0,1,1,2,1,2}))
            throw new AssertionError("bit-count recurrence");
        if(countBits(0,1)[0]!=0)throw new AssertionError("zero base");
    }
}
```

The table requires `O(n)` fixed-word time and returned entries. This differs from invoking a variable-width population-count loop for every number, and it differs from storing only the count for one input. Rejecting an insufficient entry budget is separate from answering the mathematical problem; a budget is a resource policy rather than a universal maximum n.

Bit reversal moves each low input bit to the growing output's opposite end. After t steps, the result contains the reverse of the t low input bits already consumed. The original four-bit example 13=`1101` produces intermediate outputs `1`, `10`, `101`, `1011`, giving 11. The full 32-bit reversal of 13 is a different value because the declared leading zeros also move.

```python
from bit_pattern_models import word

def reverse_bits(n,width=32):
    value=word(n,width)
    result=0
    for _ in range(width):
        result=(result<<1)|(value&1)
        value>>=1
    return result

assert reverse_bits(13,4)==11
assert reverse_bits(1,32)==0x80000000
assert reverse_bits(reverse_bits(-8,32),32)==word(-8,32)
```

This reference normalizes negative or oversized integers modulo the declared width and returns an unsigned word. It performs w iterations; `O(1)` is an appropriate width-based description only when w is fixed and its operations fit the chosen machine model. Reversing bits is not reversing bytes: for 32-bit value 1, byte reversal gives `0x01000000`, whereas bit reversal gives `0x80000000`. Byte endianness concerns serialization order across bytes; it does not redefine which bit position has place value 1.

## Subset DP: a complete travelling-salesman example

A subset alone does not identify a partial route's future cost. Record both the visited set and its last city. Fix start city 0 and define `dp[mask][last]` as the least cost of a path starting at 0, visiting exactly the vertices in mask once and ending at last. The base is `dp[0001][0]=0`. For each unvisited next with an available edge, relax `dp[mask OR (1<<next)][next]` from the old cost plus that edge's weight.

Each transition adds a bit, so the dependency graph is acyclic and smaller visited sets supply the needed predecessors. Keeping only the cheapest prefix is valid because two partial routes that finish at the same city after visiting the same set have identical available continuations; appending any one continuation adds the same cost to either prefix, so the more expensive prefix cannot lead to a cheaper completed tour. After the full mask is reached, add an actual closing edge back to 0 and minimize over last cities. That closing step is outside the visited-once DP; it is not a new `dp[full][0]` state.

For the symmetric matrix below, one optimal route is 0→1→3→2→0 with cost 80. Multiple optima may exist, and the implementation's deterministic tie handling is not a claim of lexicographic route minimality.

|From/to|0|1|2|3|
|---|---|---|---|---|
|0|0|10|15|20|
|1|10|0|35|25|
|2|15|35|0|30|
|3|20|25|30|0|

```mermaid
flowchart TB
  a[mask 0001, last 0, cost 0] -->|edge 0 to 1: 10| b[mask 0011, last 1, cost 10]
  b -->|edge 1 to 3: 25| c[mask 1011, last 3, cost 35]
  c -->|edge 3 to 2: 30| d[mask 1111, last 2, cost 65]
  d -->|closing edge 2 to 0: 15| e[Closed tour cost 80: outside DP]
```

The implementation supports asymmetric and signed exact costs. `null` means an absent edge or unreachable DP state, so a large legitimate value cannot collide with an infinity sentinel. Every nontrivial tour receives a reconstructed vertex witness, which can be checked against the input matrix and summed independently. For n≥2, if no full path has a closing edge, the answer is `null`. The empty graph and a singleton return cost 0 with empty and stay-put vertex sequences respectively; neither requires a fictitious self-edge.

```kotlin
import java.math.BigInteger

data class Tour(val cost:BigInteger,val vertices:List<Int>)
fun travellingSalesman(distances:List<List<BigInteger?>>,maxStates:Long):Tour? {
    val rows=distances.map{it.toList()};val n=rows.size
    require(rows.all{it.size==n}&&maxStates>=0){"square matrix and nonnegative budget required"}
    if(n<=1)return Tour(BigInteger.ZERO,(0 until n).toList())
    require(n<31&&n.toLong()*(1L shl n)<=maxStates){"logical-state budget exceeded"}
    val total=1 shl n
    val costs=Array(total){arrayOfNulls<BigInteger>(n)}
    val parent=Array(total){IntArray(n){-1}}
    costs[1][0]=BigInteger.ZERO
    for(mask in 1 until total) {
        if((mask and 1)==0)continue
        for(last in 0 until n) {
            val old=costs[mask][last]?:continue
            for(next in 0 until n) {
                if((mask and(1 shl next))!=0)continue
                val weight=rows[last][next]?:continue
                val target=mask or(1 shl next);val candidate=old+weight
                val current=costs[target][next]
                if(current==null||candidate<current){costs[target][next]=candidate;parent[target][next]=last}
            }
        }
    }
    var best:BigInteger?=null;var end=-1
    for(last in 1 until n) {
        val cost=costs[total-1][last]?:continue
        val back=rows[last][0]?:continue
        val candidate=cost+back
        if(best==null||candidate<best){best=candidate;end=last}
    }
    val answer=best?:return null
    var mask=total-1;var last=end;val path=mutableListOf<Int>()
    while(last!=0){path.add(last);val before=parent[mask][last];mask=mask xor(1 shl last);last=before}
    return Tour(answer,listOf(0)+path.asReversed()+listOf(0))
}
fun main() {
    val rows=listOf(listOf(0,10,15,20),listOf(10,0,35,25),listOf(15,35,0,30),listOf(20,25,30,0))
        .map{row->row.map{BigInteger.valueOf(it.toLong())}}
    val tour=travellingSalesman(rows,maxStates=64)!!
    check(tour.cost==BigInteger.valueOf(80))
    check(tour.vertices.first()==0&&tour.vertices.last()==0)
    check(tour.vertices.dropLast(1).toSet()==setOf(0,1,2,3))
    check(tour.vertices.zipWithNext().fold(BigInteger.ZERO){sum,(a,b)->sum+rows[a][b]}==tour.cost)
    check(travellingSalesman(emptyList(),0)==Tour(BigInteger.ZERO,emptyList()))
}
```

This is the subset-DP approach associated with [Held and Karp's 1962 sequencing paper](https://api.crossref.org/works/10.1137/0110015). With word-sized masks and unit-cost arithmetic, its nested loops have `O(n²2^n)` worst-case time, not the smaller bound for a one-value-per-mask recurrence. Dense storage has `n2^n` logical states, with separate cost and predecessor tables. For n=10,16,20, these state counts are 10,240;1,048,576;20,971,520 respectively. They are mathematical table sizes, not measured runtimes or byte budgets.

`maxStates` bounds logical states before table allocation for n≥2; the trivial cases allocate no DP table. The Kotlin reference also rejects counts outside its `Int` mask-index range. The matrix snapshot, row headers, both tables, allocated exact-cost objects and reconstructed output all matter to memory use. Arbitrary-size cost arithmetic has its own bit complexity. A statement such as “works for n≤20” cannot replace a budget tied to representation, transition work and the caller's available resources.

## Connect the bits to their application

For a declared packed 32-bit `0xAARRGGBB` format, shifts and masks extract channel bytes; they do not perform alpha compositing. For IPv4, the most significant prefix bits choose the network, as described by [CIDR prefix notation](https://www.rfc-editor.org/rfc/rfc4632.html). The network helper accepts unsigned 32 addresses and prefix lengths 0..32, including the all-zero `/0` mask and full `/32` mask. Bit position, address prefix and byte serialization are related representation choices, not interchangeable conventions.

A flag intersection can check whether every requested flag is allowed, but the mask alone does not authenticate a client or define conflict and inheritance rules. A read-modify-write on a shared flag word is not automatically atomic. XOR similarly appears inside a real stream-cipher construction; [RFC 8439](https://www.rfc-editor.org/rfc/rfc8439.html) specifies a complete algorithm and nonce requirements. Reusing the same XOR keystream makes the XOR of two ciphertexts equal the XOR of their plaintexts, so XOR cancellation is not itself a secure encryption scheme.

```python
from bit_pattern_models import ipv4_network
assert ipv4_network(0xC0A8017B,24)==0xC0A80100
assert ipv4_network(0xC0A8017B,0)==0
assert ipv4_network(0xC0A8017B,32)==0xC0A8017B
pixel=0xAA123456
assert ((pixel>>16)&255,(pixel>>8)&255,pixel&255)==(0x12,0x34,0x56)
allowed=0b0011
requested=0b0101
assert (requested&allowed)!=requested
values=[7]
values[0]^=values[0]; values[0]^=values[0]; values[0]^=values[0]
assert values==[0]  # Aliased XOR-swap destroys the value.
```

Bloom filters provide a different compact-set contract: an absent item can be reported as possibly present. The [official Bloom-filter documentation](https://redis.io/docs/latest/develop/data-types/probabilistic/bloom-filter/) describes approximate membership; a positive answer needs an authoritative lookup when the caller requires certainty. That differs from an exact positional subset mask. The ones/twos circuit is also an example of word-level parallelism, because each Boolean word operation updates many independent bit columns. Vector-lane SIMD has its own data layout and execution costs.

Use ordinary assignment or a temporary for swapping values. XOR-swap's cancellation proof assumes distinct storage locations; when both expressions refer to the same slot, the first update zeros it. It also offers no universal performance advantage over code a compiler can already optimize.

## Practice and primary reading

Explain the distinction among numeric value, finite-width bit pattern and positional subset before trying Single Number (136), Single Number II (137), Single Number III (260), Number of 1 Bits (191), Power of Two (231), Counting Bits (338) or Subsets (78). For each, state its frequency, width, signedness, output and input-size contract. For Minimum Number of Flips to Convert Binary Matrix to Zero Matrix (1284), encode board states and reason about shortest paths through the move graph; a bitmask does not by itself make the solution subset DP or justify a guessed difficulty rating.

Then derive the power-of-two positivity guard, trace the modulo-three machine, exercise the sign-only two-singleton split, enumerate zero-inclusive submasks, and verify a reconstructed tour. The checks compare bit fields with arithmetic, frequencies with independent counters, subsets with combinations, IPv4 networks with the standard library and TSP costs/witnesses with permutation enumeration. Run `python3 100-foundations/cs-fundamentals/examples/check_bit_patterns.py` from the vault root; the driver also compiles the three complete Kotlin programs, the Java program and an expected-failure Java precedence fixture.

Henry S. Warren's [*Hacker's Delight*, second edition](https://www.informit.com/store/hackers-delight-9780321842688), published in 2012, gives a book-length route into word-level arithmetic. Donald Knuth's [*The Art of Computer Programming*, Volume 4A (2011)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html) develops bitwise techniques and combinatorial generation. Use the language specifications for exact operator semantics and the recurrence proofs here for the supplied algorithms. Continue to [[meet-in-the-middle]] when splitting a search space can help, and to [[dp-patterns]] when reusable subset states are the central idea.
