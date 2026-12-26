package sparses

private fun checkBounds(n: Int, left: Int, right: Int) {
    require(left >= 0 && left < right && right <= n) { "Nonempty half-open range required" }
}
private fun floorLog(n: Int): Int { require(n > 0); return 31 - Integer.numberOfLeadingZeros(n) }

/** Immutable summaries and a pure associative combine are caller contracts. */
class SparseTable<T>(values: List<T>, private val combine: (T, T) -> T) {
    private val source = values.toList()
    private val rows = mutableListOf<List<T>>()
    init {
        if (source.isNotEmpty()) rows.add(source)
        var width = 2L
        while (width <= source.size.toLong()) {
            val half = (width / 2).toInt()
            val old = rows.last()
            rows.add(List(source.size - width.toInt() + 1) { i -> combine(old[i], old[i + half]) })
            width *= 2
        }
    }
    /** Associativity AND idempotence required; no commutativity requirement in 1D. */
    fun overlap(left: Int, right: Int): T {
        checkBounds(source.size, left, right)
        val k = floorLog(right - left)
        return combine(rows[k][left], rows[k][right - (1 shl k)])
    }
    /** Ordered disjoint decomposition for any associative operation; no identity required. */
    fun ordered(left: Int, right: Int): T {
        checkBounds(source.size, left, right)
        var position = left
        var k = floorLog(right - position)
        var result = rows[k][position]
        position += 1 shl k
        while (position < right) {
            k = floorLog(right - position)
            result = combine(result, rows[k][position])
            position += 1 shl k
        }
        return result
    }
    fun storedCells(): Long = rows.sumOf { it.size.toLong() }
}

class DisjointSparseTable<T>(values: List<T>, private val combine: (T, T) -> T) {
    private val source = values.toList()
    private val rows = mutableListOf<List<T>>()
    init {
        val levels = if (source.size <= 1) 0 else floorLog(source.size - 1) + 1
        for (k in 0 until levels) {
            val row = source.toMutableList()
            val half = 1L shl k
            var start = 0L
            while (start < source.size) {
                val middle = minOf(start + half, source.size.toLong()).toInt()
                val end = minOf(start + 2 * half, source.size.toLong()).toInt()
                for (i in middle - 2 downTo start.toInt()) row[i] = combine(source[i], row[i + 1])
                for (i in middle + 1 until end) row[i] = combine(row[i - 1], source[i])
                start += 2 * half
            }
            rows.add(row)
        }
    }
    fun query(left: Int, right: Int): T {
        checkBounds(source.size, left, right)
        if (right - left == 1) return source[left]
        val k = floorLog(left xor (right - 1))
        return combine(rows[k][left], rows[k][right - 1])
    }
}

class Min2D(matrix: Array<IntArray>) {
    private val n = matrix.size
    private val m = if (n == 0) 0 else matrix[0].size
    private val levels = mutableMapOf<Pair<Int, Int>, Array<IntArray>>()
    init {
        require(matrix.all { it.size == m }) { "Rectangular matrix required" }
        val nx = if (n == 0) 0 else floorLog(n) + 1
        val ny = if (m == 0) 0 else floorLog(m) + 1
        for (x in 0 until nx) for (y in 0 until ny) {
            val h = 1 shl x
            val w = 1 shl y
            val grid = when {
                x == 0 && y == 0 -> Array(n) { matrix[it].copyOf() }
                y > 0 -> {
                    val old = levels.getValue(x to y - 1)
                    Array(n - h + 1) { i -> IntArray(m - w + 1) { j -> minOf(old[i][j], old[i][j + w / 2]) } }
                }
                else -> {
                    val old = levels.getValue(x - 1 to 0)
                    Array(n - h + 1) { i -> IntArray(m) { j -> minOf(old[i][j], old[i + h / 2][j]) } }
                }
            }
            levels[x to y] = grid
        }
    }
    fun query(top: Int, left: Int, bottom: Int, right: Int): Int {
        checkBounds(n, top, bottom); checkBounds(m, left, right)
        val x = floorLog(bottom - top); val y = floorLog(right - left)
        val grid = levels.getValue(x to y)
        val i = bottom - (1 shl x); val j = right - (1 shl y)
        return minOf(minOf(grid[top][left], grid[i][left]), minOf(grid[top][j], grid[i][j]))
    }
}

/** Parent indices describe one connected rooted tree; the root has parent -1. */
class LCA(parents: IntArray) {
    private val n = parents.size
    private val first = IntArray(n) { -1 }
    private val euler = mutableListOf<Int>()
    private val depths = mutableListOf<Int>()
    private val rmq: SparseTable<Int>
    private data class Frame(val vertex: Int, val depth: Int, var next: Int = 0)
    init {
        require(n > 0 && parents.count { it == -1 } == 1)
        val children = List(n) { mutableListOf<Int>() }
        for (i in parents.indices) if (parents[i] != -1) {
            require(parents[i] in parents.indices && parents[i] != i)
            children[parents[i]].add(i)
        }
        fun emit(v: Int, d: Int) {
            if (first[v] == -1) first[v] = euler.size
            euler.add(v); depths.add(d)
        }
        val root = parents.indexOf(-1)
        val stack = ArrayDeque<Frame>(); stack.addLast(Frame(root, 0)); emit(root, 0)
        while (stack.isNotEmpty()) {
            val frame = stack.last()
            if (frame.next < children[frame.vertex].size) {
                val child = children[frame.vertex][frame.next++]
                emit(child, frame.depth + 1); stack.addLast(Frame(child, frame.depth + 1))
            } else {
                stack.removeLast()
                if (stack.isNotEmpty()) emit(stack.last().vertex, stack.last().depth)
            }
        }
        require(first.all { it >= 0 }) { "Disconnected or cyclic parent relation" }
        rmq = SparseTable(euler.indices.toList()) { a, b ->
            if (depths[a] < depths[b] || depths[a] == depths[b] && a <= b) a else b
        }
    }
    fun query(u: Int, v: Int): Int {
        require(u in 0 until n && v in 0 until n)
        return euler[rmq.overlap(minOf(first[u], first[v]), maxOf(first[u], first[v]) + 1)]
    }
    fun eulerLength(): Int = euler.size
}

fun slidingMax(values: IntArray, width: Int): IntArray {
    require(width in 1..values.size)
    val table = SparseTable(values.toList(), ::maxOf)
    return IntArray(values.size - width + 1) { table.overlap(it, it + width) }
}
