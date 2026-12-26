package stringstudy

import java.math.BigInteger

fun prefixFunction(s:String):IntArray {
    val pi=IntArray(s.length)
    for(i in 1 until s.length){var j=pi[i-1];while(j>0 && s[i]!=s[j])j=pi[j-1];if(s[i]==s[j])j++;pi[i]=j}
    return pi
}
private fun zTokens(s:IntArray):IntArray {
    val z=IntArray(s.size);if(s.isNotEmpty())z[0]=s.size;var left=0;var right=0
    for(i in 1 until s.size){if(i<right)z[i]=minOf(right-i,z[i-left]);while(i+z[i]<s.size && s[z[i]]==s[i+z[i]])z[i]++;if(i+z[i]>right){left=i;right=i+z[i]}}
    return z
}
fun zFunction(s:String)=zTokens(IntArray(s.length){s[it].code})
data class Search(val positions:List<Int>,val comparisons:Long)
class KmpMatcher(val pattern:String){
    private val pi=prefixFunction(pattern)
    private var matched=0
    var offset=0L;private set
    var comparisons=0L;private set
    init{require(pattern.isNotEmpty())}
    fun feed(chunk:String):List<Long>{
        val hits=mutableListOf<Long>()
        for(c in chunk){
            while(true){
                comparisons=Math.addExact(comparisons,1L)
                if(c==pattern[matched]){matched++;break}
                if(matched==0)break
                matched=pi[matched-1]
            }
            offset=Math.addExact(offset,1L)
            if(matched==pattern.length){hits.add(offset-pattern.length);matched=pi[matched-1]}
        }
        return hits
    }
}
fun naiveSearch(text:String,pattern:String):Search {
    val hits=mutableListOf<Int>();var comparisons=0L
    for(i in 0..text.length-pattern.length){var j=0;while(j<pattern.length){comparisons++;if(text[i+j]!=pattern[j])break;j++};if(j==pattern.length)hits.add(i)}
    return Search(hits,comparisons)
}
fun kmpSearch(text:String,pattern:String):Search {
    if(pattern.isEmpty())return Search((0..text.length).toList(),0)
    val matcher=KmpMatcher(pattern);return Search(matcher.feed(text).map{Math.toIntExact(it)},matcher.comparisons)
}
fun zSearch(text:String,pattern:String):List<Int> {
    if(pattern.isEmpty())return (0..text.length).toList()
    val size=Math.addExact(Math.addExact(pattern.length,1),text.length)
    val combined=IntArray(size){i->when{ i<pattern.length->pattern[i].code;i==pattern.length->-1;else->text[i-pattern.length-1].code}}
    val z=zTokens(combined);return (pattern.length+1 until size).filter{z[it]>=pattern.length}.map{it-pattern.length-1}
}
private val defaultModulus=BigInteger.valueOf(1_000_000_007)
private val defaultBase=BigInteger.valueOf(31)
private fun parameters(base:BigInteger,modulus:BigInteger){require(modulus>=BigInteger.TWO && base>BigInteger.ZERO && base<modulus)}
fun polynomialHash(text:String,base:BigInteger=defaultBase,modulus:BigInteger=defaultModulus):BigInteger {
    parameters(base,modulus);var value=BigInteger.ZERO
    for(c in text)value=(value*base+BigInteger.valueOf(c.code.toLong()+1)).mod(modulus)
    return value
}
fun windowHashes(text:String,width:Int,base:BigInteger=defaultBase,modulus:BigInteger=defaultModulus):Sequence<Pair<Int,BigInteger>> {
    parameters(base,modulus);require(width>=0)
    return sequence {
        if(width>text.length)return@sequence
        if(width==0){for(i in 0..text.length)yield(i to BigInteger.ZERO);return@sequence}
        val power=base.modPow(BigInteger.valueOf(width.toLong()-1),modulus);var value=polynomialHash(text.substring(0,width),base,modulus);yield(0 to value)
        for(i in 1..text.length-width){
            val old=BigInteger.valueOf(text[i-1].code.toLong()+1);val fresh=BigInteger.valueOf(text[i+width-1].code.toLong()+1)
            value=((value-old*power)*base+fresh).mod(modulus);yield(i to value)
        }
    }
}
private fun matches(text:String,pattern:String,start:Int):Pair<Boolean,Long> {
    var count=0L
    for(j in pattern.indices){count++;if(text[start+j]!=pattern[j])return false to count}
    return true to count
}
data class HashSearch(val positions:List<Int>,val candidates:Long,val comparisons:Long)
fun rabinKarp(text:String,pattern:String,base:BigInteger=defaultBase,modulus:BigInteger=defaultModulus):HashSearch {
    val target=polynomialHash(pattern,base,modulus);val hits=mutableListOf<Int>();var candidates=0L;var comparisons=0L
    for((i,value)in windowHashes(text,pattern.length,base,modulus))if(value==target){candidates++;val(equal,count)=matches(text,pattern,i);comparisons+=count;if(equal)hits.add(i)}
    return HashSearch(hits,candidates,comparisons)
}
fun multiRabinKarp(text:String,patterns:List<String>,base:BigInteger=defaultBase,modulus:BigInteger=defaultModulus):Map<String,List<Int>> {
    parameters(base,modulus);val result=linkedMapOf<String,MutableList<Int>>()
    for(p in patterns)result.putIfAbsent(p,mutableListOf())
    val groups=linkedMapOf<Int,MutableMap<BigInteger,MutableList<String>>>()
    for(p in result.keys)groups.getOrPut(p.length){linkedMapOf()}.getOrPut(polynomialHash(p,base,modulus)){mutableListOf()}.add(p)
    for((width,buckets)in groups)for((i,value)in windowHashes(text,width,base,modulus))for(p in buckets[value].orEmpty())if(matches(text,p,i).first)result.getValue(p).add(i)
    return result.mapValues{it.value.toList()}
}
fun borders(text:String):List<Int> {
    if(text.isEmpty())return emptyList()
    val pi=prefixFunction(text);var j=pi.last();val result=mutableListOf<Int>()
    while(j>0){result.add(j);j=pi[j-1]}
    return result.reversed()
}
fun repetitionPeriod(text:String):Int {
    if(text.isEmpty())return 0
    val candidate=text.length-prefixFunction(text).last();return if(text.length%candidate==0)candidate else text.length
}
