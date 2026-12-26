package binarypatterns

// All arrays must stay stable during a call. Sortedness is a caller precondition.
fun search(values: IntArray, target: Int): Int {
    var low = 0
    var high = values.lastIndex
    while (low <= high) {
        val middle = low + (high - low) / 2
        when {
            values[middle] == target -> return middle
            values[middle] < target -> low = middle + 1
            else -> high = middle - 1
        }
    }
    return -1
}

fun lowerBound(values: IntArray, target: Int): Int {
    var low = 0
    var high = values.size
    while (low < high) {
        val middle = low + (high - low) / 2
        if (values[middle] >= target) high = middle else low = middle + 1
    }
    return low
}

fun upperBound(values: IntArray, target: Int): Int {
    var low = 0
    var high = values.size
    while (low < high) {
        val middle = low + (high - low) / 2
        if (values[middle] > target) high = middle else low = middle + 1
    }
    return low
}

// These signed Long averages avoid both low + high and high - low overflow.
fun midpointFloor(low: Long, high: Long): Long {
    require(low <= high)
    return (low and high) + ((low xor high) shr 1)
}
fun midpointCeil(low: Long, high: Long): Long =
    midpointFloor(low, high) + ((low xor high) and 1L)

fun firstTrue(low: Long, high: Long, works: (Long) -> Boolean): Long? {
    require(low <= high)
    if (!works(high)) return null
    var left = low
    var right = high
    while (left < right) {
        val middle = midpointFloor(left, right)
        if (works(middle)) right = middle else left = middle + 1
    }
    return left
}

fun lastTrue(low: Long, high: Long, works: (Long) -> Boolean): Long? {
    require(low <= high)
    if (!works(low)) return null
    var left = low
    var right = high
    while (left < right) {
        val middle = midpointCeil(left, right)
        if (works(middle)) left = middle else right = middle - 1
    }
    return left
}

fun canFinish(piles: IntArray, hours: Long, rate: Long): Boolean {
    require(hours >= 0 && rate > 0 && piles.all { it > 0 })
    var used = 0L
    for (pile in piles) {
        val value = pile.toLong()
        val needed = value / rate + if (value % rate == 0L) 0L else 1L
        if (needed > hours - used) return false
        used += needed
    }
    return true
}

fun minSpeed(piles: IntArray, hours: Long): Int? {
    require(hours >= 0 && piles.all { it > 0 })
    if (piles.isEmpty()) return 0
    if (hours < piles.size.toLong()) return null
    return firstTrue(1L, piles.max().toLong()) { canFinish(piles, hours, it) }!!.toInt()
}

fun integerSqrt(value: Long): Long {
    require(value >= 0)
    return lastTrue(0L, value) { it == 0L || it <= value / it }!!
}

fun main() {
    check(search(intArrayOf(1, 3, 5, 7, 9, 11, 13), 7) == 3)
    val repeated = intArrayOf(1, 2, 4, 4, 4, 4, 5, 6)
    check(lowerBound(repeated, 4) == 2)
    check(upperBound(repeated, 4) == 6)
    check(minSpeed(intArrayOf(3, 6, 7, 11), 8L) == 4)
    check(minSpeed(intArrayOf(Int.MAX_VALUE), 1L) == Int.MAX_VALUE)
    check(minSpeed(intArrayOf(3, 6, 7, 11), 3L) == null)
    check(minSpeed(intArrayOf(), 0L) == 0)
    check(lastTrue(1L, 10L) { it <= 5L } == 5L)
    check(integerSqrt(50L) == 7L)
    println("9 binary-pattern Kotlin main assertions passed")
}
