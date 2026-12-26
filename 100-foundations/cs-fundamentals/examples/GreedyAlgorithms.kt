package greedystudy

import java.math.BigInteger
import java.util.PriorityQueue

private val ZERO=BigInteger.ZERO
private val ONE=BigInteger.ONE

data class Interval(val start: BigInteger,val end: BigInteger) {
    init { require(start<=end) }
}
fun activities(values: List<Interval>): List<Int> {
    require(values.all { it.start<it.end })
    val order=values.indices.sortedWith(compareBy<Int> { values[it].end }.thenBy { values[it].start }.thenBy { it })
    val result=mutableListOf<Int>();var last: BigInteger?=null
    for(i in order) {
        val previous=last
        if(previous==null || values[i].start>=previous) { result.add(i);last=values[i].end }
    }
    return result
}
fun minimumRemovals(values: List<Interval>)=values.size-activities(values).size
fun mergeClosed(values: List<Interval>): List<Interval> {
    val result=mutableListOf<Interval>()
    for(current in values.sortedWith(compareBy<Interval> { it.start }.thenBy { it.end })) {
        val prior=result.lastOrNull()
        if(prior!=null && current.start<=prior.end)result[result.lastIndex]=Interval(prior.start,maxOf(prior.end,current.end))
        else result.add(current)
    }
    return result
}
data class Stabbing(val points: List<BigInteger>,val witnesses: List<Int>)
fun stabClosed(values: List<Interval>): Stabbing {
    val order=values.indices.sortedWith(compareBy<Int> { values[it].end }.thenBy { values[it].start }.thenBy { it })
    val points=mutableListOf<BigInteger>();val witnesses=mutableListOf<Int>()
    for(i in order)if(points.isEmpty() || values[i].start>points.last()) { points.add(values[i].end);witnesses.add(i) }
    return Stabbing(points,witnesses)
}
@ConsistentCopyVisibility
data class Rational private constructor(val numerator: BigInteger,val denominator: BigInteger) {
    companion object {
        fun of(n: BigInteger,d: BigInteger=ONE): Rational {
            require(d>ZERO)
            val divisor=n.abs().gcd(d)
            return Rational(n/divisor,d/divisor)
        }
    }
    operator fun plus(other: Rational)=of(numerator*other.denominator+other.numerator*denominator,denominator*other.denominator)
}
data class Item(val weight: BigInteger,val value: BigInteger) {
    init { require(weight>ZERO && value>=ZERO) }
}
data class Fractional(val value: Rational,val fractions: List<Rational>)
fun fractionalKnapsack(items: List<Item>,capacity: BigInteger): Fractional {
    require(capacity>=ZERO)
    val order=items.indices.sortedWith { a,b ->
        val density=(items[b].value*items[a].weight).compareTo(items[a].value*items[b].weight)
        if(density!=0)density else a.compareTo(b)
    }
    var remaining=capacity;var value=Rational.of(ZERO)
    val fractions=MutableList(items.size) { Rational.of(ZERO) }
    for(i in order) {
        if(remaining==ZERO || items[i].value==ZERO)continue
        val take=minOf(remaining,items[i].weight)
        fractions[i]=Rational.of(take,items[i].weight)
        value+=Rational.of(items[i].value*take,items[i].weight)
        remaining-=take
    }
    return Fractional(value,fractions)
}
private fun jumps(values: List<BigInteger>) { require(values.all { it>=ZERO }) }
private fun reach(i: Int,value: BigInteger,last: Int): Int {
    val distance=last-i
    return if(value>=BigInteger.valueOf(distance.toLong()))last else i+value.toInt()
}
fun canJump(values: List<BigInteger>): Boolean {
    jumps(values)
    if(values.isEmpty())return false
    var farthest=0
    for(i in values.indices) {
        if(i>farthest)return false
        farthest=maxOf(farthest,reach(i,values[i],values.lastIndex))
        if(farthest==values.lastIndex)return true
    }
    return false
}
fun minimumJumps(values: List<BigInteger>): Int? {
    jumps(values)
    if(values.isEmpty())return null
    if(values.size==1)return 0
    var count=0;var end=0;var farthest=0
    for(i in 0 until values.lastIndex) {
        if(i>farthest)return null
        farthest=maxOf(farthest,reach(i,values[i],values.lastIndex))
        if(i==end) {
            if(farthest==end)return null
            count++;end=farthest
            if(end==values.lastIndex)return count
        }
    }
    return null
}
fun gasStart(gas: List<BigInteger>,cost: List<BigInteger>): Int? {
    require(gas.size==cost.size && gas.all { it>=ZERO } && cost.all { it>=ZERO })
    if(gas.isEmpty())return null
    var total=ZERO;var tank=ZERO;var start=0
    for(i in gas.indices) {
        val net=gas[i]-cost[i];total+=net;tank+=net
        if(tank<ZERO) { start=i+1;tank=ZERO }
    }
    return if(total>=ZERO)start%gas.size else null
}
fun partitionLabels(s: String): List<String> {
    val points=s.codePoints().toArray()
    val last=mutableMapOf<Int,Int>()
    for(i in points.indices)last[points[i]]=i
    val parts=mutableListOf<String>();var start=0;var end=0
    for(i in points.indices) {
        end=maxOf(end,checkNotNull(last[points[i]]))
        if(i==end) {
            val part=StringBuilder()
            for(j in start..i)part.appendCodePoint(points[j])
            parts.add(part.toString());start=i+1
        }
    }
    return parts
}
fun cooldownLength(tasks: List<String>,cooldown: BigInteger): BigInteger {
    require(cooldown>=ZERO)
    if(tasks.isEmpty())return ZERO
    val counts=tasks.groupingBy { it }.eachCount()
    val frequency=counts.values.max();val tied=counts.values.count { it==frequency }
    return maxOf(BigInteger.valueOf(tasks.size.toLong()),BigInteger.valueOf((frequency-1).toLong())*(cooldown+ONE)+BigInteger.valueOf(tied.toLong()))
}
data class Coding(val codes: Map<String,String>,val weightedBits: BigInteger,val mergeCost: BigInteger)
private class Node(val symbol: String?,val left: Node?=null,val right: Node?=null)
private data class Entry(val weight: BigInteger,val serial: Long,val node: Node)
fun huffman(frequencies: Map<String,BigInteger>): Coding {
    require(frequencies.values.all { it>ZERO })
    val heap=PriorityQueue<Entry>(compareBy<Entry> { it.weight }.thenBy { it.serial })
    var serial=0L
    for((symbol,weight)in frequencies.toSortedMap())heap.add(Entry(weight,serial++,Node(symbol)))
    if(heap.isEmpty())return Coding(emptyMap(),ZERO,ZERO)
    var mergeCost=ZERO
    while(heap.size>1) {
        val a=heap.remove();val b=heap.remove();val weight=a.weight+b.weight
        mergeCost+=weight;heap.add(Entry(weight,serial++,Node(null,a.node,b.node)))
    }
    val codes=mutableMapOf<String,String>();val stack=ArrayDeque<Pair<Node,String>>()
    stack.addLast(heap.remove().node to "")
    while(stack.isNotEmpty()) {
        val(node,prefix)=stack.removeLast();val symbol=node.symbol
        if(symbol!=null)codes[symbol]=prefix.ifEmpty { "0" }
        else { stack.addLast(checkNotNull(node.right) to prefix+"1");stack.addLast(checkNotNull(node.left) to prefix+"0") }
    }
    val bits=frequencies.entries.fold(ZERO) { sum,(symbol,weight) -> sum+weight*BigInteger.valueOf(checkNotNull(codes[symbol]).length.toLong()) }
    return Coding(codes.toMap(),bits,mergeCost)
}
