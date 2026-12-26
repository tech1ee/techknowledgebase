package monotonicstacks

// Every stack uses its last end as the top. Arrays stay stable during scans.
fun nextGreaterIndices(a: IntArray, orEqual: Boolean = false): IntArray {
    val result = IntArray(a.size) { -1 }
    val stack = ArrayDeque<Int>()
    for (i in a.lastIndex downTo 0) {
        while (stack.isNotEmpty()) {
            val top = stack.last()
            val failsRelation = if (orEqual) a[top] < a[i] else a[top] <= a[i]
            if (!failsRelation) break
            stack.removeLast()
        }
        if (stack.isNotEmpty()) result[i] = stack.last()
        stack.addLast(i)
    }
    return result
}

// This legacy value adapter cannot distinguish a real -1 from absence.
fun nextGreaterElement(a: IntArray): IntArray =
    nextGreaterIndices(a).map { if (it < 0) -1 else a[it] }.toIntArray()

fun nextGreaterForward(a: IntArray): IntArray {
    val result = IntArray(a.size) { -1 }
    val stack = ArrayDeque<Int>()
    for (i in a.indices) {
        while (stack.isNotEmpty() && a[stack.last()] < a[i]) {
            result[stack.removeLast()] = i
        }
        stack.addLast(i)
    }
    return result
}

fun dailyTemperatures(a: IntArray): IntArray =
    nextGreaterForward(a).mapIndexed { i, j -> if (j < 0) 0 else j - i }.toIntArray()

fun largestRectangleArea(a: IntArray): Long {
    require(a.all { it >= 0 })
    val stack = ArrayDeque<Int>()
    var best = 0L
    fun finish(right: Int) {
        val anchor = stack.removeLast()
        val left = if (stack.isEmpty()) 0 else stack.last() + 1
        best = maxOf(best, a[anchor].toLong() * (right - left).toLong())
    }
    for (i in a.indices) {
        while (stack.isNotEmpty() && a[stack.last()] > a[i]) finish(i)
        stack.addLast(i)
    }
    // Real indices only: end of input closes every remaining candidate.
    while (stack.isNotEmpty()) finish(a.size)
    return best
}

fun main() {
    val a = intArrayOf(2, 1, 2, 4, 3)
    check(nextGreaterIndices(a).contentEquals(intArrayOf(3, 2, 3, -1, -1)))
    check(nextGreaterElement(a).contentEquals(intArrayOf(4, 2, 4, -1, -1)))
    check(nextGreaterForward(a).contentEquals(nextGreaterIndices(a)))
    val temperatures = intArrayOf(73, 74, 75, 71, 69, 72, 76, 73)
    check(dailyTemperatures(temperatures).contentEquals(intArrayOf(1, 1, 4, 2, 1, 1, 0, 0)))
    check(largestRectangleArea(intArrayOf(2, 1, 5, 6, 2, 3)) == 10L)
    check(largestRectangleArea(intArrayOf(2, 2)) == 4L)
    check(largestRectangleArea(intArrayOf(Int.MAX_VALUE, Int.MAX_VALUE)) == 4294967294L)
    check(nextGreaterIndices(intArrayOf(2, 2), true).contentEquals(intArrayOf(1, -1)))
    println("8 Kotlin monotonic-stack main assertions passed")
}
