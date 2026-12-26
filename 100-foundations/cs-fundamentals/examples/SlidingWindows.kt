package slidingwindows

// Arrays must stay stable during scans. Width zero is not a full window.
fun maxSumSubarray(a: IntArray, k: Int): Long? {
    require(k > 0)
    if (k > a.size) return null
    var sum = 0L
    for (i in 0 until k) sum += a[i].toLong()
    var best = sum
    for (i in k until a.size) { sum -= a[i-k].toLong(); sum += a[i].toLong(); best = maxOf(best,sum) }
    return best
}
fun maxSlidingWindow(a: IntArray, k: Int): IntArray {
    require(k > 0)
    if (k > a.size) return intArrayOf()
    val result = IntArray(a.size-k+1); val q = ArrayDeque<Int>()
    for (i in a.indices) {
        while (q.isNotEmpty() && q.first() <= i-k) q.removeFirst()
        while (q.isNotEmpty() && a[q.last()] <= a[i]) q.removeLast()
        q.addLast(i)
        if (i >= k-1) result[i-k+1] = a[q.first()]
    }
    return result
}
fun lengthOfLongestSubstring(text: String): Int {
    val last = mutableMapOf<Char,Int>(); var left = 0; var best = 0
    for (right in text.indices) {
        val c = text[right]; left = maxOf(left,(last[c] ?: -1)+1); last[c] = right
        best = maxOf(best,right-left+1)
    }
    return best
}
fun lengthCodePoints(text: String): Int {
    val symbols = text.codePoints().toArray(); val last = mutableMapOf<Int,Int>()
    var left = 0; var best = 0
    for ((right,c) in symbols.withIndex()) {
        left = maxOf(left,(last[c] ?: -1)+1); last[c] = right; best = maxOf(best,right-left+1)
    }
    return best
}
fun minWindow(text: String, target: String): String {
    if (target.isEmpty()) return ""
    val need = mutableMapOf<Char,Int>()
    for (c in target) need[c] = (need[c] ?: 0)+1
    val counts = mutableMapOf<Char,Int>(); var have = 0; var left = 0
    var start = 0; var best: Int? = null
    for (right in text.indices) {
        val c = text[right]
        if (c in need) { counts[c] = (counts[c] ?: 0)+1; if (counts[c] == need[c]) have++ }
        while (have == need.size) {
            val size = right-left+1
            if (best == null || size < best) { best = size; start = left }
            val old = text[left]
            if (old in need) { val next = checkNotNull(counts[old])-1; counts[old] = next; if (next < checkNotNull(need[old])) have-- }
            left++
        }
    }
    return best?.let { text.substring(start,start+it) } ?: ""
}
fun minSubArrayLen(target: Long, a: IntArray): Int {
    require(target > 0 && a.all { it >= 0 })
    var left = 0; var sum = 0L; var best = 0
    for (right in a.indices) {
        sum += a[right].toLong()
        while (sum >= target) { val size = right-left+1; if (best == 0 || size < best) best = size; sum -= a[left].toLong(); left++ }
    }
    return best
}
fun characterReplacement(text: String, k: Int): Int {
    require(k >= 0 && text.all { it in 'A'..'Z' })
    val counts = IntArray(26); var left = 0; var high = 0; var best = 0
    for (right in text.indices) {
        val c = text[right]-'A'; counts[c]++; high = maxOf(high,counts[c])
        while (right-left+1-high > k) { counts[text[left]-'A']--; left++ }
        best = maxOf(best,right-left+1)
    }
    return best
}
fun characterReplacementExact(text: String, k: Int): Int {
    require(k >= 0 && text.all { it in 'A'..'Z' })
    val counts = IntArray(26); var left = 0; var best = 0
    for (right in text.indices) {
        counts[text[right]-'A']++
        while (right-left+1-counts.max() > k) { counts[text[left]-'A']--; left++ }
        best = maxOf(best,right-left+1)
    }
    return best
}
fun numSubarrayProductLessThanK(a: IntArray, k: Long): Long {
    require(a.all { it > 0 })
    if (k <= 1L) return 0L
    var left = 0; var product = 1L; var count = 0L
    for (right in a.indices) {
        val value = a[right].toLong()
        if (value >= k) { left = right+1; product = 1L; continue }
        while (product > (k-1)/value) { product /= a[left].toLong(); left++ }
        product *= value
        count += (right-left+1).toLong()
    }
    return count
}
fun findAnagrams(text: String, pattern: String): List<Int> {
    require(text.all { it in 'a'..'z' } && pattern.all { it in 'a'..'z' })
    if (pattern.isEmpty()) return (0..text.length).toList()
    val need = IntArray(26); val counts = IntArray(26); val result = mutableListOf<Int>()
    for (c in pattern) need[c-'a']++
    for (i in text.indices) {
        counts[text[i]-'a']++
        if (i >= pattern.length) counts[text[i-pattern.length]-'a']--
        if (i >= pattern.length-1 && counts.contentEquals(need)) result.add(i-pattern.length+1)
    }
    return result
}
fun main() {
    check(maxSumSubarray(intArrayOf(2,1,5,1,3,2),3)==9L)
    check(maxSlidingWindow(intArrayOf(1,3,-1,-3,5,3,6,7),3).contentEquals(intArrayOf(3,3,5,5,6,7)))
    check(lengthOfLongestSubstring("abba")==2)
    check(minWindow("ADOBECODEBANC","ABC")=="BANC")
    check(minSubArrayLen(7,intArrayOf(2,3,1,2,4,3))==2)
    check(characterReplacement("AABABBA",1)==4)
    check(numSubarrayProductLessThanK(intArrayOf(10,5,2,6),100)==8L)
    check(findAnagrams("cbaebabacd","abc")==listOf(0,6))
    println("8 Kotlin sliding-window main assertions passed")
}
