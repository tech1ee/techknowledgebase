package countingstudy

import java.math.BigInteger
import numberstudy.gcd
import numberstudy.lcm
import numberstudy.prime64
import numberstudy.inverse
private val ZERO=BigInteger.ZERO
private val ONE=BigInteger.ONE
private fun natural(n:BigInteger){require(n>=ZERO)}
private fun limit(n:Int){require(n>=0 && n<Int.MAX_VALUE)}
private fun validMod(mod:BigInteger?){require(mod==null || mod>ZERO)}
private fun reduced(value:BigInteger,mod:BigInteger?):BigInteger {validMod(mod);return if(mod==null)value else value.mod(mod)}
fun choose(n:BigInteger,selection:BigInteger,mod:BigInteger?=null):BigInteger {
    natural(n);validMod(mod);if(selection<ZERO || selection>n)return ZERO
    val k=minOf(selection,n-selection);var value=ONE;var i=ONE
    while(i<=k){val parts=(value*(n-k+i)).divideAndRemainder(i);check(parts[1]==ZERO);value=parts[0];i+=ONE}
    return reduced(value,mod)
}
fun permutations(n:BigInteger,k:BigInteger,mod:BigInteger?=null):BigInteger {
    natural(n);validMod(mod);if(k<ZERO || k>n)return ZERO
    var result=reduced(ONE,mod);var i=ZERO
    while(i<k){result=reduced(result*(n-i),mod);i+=ONE};return result
}
fun pascalRow(n:Int,mod:BigInteger?=null):List<BigInteger>{
    limit(n);val row=Array(n+1){ZERO};row[0]=reduced(ONE,mod)
    for(i in 1..n)for(j in i downTo 1)row[j]=reduced(row[j]+row[j-1],mod)
    return row.toList()
}
fun multiset(types:BigInteger,items:BigInteger,mod:BigInteger?=null):BigInteger {
    natural(types);natural(items);return if(types==ZERO)reduced(if(items==ZERO)ONE else ZERO,mod)else choose(types+items-ONE,items,mod)
}
fun distributions(items:BigInteger,boxes:BigInteger,positive:Boolean=false,mod:BigInteger?=null):BigInteger {
    natural(items);natural(boxes)
    if(boxes==ZERO)return reduced(if(items==ZERO)ONE else ZERO,mod)
    if(positive)return if(items>=boxes)choose(items-ONE,boxes-ONE,mod)else reduced(ZERO,mod)
    return choose(items+boxes-ONE,boxes-ONE,mod)
}
fun multinomial(counts:List<BigInteger>,mod:BigInteger?=null):BigInteger {
    require(counts.all{it>=ZERO});var total=ZERO;var result=reduced(ONE,mod)
    for(c in counts){result=reduced(result*choose(total+c,c),mod);total+=c};return result
}
fun catalan(n:Int,mod:BigInteger?=null):BigInteger {limit(n);val value=BigInteger.valueOf(n.toLong());return reduced(choose(value*BigInteger.TWO,value)-choose(value*BigInteger.TWO,value+ONE),mod)}
fun catalanTable(n:Int,mod:BigInteger?=null):List<BigInteger>{
    limit(n);val values=Array(n+1){ZERO};values[0]=reduced(ONE,mod)
    for(i in 1..n){var sum=ZERO;for(j in 0 until i)sum+=values[j]*values[i-1-j];values[i]=reduced(sum,mod)}
    return values.toList()
}
fun derangements(n:Int,mod:BigInteger?=null):List<BigInteger>{
    limit(n);val values=Array(n+1){ZERO};values[0]=reduced(ONE,mod)
    for(i in 2..n)values[i]=reduced(BigInteger.valueOf(i.toLong()-1)*(values[i-1]+values[i-2]),mod)
    return values.toList()
}
fun fixedPoints(n:Int,k:Int,mod:BigInteger?=null):BigInteger {
    limit(n);validMod(mod);if(k !in 0..n)return ZERO
    return reduced(choose(BigInteger.valueOf(n.toLong()),BigInteger.valueOf(k.toLong()))*derangements(n-k,mod).last(),mod)
}
fun stirlingRow(n:Int,kind:Int=2,mod:BigInteger?=null):List<BigInteger>{
    limit(n);require(kind==1 || kind==2);val row=Array(n+1){ZERO};row[0]=reduced(ONE,mod)
    for(i in 1..n){for(k in i downTo 1)row[k]=reduced(BigInteger.valueOf((if(kind==2)k else i-1).toLong())*row[k]+row[k-1],mod);row[0]=ZERO}
    return row.toList()
}
fun bell(n:Int,mod:BigInteger?=null)=reduced(stirlingRow(n,2,mod).fold(ZERO,BigInteger::add),mod)
private data class Subset(val start:Int,val mask:BigInteger,val sign:Int)
fun inclusionExclusion(size:Int,intersectionSize:(BigInteger)->BigInteger):BigInteger {
    require(size>=0);var result=ZERO;val stack=ArrayDeque<Subset>();stack.addLast(Subset(0,ZERO,1))
    while(stack.isNotEmpty()){
        val job=stack.removeLast()
        for(i in job.start until size){val mask=job.mask.setBit(i);val value=intersectionSize(mask);natural(value);result+=if(job.sign>0)value else -value;if(value>ZERO)stack.addLast(Subset(i+1,mask,-job.sign))}
    }
    return result
}
fun unionCount(sets:List<Set<Int>>):BigInteger {
    val saved=sets.map{it.toSet()}.distinct()
    return inclusionExclusion(saved.size){mask->
        var current:Set<Int>?=null
        for(i in saved.indices)if(mask.testBit(i))current=if(current==null)saved[i]else current.intersect(saved[i])
        BigInteger.valueOf(checkNotNull(current).size.toLong())
    }
}
private data class DivisorJob(val start:Int,val period:BigInteger,val sign:Int)
fun countDivisible(n:BigInteger,divisors:List<BigInteger>):BigInteger {
    natural(n);require(divisors.all{it>ZERO});val saved=mutableListOf<BigInteger>()
    for(d in divisors.distinct().sorted())if(d<=n && saved.none{d.mod(it)==ZERO})saved.add(d)
    var result=ZERO;val stack=ArrayDeque<DivisorJob>();stack.addLast(DivisorJob(0,ONE,1))
    while(stack.isNotEmpty()){
        val job=stack.removeLast()
        for(i in job.start until saved.size){val period=lcm(job.period,saved[i]);if(period<=n){val value=n/period;result+=if(job.sign>0)value else -value;stack.addLast(DivisorJob(i+1,period,-job.sign))}}
    }
    return result
}
fun rotationNecklaces(length:Int,colors:BigInteger,mod:BigInteger?=null):BigInteger {
    require(length>=0);natural(colors);if(length==0)return reduced(ONE,mod)
    val n=BigInteger.valueOf(length.toLong());var total=ZERO
    for(r in 0 until length)total+=colors.pow(gcd(n,BigInteger.valueOf(r.toLong())).intValueExact())
    val parts=total.divideAndRemainder(n);check(parts[1]==ZERO);return reduced(parts[0],mod)
}

fun choosePrimeSmallK(n:BigInteger,selection:BigInteger,prime:BigInteger):BigInteger {
    natural(n);require(prime64(prime) && n<prime)
    if(selection<ZERO || selection>n)return ZERO
    val k=minOf(selection,n-selection);var numerator=ONE;var denominator=ONE;var i=ONE
    while(i<=k){numerator=(numerator*(n-k+i)).mod(prime);denominator=(denominator*i).mod(prime);i+=ONE}
    return(numerator*inverse(denominator,prime)).mod(prime)
}
