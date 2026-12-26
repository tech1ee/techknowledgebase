package stringstudy

import java.math.BigInteger

private fun words(alphabet:String,limit:Int):List<String>{val result=mutableListOf("");var layer=listOf("");repeat(limit){layer=layer.flatMap{p->alphabet.map{p+it}};result.addAll(layer)};return result}
private fun direct(text:String,p:String)=(0..text.length).filter{text.startsWith(p,it)}
private fun refuses(block:()->Unit){var rejected=false;try{block()}catch(_:IllegalArgumentException){rejected=true};check(rejected)}
fun main(){
    val names=mutableListOf<String>();fun condition(name:String,block:()->Unit){block();names.add(name)}
    condition("all binary texts6 patterns4 direct occurrence reference"){
        for(t in words("ab",6))for(p in words("ab",4)){val want=direct(t,p);check(naiveSearch(t,p).positions==want && kmpSearch(t,p).positions==want && zSearch(t,p)==want && rabinKarp(t,p).positions==want)}
    }
    condition("all ternary strings7 prefix versus all proper borders"){
        for(s in words("abc",7)){val want=IntArray(s.length){i->(1..i).filter{s.substring(0,it)==s.substring(i-it+1,i+1)}.maxOrNull()?:0};check(prefixFunction(s).contentEquals(want))}
    }
    condition("all ternary strings7 Z versus direct prefix equality"){
        for(s in words("abc",7)){val want=IntArray(s.length){i->var j=0;while(i+j<s.length && s[j]==s[i+j])j++;j};check(zFunction(s).contentEquals(want))}
    }
    condition("all small chunk splits retain overlap global offsets"){
        for(t in words("ab",5))for(p in listOf("a","b","aa","ab","aba"))for(split in 0..t.length){val m=KmpMatcher(p);val hits=m.feed(t.substring(0,split))+m.feed("")+m.feed(t.substring(split));check(hits==direct(t,p).map{it.toLong()} && m.offset==t.length.toLong())}
        refuses{KmpMatcher("")}
    }
    condition("all256 partitions of overlapping nine unit stream"){
        val t="ababababa";repeat(256){mask->val m=KmpMatcher("ababa");val hits=mutableListOf<Long>();var start=0
            for(end in 1..t.length)if(end==t.length || mask and (1 shl (end-1))!=0){hits.addAll(m.feed(t.substring(start,end)));start=end};check(hits==listOf(0L,2L,4L))}
    }
    condition("empty boundaries longer patterns and zero input"){
        for((t,p)in listOf("" to "","ab" to "","" to "a","ab" to "abc")){val want=direct(t,p);check(kmpSearch(t,p).positions==want && zSearch(t,p)==want && rabinKarp(t,p).positions==want)}
    }
    condition("separator hash dollar NUL never reserved from input"){
        for(t in words("#$\u0000",4))for(p in words("#$\u0000",2))check(zSearch(t,p)==direct(t,p))
    }
    condition("UTF16 supplementary offsets and surrogate split stream"){
        val text="\uD83D\uDE00a\uD83D\uDE00a";check(kmpSearch(text,"a").positions==listOf(2,5) && zSearch(text,"a")==listOf(2,5) && rabinKarp(text,"a").positions==listOf(2,5))
        val m=KmpMatcher("\uD83D\uDE00");check(m.feed(text.substring(0,1)).isEmpty());check(m.feed(text.substring(1))==listOf(0L,3L));check(kmpSearch("e\u0301","é").positions.isEmpty())
    }
    condition("failed comparisons counted and aggregate KMP linear"){
        check(naiveSearch("AAAAAB","AAAB").comparisons==12L && kmpSearch("AAAAAB","AAAB").comparisons==8L)
        check(naiveSearch("ABCABCABD","ABCABD").comparisons==14L)
        for(t in words("ab",6))for(p in words("ab",4).drop(1))check(kmpSearch(t,p).comparisons<=2L*t.length)
    }
    condition("all small rolling windows versus direct polynomial"){
        val base=BigInteger.valueOf(31);val mod=BigInteger.valueOf(101)
        for(t in words("a\u0000\uffff",4))for(width in 0..5)for((i,h)in windowHashes(t,width,base,mod)){
            var want=BigInteger.ZERO
            for(j in 0 until width)want+=BigInteger.valueOf(t[i+j].code.toLong()+1)*base.pow(width-1-j)
            check(h==want.mod(mod))}
        check(windowHashes("CATS",3).toList()==listOf(0 to BigInteger.valueOf(67479),1 to BigInteger.valueOf(66145)))
    }
    condition("deliberately forced collisions require character verification"){
        val b=BigInteger.ONE;val m=BigInteger.TWO;check(polynomialHash("ab",b,m)==polynomialHash("ba",b,m));val r=rabinKarp("aba","ab",b,m);check(r.positions==listOf(0) && r.candidates==2L)
    }
    condition("quadratic verified work from genuine repeated matches"){
        val r=rabinKarp("a".repeat(100),"a".repeat(50));check(r.positions.size==51 && r.comparisons==2550L);check(kmpSearch("a".repeat(100),"a".repeat(50)).comparisons==100L)
    }
    condition("beyondLong arithmetic and canonical nonnegative remainder"){
        val b=BigInteger.ONE.shiftLeft(100)+BigInteger.ONE;val m=BigInteger.ONE.shiftLeft(127)-BigInteger.ONE;val t="\uffff\u0000ab"
        for((i,h)in windowHashes(t,2,b,m))check(h==polynomialHash(t.substring(i,i+2),b,m) && h.signum()>=0)
        check(rabinKarp(t,"\u0000a",b,m).positions==listOf(1))
    }
    condition("invalid hash parameters and widths refused"){
        for((b,m)in listOf(0L to 7L,-1L to 7L,7L to 7L,1L to 1L))refuses{polynomialHash("a",BigInteger.valueOf(b),BigInteger.valueOf(m))}
        refuses{windowHashes("a",-1)}
    }
    condition("mixed lengths forced buckets duplicate patterns coalesce"){
        val patterns=words("ab",3)+listOf("a","","#")
        for(t in words("ab",5))check(multiRabinKarp(t,patterns,BigInteger.ONE,BigInteger.TWO)==patterns.associateWith{direct(t,it)})
        check(multiRabinKarp("aaaa",listOf("aa","aa","a","aa"))["aa"]==listOf(0,1,2));check(multiRabinKarp("a",emptyList()).isEmpty())
    }
    condition("all binary strings7 borders and exact tiling periods"){
        for(s in words("ab",7)){
            check(borders(s)==(1 until s.length).filter{s.take(it)==s.takeLast(it)})
            val want=(1..s.length).firstOrNull{s.length%it==0 && s.take(it).repeat(s.length/it)==s}?:0;check(repetitionPeriod(s)==want)}
        check(prefixFunction("AABAAAB").contentEquals(intArrayOf(0,1,0,1,2,2,3)));check(prefixFunction("ababaa").last()==1);check(repetitionPeriod("ababa")==5)
    }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
