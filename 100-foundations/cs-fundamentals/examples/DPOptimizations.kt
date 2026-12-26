package dpostudy

import java.math.BigInteger

private val ZERO=BigInteger.ZERO
private val ONE=BigInteger.ONE
private fun modulus(m: BigInteger?) { require(m==null || m>ZERO) }
private fun normalize(x: BigInteger,m: BigInteger?)=if(m==null)x else x.mod(m)

data class AffineLine(val slope: BigInteger,val intercept: BigInteger) {
    fun at(x: BigInteger)=slope*x+intercept
}
class MonotoneHull {
    private val lines=ArrayDeque<AffineLine>()
    private var lastSlope: BigInteger?=null
    private var lastX: BigInteger?=null
    fun add(slope: BigInteger,intercept: BigInteger) {
        val prior=lastSlope
        require(prior==null || slope<=prior)
        lastSlope=slope
        val line=AffineLine(slope,intercept)
        if(lines.isNotEmpty() && lines.last().slope==slope) {
            if(lines.last().intercept<=intercept)return
            lines.removeLast()
        }
        while(lines.size>=2) {
            val a=lines[lines.size-2];val b=lines.last()
            if((b.intercept-a.intercept)*(b.slope-line.slope)<(line.intercept-b.intercept)*(a.slope-b.slope))break
            lines.removeLast()
        }
        lines.addLast(line)
    }
    fun query(x: BigInteger): BigInteger? {
        val prior=lastX
        require(prior==null || x>=prior)
        lastX=x
        while(lines.size>=2 && lines[0].at(x)>=lines[1].at(x))lines.removeFirst()
        return lines.firstOrNull()?.at(x)
    }
}
class LiChao(coordinates: List<BigInteger>) {
    private val xs=coordinates.distinct().sorted()
    private class Node(var line: AffineLine,var left: Node?=null,var right: Node?=null)
    private var root: Node?=null
    init { require(xs.isNotEmpty()) }
    fun add(slope: BigInteger,intercept: BigInteger) {
        fun insert(node: Node?,incoming: AffineLine,l: Int,r: Int): Node {
            if(node==null)return Node(incoming)
            var line=incoming
            val mid=l+(r-l)/2
            val left=line.at(xs[l])<node.line.at(xs[l])
            val middle=line.at(xs[mid])<node.line.at(xs[mid])
            if(middle) { val old=node.line;node.line=line;line=old }
            if(l==r)return node
            if(left!=middle)node.left=insert(node.left,line,l,mid)
            else node.right=insert(node.right,line,mid+1,r)
            return node
        }
        root=insert(root,AffineLine(slope,intercept),0,xs.lastIndex)
    }
    fun query(x: BigInteger): BigInteger? {
        val index=xs.binarySearch(x)
        require(index>=0)
        var l=0;var r=xs.lastIndex;var node=root;var best: BigInteger?=null
        while(node!=null) {
            val value=node.line.at(x)
            best=best?.min(value)?:value
            if(l==r)break
            val mid=l+(r-l)/2
            if(index<=mid) { node=node.left;r=mid } else { node=node.right;l=mid+1 }
        }
        return best
    }
}
fun quadraticDP(xs: List<BigInteger>,penalty: BigInteger): List<BigInteger> {
    require(xs.zipWithNext().all { (a,b)->a<=b })
    if(xs.isEmpty())return emptyList()
    val hull=MonotoneHull();hull.add(-xs[0]*BigInteger.TWO,xs[0]*xs[0])
    val answer=mutableListOf(ZERO)
    for(x in xs.drop(1)) {
        val value=x*x+penalty+checkNotNull(hull.query(x))
        answer.add(value);hull.add(-x*BigInteger.TWO,value+x*x)
    }
    return answer
}
data class PartitionResult(val cost: BigInteger,val cuts: List<Int>,val evaluations: Long)
fun partition(n: Int,groups: Int,cost: (Int,Int)->BigInteger,monotone: Boolean=false): PartitionResult? {
    require(n>=0 && n<Int.MAX_VALUE && groups>=0)
    if(groups>n || (groups==0 && n>0))return null
    if(n==0)return PartitionResult(ZERO,listOf(0),0)
    var previous=arrayOfNulls<BigInteger>(n+1);previous[0]=ZERO
    val parents=mutableListOf<IntArray>();var evaluations=0L
    for(g in 1..groups) {
        val current=arrayOfNulls<BigInteger>(n+1);val opt=IntArray(n+1) { -1 }
        fun consider(r: Int,k: Int) {
            val prior=previous[k]?:return
            val candidate=prior+cost(k,r);evaluations++
            val old=current[r]
            if(old==null || candidate<old) { current[r]=candidate;opt[r]=k }
        }
        fun solve(l: Int,r: Int,lo: Int,hi: Int) {
            if(l>r)return
            val mid=l+(r-l)/2
            for(k in maxOf(g-1,lo)..minOf(mid-1,hi))consider(mid,k)
            val split=opt[mid];check(split>=0)
            solve(l,mid-1,lo,split);solve(mid+1,r,split,hi)
        }
        if(monotone)solve(g,n,g-1,n-1)
        else for(r in g..n)for(k in g-1 until r)consider(r,k)
        previous=current;parents.add(opt)
    }
    val cuts=mutableListOf(n);var end=n
    for(g in groups-1 downTo 0) { end=parents[g][end];cuts.add(end) }
    cuts.reverse()
    return PartitionResult(checkNotNull(previous[n]),cuts,evaluations)
}
fun partitionSquared(values: List<BigInteger>,groups: Int,fast: Boolean=true): PartitionResult? {
    require(values.all { it>=ZERO })
    val prefix=mutableListOf(ZERO)
    for(x in values)prefix.add(prefix.last()+x)
    return partition(values.size,groups,{ l,r -> val sum=prefix[r]-prefix[l];sum*sum },fast)
}
data class MergeResult(val cost: BigInteger,val splits: List<Triple<Int,Int,Int>>,val evaluations: Long)
fun adjacentMerge(weights: List<BigInteger>,fast: Boolean=true): MergeResult {
    require(weights.all { it>=ZERO })
    val n=weights.size
    if(n==0)return MergeResult(ZERO,emptyList(),0)
    val prefix=mutableListOf(ZERO)
    for(x in weights)prefix.add(prefix.last()+x)
    val dp=Array(n) { Array(n+1) { ZERO } };val opt=Array(n) { IntArray(n+1) }
    for(i in 0 until n)opt[i][i+1]=i+1
    var evaluations=0L
    for(size in 2..n)for(i in 0..n-size) {
        val j=i+size
        val lo=if(fast)maxOf(i+1,opt[i][j-1])else i+1
        val hi=if(fast)minOf(j-1,opt[i+1][j])else j-1
        var best: BigInteger?=null
        for(k in lo..hi) {
            val candidate=dp[i][k]+dp[k][j]+prefix[j]-prefix[i];evaluations++
            val prior=best
            if(prior==null || candidate<prior) { best=candidate;opt[i][j]=k }
        }
        dp[i][j]=checkNotNull(best)
    }
    val splits=mutableListOf<Triple<Int,Int,Int>>()
    val stack=ArrayDeque<Triple<Int,Int,Boolean>>();stack.addLast(Triple(0,n,false))
    while(stack.isNotEmpty()) {
        val(i,j,finish)=stack.removeLast()
        if(j-i<2)continue
        val k=opt[i][j]
        if(finish)splits.add(Triple(i,k,j)) else {
            stack.addLast(Triple(i,j,true));stack.addLast(Triple(k,j,false));stack.addLast(Triple(i,k,false))
        }
    }
    return MergeResult(dp[0][n],splits,evaluations)
}
fun zeta(values: List<BigInteger>,supersets: Boolean=false,inverse: Boolean=false,mod: BigInteger?=null): List<BigInteger> {
    modulus(mod)
    val size=values.size
    require(size>0 && size and (size-1)==0)
    val out=values.map { normalize(it,mod) }.toMutableList()
    var flag=1
    while(flag<size) {
        for(mask in 0 until size)if((mask and flag!=0)!=supersets) {
            val source=if(supersets)mask or flag else mask xor flag
            out[mask]=normalize(if(inverse)out[mask]-out[source]else out[mask]+out[source],mod)
        }
        flag=flag shl 1
    }
    return out
}
typealias Matrix=List<List<BigInteger>>
private fun square(matrix: Matrix): Matrix {
    require(matrix.all { it.size==matrix.size })
    return matrix.map { it.toList() }
}
fun matrixMultiply(a: Matrix,b: Matrix,mod: BigInteger?=null): Matrix {
    val x=square(a);val y=square(b);modulus(mod)
    require(x.size==y.size)
    val n=x.size
    val out=Array(n) { Array(n) { ZERO } }
    for(i in 0 until n)for(k in 0 until n)for(j in 0 until n)
        out[i][j]=normalize(out[i][j]+x[i][k]*y[k][j],mod)
    return out.map { it.toList() }
}
data class MatrixPower(val matrix: Matrix,val squarings: Int,val accumulatorProducts: Int)
fun matrixPower(matrix: Matrix,exponent: BigInteger,mod: BigInteger?=null): MatrixPower {
    modulus(mod);require(exponent>=ZERO)
    var base=square(matrix).map { row -> row.map { normalize(it,mod) } }
    val n=base.size
    var result=List(n) { i -> List(n) { j -> if(i==j)normalize(ONE,mod)else ZERO } }
    var e=exponent;var squarings=0;var products=0
    while(e>ZERO) {
        if(e.testBit(0)) { result=matrixMultiply(result,base,mod);products++ }
        e=e.shiftRight(1)
        if(e>ZERO) { base=matrixMultiply(base,base,mod);squarings++ }
    }
    return MatrixPower(result,squarings,products)
}
fun linearRecurrence(coefficients: List<BigInteger>,initial: List<BigInteger>,index: BigInteger,mod: BigInteger?=null): BigInteger {
    modulus(mod);require(coefficients.isNotEmpty() && coefficients.size==initial.size && index>=ZERO)
    val k=coefficients.size
    if(index<BigInteger.valueOf(k.toLong()))return normalize(initial[index.toInt()],mod)
    val matrix=listOf(coefficients)+List(k-1) { row -> List(k) { column -> if(row==column)ONE else ZERO } }
    val power=matrixPower(matrix,index-BigInteger.valueOf(k.toLong())+ONE,mod).matrix
    var value=ZERO
    for(i in 0 until k)value+=power[0][i]*initial[k-1-i]
    return normalize(value,mod)
}
fun countWalks(adjacency: Matrix,length: BigInteger,mod: BigInteger?=null): Matrix {
    require(adjacency.all { row -> row.all { it>=ZERO } })
    return matrixPower(adjacency,length,mod).matrix
}
