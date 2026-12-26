package mitmpatterns
import java.math.BigInteger

private data class Entry(val total:BigInteger,val mask:Long)
private data class Prepared(val values:List<BigInteger>,val middle:Int,val left:List<Entry>,val right:List<Entry>)
data class Subset(val total:BigInteger,val indices:List<Int>)
data class Closest(val difference:BigInteger,val subset:Subset)
private fun entries(values:List<BigInteger>):List<Entry> {
    val result=mutableListOf(Entry(BigInteger.ZERO,0))
    for((i,value)in values.withIndex()) {
        val oldSize=result.size
        for(j in 0 until oldSize){val old=result[j];result.add(Entry(old.total+value,old.mask or(1L shl i)))}
    }
    return result
}
private fun prepare(input:List<BigInteger>,maxEntries:Long):Prepared {
    val values=input.toList();val a=values.size/2;val b=values.size-a
    require(maxEntries>=2&&a<31&&b<31){"half count outside index range or entry budget"}
    require((1L shl a)+(1L shl b)<=maxEntries){"combined half-entry budget exceeded"}
    return Prepared(values,a,entries(values.subList(0,a)),entries(values.subList(a,values.size)))
}
private fun lowerBound(rows:List<Entry>,key:BigInteger):Int {
    var lo=0;var hi=rows.size
    while(lo<hi){val mid=lo+(hi-lo)/2;if(rows[mid].total<key)lo=mid+1 else hi=mid}
    return lo
}
private fun upperBound(rows:List<Entry>,key:BigInteger):Int {
    var lo=0;var hi=rows.size
    while(lo<hi){val mid=lo+(hi-lo)/2;if(rows[mid].total<=key)lo=mid+1 else hi=mid}
    return lo
}
private fun witness(p:Prepared,a:Entry,b:Entry):Subset {
    val mask=a.mask or(b.mask shl p.middle)
    return Subset(a.total+b.total,p.values.indices.filter{(mask and(1L shl it))!=0L})
}
fun minAbsDifference(values:List<BigInteger>,goal:BigInteger,maxEntries:Long):Closest {
    val p=prepare(values,maxEntries);val right=p.right.sortedBy{it.total}
    var best:BigInteger?=null;var chosen:Pair<Entry,Entry>?=null
    for(a in p.left) {
        val pos=lowerBound(right,goal-a.total)
        for(j in listOf(pos,pos-1))if(j in right.indices) {
            val delta=(a.total+right[j].total-goal).abs()
            if(best==null||delta<best){best=delta;chosen=a to right[j]}
        }
        if(best==BigInteger.ZERO)break
    }
    val(a,b)=checkNotNull(chosen)
    return Closest(checkNotNull(best),witness(p,a,b))
}
fun maxSubsetSum(values:List<BigInteger>,target:BigInteger,maxEntries:Long):Subset? {
    val p=prepare(values,maxEntries);val right=p.right.sortedBy{it.total}
    var best:BigInteger?=null;var chosen:Pair<Entry,Entry>?=null
    for(a in p.left) {
        val j=upperBound(right,target-a.total)-1
        if(j>=0) {
            val sum=a.total+right[j].total
            if(best==null||sum>best){best=sum;chosen=a to right[j]}
        }
    }
    val(a,b)=chosen?:return null
    return witness(p,a,b)
}
fun exactSubset(values:List<BigInteger>,target:BigInteger,maxEntries:Long):Subset? {
    val p=prepare(values,maxEntries);val lookup=HashMap<BigInteger,Entry>()
    for(b in p.right)lookup.putIfAbsent(b.total,b)
    for(a in p.left){val b=lookup[target-a.total]?:continue;return witness(p,a,b)}
    return null
}
fun canPartition(input:List<BigInteger>,maxEntries:Long):Boolean {
    require(maxEntries>=2){"two identity entries required"}
    val values=input.toList();val total=values.fold(BigInteger.ZERO){sum,v->sum+v}
    if(total.remainder(BigInteger.TWO)!=BigInteger.ZERO)return false
    return exactSubset(values,total/BigInteger.TWO,maxEntries)!=null
}
