package walkthroughstudy

import java.math.BigInteger
import geometrystudy.GPoint
import geometrystudy.cross
import geometrystudy.onSegment
import geometrystudy.turn
import geometrystudy.hull
import geometrystudy.twiceArea
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.roundToLong

private val ZERO = BigInteger.ZERO
fun matrixChain(dimensions: IntArray): BigInteger {
    val p = dimensions.copyOf(); require(p.all { it > 0 })
    val n = maxOf(0, p.size - 1)
    if (n == 0) return ZERO
    val dp = Array(n) { Array(n) { ZERO } }
    for (length in 2..n) for (i in 0..n-length) {
        val j = i + length - 1
        dp[i][j] = (i until j).minOf { k ->
            dp[i][k] + dp[k+1][j] + BigInteger.valueOf(p[i].toLong()) * BigInteger.valueOf(p[k+1].toLong()) * BigInteger.valueOf(p[j+1].toLong())
        }
    }
    return dp[0][n-1]
}
fun minCuts(text: String): Int {
    val n = text.length
    if (n == 0) return 0
    val palindrome = Array(n) { BooleanArray(n) }
    for (length in 1..n) for (i in 0..n-length) {
        val j = i + length - 1
        palindrome[i][j] = text[i] == text[j] && (length <= 2 || palindrome[i+1][j-1])
    }
    val dp = IntArray(Math.addExact(n, 1)) { it - 1 }
    for (end in 1..n) dp[end] = (0 until end).filter { palindrome[it][end-1] }.minOf { dp[it] + 1 }
    return dp[n]
}
fun tsp(distances: Array<IntArray>, maxCells: Long = 1_000_000): Long {
    val rows = distances.map { it.copyOf() }; val n = rows.size
    require(rows.all { it.size == n } && maxCells >= 0 && n < 31)
    require(n.toLong() * (1L shl n) <= maxCells) { "state table exceeds declared slot budget" }
    if (n < 2) return 0
    val dp = Array(1 shl n) { arrayOfNulls<Long>(n) }; dp[1][0] = 0
    for (mask in 1 until (1 shl n)) for (last in 0 until n) {
        val before = dp[mask][last] ?: continue
        for (next in 0 until n) if (mask and (1 shl next) == 0) {
            val fresh = mask or (1 shl next); val cost = before + rows[last][next]
            if (dp[fresh][next] == null || cost < dp[fresh][next]!!) dp[fresh][next] = cost
        }
    }
    return (1 until n).minOf { dp.last()[it]!! + rows[it][0] }
}
private fun tree(size: Int, edges: List<Pair<Int, Int>>): Array<List<Int>> {
    require(size >= 0)
    val saved = edges.toList(); require(saved.size == maxOf(0, size-1))
    require(saved.all { (u,v) -> u in 0 until size && v in 0 until size })
    val adj = Array(size) { mutableListOf<Int>() }
    for ((u,v) in saved) { adj[u].add(v); adj[v].add(u) }
    if (size > 0) {
        val parent = IntArray(size) { -2 }; parent[0] = -1
        val stack = ArrayDeque<Int>(); stack.addLast(0)
        while (stack.isNotEmpty()) {
            val v = stack.removeLast()
            for (u in adj[v]) {
                if (u == parent[v]) continue
                require(parent[u] == -2) { "cycle or duplicate edge" }
                parent[u] = v; stack.addLast(u)
            }
        }
        require(parent.none { it == -2 })
    }
    return Array(size) { adj[it].toList() }
}
private fun order(adj: Array<List<Int>>): Pair<IntArray, List<Int>> {
    val parent = IntArray(adj.size) { -1 }; val order = mutableListOf(0); var index = 0
    while (index < order.size) {
        val v = order[index++]
        for (u in adj[v]) if (u != parent[v]) { parent[u] = v; order.add(u) }
    }
    return parent to order
}
fun independentTreeSum(values: LongArray, edges: List<Pair<Int, Int>>): BigInteger {
    val weights = values.copyOf(); val adj = tree(weights.size, edges)
    if (weights.isEmpty()) return ZERO
    val (parent, order) = order(adj)
    val skip = Array(weights.size) { ZERO }; val take = Array(weights.size) { BigInteger.valueOf(weights[it]) }
    for (v in order.asReversed()) if (parent[v] >= 0) {
        val p = parent[v]; skip[p] += maxOf(skip[v], take[v]); take[p] += skip[v]
    }
    return maxOf(skip[0], take[0])
}
fun treeDiameter(size: Int, edges: List<Pair<Int, Int>>): Int {
    val adj = tree(size, edges); if (size == 0) return 0
    val (parent, order) = order(adj); val depth = IntArray(size); var best = 0
    for (v in order.asReversed()) {
        var first = 0; var second = 0
        for (u in adj[v]) if (u != parent[v]) {
            val candidate = depth[u] + 1
            if (candidate > first) { second = first; first = candidate } else if (candidate > second) second = candidate
        }
        depth[v] = first; best = maxOf(best, first + second)
    }
    return best
}

data class Complex(val real: Double, val imaginary: Double = 0.0) {
    operator fun plus(z: Complex) = Complex(real+z.real, imaginary+z.imaginary)
    operator fun minus(z: Complex) = Complex(real-z.real, imaginary-z.imaginary)
    operator fun times(z: Complex) = Complex(real*z.real-imaginary*z.imaginary, real*z.imaginary+imaginary*z.real)
    operator fun div(x: Double) = Complex(real/x, imaginary/x)
    fun finite() = real.isFinite() && imaginary.isFinite()
}
fun fft(values: Array<Complex>, inverse: Boolean = false): Array<Complex> {
    require(values.all { it.finite() }); val n = values.size
    require(n == 0 || n and (n-1) == 0) { "radix-two length required" }
    val a = values.copyOf(); if (n == 0) return a
    var j = 0
    for (i in 1 until n) {
        var bit = n shr 1
        while (j and bit != 0) { j = j xor bit; bit = bit shr 1 }
        j = j xor bit
        if (i < j) { val saved = a[i]; a[i] = a[j]; a[j] = saved }
    }
    var length = 2
    while (length <= n) {
        val angle = (if (inverse) -1 else 1) * 2 * PI / length
        val root = Complex(cos(angle), sin(angle))
        var start = 0
        while (start < n) {
            var power = Complex(1.0)
            for (offset in 0 until length/2) {
                val u = a[start+offset]; val v = a[start+offset+length/2] * power
                a[start+offset] = u+v; a[start+offset+length/2] = u-v; power *= root
            }
            start += length
        }
        if (length == n) break
        length = Math.multiplyExact(length, 2)
    }
    if (inverse) for (i in a.indices) a[i] = a[i] / n.toDouble()
    check(a.all { it.finite() }) { "floating transform overflow" }
    return a
}
fun convolutionReal(left: DoubleArray, right: DoubleArray): DoubleArray {
    require(left.all { it.isFinite() } && right.all { it.isFinite() })
    if (left.isEmpty() || right.isEmpty()) return DoubleArray(0)
    val size = Math.addExact(left.size, right.size) - 1; var n = 1
    while (n < size) n = Math.multiplyExact(n, 2)
    val a = fft(Array(n) { Complex(if (it < left.size) left[it] else 0.0) })
    val b = fft(Array(n) { Complex(if (it < right.size) right[it] else 0.0) })
    return fft(Array(n) { a[it]*b[it] }, true).take(size).map { it.real }.toDoubleArray()
}
const val NTT_MOD = 998244353L
const val NTT_MAX = 1 shl 23
private fun power(base: Long, exponent: Long): Long {
    var b = base; var e = exponent; var value = 1L
    while (e > 0) { if (e and 1L != 0L) value = value*b % NTT_MOD; b = b*b % NTT_MOD; e = e shr 1 }
    return value
}
fun ntt(values: LongArray, inverse: Boolean = false): LongArray {
    val n = values.size; require(n == 0 || n <= NTT_MAX && n and (n-1) == 0)
    val a = LongArray(n) { Math.floorMod(values[it], NTT_MOD) }; if (n == 0) return a
    var j = 0
    for (i in 1 until n) {
        var bit = n shr 1
        while (j and bit != 0) { j = j xor bit; bit = bit shr 1 }
        j = j xor bit
        if (i < j) { val saved = a[i]; a[i] = a[j]; a[j] = saved }
    }
    var length = 2
    while (length <= n) {
        var root = power(3, (NTT_MOD-1)/length)
        if (inverse) root = power(root, NTT_MOD-2)
        var start = 0
        while (start < n) {
            var factor = 1L
            for (offset in 0 until length/2) {
                val u = a[start+offset]; val v = a[start+offset+length/2]*factor % NTT_MOD
                a[start+offset] = (u+v)%NTT_MOD; a[start+offset+length/2] = (u-v+NTT_MOD)%NTT_MOD
                factor = factor*root%NTT_MOD
            }
            start += length
        }
        length *= 2
    }
    if (inverse) { val scale = power(n.toLong(), NTT_MOD-2); for (i in a.indices) a[i] = a[i]*scale%NTT_MOD }
    return a
}
fun convolutionMod(left: LongArray, right: LongArray): LongArray {
    if (left.isEmpty() || right.isEmpty()) return LongArray(0)
    val size = Math.addExact(left.size, right.size)-1; require(size <= NTT_MAX)
    var n = 1; while (n < size) n *= 2
    val a = ntt(LongArray(n) { if (it < left.size) left[it] else 0 })
    val b = ntt(LongArray(n) { if (it < right.size) right[it] else 0 })
    return ntt(LongArray(n) { a[it]*b[it]%NTT_MOD }, true).copyOf(size)
}
private class SumTree(values: List<BigInteger>) {
    private val width: Int
    private val sums: Array<BigInteger>
    init {
        var n = 1; while (n < values.size) n = Math.multiplyExact(n,2)
        width = n; sums = Array(Math.multiplyExact(n,2)) { ZERO }
        for (i in values.indices) sums[n+i] = values[i]
        for (i in n-1 downTo 1) sums[i] = sums[2*i]+sums[2*i+1]
    }
    fun set(index: Int, value: BigInteger) {
        var i = width+index; sums[i] = value
        while (i > 1) { i /= 2; sums[i] = sums[2*i]+sums[2*i+1] }
    }
    fun sum(start: Int, end: Int): BigInteger {
        var left = width+start; var right = width+end; var result = ZERO
        while (left < right) {
            if (left and 1 != 0) result += sums[left++]
            if (right and 1 != 0) result += sums[--right]
            left /= 2; right /= 2
        }
        return result
    }
}
class HeavyLight(values: LongArray, edges: List<Pair<Int, Int>>) {
    private val size = values.size
    private val parent: IntArray
    private val depth = IntArray(size)
    private val head = IntArray(size)
    private val position = IntArray(size)
    private val segment: SumTree
    val positions: IntArray get() = position.copyOf()
    init {
        require(size > 0); val weights = values.copyOf(); val adj = tree(size, edges)
        val (p, order) = order(adj); parent = p
        val subtree = IntArray(size) { 1 }; val heavy = IntArray(size) { -1 }
        for (v in order.drop(1)) depth[v] = depth[parent[v]]+1
        for (v in order.drop(1).asReversed()) {
            val up = parent[v]; subtree[up] += subtree[v]
            if (heavy[up] == -1 || subtree[v] > subtree[heavy[up]]) heavy[up] = v
        }
        val pending = ArrayDeque<Pair<Int,Int>>(); pending.addLast(0 to 0); var next = 0
        while (pending.isNotEmpty()) {
            val (start,h) = pending.removeLast(); var v = start
            while (v != -1) {
                head[v] = h; position[v] = next++
                for (u in adj[v]) if (u != parent[v] && u != heavy[v]) pending.addLast(u to u)
                v = heavy[v]
            }
        }
        val ordered = MutableList(size) { ZERO }
        for (v in weights.indices) ordered[position[v]] = BigInteger.valueOf(weights[v])
        segment = SumTree(ordered)
    }
    private fun vertex(v: Int) { require(v in 0 until size) }
    fun set(v: Int, value: Long) { vertex(v); segment.set(position[v], BigInteger.valueOf(value)) }
    fun pathSum(from: Int, to: Int): BigInteger {
        vertex(from); vertex(to); var a = from; var b = to; var result = ZERO
        while (head[a] != head[b]) {
            if (depth[head[a]] < depth[head[b]]) { val saved = a; a = b; b = saved }
            val h = head[a]; result += segment.sum(position[h], position[a]+1); a = parent[h]
        }
        return result+segment.sum(minOf(position[a],position[b]), maxOf(position[a],position[b])+1)
    }
}
class CentroidIndex(size: Int, edges: List<Pair<Int,Int>>) {
    private val paths: List<List<Pair<Int,Int>>>
    private val groups: List<List<List<Int>>>
    private val best: IntArray
    private val componentSize: IntArray
    private val largestPart: IntArray
    val balanceCertificates: List<Pair<Int,Int>> get() = componentSize.indices.map { componentSize[it] to largestPart[it] }
    init {
        require(size > 0); val adj = tree(size, edges)
        val removed = BooleanArray(size); val routes = List(size) { mutableListOf<Pair<Int,Int>>() }
        val branches = MutableList<List<List<Int>>>(size) { emptyList() }
        componentSize = IntArray(size); largestPart = IntArray(size)
        val tasks = ArrayDeque<Int>(); tasks.addLast(0)
        while (tasks.isNotEmpty()) {
            val seed = tasks.removeLast(); val order = mutableListOf(seed); val parent = mutableMapOf(seed to -1); var at = 0
            while (at < order.size) {
                val v = order[at++]
                for (u in adj[v]) if (!removed[u] && u != parent[v]) { parent[u] = v; order.add(u) }
            }
            val sub = order.associateWith { 1 }.toMutableMap()
            for (v in order.drop(1).asReversed()) sub[parent.getValue(v)] = sub.getValue(parent.getValue(v))+sub.getValue(v)
            fun largest(v: Int): Int = maxOf(order.size-sub.getValue(v), adj[v].filter { !removed[it] && parent[it] == v }.maxOfOrNull { sub.getValue(it) } ?: 0)
            val parts = order.associateWith { largest(it) }
            val centre = order.minWith(compareBy<Int> { parts.getValue(it) }.thenBy { it })
            componentSize[centre] = order.size; largestPart[centre] = parts.getValue(centre); routes[centre].add(centre to 0)
            val saved = mutableListOf<List<Int>>()
            for (child in adj[centre]) if (!removed[child]) {
                val distances = mutableListOf<Int>(); val stack = ArrayDeque<Triple<Int,Int,Int>>(); stack.addLast(Triple(child,centre,1))
                while (stack.isNotEmpty()) {
                    val (v,p,d) = stack.removeLast(); routes[v].add(centre to d); distances.add(d)
                    for (u in adj[v]) if (u != p && !removed[u]) stack.addLast(Triple(u,v,d+1))
                }
                saved.add(distances.toList())
            }
            branches[centre] = saved.toList(); removed[centre] = true
            for (u in adj[centre]) if (!removed[u]) tasks.addLast(u)
        }
        paths = routes.map { it.toList() }; groups = branches.toList(); best = IntArray(size) { Int.MAX_VALUE }
    }
    private fun vertex(v: Int) { require(v in paths.indices) }
    fun activate(v: Int) { vertex(v); for ((c,d) in paths[v]) best[c] = minOf(best[c],d) }
    fun nearest(v: Int): Int? {
        vertex(v)
        return paths[v].filter { best[it.first] != Int.MAX_VALUE }.minOfOrNull { (c,d) -> d.toLong()+best[c] }?.let { Math.toIntExact(it) }
    }
    fun countPairs(distance: Int): Long {
        require(distance >= 0); var result = 0L
        for (branches in groups) {
            val seen = mutableMapOf(0 to 1L)
            for (branch in branches) {
                for (d in branch) result += seen.getOrDefault(distance-d,0)
                for (d in branch) seen[d] = seen.getOrDefault(d,0)+1
            }
        }
        return result
    }
}

enum class Location { INSIDE, OUTSIDE, BOUNDARY }
fun locateWalk(points: List<GPoint>, q: GPoint): Location {
    var winding = 0
    for (i in points.indices) {
        val a = points[i]; val b = points[(i+1)%points.size]
        if (onSegment(a,b,q)) return Location.BOUNDARY
        if (a.y <= q.y && q.y < b.y && turn(a,b,q).signum() > 0) winding++
        else if (b.y <= q.y && q.y < a.y && turn(a,b,q).signum() < 0) winding--
    }
    return if (winding == 0) Location.OUTSIDE else Location.INSIDE
}
data class RationalPoint(val xNumerator: BigInteger, val yNumerator: BigInteger, val denominator: BigInteger) {
    init { require(denominator.signum() > 0 && xNumerator.abs().gcd(yNumerator.abs()).gcd(denominator) == BigInteger.ONE) }
}
private fun rationalPoint(x: BigInteger,y: BigInteger,d: BigInteger): RationalPoint {
    require(d != ZERO)
    val sign = BigInteger.valueOf(d.signum().toLong()); val g = x.abs().gcd(y.abs()).gcd(d.abs())
    return RationalPoint(x/g*sign,y/g*sign,d.abs()/g)
}
data class SegmentHit(val kind: String, val points: List<RationalPoint> = emptyList())
fun lineIntersection(a: GPoint,b: GPoint,c: GPoint,d: GPoint): RationalPoint? {
    require(a != b && c != d) { "two nondegenerate lines required" }
    val r = b-a; val s = d-c; val denominator = cross(r,s)
    if (denominator == ZERO) return null // No unique intersection of these infinite lines.
    val t = cross(c-a,s)
    return rationalPoint(a.x*denominator+r.x*t,a.y*denominator+r.y*t,denominator)
}
fun segmentIntersection(a: GPoint,b: GPoint,c: GPoint,d: GPoint): SegmentHit {
    val r = b-a; val s = d-c; val denominator = cross(r,s)
    if (denominator != ZERO) {
        val sign = BigInteger.valueOf(denominator.signum().toLong()); val limit = denominator.abs()
        val t = cross(c-a,s)*sign; val u = cross(c-a,r)*sign
        return if (t in ZERO..limit && u in ZERO..limit) SegmentHit("point",listOf(lineIntersection(a,b,c,d)!!)) else SegmentHit("empty")
    }
    val shared = listOf(a,b,c,d).distinct().filter { onSegment(a,b,it) && onSegment(c,d,it) }.sorted()
    if (shared.isEmpty()) return SegmentHit("empty")
    val ends = if (shared.size == 1) shared else listOf(shared.first(),shared.last())
    return SegmentHit(if (ends.size == 1) "point" else "overlap",ends.map { rationalPoint(it.x,it.y,BigInteger.ONE) })
}

fun main() {
    check(matrixChain(intArrayOf(2000,2000,2000,1)) == BigInteger.valueOf(8_000_000))
    check(minCuts("aab") == 1 && minCuts("") == 0)
    check(tsp(arrayOf(intArrayOf(0,600_000_000),intArrayOf(600_000_000,0))) == 1_200_000_000L)
    val edges = listOf(0 to 1,0 to 2,1 to 3)
    check(independentTreeSum(longArrayOf(10,5,6,3),edges) == BigInteger.valueOf(13))
    check(treeDiameter(4,edges) == 3)
    check(convolutionReal(doubleArrayOf(1.0,2.0,3.0),doubleArrayOf(4.0,5.0)).map { it.roundToLong() } == listOf(4L,13L,22L,15L))
    check(convolutionReal(doubleArrayOf(-2.0),doubleArrayOf(1.0)).single() == -2.0)
    check(convolutionMod(longArrayOf(-2),longArrayOf(1)).single() == NTT_MOD-2)
    val h = HeavyLight(longArrayOf(10,20,30,40,50,60),listOf(0 to 1,0 to 2,1 to 3,1 to 4,2 to 5))
    check(h.pathSum(3,5) == BigInteger.valueOf(160))
    h.set(1,-20); check(h.pathSum(3,5) == BigInteger.valueOf(120))
    val c = CentroidIndex(4,listOf(0 to 1,1 to 2,2 to 3))
    check(c.nearest(0) == null)
    c.activate(3); check(c.nearest(0) == 3)
    check(c.countPairs(2) == 2L)
    check(c.balanceCertificates.all { (size,part) -> part <= size/2 })
    val polygon = hull(listOf(GPoint(0,0),GPoint(4,0),GPoint(2,3)))
    check(twiceArea(polygon).signum() > 0 && locateWalk(polygon,GPoint(2,1)) == Location.INSIDE)
    check(locateWalk(listOf(GPoint(0,0),GPoint(2,0),GPoint(2,2),GPoint(0,2)),GPoint(2,1)) == Location.BOUNDARY)
    check(segmentIntersection(GPoint(0,0),GPoint(2,2),GPoint(0,2),GPoint(2,0)).kind == "point")
    println("17 Kotlin advanced-walkthrough main assertions passed")
}
