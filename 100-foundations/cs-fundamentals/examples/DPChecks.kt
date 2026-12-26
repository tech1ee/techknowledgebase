package dpstudy

import java.math.BigInteger

fun main() {
    val names = mutableListOf<String>()
    fun condition(name: String, value: Boolean) { check(value) { name }; names.add(name) }
    fun rejects(block: () -> Unit): Boolean = try { block(); false } catch (_: IllegalArgumentException) { true }
    condition("empty Fibonacci",fibTab(0)==BigInteger.ZERO)
    condition("one Fibonacci",fibMemo(1)==BigInteger.ONE)
    condition("three evaluations",(0..100).all { fibMemo(it)==fibTab(it) && fibTab(it)==fibRolling(it) })
    condition("beyond Long",fibRolling(100)==BigInteger("354224848179261915075"))
    condition("negative index",rejects { fibTab(-1) })
    condition("allocation index overflow",rejects { fibTab(Int.MAX_VALUE) })
    condition("empty stair composition",stairs(0)==BigInteger.ONE)
    condition("shifted Fibonacci",(0..50).all { stairs(it)==fibRolling(it+1) })
    condition("greedy counterexample",minCoins(listOf(1,3,4),6)==2)
    condition("unreachable nullable",minCoins(listOf(2,4),7)==null)
    condition("empty coin selection",minCoins(emptyList(),0)==0 && minCoins(emptyList(),2)==null)
    condition("duplicate denominations",minCoins(listOf(1,1,2),7)==4)
    condition("nonpositive denomination",rejects { minCoins(listOf(0,1),2) })
    condition("one-use item",packOnce(listOf(2 to BigInteger.valueOf(3)),4)==BigInteger.valueOf(3))
    condition("indexed duplicate items",packOnce(listOf(2 to BigInteger.valueOf(3),2 to BigInteger.valueOf(3)),4)==BigInteger.valueOf(6))
    condition("negative values allow empty",packOnce(listOf(1 to BigInteger.valueOf(-5)),4)==BigInteger.ZERO)
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":[${names.joinToString(",") { "\"$it\"" }}]}")
}
