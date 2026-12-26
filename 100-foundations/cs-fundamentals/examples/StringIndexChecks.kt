package stringindexstudy

private fun words(alpha:String,limit:Int):List<String>{val result=mutableListOf("");var layer=listOf("");repeat(limit){layer=layer.flatMap{p->alpha.map{p+it}};result.addAll(layer)};return result}
private fun canonical(matches:List<Match>)=matches.sortedWith(compareBy<Match>{it.end}.thenBy{it.patternId}.thenBy{it.start})
private fun reference(t:String,patterns:List<String>)=canonical(patterns.flatMapIndexed{pid,p->(0..t.length).filter{t.startsWith(p,it)}.map{Match((it+p.length).toLong(),pid,it.toLong())}})
private fun palindromeReference(s:String):List<Pair<Int,Int>> {
    val out=mutableListOf<Pair<Int,Int>>()
    for(i in s.indices)for(j in i+1..s.length){val sub=s.substring(i,j);if(sub.indices.all{sub[it]==sub[sub.lastIndex-it]})out.add(i to j-i)}
    return out
}
fun main(){
    val names=mutableListOf<String>();fun condition(name:String,block:()->Unit){block();names.add(name)}
    condition("all128 small dictionary subsets all binary texts4 direct starts"){
        val pool=listOf("","a","b","aa","ab","ba","bb")
        repeat(128){mask->val pats=pool.filterIndexed{i,_->mask and (1 shl i)!=0};val x=AhoCorasick(pats)
            for(t in words("ab",4))check(canonical(x.search(t))==reference(t,pats))}
    }
    condition("she reports he and fallback goes to her before hers"){
        val pats=listOf("he","she","his","hers");val result=AhoCorasick(pats).search("ushers");check(result==listOf(Match(4,1,1),Match(4,0,2),Match(6,3,2)))
    }
    condition("all256 chunk partitions empty outputs exactly once per boundary"){
        val text="ababababa";val pats=listOf("","ababa","aba","ba","");val x=AhoCorasick(pats)
        repeat(256){mask->val matcher=x.matcher();val hits=matcher.feed("").toMutableList();var start=0
            for(end in 1..text.length)if(end==text.length || mask and (1 shl(end-1))!=0){hits.addAll(matcher.feed(text.substring(start,end)));hits.addAll(matcher.feed(""));start=end}
            check(canonical(hits)==reference(text,pats) && matcher.offset==9L)}
    }
    condition("duplicate pattern IDs and zero alphabet empty dictionary"){
        check(AhoCorasick(listOf("a","a","")).search("aa").size==7);check(AhoCorasick(emptyList()).search("xyz").isEmpty());check(AhoCorasick(listOf("","")).search("x").size==4)
    }
    condition("unknown tokens reset and UTF16 surrogate chunk boundaries"){
        val pats=listOf("\uD83D\uDE00","a\uD83D\uDE00","\u0000","#");val text="a\uD83D\uDE00x\uD83D\uDE00\u0000#";val x=AhoCorasick(pats)
        check(canonical(x.search(text))==reference(text,pats));val m=x.matcher();check(canonical(m.feed(text.substring(0,2))+m.feed(text.substring(2)))==reference(text,pats))
    }
    condition("suffix chain output storage linear while reports quadratic"){
        val x=AhoCorasick((1..100).map{"a".repeat(it)});check(x.nodeCount==101 && x.outputEntries==100 && x.transitionSlots==101L);check(x.search("a".repeat(100)).size==5050)
    }
    condition("copied dictionary repeated search and matcher isolation"){
        val pats=mutableListOf("a");val x=AhoCorasick(pats);pats.add("b");check(x.search("b").isEmpty() && x.search("aa")==x.search("aa"));check(x.matcher().feed("a")==x.matcher().feed("a"))
    }
    condition("dense representation records alphabet times states"){
        val x=AhoCorasick(listOf("abc","d"));check(x.alphabetSize==4 && x.nodeCount==5 && x.transitionSlots==20L)
    }
    condition("all ternary strings7 palindrome spans versus direct reversals"){
        for(s in words("abc",7)){
            val r=manacher(s);val spans=palindromeReference(s);val best=spans.minWithOrNull(compareByDescending<Pair<Int,Int>>{it.second}.thenBy{it.first})?: (0 to 0)
            check(r.start==best.first && r.length==best.second && r.count==spans.size.toLong())
            val actual=mutableSetOf<Pair<Int,Int>>()
            for(i in s.indices){for(k in 1..r.odd[i])actual.add(i-k+1 to 2*k-1);for(k in 1..r.even[i])actual.add(i-k to 2*k)}
            check(actual==spans.toSet())
        }
    }
    condition("odd even radii empty boundaries and earliest tie"){
        check(manacher("abba").even.contentEquals(intArrayOf(0,0,2,0)));check(manacher("abacaba").odd.contentEquals(intArrayOf(1,2,1,4,1,2,1)));check(manacher("babad").start==0);check(manacher("").count==0L)
    }
    condition("literal separators NUL and UTF16 token equality"){
        for(s in listOf("#a#a#","\u0000$$\u0000","\uD83D\uDE00a\uD83D\uDE00")){
            val spans=palindromeReference(s);val r=manacher(s);check(r.count==spans.size.toLong());val chosen=s.substring(r.start,r.start+r.length);check(chosen.indices.all{chosen[it]==chosen[chosen.lastIndex-it]})}
    }
    condition("100000 equal units compact radii and beyondInt count"){
        val r=manacher("a".repeat(100000));check(r.length==100000 && r.count==5_000_050_000L && r.odd.size+r.even.size==200000)
    }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
