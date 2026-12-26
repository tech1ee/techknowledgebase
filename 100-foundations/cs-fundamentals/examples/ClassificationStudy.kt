package classificationstudy

fun lisLength(values: IntArray): Int {
    val tails = ArrayList<Int>()
    for (value in values) {
        val found = tails.binarySearch(value)
        val position = if (found < 0) -found - 1 else found
        if (position == tails.size) tails.add(value) else tails[position] = value
    }
    return tails.size
}

fun minimumTour(cost: Array<IntArray>): Long {
    val n = cost.size
    require(n <= 16 && cost.all { it.size == n })
    if (n <= 1) return 0L
    val states = 1 shl n
    val unreachable = Long.MAX_VALUE
    val dp = LongArray(states * n) { unreachable }
    dp[n] = 0L // Mask 1 contains only the starting vertex 0.
    for (mask in 1 until states) {
        if (mask and 1 == 0) continue
        for (last in 0 until n) {
            if (mask and (1 shl last) == 0) continue
            val current = dp[mask * n + last]
            if (current == unreachable) continue
            for (next in 1 until n) {
                if (mask and (1 shl next) != 0) continue
                val newMask = mask or (1 shl next)
                val index = newMask * n + next
                val candidate = current + cost[last][next].toLong()
                dp[index] = minOf(dp[index], candidate)
            }
        }
    }
    val full = (states - 1) * n
    return (1 until n).minOf { dp[full + it] + cost[it][0].toLong() }
}

fun countTargetSubsets(values: IntArray, target: Long): Long {
    require(values.size <= 40)
    var minimum = 0L
    var maximum = 0L
    for (value in values) {
        if (value < 0) minimum += value.toLong() else maximum += value.toLong()
    }
    if (target < minimum || target > maximum) return 0L
    fun sums(offset: Int, size: Int): LongArray {
        val result = LongArray(1 shl size)
        for (mask in 1 until result.size) {
            val bit = Integer.numberOfTrailingZeros(mask)
            result[mask] = result[mask and (mask - 1)] + values[offset + bit].toLong()
        }
        return result
    }
    val middle = values.size / 2
    val left = sums(0, middle)
    val right = sums(middle, values.size - middle)
    right.sort()
    fun bound(value: Long, afterEqual: Boolean): Int {
        var low = 0
        var high = right.size
        while (low < high) {
            val mid = low + (high - low) / 2
            if (right[mid] < value || (afterEqual && right[mid] == value)) low = mid + 1
            else high = mid
        }
        return low
    }
    var count = 0L
    for (sum in left) {
        val complement = target - sum
        count += (bound(complement, true) - bound(complement, false)).toLong()
    }
    return count
}

fun main() {
    check(lisLength(intArrayOf(2, 2, 2)) == 1)
    check(lisLength(intArrayOf(2, 3, 1)) == 2)
    check(minimumTour(arrayOf(intArrayOf(0, 600_000_000), intArrayOf(600_000_000, 0))) == 1_200_000_000L)
    check(minimumTour(emptyArray()) == 0L)
    check(countTargetSubsets(intArrayOf(1, 2, 3, 2), 5L) == 3L)
    check(countTargetSubsets(intArrayOf(), 0L) == 1L)
    println("Six classification examples passed")
}
