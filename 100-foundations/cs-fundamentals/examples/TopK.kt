package topk

import java.math.BigInteger
import java.util.PriorityQueue
import kotlin.random.Random

private fun cardinality(k: Int, size: Int) { require(k >= 0 && k <= size) }
private fun rank(k: Int, size: Int) { require(k >= 1 && k <= size) }

fun findKthLargestHeap(values: IntArray, k: Int): Int {
    rank(k, values.size)
    val heap = PriorityQueue<Int>()
    for (value in values) {
        if (heap.size < k) heap.offer(value)
        else if (value > heap.peek()) { heap.poll(); heap.offer(value) }
    }
    return heap.peek()
}

fun findKthLargestQuickSelect(values: IntArray, k: Int, seed: Int = 7): Int {
    rank(k, values.size)
    val random = Random(seed)
    val target = values.size - k
    var left = 0
    var right = values.lastIndex
    fun swap(i: Int, j: Int) {
        val held = values[i]; values[i] = values[j]; values[j] = held
    }
    while (left <= right) {
        val pivot = values[left + random.nextInt(right - left + 1)]
        var lo = left
        var i = left
        var hi = right
        while (i <= hi) {
            when {
                values[i] < pivot -> { swap(lo, i); lo++; i++ }
                values[i] > pivot -> { swap(i, hi); hi-- }
                else -> i++
            }
        }
        when {
            target < lo -> right = lo - 1
            target > hi -> left = hi + 1
            else -> return values[target]
        }
    }
    error("partition invariant violated")
}

private data class Frequency(val key: Int, val count: Int, val first: Int)
private fun frequencies(values: IntArray): List<Frequency> {
    val counts = linkedMapOf<Int, Int>()
    for (value in values) counts[value] = (counts[value] ?: 0) + 1
    return counts.entries.mapIndexed { first, item -> Frequency(item.key, item.value, first) }
}
private val frequencyBest = compareByDescending<Frequency> { it.count }.thenBy { it.first }
private val frequencyWorst = compareBy<Frequency> { it.count }.thenByDescending { it.first }

fun topKFrequentHeap(values: IntArray, k: Int): IntArray {
    val counts = frequencies(values)
    cardinality(k, counts.size)
    if (k == 0) return intArrayOf()
    val heap = PriorityQueue(frequencyWorst)
    for (entry in counts) {
        heap.offer(entry)
        if (heap.size > k) heap.poll()
    }
    return heap.sortedWith(frequencyBest).map { it.key }.toIntArray()
}

fun topKFrequentBucket(values: IntArray, k: Int): IntArray {
    val counts = frequencies(values)
    cardinality(k, counts.size)
    if (k == 0) return intArrayOf()
    // Frequency f uses index f-1, avoiding an unused extra bucket.
    val buckets = Array(values.size) { mutableListOf<Int>() }
    for (entry in counts) buckets[entry.count - 1].add(entry.key)
    val result = IntArray(k)
    var size = 0
    for (bucket in buckets.reversed()) {
        for (key in bucket) {
            result[size++] = key
            if (size == k) return result
        }
    }
    error("frequency invariant violated")
}

fun exactDistance(x: Int, y: Int): BigInteger =
    BigInteger.valueOf(x.toLong()).pow(2).add(BigInteger.valueOf(y.toLong()).pow(2))
private data class PointCandidate(val index: Int, val x: Int, val y: Int, val distance: BigInteger)
private val pointBest = compareBy<PointCandidate> { it.distance }.thenBy { it.index }
private val pointWorst = Comparator<PointCandidate> { a, b -> pointBest.compare(b, a) }

fun kClosest(points: Array<IntArray>, k: Int): Array<IntArray> {
    require(points.all { it.size == 2 }) { "two coordinates required" }
    cardinality(k, points.size)
    if (k == 0) return emptyArray()
    val heap = PriorityQueue(pointWorst)
    for ((index, point) in points.withIndex()) {
        val entry = PointCandidate(index, point[0], point[1], exactDistance(point[0], point[1]))
        heap.offer(entry)
        if (heap.size > k) heap.poll()
    }
    return heap.sortedWith(pointBest).map { intArrayOf(it.x, it.y) }.toTypedArray()
}

class KthLargest(private val k: Int, values: IntArray = intArrayOf()) {
    private val heap = PriorityQueue<Int>()
    init {
        require(k > 0)
        for (value in values) add(value)
    }
    fun add(value: Int): Int? {
        if (heap.size < k) heap.offer(value)
        else if (value > heap.peek()) { heap.poll(); heap.offer(value) }
        return if (heap.size == k) heap.peek() else null
    }
    fun retained(): Int = heap.size
}

fun frequencySort(text: String): String {
    val counts = frequencies(text.codePoints().toArray())
    val heap = PriorityQueue(frequencyBest)
    heap.addAll(counts)
    val result = StringBuilder()
    while (heap.isNotEmpty()) {
        val entry = heap.poll()
        repeat(entry.count) { result.appendCodePoint(entry.key) }
    }
    return result.toString()
}

fun reorganizeOrNull(text: String): String? {
    val points = text.codePoints().toArray()
    val counts = frequencies(points)
    if ((counts.maxOfOrNull { it.count } ?: 0).toLong() > (points.size.toLong() + 1) / 2) return null
    val heap = PriorityQueue(frequencyBest)
    heap.addAll(counts)
    var held: Frequency? = null
    val result = StringBuilder()
    var emitted = 0
    while (heap.isNotEmpty()) {
        val current = heap.poll()
        result.appendCodePoint(current.key)
        emitted++
        val previous = held
        if (previous != null && previous.count > 0) heap.offer(previous)
        held = current.copy(count = current.count - 1)
    }
    return if (emitted == points.size) result.toString() else null
}

// Legacy task adapter uses the same empty string for failure and valid empty input.
fun reorganizeString(text: String): String = reorganizeOrNull(text).orEmpty()

fun main() {
    val values = intArrayOf(3, 2, 1, 5, 6, 4)
    check(findKthLargestHeap(values, 2) == 5)
    check(findKthLargestQuickSelect(values.copyOf(), 2) == 5)
    check(topKFrequentHeap(intArrayOf(1, 1, 1, 2, 2, 3), 2).contentEquals(intArrayOf(1, 2)))
    check(topKFrequentBucket(intArrayOf(1, 1, 1, 2, 2, 3), 2).contentEquals(intArrayOf(1, 2)))
    check(kClosest(arrayOf(intArrayOf(1, 3), intArrayOf(-2, 2), intArrayOf(5, -1)), 2)[0].contentEquals(intArrayOf(-2, 2)))
    val stream = KthLargest(3)
    check(listOf(4, 5, 8, 2, 3, 10).map { stream.add(it) } == listOf(null, null, 4, 4, 4, 5))
    check(frequencySort("K🙂K🙂a") == "KK🙂🙂a")
    check(reorganizeOrNull("aaabc") != null && reorganizeOrNull("aaaabc") == null)
    println("8 Kotlin top-k main assertions passed")
}
