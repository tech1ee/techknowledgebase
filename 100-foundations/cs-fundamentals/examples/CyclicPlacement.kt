package cyclicplacement

private fun IntArray.swap(i: Int, j: Int) {
    val held = this[i]
    this[i] = this[j]
    this[j] = held
}

private fun bounded(a: IntArray, low: Int, high: Int) {
    require(a.all { it in low..high }) { "key outside declared range" }
}

// A swap fills a new home; only a non-swap advances the scan cursor.
private fun place(a: IntArray, base: Int = 1) {
    var i = 0
    while (i < a.size) {
        val value = a[i]
        val inside = if (base == 1) value >= 1 && value <= a.size
                     else value >= 0 && value < a.size
        if (inside) {
            val target = value - base
            if (a[target] != value) {
                a.swap(i, target)
                continue
            }
        }
        i++
    }
}

fun cyclicSort(a: IntArray) {
    bounded(a, 1, a.size)
    place(a)
    require(a.indices.all { a[it] == it + 1 }) {
        "not a permutation; input may already be rearranged"
    }
}

fun sortedPermutationCopy(a: IntArray): IntArray = a.copyOf().also { cyclicSort(it) }

fun missingNumber(a: IntArray): Int {
    val n = a.size
    bounded(a, 0, n)
    place(a, base = 0)
    var missing = -1
    for (i in a.indices) {
        if (a[i] != i) {
            require(a[i] == n && missing == -1) {
                "keys are not distinct; input may be rearranged"
            }
            missing = i
        }
    }
    return if (missing == -1) n else missing
}

fun findDisappearedNumbers(a: IntArray): List<Int> {
    bounded(a, 1, a.size)
    place(a)
    val result = mutableListOf<Int>()
    for (i in a.indices) if (a[i] != i + 1) result.add(i + 1)
    return result
}

fun findDuplicate(a: IntArray): Int {
    require(a.size >= 2)
    bounded(a, 1, a.size - 1)
    var i = 0
    while (i < a.size) {
        val value = a[i]
        if (value == i + 1) i++
        else {
            val target = value - 1
            if (a[target] == value) return value
            a.swap(i, target)
        }
    }
    error("pigeonhole invariant violated")
}

fun excessDuplicates(a: IntArray): List<Int> {
    bounded(a, 1, a.size)
    place(a)
    val result = mutableListOf<Int>()
    for (i in a.indices) if (a[i] != i + 1) result.add(a[i])
    return result
}

// Home-slot signs deduplicate reports, then finally restores positive keys.
fun findDuplicates(a: IntArray): List<Int> {
    bounded(a, 1, a.size)
    place(a)
    val result = mutableListOf<Int>()
    try {
        for (i in a.indices) {
            val value = if (a[i] < 0) -a[i] else a[i]
            if (value != i + 1) {
                val home = value - 1
                if (a[home] > 0) {
                    result.add(value)
                    a[home] = -a[home]
                }
            }
        }
        return result
    } finally {
        for (i in a.indices) if (a[i] < 0) a[i] = -a[i]
    }
}

// Long represents the n+1 answer without relying on practical array-size limits.
fun firstMissingPositive(a: IntArray): Long {
    place(a)
    for (i in a.indices) if (a[i] != i + 1) return i.toLong() + 1
    return a.size.toLong() + 1
}

fun findCorruptPair(a: IntArray): IntArray {
    bounded(a, 1, a.size)
    place(a)
    var duplicate = -1
    var missing = -1
    for (i in a.indices) {
        if (a[i] != i + 1) {
            require(missing == -1) { "multiple missing keys; input may be rearranged" }
            duplicate = a[i]
            missing = i + 1
        }
    }
    return intArrayOf(duplicate, missing)
}

fun main() {
    val a = intArrayOf(3, 1, 5, 4, 2)
    cyclicSort(a)
    check(a.contentEquals(intArrayOf(1, 2, 3, 4, 5)))
    check(missingNumber(intArrayOf(3, 0, 1)) == 2)
    check(findDisappearedNumbers(intArrayOf(4, 3, 2, 7, 8, 2, 3, 1)) == listOf(5, 6))
    check(findDuplicate(intArrayOf(1, 3, 4, 2, 2)) == 2)
    check(findDuplicates(intArrayOf(4, 3, 2, 7, 8, 2, 3, 1)).toSet() == setOf(2, 3))
    check(firstMissingPositive(intArrayOf(3, 4, -1, 1)) == 2L)
    check(findCorruptPair(intArrayOf(3, 1, 2, 5, 2)).contentEquals(intArrayOf(2, 4)))
    val original = intArrayOf(3, 1, 2)
    check(sortedPermutationCopy(original).contentEquals(intArrayOf(1, 2, 3)) && original[0] == 3)
    println("8 Kotlin cyclic-placement main assertions passed")
}
