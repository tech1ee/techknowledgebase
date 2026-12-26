package implementation

import java.io.InputStream
import java.math.BigInteger

/** ASCII-whitespace token reader for signed decimal integers that fit in Long. */
class FastScanner(private val input: InputStream = System.`in`) {
    private val buffer = ByteArray(1 shl 16)
    private var length = 0
    private var position = 0

    private fun readByte(): Int {
        if (length < 0) return -1
        if (position == length) {
            length = input.read(buffer)
            position = 0
            if (length < 0) return -1
        }
        return buffer[position++].toInt() and 0xff
    }

    fun nextLongOrNull(): Long? {
        var c: Int
        do {
            c = readByte()
            if (c < 0) return null
        } while (c <= 32)

        val negative = c == '-'.code
        if (negative) c = readByte()
        require(c in '0'.code..'9'.code) { "Expected a signed decimal integer" }

        // Accumulate negatively so Long.MIN_VALUE remains representable.
        val limit = if (negative) Long.MIN_VALUE else -Long.MAX_VALUE
        val multiplyLimit = limit / 10
        var result = 0L
        while (c in '0'.code..'9'.code) {
            val digit = (c - '0'.code).toLong()
            require(result >= multiplyLimit) { "Integer token is outside Long range" }
            result *= 10
            require(result >= limit + digit) { "Integer token is outside Long range" }
            result -= digit
            c = readByte()
        }
        require(c < 0 || c <= 32) { "Invalid character in integer token" }
        return if (negative) result else -result
    }

    fun nextLong(): Long = nextLongOrNull() ?: error("Unexpected end of input")
    fun nextInt(): Int = Math.toIntExact(nextLong())
}

/** Normalize to [0, modulus); modulus must be positive. */
fun floorMod(value: Long, modulus: Long): Long {
    require(modulus > 0)
    val remainder = value % modulus
    return if (remainder < 0) remainder + modulus else remainder
}

/** Add normalized residues without overflowing a signed Long. */
fun addMod(a: Long, b: Long, modulus: Long): Long {
    require(modulus > 0)
    val x = floorMod(a, modulus)
    val y = floorMod(b, modulus)
    val distanceToModulus = modulus - y
    return if (x >= distanceToModulus) x - distanceToModulus else x + y
}

/** Multiply modulo a positive Long modulus with O(log modulus) additions. */
fun multiplyMod(a: Long, b: Long, modulus: Long): Long {
    require(modulus > 0)
    var x = floorMod(a, modulus)
    var y = floorMod(b, modulus)
    var result = 0L
    while (y > 0) {
        if ((y and 1L) != 0L) result = addMod(result, x, modulus)
        y = y ushr 1
        if (y > 0) x = addMod(x, x, modulus)
    }
    return result
}

/** Binary exponentiation; exponent must be nonnegative and modulus positive. */
fun powerMod(base: Long, exponent: Long, modulus: Long): Long {
    require(exponent >= 0 && modulus > 0)
    var e = exponent
    var factor = floorMod(base, modulus)
    var result = floorMod(1, modulus)
    while (e > 0) {
        if ((e and 1L) != 0L) result = multiplyMod(result, factor, modulus)
        e = e ushr 1
        if (e > 0) factor = multiplyMod(factor, factor, modulus)
    }
    return result
}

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

/** A merge-only partition structure. Elements are numbered 0 until size. */
class DisjointSetUnion(size: Int) {
    private val parent = IntArray(size.also { require(it >= 0) }) { it }
    private val componentSize = IntArray(size) { 1 }

    init { require(size >= 0) }

    fun find(element: Int): Int {
        require(element in parent.indices)
        var root = element
        while (parent[root] != root) root = parent[root]
        var current = element
        while (parent[current] != current) {
            val next = parent[current]
            parent[current] = root
            current = next
        }
        return root
    }

    fun union(first: Int, second: Int): Boolean {
        var a = find(first)
        var b = find(second)
        if (a == b) return false
        if (componentSize[a] < componentSize[b]) {
            val temporary = a
            a = b
            b = temporary
        }
        parent[b] = a
        componentSize[a] += componentSize[b]
        return true
    }

    fun connected(first: Int, second: Int): Boolean = find(first) == find(second)
}

/**
 * Zero-based point increments and Long prefix/range sums.
 * All intermediate sums must fit in Long.
 */
class FenwickTree(size: Int) {
    private val tree = LongArray(size.also { require(it < Int.MAX_VALUE) } + 1)
    val size: Int get() = tree.size - 1

    init { require(size >= 0) }

    fun add(index: Int, delta: Long) {
        require(index in 0 until size)
        var i = index + 1
        while (i <= size) {
            tree[i] = Math.addExact(tree[i], delta)
            i += i and -i
        }
    }

    /** Sum on [0, endExclusive). */
    fun prefixSum(endExclusive: Int): Long {
        require(endExclusive in 0..size)
        var i = endExclusive
        var result = 0L
        while (i > 0) {
            result = Math.addExact(result, tree[i])
            i -= i and -i
        }
        return result
    }

    /** Sum on [left, right). */
    fun rangeSum(left: Int, right: Int): Long {
        require(left in 0..right && right <= size)
        return Math.subtractExact(prefixSum(right), prefixSum(left))
    }
}

/** Iterative range-sum tree over half-open intervals [left, right). */
class SumSegmentTree(values: LongArray) {
    private val n = values.size
    private val tree: LongArray

    init {
        require(n <= Int.MAX_VALUE / 2) { "Tree index space is too large" }
        tree = LongArray(2 * n)
        for (i in values.indices) tree[n + i] = values[i]
        for (i in n - 1 downTo 1) tree[i] = Math.addExact(tree[2 * i], tree[2 * i + 1])
    }

    fun assign(index: Int, value: Long) {
        require(index in 0 until n)
        var i = n + index
        tree[i] = value
        i /= 2
        while (i > 0) {
            tree[i] = Math.addExact(tree[2 * i], tree[2 * i + 1])
            i /= 2
        }
    }

    /** Sum on [left, right); the empty range has sum zero. */
    fun sum(left: Int, right: Int): Long {
        require(left in 0..right && right <= n)
        var l = left + n
        var r = right + n
        var result = 0L
        while (l < r) {
            if ((l and 1) != 0) result = Math.addExact(result, tree[l++])
            if ((r and 1) != 0) result = Math.addExact(result, tree[--r])
            l /= 2
            r /= 2
        }
        return result
    }
}

/** Input: t, then for each case n followed by n signed Long values. */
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
