package bitpatterns
import java.math.BigInteger

object BitOps {
    private fun position(pos:Int) {require(pos in 0..31){"bit position outside Int word"}}
    fun isEven(n:Int):Boolean=(n and 1)==0
    fun isPowerOfTwo(n:Int):Boolean=n>0&&(n and(n-1))==0
    fun lowestSetBit(n:Int):Int=n and -n
    fun clearLowestSetBit(n:Int):Int=n and(n-1)
    fun countSetBits(n:Int):Int {
        var value=n;var count=0
        while(value!=0){value=value and(value-1);count++}
        return count
    }
    fun getBit(n:Int,pos:Int):Int {position(pos);return(n ushr pos)and 1}
    fun setBit(n:Int,pos:Int):Int {position(pos);return n or(1 shl pos)}
    fun clearBit(n:Int,pos:Int):Int {position(pos);return n and(1 shl pos).inv()}
    fun toggleBit(n:Int,pos:Int):Int {position(pos);return n xor(1 shl pos)}
    fun fullMask(bits:Int):Int {require(bits in 0..32);return if(bits==32)-1 else(1 shl bits)-1}
    fun logicalRight(n:Int,bits:Int):Int {require(bits in 0..32);return if(bits==32)0 else n ushr bits}
}

fun singleNumber(values:IntArray):Int {
    require(values.isNotEmpty());var result=0
    for(x in values)result=result xor x
    return result
}
fun singleNumber2(values:IntArray):Int {
    require(values.isNotEmpty());var ones=0;var twos=0
    for(x in values){ones=(ones xor x)and twos.inv();twos=(twos xor x)and ones.inv()}
    return ones
}
fun singleNumber3(values:IntArray):IntArray {
    require(values.size>=2);var diff=0
    for(x in values)diff=diff xor x
    require(diff!=0){"distinct-singleton promise violated"}
    val bit=diff and -diff;var a=0;var b=0
    for(x in values)if((x and bit)!=0)a=a xor x else b=b xor x
    return intArrayOf(a,b).sortedArray()
}
fun subsets(values:IntArray,maxSubsets:Int):List<List<Int>> {
    val n=values.size
    require(maxSubsets>=1&&n<31&&(1L shl n)<=maxSubsets.toLong()){"subset budget exceeded"}
    return(0 until(1 shl n)).map{mask->values.indices.filter{((mask ushr it)and 1)!=0}.map{values[it]}}
}

data class Tour(val cost:BigInteger,val vertices:List<Int>)
fun travellingSalesman(distances:List<List<BigInteger?>>,maxStates:Long):Tour? {
    val rows=distances.map{it.toList()};val n=rows.size
    require(rows.all{it.size==n}&&maxStates>=0){"square matrix and nonnegative budget required"}
    if(n<=1)return Tour(BigInteger.ZERO,(0 until n).toList())
    require(n<31&&n.toLong()*(1L shl n)<=maxStates){"logical-state budget exceeded"}
    val total=1 shl n
    val costs=Array(total){arrayOfNulls<BigInteger>(n)}
    val parent=Array(total){IntArray(n){-1}}
    costs[1][0]=BigInteger.ZERO
    for(mask in 1 until total) {
        if((mask and 1)==0)continue
        for(last in 0 until n) {
            val old=costs[mask][last]?:continue
            for(next in 0 until n) {
                if((mask and(1 shl next))!=0)continue
                val weight=rows[last][next]?:continue
                val target=mask or(1 shl next);val candidate=old+weight
                val current=costs[target][next]
                if(current==null||candidate<current){costs[target][next]=candidate;parent[target][next]=last}
            }
        }
    }
    var best:BigInteger?=null;var end=-1
    for(last in 1 until n) {
        val cost=costs[total-1][last]?:continue
        val back=rows[last][0]?:continue
        val candidate=cost+back
        if(best==null||candidate<best){best=candidate;end=last}
    }
    val answer=best?:return null
    var mask=total-1;var last=end;val path=mutableListOf<Int>()
    while(last!=0){path.add(last);val before=parent[mask][last];mask=mask xor(1 shl last);last=before}
    return Tour(answer,listOf(0)+path.asReversed()+listOf(0))
}
