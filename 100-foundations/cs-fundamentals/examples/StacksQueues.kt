package stacksqueues

fun balancedBrackets(text: String, ignoreOther: Boolean = false): Boolean {
    val stack = ArrayDeque<Char>()
    for (symbol in text) {
        when (symbol) {
            '(', '[', '{' -> stack.addLast(symbol)
            ')', ']', '}' -> {
                val expected = when (symbol) { ')' -> '('; ']' -> '['; else -> '{' }
                if (stack.isEmpty() || stack.removeLast() != expected) return false
            }
            else -> if (!ignoreOther) return false
        }
    }
    return stack.isEmpty()
}

class MinStack {
    private val values = ArrayDeque<Int>()
    private val minima = ArrayDeque<Int>()
    val size: Int get() = values.size
    fun push(value: Int) {
        values.addLast(value)
        if (minima.isEmpty() || value <= minima.last()) minima.addLast(value)
    }
    fun pop(): Int {
        val removed = values.removeLast()
        if (removed == minima.last()) minima.removeLast()
        return removed
    }
    fun top(): Int = values.last()
    fun minimum(): Int = minima.last()
}

class TwoStackQueue<T> {
    private val incoming = ArrayDeque<T>()
    private val outgoing = ArrayDeque<T>()
    var movedElements = 0L
        private set
    val size: Int get() = incoming.size + outgoing.size
    fun add(value: T) {
        check(incoming.size.toLong() + outgoing.size < Int.MAX_VALUE)
        incoming.addLast(value)
    }
    private fun transferIfEmpty() {
        if (outgoing.isEmpty()) {
            while (incoming.isNotEmpty()) {
                outgoing.addLast(incoming.removeLast())
                movedElements++
            }
        }
    }
    fun remove(): T { transferIfEmpty(); return outgoing.removeLast() }
    fun peek(): T { transferIfEmpty(); return outgoing.last() }
    fun snapshot(): List<T> = outgoing.reversed() + incoming.toList()
}

class RingQueue<T>(val capacity: Int) {
    init { require(capacity > 0) }
    private val slots = arrayOfNulls<Any?>(capacity)
    private var head = 0
    var size = 0
        private set
    private fun index(offset: Int): Int = ((head.toLong() + offset) % capacity).toInt()
    fun offer(value: T): Boolean {
        if (size == capacity) return false
        slots[index(size)] = value
        size++
        return true
    }
    @Suppress("UNCHECKED_CAST")
    fun peek(): T {
        if (size == 0) throw NoSuchElementException("Empty ring")
        return slots[head] as T
    }
    fun remove(): T {
        val result = peek()
        slots[head] = null
        head = if (head == capacity - 1) 0 else head + 1
        size--
        return result
    }
    @Suppress("UNCHECKED_CAST")
    fun snapshot(): List<T> = (0 until size).map { slots[index(it)] as T }
}

/** Return first strictly greater right-side index, or -1 when absent. */
fun nextGreaterIndices(values: IntArray): IntArray {
    val answer = IntArray(values.size) { -1 }
    val candidates = ArrayDeque<Int>()
    for (index in values.indices) {
        while (candidates.isNotEmpty() && values[candidates.last()] < values[index]) {
            answer[candidates.removeLast()] = index
        }
        candidates.addLast(index)
    }
    return answer
}

fun dailyTemperatures(values: IntArray): IntArray {
    val next = nextGreaterIndices(values)
    return IntArray(values.size) { if (next[it] == -1) 0 else next[it] - it }
}

fun largestRectangle(heights: IntArray): Long {
    require(heights.all { it >= 0 })
    val stack = ArrayDeque<Int>()
    var best = 0L
    fun finish(right: Int) {
        val height = heights[stack.removeLast()].toLong()
        val left = if (stack.isEmpty()) -1 else stack.last()
        val width = right.toLong() - left - 1L
        best = maxOf(best, height * width)
    }
    for (index in heights.indices) {
        while (stack.isNotEmpty() && heights[stack.last()] > heights[index]) finish(index)
        stack.addLast(index)
    }
    // Explicit end flush: no out-of-range virtual index is stored or dereferenced.
    while (stack.isNotEmpty()) finish(heights.size)
    return best
}

fun slidingMaximum(values: IntArray, width: Int): IntArray {
    require(width in 1..values.size)
    val answer = IntArray(values.size - width + 1)
    val candidates = ArrayDeque<Int>()
    for (index in values.indices) {
        val oldest = index - width + 1
        while (candidates.isNotEmpty() && candidates.first() < oldest) candidates.removeFirst()
        while (candidates.isNotEmpty() && values[candidates.last()] <= values[index]) candidates.removeLast()
        candidates.addLast(index)
        if (index >= width - 1) answer[oldest] = values[candidates.first()]
    }
    return answer
}
