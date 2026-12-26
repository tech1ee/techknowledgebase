package dppstudy

import java.math.BigInteger

private val ZERO = BigInteger.ZERO
private val ONE = BigInteger.ONE
private fun points(s: String): IntArray = s.codePoints().toArray()
private fun text(p: IntArray, start: Int, end: Int): String {
    val out=StringBuilder()
    for (i in start until end) out.appendCodePoint(p[i])
    return out.toString()
}
fun targetWays(values: List<Int>, target: BigInteger): BigInteger {
    require(values.all { it>=0 })
    var states=mapOf(ZERO to ONE)
    for (v in values) {
        val value=BigInteger.valueOf(v.toLong())
        val next=mutableMapOf<BigInteger,BigInteger>()
        for ((s,count) in states) for (t in listOf(s+value,s-value)) next[t]=(next[t]?:ZERO)+count
        states=next
    }
    return states[target]?:ZERO
}
fun partitionEqual(values: List<Int>): Boolean {
    require(values.all { it>=0 })
    val total=values.fold(ZERO) { sum,x -> sum+BigInteger.valueOf(x.toLong()) }
    if (total.testBit(0)) return false
    val target=total/BigInteger.TWO
    var possible=setOf(ZERO)
    for (v in values) {
        val value=BigInteger.valueOf(v.toLong())
        possible=possible + possible.map { it+value }.filter { it<=target }
    }
    return target in possible
}
fun lcsLength(a: String,b: String): Int {
    val x=points(a);val y=points(b)
    val short=if(x.size<y.size)x else y
    val long=if(x.size<y.size)y else x
    var old=IntArray(short.size+1)
    for(v in long) {
        val row=IntArray(short.size+1)
        for(j in short.indices) row[j+1]=if(v==short[j])old[j]+1 else maxOf(old[j+1],row[j])
        old=row
    }
    return old.last()
}
fun lcsTable(a: String,b: String): Int {
    val x=points(a);val y=points(b)
    val rows=Array(x.size+1) { IntArray(y.size+1) }
    for(i in x.indices) for(j in y.indices)
        rows[i+1][j+1]=if(x[i]==y[j])rows[i][j]+1 else maxOf(rows[i][j+1],rows[i+1][j])
    return rows.last().last()
}
fun editDistance(a: String,b: String): Int {
    val x=points(a);val y=points(b)
    var old=IntArray(y.size+1) { it }
    for(i in x.indices) {
        val row=IntArray(y.size+1);row[0]=i+1
        for(j in y.indices) row[j+1]=if(x[i]==y[j])old[j] else 1+minOf(old[j+1],row[j],old[j])
        old=row
    }
    return old.last()
}
fun lisQuadratic(values: List<Int>): Int {
    val lengths=IntArray(values.size) { 1 }
    for(i in values.indices) for(j in 0 until i) if(values[j]<values[i]) lengths[i]=maxOf(lengths[i],lengths[j]+1)
    return lengths.maxOrNull()?:0
}
fun lisIndices(values: List<Int>,nondecreasing: Boolean=false): List<Int> {
    val tails=mutableListOf<Int>();val ends=mutableListOf<Int>()
    val previous=IntArray(values.size) { -1 }
    for((i,x)in values.withIndex()) {
        var lo=0;var hi=tails.size
        while(lo<hi) {
            val mid=lo+(hi-lo)/2
            if(tails[mid]<x || (nondecreasing && tails[mid]==x)) lo=mid+1 else hi=mid
        }
        if(lo>0) previous[i]=ends[lo-1]
        if(lo==tails.size) { tails.add(x);ends.add(i) } else { tails[lo]=x;ends[lo]=i }
    }
    val result=mutableListOf<Int>();var i=ends.lastOrNull()?:-1
    while(i>=0) { result.add(i);i=previous[i] }
    result.reverse();return result
}
fun uniquePaths(height: Int,width: Int): BigInteger {
    require(height>=0 && width>=0)
    if(height==0 || width==0)return ZERO
    val ways=Array(minOf(height,width)) { ONE }
    repeat(maxOf(height,width)-1) { for(j in 1 until ways.size)ways[j]+=ways[j-1] }
    return ways.last()
}
fun gridPaths(blocked: List<List<Boolean>>): BigInteger {
    if(blocked.isEmpty())return ZERO
    val width=blocked[0].size
    require(blocked.all { it.size==width })
    if(width==0)return ZERO
    val ways=Array(width) { ZERO };ways[0]=ONE
    for(row in blocked)for(j in row.indices)ways[j]=if(row[j])ZERO else ways[j]+if(j>0)ways[j-1]else ZERO
    return ways.last()
}
fun minPath(grid: List<List<BigInteger>>): BigInteger? {
    if(grid.isEmpty())return null
    val width=grid[0].size
    require(grid.all { it.size==width })
    if(width==0)return null
    val best=arrayOfNulls<BigInteger>(width)
    for((i,row)in grid.withIndex())for(j in row.indices) {
        best[j]=if(i==0 && j==0)row[j] else {
            val sources=listOfNotNull(best[j],if(j>0)best[j-1]else null)
            sources.min()+row[j]
        }
    }
    return best.last()
}
fun maxSubarray(values: List<BigInteger>): BigInteger? {
    if(values.isEmpty())return null
    var ending=values[0];var best=ending
    for(i in 1 until values.size) { val x=values[i];ending=maxOf(x,ending+x);best=maxOf(best,ending) }
    return best
}
fun longestPalindrome(s: String): String {
    val p=points(s);val n=p.size
    val table=Array(n) { BooleanArray(n) };var start=0;var length=0
    for(size in 1..n)for(i in 0..n-size) {
        val j=i+size-1
        table[i][j]=p[i]==p[j] && (size<=2 || table[i+1][j-1])
        if(table[i][j] && size>length) { start=i;length=size }
    }
    return text(p,start,start+length)
}
private class TrieNode {
    val next=mutableMapOf<Int,TrieNode>()
    var terminal=false
}
fun wordBreak(s: String,dictionary: List<String>): List<String>? {
    require(dictionary.all { it.isNotEmpty() })
    val root=TrieNode()
    for(word in dictionary.distinct()) {
        var node=root
        for(c in points(word))node=node.next.getOrPut(c) { TrieNode() }
        node.terminal=true
    }
    val p=points(s);val parent=IntArray(p.size+1) { -1 };parent[0]=0
    for(i in p.indices) {
        if(parent[i]<0)continue
        var node=root
        for(j in i until p.size) {
            node=node.next[p[j]]?:break
            if(node.terminal && parent[j+1]<0)parent[j+1]=i
        }
    }
    if(parent.last()<0)return null
    val words=mutableListOf<String>();var end=p.size
    while(end>0) { val start=parent[end];words.add(text(p,start,end));end=start }
    words.reverse();return words
}

fun nonadjacent(values: List<BigInteger>): BigInteger {
    var before=ZERO;var prior=ZERO
    for(value in values) { val next=maxOf(prior,before+value);before=prior;prior=next }
    return prior
}
fun coinWays(coins: List<Int>,amount: Int): BigInteger {
    require(amount>=0 && amount<Int.MAX_VALUE && coins.all { it>0 })
    val ways=Array(amount+1) { ZERO };ways[0]=ONE
    for(c in coins.distinct().sorted())for(a in c..amount)ways[a]+=ways[a-c]
    return ways[amount]
}
fun uniquePathsTable(height: Int,width: Int): BigInteger {
    require(height>=0 && width>=0)
    if(height==0 || width==0)return ZERO
    val rows=Array(height) { Array(width) { ONE } }
    for(i in 1 until height)for(j in 1 until width)rows[i][j]=rows[i-1][j]+rows[i][j-1]
    return rows.last().last()
}
