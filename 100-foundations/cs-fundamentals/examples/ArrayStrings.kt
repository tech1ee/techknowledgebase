package arraysstrings

fun isPalindromeUnits(text: String): Boolean {
    var left = 0
    var right = text.lastIndex
    while (left < right) {
        if (text[left] != text[right]) return false
        left++
        right--
    }
    return true
}

fun isPalindromeCodePoints(text: String): Boolean {
    val points = text.codePoints().toArray()
    var left = 0
    var right = points.lastIndex
    while (left < right) {
        if (points[left++] != points[right--]) return false
    }
    return true
}

private fun sortedPrefix(values: IntArray, count: Int): Boolean =
    (1 until count).all { values[it - 1] <= values[it] }

fun compactSorted(values: IntArray): Int {
    require(sortedPrefix(values, values.size))
    var write = 0
    for (read in values.indices) {
        if (write == 0 || values[read] != values[write - 1]) {
            values[write++] = values[read]
        }
    }
    return write
}

fun mergeInto(destination: IntArray, m: Int, source: IntArray, n: Int) {
    require(destination !== source) { "Source must not alias destination" }
    require(m >= 0 && n >= 0 && n <= source.size && n <= destination.size &&
            m <= destination.size - n)
    require(sortedPrefix(destination, m) && sortedPrefix(source, n))
    var i = m - 1
    var j = n - 1
    var write = m + n - 1
    while (j >= 0) {
        destination[write--] = if (i >= 0 && destination[i] > source[j])
            destination[i--] else source[j--]
    }
}

fun maxFixedSum(values: IntArray, width: Int): Long {
    require(width in 1..values.size)
    var total = 0L
    for (i in 0 until width) total += values[i].toLong()
    var best = total
    for (right in width until values.size) {
        total += values[right].toLong() - values[right - width].toLong()
        best = maxOf(best, total)
    }
    return best
}

fun minLengthAtLeast(values: IntArray, target: Long): Int {
    require(target > 0)
    require(values.all { it >= 0 })
    var left = 0
    var total = 0L
    var best = 0
    for (right in values.indices) {
        total += values[right].toLong()
        while (total >= target) {
            val length = right - left + 1
            best = if (best == 0) length else minOf(best, length)
            total -= values[left++].toLong()
        }
    }
    return best
}

fun swap(values: IntArray, i: Int, j: Int) {
    require(i in values.indices && j in values.indices)
    val temporary = values[i]
    values[i] = values[j]
    values[j] = temporary
}

fun reverseRange(values: IntArray, from: Int, until: Int) {
    require(from >= 0 && from <= until && until <= values.size)
    var left = from
    var right = until - 1
    while (left < right) swap(values, left++, right--)
}

fun rotateRight(values: IntArray, distance: Int) {
    if (values.isEmpty()) return
    val shift = Math.floorMod(distance, values.size)
    if (shift == 0) return
    reverseRange(values, 0, values.size)
    reverseRange(values, 0, shift)
    reverseRange(values, shift, values.size)
}

fun sortThree(values: IntArray) {
    require(values.all { it in 0..2 })
    var low = 0
    var mid = 0
    var high = values.lastIndex
    while (mid <= high) {
        when (values[mid]) {
            0 -> { swap(values, low, mid); low++; mid++ }
            1 -> mid++
            2 -> { swap(values, mid, high); high-- }
        }
    }
}

class PrefixTotals(values: IntArray) {
    private val prefix: LongArray
    init {
        require(values.size < Int.MAX_VALUE)
        prefix = LongArray(values.size + 1)
        for (i in values.indices) prefix[i + 1] = prefix[i] + values[i].toLong()
    }
    val size: Int get() = prefix.size - 1
    fun sum(from: Int, until: Int): Long {
        require(from >= 0 && from <= until && until <= size)
        return prefix[until] - prefix[from]
    }
}

fun countTargetSubarrays(values: IntArray, target: Int): Long {
    val counts = mutableMapOf(0L to 1L)
    var prefix = 0L
    var answer = 0L
    for (value in values) {
        prefix += value.toLong()
        answer += counts.getOrDefault(prefix - target.toLong(), 0L)
        counts[prefix] = counts.getOrDefault(prefix, 0L) + 1L
    }
    return answer
}

fun naiveSearchUnits(text: String, pattern: String): Int {
    if (pattern.isEmpty()) return 0
    if (pattern.length > text.length) return -1
    for (start in 0..text.length - pattern.length) {
        var matched = 0
        while (matched < pattern.length && text[start + matched] == pattern[matched]) matched++
        if (matched == pattern.length) return start
    }
    return -1
}

fun prefixFunction(pattern: String): IntArray {
    val table = IntArray(pattern.length)
    var matched = 0
    for (i in 1 until pattern.length) {
        while (matched > 0 && pattern[i] != pattern[matched]) matched = table[matched - 1]
        if (pattern[i] == pattern[matched]) matched++
        table[i] = matched
    }
    return table
}

fun kmpSearchUnits(text: String, pattern: String): Int {
    if (pattern.isEmpty()) return 0
    val table = prefixFunction(pattern)
    var matched = 0
    for (i in text.indices) {
        while (matched > 0 && text[i] != pattern[matched]) matched = table[matched - 1]
        if (text[i] == pattern[matched]) matched++
        if (matched == pattern.length) return i - matched + 1
    }
    return -1
}

fun anagramLowercase(first: String, second: String): Boolean {
    require(first.all { it in 'a'..'z' } && second.all { it in 'a'..'z' })
    if (first.length != second.length) return false
    val counts = IntArray(26)
    for (i in first.indices) {
        counts[first[i] - 'a']++
        counts[second[i] - 'a']--
    }
    return counts.all { it == 0 }
}

fun anagramCodePoints(first: String, second: String): Boolean {
    val counts = mutableMapOf<Int, Int>()
    first.codePoints().forEach { counts[it] = counts.getOrDefault(it, 0) + 1 }
    second.codePoints().forEach { counts[it] = counts.getOrDefault(it, 0) - 1 }
    return counts.values.all { it == 0 }
}
