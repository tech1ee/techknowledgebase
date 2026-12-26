package binarypatterns
import java.math.BigInteger

fun main() {
    val names = mutableListOf<String>()
    fun verify(name: String, condition: Boolean) { check(condition) { name }; names.add(name) }
    fun rejected(block: () -> Unit): Boolean = try { block(); false } catch (_: IllegalArgumentException) { true }
    verify("any present", search(intArrayOf(1, 3, 7), 7) == 2)
    verify("any empty", search(intArrayOf(), 0) == -1)
    verify("any absent", search(intArrayOf(1, 3, 7), 2) == -1)
    verify("any singleton", search(intArrayOf(5), 5) == 0)
    val a = intArrayOf(1, 2, 4, 4, 4, 4, 5, 6)
    verify("duplicate lower", lowerBound(a, 4) == 2)
    verify("duplicate upper", upperBound(a, 4) == 6)
    verify("end sentinel", lowerBound(a, 9) == a.size)
    verify("empty boundaries", lowerBound(intArrayOf(), 0) == 0 && upperBound(intArrayOf(), 0) == 0)
    verify("boundary not membership", lowerBound(intArrayOf(1, 3), 2) == 1)
    verify("original rate", minSpeed(intArrayOf(3, 6, 7, 11), 8L) == 4)
    verify("infeasible hours", minSpeed(intArrayOf(3, 6, 7, 11), 3L) == null)
    verify("empty work", minSpeed(intArrayOf(), 0L) == 0)
    verify("invalid work", rejected { minSpeed(intArrayOf(0), 1L) } && rejected { canFinish(intArrayOf(1), 0L, 0L) })
    verify("ceiling numerator overflow regression", !canFinish(intArrayOf(Int.MAX_VALUE), 1L, 2L))
    verify("max Int rate", minSpeed(intArrayOf(Int.MAX_VALUE), 1L) == Int.MAX_VALUE)
    verify("ceiling exact", canFinish(intArrayOf(7), 3L, 3L) && !canFinish(intArrayOf(7), 2L, 3L))
    verify("last accepted", lastTrue(1, 10) { it <= 5 } == 5L)
    verify("last absent", lastTrue(1, 10) { false } == null)
    verify("first absent", firstTrue(1, 10) { false } == null)
    verify("full signed first", firstTrue(Long.MIN_VALUE, Long.MAX_VALUE) { it >= 0 } == 0L)
    verify("full signed last", lastTrue(Long.MIN_VALUE, Long.MAX_VALUE) { it <= 0 } == 0L)
    val samples = listOf(Long.MIN_VALUE, Long.MIN_VALUE + 1, -3, -1, 0, 1, 3, Long.MAX_VALUE - 1, Long.MAX_VALUE)
    val two = BigInteger.TWO
    verify("averages versus exact BigInteger", samples.all { low -> samples.filter { it >= low }.all { high ->
        val sum = BigInteger.valueOf(low).add(BigInteger.valueOf(high))
        val qr = sum.divideAndRemainder(two)
        val floor = if (sum.signum() < 0 && qr[1].signum() != 0) qr[0].subtract(BigInteger.ONE) else qr[0]
        val ceil = if (sum.signum() > 0 && qr[1].signum() != 0) qr[0].add(BigInteger.ONE) else qr[0]
        midpointFloor(low, high) == floor.toLong() && midpointCeil(low, high) == ceil.toLong()
    } })
    var calls = 0
    val edge = firstTrue(Long.MIN_VALUE, Long.MAX_VALUE) { calls++; it == Long.MAX_VALUE }
    verify("bounded full signed probes", edge == Long.MAX_VALUE && calls <= 65)
    verify("all small monotone cuts", (0L..32L).all { high -> (0L..high + 1).all { cut ->
        firstTrue(0, high) { it >= cut } == if (cut <= high) cut else null
    } })
    verify("integer square root floor", integerSqrt(50L) == 7L && integerSqrt(0L) == 0L && rejected { integerSqrt(-1L) })
    val root = integerSqrt(Long.MAX_VALUE)
    val r = BigInteger.valueOf(root)
    val n = BigInteger.valueOf(Long.MAX_VALUE)
    verify("integer square root exact certificate", r.multiply(r) <= n && r.add(BigInteger.ONE).pow(2) > n)
    verify("stdlib duplicate contract", a.binarySearch(4) in 2..5)
    val missing = intArrayOf(1, 3).binarySearch(2)
    verify("stdlib absent insertion decoding", missing < 0 && -missing - 1 == 1)
    println("{\"named_Kotlin_conditions\":" + names.size + ",\"names\":[" + names.joinToString(",") { "\"$it\"" } + "]}")
}
