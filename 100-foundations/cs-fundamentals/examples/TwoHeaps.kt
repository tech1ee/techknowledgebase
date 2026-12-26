package twoheaps

import java.util.PriorityQueue

class MedianFinder {
    private val lower = PriorityQueue<Int>(reverseOrder())
    private val upper = PriorityQueue<Int>()
    fun addNum(value: Int) {
        if (lower.isEmpty() || value <= lower.peek()) lower.add(value) else upper.add(value)
        if (lower.size > upper.size+1) upper.add(lower.remove())
        else if (upper.size > lower.size) lower.add(upper.remove())
    }
    fun findMedian(): Double {
        require(lower.isNotEmpty()) { "median of empty input" }
        return if (lower.size > upper.size) lower.peek().toDouble()
        else (lower.peek().toLong()+upper.peek().toLong())/2.0
    }
}

private data class Key(val value: Int, val id: Long) : Comparable<Key> {
    override fun compareTo(other: Key): Int = compareValuesBy(this,other,{it.value},{it.id})
}

class SlidingMedian(val width: Int) {
    init { require(width >= 1) }
    private val lower = PriorityQueue<Key>(reverseOrder())
    private val upper = PriorityQueue<Key>()
    private val live = LinkedHashMap<Long,Int>()
    private val side = HashMap<Long,Boolean>()
    private var lowerSize = 0
    private var upperSize = 0
    private var nextId = 0L
    var rebuilds = 0L; private set
    var peakPhysical = 0L; private set
    val physical: Long get() = lower.size.toLong()+upper.size
    val liveSize: Int get() = live.size

    private fun prune(queue: PriorityQueue<Key>) {
        while (queue.isNotEmpty() && !live.containsKey(queue.peek().id)) queue.remove()
    }
    private fun balance() {
        prune(lower);prune(upper)
        while (lowerSize > upperSize+1) {
            prune(lower)
            val key=lower.remove();upper.add(key);side[key.id]=false
            lowerSize--;upperSize++
        }
        while (upperSize > lowerSize) {
            prune(upper)
            val key=upper.remove();lower.add(key);side[key.id]=true
            upperSize--;lowerSize++
        }
        prune(lower);prune(upper)
    }
    private fun rebuild() {
        val keys=live.map { Key(it.value,it.key) }.sorted()
        val cut=keys.size/2+keys.size%2
        lower.clear();upper.clear();side.clear()
        for ((i,key) in keys.withIndex()) {
            if (i < cut) { lower.add(key);side[key.id]=true }
            else { upper.add(key);side[key.id]=false }
        }
        lowerSize=cut;upperSize=keys.size-cut;rebuilds++
    }
    fun push(value: Int): Double {
        check(nextId < Long.MAX_VALUE) { "occurrence identity exhausted" }
        if (live.size == width) {
            val id=live.keys.first();live.remove(id)
            if (side.remove(id) == true) lowerSize-- else upperSize--
            balance()
        }
        val key=Key(value,nextId++)
        live[key.id]=value;prune(lower)
        if (lower.isEmpty() || key <= lower.peek()) {
            lower.add(key);side[key.id]=true;lowerSize++
        } else { upper.add(key);side[key.id]=false;upperSize++ }
        balance()
        peakPhysical=maxOf(peakPhysical,physical)
        if (physical > 2L*width) rebuild()
        return median()
    }
    fun median(): Double {
        require(live.isNotEmpty()) { "median of empty input" }
        return if (lowerSize > upperSize) lower.peek().value.toDouble()
        else (lower.peek().value.toLong()+upper.peek().value.toLong())/2.0
    }
}

fun medianSlidingWindow(values: IntArray, width: Int): DoubleArray {
    require(width >= 1 && width <= values.size)
    val state=SlidingMedian(width)
    val result=DoubleArray(values.size-width+1)
    for (i in values.indices) {
        val median=state.push(values[i])
        if (i >= width-1) result[i-width+1]=median
    }
    return result
}

private data class Project(val required: Int,val profit: Int,val id: Int)
fun findMaximizedCapital(k: Int,w: Int,profits: IntArray,capital: IntArray): Long {
    require(k >= 0 && w >= 0 && profits.size == capital.size && capital.all { it >= 0 })
    val locked=PriorityQueue<Project>(compareBy<Project> { it.required }.thenBy { it.id })
    for (i in profits.indices) locked.add(Project(capital[i],profits[i],i))
    val available=PriorityQueue<Project>(compareByDescending<Project> { it.profit }.thenBy { it.id })
    var current=w.toLong()
    repeat(minOf(k,profits.size)) {
        while (locked.isNotEmpty() && locked.peek().required.toLong() <= current)
            available.add(locked.remove())
        if (available.isEmpty() || available.peek().profit <= 0) return current
        current += available.remove().profit.toLong()
    }
    return current
}

fun findRightInterval(intervals: Array<IntArray>): IntArray {
    for (row in intervals) require(row.size == 2 && row[0] <= row[1])
    val starts=PriorityQueue(intervals.mapIndexed { i,row -> Key(row[0],i.toLong()) })
    val ends=PriorityQueue(intervals.mapIndexed { i,row -> Key(row[1],i.toLong()) })
    val result=IntArray(intervals.size) { -1 }
    while (ends.isNotEmpty()) {
        val end=ends.remove()
        while (starts.isNotEmpty() && starts.peek().value < end.value) starts.remove()
        if (starts.isNotEmpty()) result[end.id.toInt()]=starts.peek().id.toInt()
    }
    return result
}

fun main() {
    val finder=MedianFinder()
    check(listOf(1,5,2,10,3).map { finder.addNum(it);finder.findMedian() } == listOf(1.0,3.0,2.0,3.5,3.0))
    val large=MedianFinder();large.addNum(Int.MAX_VALUE);large.addNum(Int.MAX_VALUE)
    check(large.findMedian()==Int.MAX_VALUE.toDouble())
    check(medianSlidingWindow(intArrayOf(1,3,-1,-3,5,3,6,7),3).contentEquals(doubleArrayOf(1.0,-1.0,-1.0,3.0,5.0,6.0)))
    check(medianSlidingWindow(intArrayOf(1,2,3,4),3).contentEquals(doubleArrayOf(2.0,3.0)))
    check(findMaximizedCapital(2,0,intArrayOf(1,2,3),intArrayOf(0,1,1))==4L)
    check(findMaximizedCapital(2,0,intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE),intArrayOf(0,0))==4294967294L)
    check(findRightInterval(arrayOf(intArrayOf(1,2),intArrayOf(2,3),intArrayOf(3,4))).contentEquals(intArrayOf(1,2,-1)))
    check(findRightInterval(arrayOf(intArrayOf(1,1),intArrayOf(1,2))).contentEquals(intArrayOf(0,-1)))
    println("8 Kotlin two-heaps main assertions passed")
}
