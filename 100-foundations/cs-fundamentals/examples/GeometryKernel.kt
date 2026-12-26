package geometrystudy

import java.math.BigInteger

data class GPoint(val x: BigInteger, val y: BigInteger) : Comparable<GPoint> {
    constructor(x: Long, y: Long) : this(BigInteger.valueOf(x), BigInteger.valueOf(y))
    override fun compareTo(other: GPoint): Int = x.compareTo(other.x).takeIf { it != 0 } ?: y.compareTo(other.y)
    operator fun minus(other: GPoint) = GPoint(x - other.x, y - other.y)
}
fun cross(a: GPoint, b: GPoint): BigInteger = a.x * b.y - a.y * b.x
fun turn(a: GPoint, b: GPoint, c: GPoint): BigInteger = cross(b-a,c-a)
fun distanceSquared(a: GPoint, b: GPoint): BigInteger {
    val d = a-b
    return d.x*d.x + d.y*d.y
}
fun onSegment(a: GPoint, b: GPoint, p: GPoint): Boolean =
    turn(a,b,p).signum() == 0 && p.x in minOf(a.x,b.x)..maxOf(a.x,b.x) && p.y in minOf(a.y,b.y)..maxOf(a.y,b.y)
fun twiceArea(points: List<GPoint>): BigInteger {
    if (points.isEmpty()) return BigInteger.ZERO
    return points.indices.fold(BigInteger.ZERO) { sum,i -> sum + cross(points[i],points[(i+1)%points.size]) }
}
fun hull(points: List<GPoint>, keepCollinear: Boolean = false): List<GPoint> {
    val sorted = points.distinct().sorted()
    if (sorted.size <= 2) return sorted
    if (sorted.all { turn(sorted.first(),sorted.last(),it).signum() == 0 })
        return if (keepCollinear) sorted else listOf(sorted.first(),sorted.last())
    fun chain(order: List<GPoint>): List<GPoint> {
        val result = mutableListOf<GPoint>()
        for (p in order) {
            while (result.size >= 2) {
                val sign = turn(result[result.size-2],result.last(),p).signum()
                if (sign > 0 || (keepCollinear && sign == 0)) break
                result.removeAt(result.lastIndex)
            }
            result.add(p)
        }
        return result.dropLast(1)
    }
    return chain(sorted) + chain(sorted.asReversed())
}
