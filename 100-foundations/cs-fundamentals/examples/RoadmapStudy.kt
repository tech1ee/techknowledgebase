package roadmapstudy

fun validBrackets(text: String): Boolean {
    val expected = ArrayDeque<Char>()
    for (ch in text) {
        when (ch) {
            '(' -> expected.addLast(')')
            '[' -> expected.addLast(']')
            '{' -> expected.addLast('}')
            ')', ']', '}' -> if (expected.isEmpty() || expected.removeLast() != ch) return false
            else -> return false
        }
    }
    return expected.isEmpty()
}

fun zeroTriples(nums: IntArray): List<List<Int>> {
    val a = nums.sortedArray()
    val result = mutableListOf<List<Int>>()
    var i = 0
    while (i < a.size - 2) {
        if (i > 0 && a[i] == a[i - 1]) { i++; continue }
        if (a[i] > 0) break
        var left = i + 1
        var right = a.lastIndex
        while (left < right) {
            val sum = a[i].toLong() + a[left] + a[right]
            when {
                sum < 0 -> left++
                sum > 0 -> right--
                else -> {
                    result.add(listOf(a[i], a[left], a[right]))
                    val low = a[left]
                    val high = a[right]
                    while (left < right && a[left] == low) left++
                    while (left < right && a[right] == high) right--
                }
            }
        }
        i++
    }
    return result
}

fun trappedWater(height: IntArray): Long {
    require(height.all { it >= 0 }) { "Heights must be nonnegative" }
    var left = 0
    var right = height.lastIndex
    var leftMax = 0
    var rightMax = 0
    var total = 0L
    while (left <= right) {
        if (leftMax <= rightMax) {
            leftMax = maxOf(leftMax, height[left])
            total += leftMax.toLong() - height[left]
            left++
        } else {
            rightMax = maxOf(rightMax, height[right])
            total += rightMax.toLong() - height[right]
            right--
        }
    }
    return total
}

// Batch adapter for the independent checker, not an interview-platform signature.
fun main() {
    for (line in System.`in`.bufferedReader().lineSequence()) {
        val kind = line.substringBefore(':')
        val payload = line.substringAfter(':')
        val nums = if (kind == "B" || payload.isEmpty()) intArrayOf()
                   else payload.split(',').map { it.toInt() }.toIntArray()
        val answer = when (kind) {
            "B" -> validBrackets(payload).toString()
            "T" -> zeroTriples(nums).joinToString(";") { it.joinToString(",") }
            "W" -> trappedWater(nums).toString()
            "P" -> interviewstudy.twoSumIndices(nums, 0L)?.let { "${it.first},${it.second}" } ?: "none"
            else -> error("Unknown test command")
        }
        println(answer)
    }
}
