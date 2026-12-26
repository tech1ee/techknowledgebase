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
