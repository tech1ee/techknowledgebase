package stringpatternstudy

import java.math.BigInteger
import stringstudy.polynomialHash
import stringstudy.zSearch
import stringstudy.rabinKarp
import stringindexstudy.AhoCorasick

fun main() {
    val names = mutableListOf<String>()
    fun test(name: String, pass: Boolean) { check(pass) { name }; names.add(name) }
    fun rejects(f: () -> Unit): Boolean = try { f(); false } catch (_: IllegalArgumentException) { true }
    val words = (0..7).flatMap { n -> (0 until (1 shl n)).map { bits -> (0 until n).map { if ((bits shr it) and 1 == 0) 'a' else '#' }.joinToString("") } }
    fun hits(t: String, p: String) = (0..t.length-p.length).filter { t.startsWith(p, it) }
    test("delimiter negative-offset regression", kmpConcatenated("a", "#a").isEmpty())
    test("delimiter inside text", kmpConcatenated("aa#a", "a") == listOf(0, 1, 3))
    test("concat exhaustive alignments", words.filter { it.length <= 5 }.all { t -> words.filter { it.length <= 3 }.all { p -> kmpConcatenated(t, p) == hits(t, p) } })
    test("concat empty boundaries", kmpConcatenated("ab", "") == listOf(0, 1, 2) && kmpConcatenated("", "a").isEmpty())
    test("UTF16 positions explicit", kmpConcatenated("😀a😀a", "a") == listOf(2, 5))
    test("prefix polynomial slices", words.filter { it.length <= 4 }.all { t -> val h = PrefixHashes(t); (0..t.length).all { a -> (a..t.length).all { b -> h.substringHash(a, b) == polynomialHash(t.substring(a, b)) } } })
    val collision = PrefixHashes("abba", BigInteger.ONE, BigInteger.TWO)
    test("collision requires verification", collision.substringHash(0, 2) == collision.substringHash(2, 4) && !collision.equalRanges(0, 2, 2, 4))
    val h = PrefixHashes("ababa")
    test("length and contents", h.equalRanges(0, 3, 2, 5) && !h.equalRanges(0, 1, 0, 3) && h.equalRanges(1, 1, 5, 5))
    test("range guard", rejects { h.substringHash(-1, 0) } && rejects { h.substringHash(2, 1) } && rejects { h.equalRanges(0, 0, 0, 8) })
    test("parameter guard", rejects { PrefixHashes("a", BigInteger.ZERO) } && rejects { PrefixHashes("a", BigInteger.TWO, BigInteger.TWO) })
    test("doubling direct suffix order", words.all { t -> ComparisonSuffixIndex(t).suffixes.toList() == t.indices.sortedBy { t.substring(it) } })
    test("Kasai direct adjacent prefixes", words.all { t ->
        val i = ComparisonSuffixIndex(t); val sa = i.suffixes
        i.prefixes.toList() == sa.indices.map { r ->
            if (r == 0) 0 else { var n = 0; while (sa[r] + n < t.length && sa[r-1] + n < t.length && t[sa[r] + n] == t[sa[r-1] + n]) n++; n }
        }
    })
    val index = ComparisonSuffixIndex("banana")
    test("query interval", index.interval("ana") == (1 to 3))
    test("lexicographic versus text order", index.findAll("ana") == listOf(3, 1) && index.findAll("ana", true) == listOf(1, 3))
    test("any hit versus absent", index.findAny("ana") == 3 && index.findAny("xyz") == -1)
    test("empty repeat and boundaries", ComparisonSuffixIndex("").longestRepeated() == "" && index.findAll("") == (0..6).toList())
    test("distinct set oracle", words.all { t -> val values = mutableSetOf<String>(); for(a in t.indices)for(b in a+1..t.length)values.add(t.substring(a,b)); ComparisonSuffixIndex(t).distinctCount() == values.size.toLong() })
    test("longest repeated overlapping", index.longestRepeated() == "ana" && ComparisonSuffixIndex("aaaa").longestRepeated() == "aaa")
    val copy = index.suffixes; copy[0] = -1; val lcpCopy = index.prefixes; lcpCopy[0] = -1
    test("owned output arrays", index.suffixes[0] == 5 && index.prefixes[0] == 0)
    test("arbitrary sentinel characters", listOf("\u0000$#\u0000", "😀a😀", "\uffff\u0000").all { t -> ComparisonSuffixIndex(t).suffixes.toList() == t.indices.sortedBy { t.substring(it) } })
    test("wide distinct sum", countDistinctSubstrings("a".repeat(65537)) == 65537L)
    test("transformed empty shape", transformedRadii("").toList() == listOf(0))
    test("transformed direct radii", words.all { t ->
        val tokens = "#" + t.map { "$it#" }.joinToString("")
        val want = tokens.indices.map { i -> var r=0;while(i-r-1>=0 && i+r+1<tokens.length && tokens[i-r-1]==tokens[i+r+1])r++;r }
        transformedRadii(t).toList() == want
    })
    test("palindrome spans and earliest tie", words.all { t ->
        val values = mutableListOf<Pair<Int, String>>()
        for(a in t.indices)for(b in a+1..t.length){val s=t.substring(a,b);if(s==s.reversed())values.add(a to s)}
        val best=values.sortedWith(compareByDescending<Pair<Int,String>>{it.second.length}.thenBy{it.first}).firstOrNull()?.second ?: ""
        countPalindromes(t) == values.size.toLong() && longestPalindrome(t) == best
    })
    test("literal hash is valid", countPalindromes("##") == 3L && longestPalindrome("#a#") == "#a#")
    test("first search and exact repetition", strStr("banana", "ana") == 1 && strStr("", "") == 0 && repeatedSubstringPattern("abab") && !repeatedSubstringPattern("ababa"))
    test("shared corrected matcher integration", rabinKarp("xAb", "Ab").positions == listOf(1) && zSearch("aa#a", "a") == listOf(0, 1, 3))
    val dictionary = AhoCorasick(listOf("a", "aa", "a", ""));val reports = dictionary.search("aa")
    test("shared frozen dictionary integration", reports == dictionary.search("aa") && reports.count { it.patternId == 0 } == 2 && reports.count { it.patternId == 2 } == 2 && reports.count { it.patternId == 3 } == 3 && dictionary.outputEntries == 4)
    check(names.size == 28 && names.toSet().size == 28)
    println("{\"named_Kotlin_conditions\":28,\"names\":[" + names.joinToString(",") { "\"$it\"" } + "]}")
}
