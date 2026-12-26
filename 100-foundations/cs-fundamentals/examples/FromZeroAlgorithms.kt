package fromzero

import java.util.PriorityQueue

/** Functions use Kotlin/JVM Int inputs and Long aggregates with explicit domains. */
fun checkedPower(base: Long, exponent: Int = 2): Long {
    require(exponent >= 0) { "Exponent must be nonnegative" }
    var result = 1L
    repeat(exponent) { result = Math.multiplyExact(result, base) }
    return result
}

fun maximum(values: IntArray): Int {
    require(values.isNotEmpty()) { "Maximum needs at least one value" }
    var best = values[0]
    for (index in 1 until values.size) {
        if (values[index] > best) best = values[index]
    }
    return best
}

fun linearSearch(values: IntArray, target: Int): Int {
    for (index in values.indices) if (values[index] == target) return index
    return -1
}

/** Caller supplies ascending sorted input; any matching index may be returned. */
fun binarySearch(values: IntArray, target: Int): Int {
    var left = 0
    var right = values.lastIndex
    while (left <= right) {
        val middle = left + (right - left) / 2
        when {
            values[middle] < target -> left = middle + 1
            values[middle] > target -> right = middle - 1
            else -> return middle
        }
    }
    return -1
}

/** Mutates its input; the no-swap early exit makes sorted input a linear case. */
fun bubbleSort(values: IntArray) {
    for (pass in 0 until values.lastIndex) {
        var swapped = false
        for (index in 0 until values.lastIndex - pass) {
            if (values[index] > values[index + 1]) {
                val saved = values[index]
                values[index] = values[index + 1]
                values[index + 1] = saved
                swapped = true
            }
        }
        if (!swapped) return
    }
}

/** Returns a distinct array, including for empty and singleton input. */
fun mergeSort(values: IntArray): IntArray {
    if (values.size <= 1) return values.copyOf()
    val middle = values.size / 2
    val left = mergeSort(values.copyOfRange(0, middle))
    val right = mergeSort(values.copyOfRange(middle, values.size))
    val result = IntArray(values.size)
    var i = 0
    var j = 0
    var out = 0
    while (i < left.size && j < right.size) {
        result[out++] = if (left[i] <= right[j]) left[i++] else right[j++]
    }
    while (i < left.size) result[out++] = left[i++]
    while (j < right.size) result[out++] = right[j++]
    return result
}

class Stack<T : Any> {
    private val items = ArrayDeque<T>()
    fun push(value: T) { items.addLast(value) }
    fun pop(): T = items.removeLast()
    fun peek(): T = items.last()
    fun isEmpty(): Boolean = items.isEmpty()
    val size: Int get() = items.size
}

class Queue<T : Any> {
    private val items = ArrayDeque<T>()
    fun enqueue(value: T) { items.addLast(value) }
    fun dequeue(): T = items.removeFirst()
    fun peek(): T = items.first()
    fun isEmpty(): Boolean = items.isEmpty()
    val size: Int get() = items.size
}

/** Ignores non-bracket characters; only (), [] and {} affect the result. */
fun balancedBrackets(text: String): Boolean {
    val stack = Stack<Char>()
    for (character in text) {
        when (character) {
            '(', '[', '{' -> stack.push(character)
            ')', ']', '}' -> {
                if (stack.isEmpty()) return false
                val required = when (character) { ')' -> '('; ']' -> '['; else -> '{' }
                if (stack.pop() != required) return false
            }
        }
    }
    return stack.isEmpty()
}

class SinglyLinkedList<T : Any> {
    private class Link<T : Any>(val value: T, var next: Link<T>? = null)
    private var head: Link<T>? = null
    private var tail: Link<T>? = null
    var size: Int = 0
        private set

    fun addFirst(value: T) {
        val link = Link(value, head)
        head = link
        if (tail == null) tail = link
        size++
    }

    fun addLast(value: T) {
        val link = Link(value)
        val oldTail = tail
        if (oldTail == null) head = link else oldTail.next = link
        tail = link
        size++
    }

    fun removeFirstOrNull(): T? {
        val first = head ?: return null
        head = first.next
        if (head == null) tail = null
        size--
        return first.value
    }

    fun contains(value: T): Boolean {
        var current = head
        while (current != null) {
            if (current.value == value) return true
            current = current.next
        }
        return false
    }

    fun toList(): List<T> {
        val result = mutableListOf<T>()
        var current = head
        while (current != null) {
            result.add(current.value)
            current = current.next
        }
        return result
    }
}

fun factorial(n: Int): Long {
    require(n in 0..20) { "This Long factorial accepts 0 through 20" }
    return if (n == 0) 1L else n * factorial(n - 1)
}

/** Deliberately restricted so a teaching call cannot launch enormous work. */
fun fibonacciNaive(n: Int): Long {
    require(n in 0..30) { "Naive demonstration accepts 0 through 30" }
    return if (n < 2) n.toLong() else fibonacciNaive(n - 1) + fibonacciNaive(n - 2)
}

fun fibonacciMemo(n: Int): Long {
    require(n in 0..92) { "Long Fibonacci accepts 0 through 92" }
    val memo = LongArray(n + 1) { -1 }
    fun solve(index: Int): Long {
        if (index < 2) return index.toLong()
        if (memo[index] != -1L) return memo[index]
        val result = solve(index - 1) + solve(index - 2)
        memo[index] = result
        return result
    }
    return solve(n)
}

fun fibonacciTable(n: Int): Long {
    require(n in 0..92) { "Long Fibonacci accepts 0 through 92" }
    if (n < 2) return n.toLong()
    val table = LongArray(n + 1)
    table[1] = 1
    for (index in 2..n) table[index] = table[index - 1] + table[index - 2]
    return table[n]
}

fun fibonacciConstantSpace(n: Int): Long {
    require(n in 0..92) { "Long Fibonacci accepts 0 through 92" }
    if (n < 2) return n.toLong()
    var previousTwo = 0L
    var previousOne = 1L
    for (index in 2..n) {
        val current = previousTwo + previousOne
        previousTwo = previousOne
        previousOne = current
    }
    return previousOne
}

/** Each item can be used at most once; zero weight is allowed, capacity is integral. */
fun knapsack(weights: IntArray, values: IntArray, capacity: Int): Long {
    require(weights.size == values.size && capacity >= 0)
    require(weights.all { it >= 0 }) { "Weights must be nonnegative" }
    val columns = Math.addExact(capacity, 1)
    val rows = Math.addExact(weights.size, 1)
    val table = Array(rows) { LongArray(columns) }
    for (item in 1..weights.size) {
        for (room in 0..capacity) {
            var best = table[item - 1][room]
            if (weights[item - 1] <= room) {
                best = maxOf(best, table[item - 1][room - weights[item - 1]] + values[item - 1])
            }
            table[item][room] = best
        }
    }
    return table[weights.size][capacity]
}

fun undirectedGraph(size: Int, edges: List<Pair<Int, Int>>): Array<MutableList<Int>> {
    require(size >= 0)
    val graph = Array(size) { mutableListOf<Int>() }
    for ((from, to) in edges) {
        require(from in graph.indices && to in graph.indices)
        graph[from].add(to)
        graph[to].add(from)
    }
    return graph
}

fun adjacencyMatrix(size: Int, edges: List<Pair<Int, Int>>): Array<IntArray> {
    require(size >= 0)
    val graph = Array(size) { IntArray(size) }
    for ((from, to) in edges) {
        require(from in graph.indices && to in graph.indices)
        graph[from][to] = 1
        graph[to][from] = 1
    }
    return graph
}

private fun validateGraph(graph: Array<out List<Int>>, start: Int) {
    require(start in graph.indices)
    require(graph.all { neighbors -> neighbors.all { it in graph.indices } })
}

/** Recursive version is for small graphs; JVM stack space is finite. */
fun dfsRecursive(graph: Array<out List<Int>>, start: Int): List<Int> {
    validateGraph(graph, start)
    val visited = BooleanArray(graph.size)
    val result = mutableListOf<Int>()
    fun visit(vertex: Int) {
        visited[vertex] = true
        result.add(vertex)
        for (neighbor in graph[vertex]) if (!visited[neighbor]) visit(neighbor)
    }
    visit(start)
    return result
}

/** Explicit frames reproduce recursive neighbor order without JVM recursion. */
fun dfsIterative(graph: Array<out List<Int>>, start: Int): List<Int> {
    validateGraph(graph, start)
    data class Frame(val vertex: Int, var nextNeighbor: Int = 0)
    val frames = ArrayDeque<Frame>()
    val visited = BooleanArray(graph.size)
    val result = mutableListOf<Int>()
    visited[start] = true
    result.add(start)
    frames.addLast(Frame(start))
    while (frames.isNotEmpty()) {
        val frame = frames.last()
        if (frame.nextNeighbor == graph[frame.vertex].size) {
            frames.removeLast()
        } else {
            val neighbor = graph[frame.vertex][frame.nextNeighbor++]
            if (!visited[neighbor]) {
                visited[neighbor] = true
                result.add(neighbor)
                frames.addLast(Frame(neighbor))
            }
        }
    }
    return result
}

fun bfs(graph: Array<out List<Int>>, start: Int): List<Int> {
    validateGraph(graph, start)
    val visited = BooleanArray(graph.size)
    val queue = ArrayDeque<Int>()
    val result = mutableListOf<Int>()
    visited[start] = true
    queue.addLast(start)
    while (queue.isNotEmpty()) {
        val vertex = queue.removeFirst()
        result.add(vertex)
        for (neighbor in graph[vertex]) {
            if (!visited[neighbor]) {
                visited[neighbor] = true
                queue.addLast(neighbor)
            }
        }
    }
    return result
}

fun shortestUnweightedPath(graph: Array<out List<Int>>, start: Int, end: Int): List<Int> {
    validateGraph(graph, start)
    require(end in graph.indices)
    val parent = IntArray(graph.size) { -1 }
    val queue = ArrayDeque<Int>()
    parent[start] = -2
    queue.addLast(start)
    while (queue.isNotEmpty()) {
        val vertex = queue.removeFirst()
        if (vertex == end) break
        for (neighbor in graph[vertex]) {
            if (parent[neighbor] == -1) {
                parent[neighbor] = vertex
                queue.addLast(neighbor)
            }
        }
    }
    if (parent[end] == -1) return emptyList()
    val path = mutableListOf<Int>()
    var current = end
    while (current >= 0) {
        path.add(current)
        current = parent[current]
    }
    path.reverse()
    return path
}

data class WeightedEdge(val to: Int, val weight: Int)
private data class DistanceState(val distance: Long, val vertex: Int)

/** Int nonnegative weights; a simple shortest path has at most V-1 edges. */
fun dijkstra(graph: List<List<WeightedEdge>>, start: Int): LongArray {
    require(start in graph.indices)
    require(graph.all { edges -> edges.all { it.to in graph.indices && it.weight >= 0 } })
    val distances = LongArray(graph.size) { Long.MAX_VALUE }
    val pending = PriorityQueue(compareBy<DistanceState> { it.distance }.thenBy { it.vertex })
    distances[start] = 0
    pending.add(DistanceState(0, start))
    while (pending.isNotEmpty()) {
        val state = pending.remove()
        if (state.distance != distances[state.vertex]) continue
        for (edge in graph[state.vertex]) {
            val candidate = state.distance + edge.weight.toLong()
            if (candidate < distances[edge.to]) {
                distances[edge.to] = candidate
                pending.add(DistanceState(candidate, edge.to))
            }
        }
    }
    return distances
}

/** Point updates and half-open range sums; an empty tree supports query(0,0). */
class SegmentTree(values: IntArray) {
    private val count = values.size
    private var leaves = 1
    private val tree: LongArray
    init {
        while (leaves < count) leaves = Math.multiplyExact(leaves, 2)
        tree = LongArray(Math.multiplyExact(leaves, 2))
        for (index in values.indices) tree[leaves + index] = values[index].toLong()
        for (node in leaves - 1 downTo 1) tree[node] = tree[2 * node] + tree[2 * node + 1]
    }
    fun query(left: Int, right: Int): Long {
        require(0 <= left && left <= right && right <= count)
        var l = left + leaves
        var r = right + leaves
        var total = 0L
        while (l < r) {
            if (l % 2 == 1) total += tree[l++]
            if (r % 2 == 1) total += tree[--r]
            l /= 2
            r /= 2
        }
        return total
    }
    fun update(position: Int, value: Int) {
        require(position in 0 until count)
        var node = leaves + position
        tree[node] = value.toLong()
        while (node > 1) {
            node /= 2
            tree[node] = tree[2 * node] + tree[2 * node + 1]
        }
    }
}

class DisjointSets(size: Int) {
    init { require(size >= 0) }
    private val parent = IntArray(size) { it }
    private val rank = IntArray(size)
    var components: Int = size
        private set
    fun find(value: Int): Int {
        require(value in parent.indices)
        var current = value
        while (current != parent[current]) {
            parent[current] = parent[parent[current]]
            current = parent[current]
        }
        return current
    }
    fun union(first: Int, second: Int): Boolean {
        var a = find(first)
        var b = find(second)
        if (a == b) return false
        if (rank[a] < rank[b]) { val saved = a; a = b; b = saved }
        parent[b] = a
        if (rank[a] == rank[b]) rank[a]++
        components--
        return true
    }
    fun connected(first: Int, second: Int): Boolean = find(first) == find(second)
}

/** Ascending order is validated; result indices refer to the original sorted input. */
fun twoSumSorted(values: IntArray, target: Long): Pair<Int, Int>? {
    for (index in 1 until values.size) require(values[index - 1] <= values[index])
    var left = 0
    var right = values.lastIndex
    while (left < right) {
        val total = values[left].toLong() + values[right].toLong()
        when {
            total < target -> left++
            total > target -> right--
            else -> return left to right
        }
    }
    return null
}

fun maximumFixedWindowSum(values: IntArray, width: Int): Long {
    require(width in 1..values.size) { "Window width must select a nonempty interval" }
    var sum = 0L
    for (index in 0 until width) sum += values[index]
    var best = sum
    for (right in width until values.size) {
        sum += values[right].toLong() - values[right - width].toLong()
        best = maxOf(best, sum)
    }
    return best
}

/** Shortest nonempty interval of sum at least target; zero means no such interval. */
fun minimumPositiveSumLength(values: IntArray, target: Long): Int {
    require(target > 0 && values.all { it >= 0 })
    var left = 0
    var sum = 0L
    var best = Int.MAX_VALUE
    for (right in values.indices) {
        sum += values[right]
        while (sum >= target) {
            best = minOf(best, right - left + 1)
            sum -= values[left++]
        }
    }
    return if (best == Int.MAX_VALUE) 0 else best
}

fun prefixSums(values: IntArray): LongArray {
    val prefix = LongArray(Math.addExact(values.size, 1))
    for (index in values.indices) prefix[index + 1] = prefix[index] + values[index]
    return prefix
}

/** Half-open [left,right); prefix must be a zero-based array built by prefixSums. */
fun rangeSum(prefix: LongArray, left: Int, right: Int): Long {
    require(prefix.isNotEmpty() && prefix[0] == 0L)
    require(0 <= left && left <= right && right < prefix.size)
    return prefix[right] - prefix[left]
}

/** Rectangular input, including an empty matrix or zero columns. Checked Long arithmetic. */
fun prefixSums2D(values: Array<IntArray>): Array<LongArray> {
    val rows = values.size
    val columns = values.firstOrNull()?.size ?: 0
    require(values.all { it.size == columns }) { "Matrix must be rectangular" }
    val prefix = Array(Math.addExact(rows, 1)) { LongArray(Math.addExact(columns, 1)) }
    for (row in values.indices) {
        var rowSum = 0L
        for (column in 0 until columns) {
            rowSum = Math.addExact(rowSum, values[row][column].toLong())
            prefix[row + 1][column + 1] = Math.addExact(prefix[row][column + 1], rowSum)
        }
    }
    return prefix
}

/** Rectangle [top,bottom) x [left,right); prefix comes from prefixSums2D. */
fun rectangleSum(prefix: Array<LongArray>, top: Int, left: Int, bottom: Int, right: Int): Long {
    require(prefix.isNotEmpty() && prefix[0].isNotEmpty())
    val columns = prefix[0].size
    require(0 <= top && top <= bottom && bottom < prefix.size)
    require(0 <= left && left <= right && right < columns)
    val fullMinusTop = Math.subtractExact(prefix[bottom][right], prefix[top][right])
    val leftMinusOverlap = Math.subtractExact(prefix[bottom][left], prefix[top][left])
    return Math.subtractExact(fullMinusTop, leftMinusOverlap)
}
