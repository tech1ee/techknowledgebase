package dpstudy

import java.math.BigInteger

private fun index(n: Int) { require(n >= 0 && n < Int.MAX_VALUE) }
fun fibMemo(n: Int): BigInteger {
    index(n)
    val memo = arrayOfNulls<BigInteger>(n+1)
    fun visit(k: Int): BigInteger {
        memo[k]?.let { return it }
        val value = if (k < 2) BigInteger.valueOf(k.toLong()) else visit(k-1)+visit(k-2)
        memo[k] = value
        return value
    }
    return visit(n)
}
fun fibTab(n: Int): BigInteger {
    index(n)
    val values = Array(n+1) { BigInteger.ZERO }
    if (n > 0) values[1] = BigInteger.ONE
    for (k in 2..n) values[k] = values[k-1]+values[k-2]
    return values[n]
}
fun fibRolling(n: Int): BigInteger {
    index(n)
    var a = BigInteger.ZERO
    var b = BigInteger.ONE
    repeat(n) { val next = a+b; a=b; b=next }
    return a
}
fun stairs(n: Int): BigInteger {
    index(n)
    var a = BigInteger.ONE
    var b = BigInteger.ONE
    repeat(n) { val next=a+b; a=b; b=next }
    return a
}
fun minCoins(coins: List<Int>, amount: Int): Int? {
    index(amount)
    require(coins.all { it > 0 })
    val types = coins.distinct().sorted()
    val best = arrayOfNulls<Int>(amount+1)
    best[0] = 0
    for (a in 1..amount) for (c in types) {
        if (c > a) break
        val prior = best[a-c] ?: continue
        val candidate = prior+1
        if (best[a] == null || candidate < best[a]!!) best[a] = candidate
    }
    return best[amount]
}
fun packOnce(items: List<Pair<Int,BigInteger>>, capacity: Int): BigInteger {
    index(capacity)
    require(items.all { it.first > 0 })
    val best = Array(capacity+1) { BigInteger.ZERO }
    for ((weight,value) in items) for (w in capacity downTo weight)
        best[w] = maxOf(best[w],best[w-weight]+value)
    return best[capacity]
}
