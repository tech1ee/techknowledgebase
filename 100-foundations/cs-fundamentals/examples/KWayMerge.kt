package kway

import java.util.Collections
import java.util.IdentityHashMap
import java.util.PriorityQueue

private data class Entry(val key: Long, val source: Int, val position: Int,
                         val node: ListNode? = null) : Comparable<Entry> {
    override fun compareTo(other: Entry): Int =
        compareValuesBy(this, other, { it.key }, { it.source }, { it.position })
}

private fun validateRows(rows: List<IntArray>) {
    for (row in rows) for (j in 1 until row.size)
        require(row[j-1] <= row[j]) { "rows must be nondecreasing" }
}

private fun frontier(rows: List<IntArray>, limit: Int = rows.size): PriorityQueue<Entry> {
    val entries = ArrayList<Entry>()
    for (i in 0 until minOf(limit, rows.size)) if (rows[i].isNotEmpty())
        entries.add(Entry(rows[i][0].toLong(), i, 0))
    return PriorityQueue(entries)
}

private fun advance(rows: List<IntArray>, heap: PriorityQueue<Entry>, entry: Entry) {
    val next = entry.position + 1
    if (next < rows[entry.source].size)
        heap.add(Entry(rows[entry.source][next].toLong(), entry.source, next))
}

fun mergeKSortedArrays(rows: List<IntArray>): IntArray {
    validateRows(rows)
    val heap = frontier(rows)
    val result = ArrayList<Int>()
    while (heap.isNotEmpty()) {
        val entry = heap.remove()
        result.add(entry.key.toInt())
        advance(rows, heap, entry)
    }
    return result.toIntArray()
}

class ListNode(var `val`: Int, var next: ListNode? = null)

// Trusted entry: exclusively owned, sorted, finite, acyclic, disjoint chains.
fun mergeKLists(heads: Array<ListNode?>): ListNode? {
    val entries = ArrayList<Entry>()
    for ((i, node) in heads.withIndex()) if (node != null)
        entries.add(Entry(node.`val`.toLong(), i, 0, node))
    val heap = PriorityQueue(entries)
    val dummy = ListNode(0)
    var tail = dummy
    while (heap.isNotEmpty()) {
        val entry = heap.remove()
        val node = requireNotNull(entry.node)
        val following = node.next
        tail.next = node
        tail = node
        node.next = null
        if (following != null)
            heap.add(Entry(following.`val`.toLong(), entry.source, 0, following))
    }
    return dummy.next
}

fun mergeKListsChecked(heads: Array<ListNode?>): ListNode? {
    val tails = Collections.newSetFromMap(IdentityHashMap<ListNode, Boolean>())
    for (head in heads) {
        var slow = head
        var fast = head
        while (true) {
            val next = fast?.next ?: break
            slow = slow?.next
            fast = next.next
            require(slow !== fast) { "cyclic chain" }
        }
        var node = head
        var previous: Int? = null
        var last: ListNode? = null
        while (node != null) {
            val value = node.`val`
            require(previous == null || previous <= value) { "unsorted chain" }
            previous = value
            last = node
            node = node.next
        }
        if (last != null) require(tails.add(last)) { "shared tail" }
    }
    return mergeKLists(heads)
}

private fun validateRank(rows: List<IntArray>, k: Int) {
    val total = rows.sumOf { it.size.toLong() }
    require(k >= 1 && k.toLong() <= total) { "rank must be in 1..N" }
}

private fun rankFrom(rows: List<IntArray>, k: Int, limit: Int): Int {
    val heap = frontier(rows, limit)
    var result = 0
    repeat(k) {
        val entry = heap.remove()
        result = entry.key.toInt()
        advance(rows, heap, entry)
    }
    return result
}

fun kthSmallestRows(rows: List<IntArray>, k: Int): Int {
    validateRows(rows)
    validateRank(rows, k)
    return rankFrom(rows, k, rows.size)
}

fun kthSmallest(matrix: Array<IntArray>, k: Int): Int {
    val rows = matrix.asList()
    validateRows(rows)
    val width = rows.firstOrNull()?.size ?: 0
    require(rows.all { it.size == width }) { "rectangular matrix required" }
    for (i in 1 until rows.size) for (j in 0 until width)
        require(rows[i-1][j] <= rows[i][j]) { "columns must be nondecreasing" }
    validateRank(rows, k)
    return rankFrom(rows, k, minOf(rows.size, k))
}

fun smallestRangeOrNull(rows: List<List<Int>>): IntArray? {
    for (row in rows) for (j in 1 until row.size) require(row[j-1] <= row[j])
    if (rows.isEmpty() || rows.any { it.isEmpty() }) return null
    val entries = rows.mapIndexed { i, row -> Entry(row[0].toLong(), i, 0) }
    val heap = PriorityQueue(entries)
    var high = entries.maxOf { it.key }
    var best: IntArray? = null
    var bestWidth = Long.MAX_VALUE
    while (heap.isNotEmpty()) {
        val entry = heap.remove()
        val width = high - entry.key
        if (width < bestWidth || (width == bestWidth && entry.key < requireNotNull(best)[0])) {
            bestWidth = width
            best = intArrayOf(entry.key.toInt(), high.toInt())
        }
        val next = entry.position + 1
        if (next == rows[entry.source].size) break
        val value = rows[entry.source][next].toLong()
        high = maxOf(high, value)
        heap.add(Entry(value, entry.source, next))
    }
    return best
}

fun smallestRange(rows: List<List<Int>>): IntArray =
    requireNotNull(smallestRangeOrNull(rows)) { "one nonempty row per source required" }

fun kSmallestPairs(a: IntArray, b: IntArray, k: Int): List<List<Int>> {
    validateRows(listOf(a, b))
    require(k >= 0)
    if (a.isEmpty() || b.isEmpty() || k == 0) return emptyList()
    val entries = (0 until minOf(k, a.size)).map { Entry(a[it].toLong()+b[0], it, 0) }
    val heap = PriorityQueue(entries)
    val result = ArrayList<List<Int>>()
    while (result.size < k && heap.isNotEmpty()) {
        val entry = heap.remove()
        result.add(listOf(a[entry.source], b[entry.position]))
        val next = entry.position + 1
        if (next < b.size)
            heap.add(Entry(a[entry.source].toLong()+b[next], entry.source, next))
    }
    return result
}

fun main() {
    check(mergeKSortedArrays(listOf(intArrayOf(1,4,7),intArrayOf(2,5,8),intArrayOf(3,6,9))).contentEquals((1..9).toList().toIntArray()))
    val node = mergeKListsChecked(arrayOf(ListNode(1,ListNode(4)),ListNode(2)))!!
    check(listOf(node.`val`,node.next!!.`val`,node.next!!.next!!.`val`) == listOf(1,2,4))
    check(kthSmallest(arrayOf(intArrayOf(1,5,9),intArrayOf(10,11,13),intArrayOf(12,13,15)),8) == 13)
    check(kthSmallestRows(listOf(intArrayOf(1,100),intArrayOf(),intArrayOf(0,2)),1) == 0)
    check(smallestRange(listOf(listOf(4,10,15,24,26),listOf(0,9,12,20),listOf(5,18,22,30))).contentEquals(intArrayOf(20,24)))
    check(smallestRangeOrNull(listOf(emptyList(),listOf(1))) == null)
    check(kSmallestPairs(intArrayOf(1,7,11),intArrayOf(2,4,6),3) == listOf(listOf(1,2),listOf(1,4),listOf(1,6)))
    check(kSmallestPairs(intArrayOf(Int.MIN_VALUE,0),intArrayOf(Int.MIN_VALUE,0),1) == listOf(listOf(Int.MIN_VALUE,Int.MIN_VALUE)))
    println("8 Kotlin k-way main assertions passed")
}
