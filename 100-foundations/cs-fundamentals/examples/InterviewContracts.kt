package interviewstudy

/** Sorted, stable array input; returns the first matching index or null. */
fun firstPosition(values: IntArray, target: Int): Int? {
    val index = firstTrueIndex(values.size) { values[it] >= target }
    return if (index < values.size && values[index] == target) index else null
}

/** Stable false-prefix/true-suffix predicate on [0, n); n means absent. */
fun firstTrueIndex(n: Int, predicate: (Int) -> Boolean): Int {
    require(n >= 0)
    var lo = 0
    var hi = n
    while (lo < hi) {
        val mid = lo + (hi - lo) / 2
        if (predicate(mid)) hi = mid else lo = mid + 1
    }
    return lo
}

/** The same boundary contract on a closed Int value domain, without allocation. */
fun firstTrueClosed(low: Int, high: Int, predicate: (Int) -> Boolean): Int? {
    if (low > high) return null
    var lo = low.toLong()
    var hi = high.toLong() + 1
    while (lo < hi) {
        val mid = lo + (hi - lo) / 2
        if (predicate(mid.toInt())) hi = mid else lo = mid + 1
    }
    return if (lo <= high.toLong()) lo.toInt() else null
}

/** Stable true-prefix/false-suffix predicate; the upper midpoint permits lo=mid. */
fun lastTrueClosed(low: Int, high: Int, predicate: (Int) -> Boolean): Int? {
    if (low > high || !predicate(low)) return null
    var lo = low.toLong()
    var hi = high.toLong()
    while (lo < hi) {
        val mid = lo + (hi - lo + 1) / 2
        if (predicate(mid.toInt())) lo = mid else hi = mid - 1
    }
    return lo.toInt()
}

/** Empty input has no maximum; every Int value remains a legal result. */
fun maximumOrAbsent(values: IntArray): Int? = values.maxOrNull()

/** Returns an owned primitive-array copy of [0, endExclusive). */
fun prefixCopy(values: IntArray, endExclusive: Int): IntArray {
    require(endExclusive in 0..values.size)
    return values.copyOfRange(0, endExclusive)
}

fun hasRepeated(values: IntArray): Boolean {
    val seen = HashSet<Int>()
    for (value in values) if (!seen.add(value)) return true
    return false
}

/** Distinct indices, arbitrary Int values, exact Long target; inputs are read only. */
fun twoSumIndices(values: IntArray, target: Long): Pair<Int, Int>? {
    if (target < 2L * Int.MIN_VALUE || target > 2L * Int.MAX_VALUE) return null
    val firstIndex = HashMap<Int, Int>()
    for (right in values.indices) {
        val complement = target - values[right].toLong()
        if (complement in Int.MIN_VALUE.toLong()..Int.MAX_VALUE.toLong()) {
            val left = firstIndex[complement.toInt()]
            if (left != null) return left to right
        }
        firstIndex.putIfAbsent(values[right], right)
    }
    return null
}

/** Nonnegative Int heights and Int-sized width make every area fit Long. */
fun maxContainerArea(heights: IntArray): Long {
    require(heights.all { it >= 0 })
    var left = 0
    var right = heights.lastIndex
    var best = 0L
    while (left < right) {
        val width = right - left
        val height = minOf(heights[left], heights[right])
        val area = width.toLong() * height
        best = maxOf(best, area)
        if (heights[left] < heights[right]) left++ else right--
    }
    return best
}

data class StudyNode(val value: Int, val left: StudyNode? = null, val right: StudyNode? = null)

/** A finite tree, with distinct node identities; a graph needs a visit policy. */
fun breadthValues(root: StudyNode?): List<Int> {
    if (root == null) return emptyList()
    val result = ArrayList<Int>()
    val queue = ArrayDeque<StudyNode>()
    queue.addLast(root)
    while (queue.isNotEmpty()) {
        val node = queue.removeFirst()
        result.add(node.value)
        node.left?.let { queue.addLast(it) }
        node.right?.let { queue.addLast(it) }
    }
    return result
}

/** Sorted inputs; materialized output must fit an Int-sized primitive array. */
fun mergeSorted(first: IntArray, second: IntArray): IntArray {
    require((1 until first.size).all { first[it - 1] <= first[it] })
    require((1 until second.size).all { second[it - 1] <= second[it] })
    val total = first.size.toLong() + second.size.toLong()
    require(total <= Int.MAX_VALUE.toLong())
    val result = IntArray(total.toInt())
    var left = 0
    var right = 0
    var out = 0
    while (left < first.size && right < second.size) {
        result[out++] = if (first[left] <= second[right]) first[left++] else second[right++]
    }
    while (left < first.size) result[out++] = first[left++]
    while (right < second.size) result[out++] = second[right++]
    return result
}

fun main() {
    var checked = 0
    fun verify(condition: Boolean) { check(condition); checked++ }
    fun rejects(action: () -> Unit): Boolean {
        return try { action(); false } catch (_: IllegalArgumentException) { true }
    }
    val values = intArrayOf(10, 20, 30)
    verify(values.slice(0 until 1) == listOf(10))
    verify(values.slice(0..1) == listOf(10, 20))
    verify(prefixCopy(values, 0).isEmpty())
    verify(prefixCopy(values, 3).contentEquals(values))
    verify(prefixCopy(values, 2).contentEquals(intArrayOf(10, 20)))
    verify(rejects { prefixCopy(values, 4) })
    verify(values.contentEquals(intArrayOf(10, 20, 30)))
    val copied = prefixCopy(values, 3)
    copied[0] = -1
    verify(copied !== values)
    verify(values[0] == 10)
    verify(firstPosition(intArrayOf(), 1) == null)
    verify(firstPosition(intArrayOf(1), 1) == 0)
    verify(firstPosition(intArrayOf(1, 1, 3), 1) == 0)
    verify(firstPosition(intArrayOf(1, 1, 3), 2) == null)
    verify(firstTrueIndex(0) { error("empty domain predicate called") } == 0)
    verify(firstTrueIndex(4) { it >= 2 } == 2)
    verify(firstTrueIndex(4) { false } == 4)
    verify(firstTrueIndex(Int.MAX_VALUE) { it >= Int.MAX_VALUE - 1 } == Int.MAX_VALUE - 1)
    verify(firstTrueClosed(Int.MIN_VALUE, Int.MAX_VALUE) { it >= -1 } == -1)
    verify(firstTrueClosed(Int.MIN_VALUE, Int.MAX_VALUE) { false } == null)
    verify(firstTrueClosed(2, 1) { error("empty domain predicate called") } == null)
    verify(lastTrueClosed(0, 1) { true } == 1)
    verify(lastTrueClosed(Int.MIN_VALUE, Int.MAX_VALUE) { it <= -1 } == -1)
    verify(lastTrueClosed(0, 3) { false } == null)
    verify(maximumOrAbsent(intArrayOf()) == null)
    verify(maximumOrAbsent(intArrayOf(Int.MIN_VALUE)) == Int.MIN_VALUE)
    verify(maximumOrAbsent(intArrayOf(-4, -1, -2)) == -1)
    verify(!hasRepeated(intArrayOf()))
    verify(!hasRepeated(intArrayOf(Int.MIN_VALUE, Int.MAX_VALUE)))
    verify(hasRepeated(intArrayOf(2, 2)))
    verify(twoSumIndices(intArrayOf(2), 4) == null)
    verify(twoSumIndices(intArrayOf(2, 2), 4) == (0 to 1))
    verify(twoSumIndices(intArrayOf(1, 2, 3), 4) == (0 to 2))
    verify(twoSumIndices(intArrayOf(Int.MAX_VALUE, Int.MAX_VALUE), 4294967294L) == (0 to 1))
    verify(twoSumIndices(intArrayOf(Int.MIN_VALUE, Int.MIN_VALUE), -4294967296L) == (0 to 1))
    verify(twoSumIndices(intArrayOf(1, 2), Long.MAX_VALUE) == null)
    verify(twoSumIndices(intArrayOf(1, 2), Long.MIN_VALUE) == null)
    verify(maxContainerArea(intArrayOf()) == 0L)
    verify(maxContainerArea(intArrayOf(7)) == 0L)
    verify(maxContainerArea(intArrayOf(Int.MAX_VALUE, Int.MAX_VALUE, Int.MAX_VALUE)) == 4294967294L)
    verify(rejects { maxContainerArea(intArrayOf(-1, 2)) })
    verify(breadthValues(null).isEmpty())
    verify(breadthValues(StudyNode(0, StudyNode(1), StudyNode(2))) == listOf(0, 1, 2))
    verify(mergeSorted(intArrayOf(1, 3, 5), intArrayOf(2, 4)).contentEquals(intArrayOf(1, 2, 3, 4, 5)))
    verify(mergeSorted(intArrayOf(), intArrayOf(2, 2)).contentEquals(intArrayOf(2, 2)))
    verify(mergeSorted(intArrayOf(), intArrayOf()).isEmpty())
    verify(mergeSorted(intArrayOf(1, 1), intArrayOf(1)).contentEquals(intArrayOf(1, 1, 1)))
    verify(rejects { mergeSorted(intArrayOf(2, 1), intArrayOf()) })
    val face = "\uD83D\uDE00"
    verify(face.length == 2)
    verify(face.codePointCount(0, face.length) == 1)
    println("{\"native_study_conditions\":" + checked + "}")
}
