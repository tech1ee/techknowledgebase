package countingstudy

import java.math.BigInteger
import numberstudy.PrimeBinomial
private fun b(n:Int)=BigInteger.valueOf(n.toLong())
private fun refuses(block:()->Unit){var hit=false;try{block()}catch(_:IllegalArgumentException){hit=true};check(hit)}
private fun rows(limit:Int):List<List<BigInteger>>{val out=mutableListOf(listOf(BigInteger.ONE));for(n in 1..limit){val old=out.last();out.add(listOf(BigInteger.ONE)+(1 until n).map{old[it-1]+old[it]}+BigInteger.ONE)};return out}
private fun arrangements(n:Int):List<List<Int>>{
    val out=mutableListOf<List<Int>>()
    fun visit(prefix:List<Int>,left:Set<Int>){if(left.isEmpty())out.add(prefix)else for(v in left)visit(prefix+v,left-v)}
    visit(emptyList(),(0 until n).toSet());return out
}
private fun partitions(n:Int):List<List<Int>>{var result=listOf(emptyList<Int>());repeat(n){result=result.flatMap{p->(0..((p.maxOrNull()?:-1)+1)).map{p+it}}};return result}
private fun cycles(p:List<Int>):Int{val seen=mutableSetOf<Int>();var count=0;for(i in p.indices)if(i !in seen){count++;var u=i;while(u !in seen){seen.add(u);u=p[u]}};return count}
fun main(){
    val names=mutableListOf<String>();fun condition(name:String,block:()->Unit){block();names.add(name)}
    condition("exact choices small Pascal reference and impossible selections"){
        val ref=rows(70)
        for(n in 0..70)for(k in -1..n+1)check(choose(b(n),b(k))==if(k in 0..n)ref[n][k]else BigInteger.ZERO)
        check(choose(b(30),b(5))==b(142506))
    }
    condition("ordered selections versus full permutation prefix sets"){
        for(n in 0..6)for(k in 0..n){val words=arrangements(n).map{it.take(k)}.toSet();check(permutations(b(n),b(k))==b(words.size));check(choose(b(n),b(k))==b(words.map{it.toSet()}.toSet().size))}
    }
    condition("small k prime products no table through huge n"){
        for(p in listOf(2,3,5,7,11,17,31))for(n in 0 until p)for(k in -1..n+1)check(choosePrimeSmallK(b(n),b(k),b(p))==choose(b(n),b(k)).mod(b(p)))
        val n=b(1_000_000_000);val p=b(1_000_000_007);check(choosePrimeSmallK(n,b(3),p)==choose(n,b(3)).mod(p));refuses{choosePrimeSmallK(b(7),b(1),b(7))}
    }
    condition("Pascal exact growth and arbitrary composite reductions"){
        val ref=rows(67)
        for(n in 0..40)for(m in listOf(1,4,8,10))check(pascalRow(n,b(m))==ref[n].map{it.mod(b(m))})
        check(pascalRow(67)[33]>BigInteger.valueOf(Long.MAX_VALUE))
    }
    condition("multisets stars bars empty types and direct box vectors"){
        for(boxes in 0..4)for(items in 0..6){var all=0;var positive=0
            fun visit(left:Int,remaining:Int,hasZero:Boolean){if(left==0){if(remaining==0){all++;if(!hasZero)positive++}}else for(value in 0..remaining)visit(left-1,remaining-value,hasZero||value==0)}
            visit(boxes,items,false);check(distributions(b(items),b(boxes))==b(all));check(distributions(b(items),b(boxes),true)==b(positive));check(multiset(b(boxes),b(items))==b(all))}
    }
    condition("multinomial words grouped by actual category counts"){
        for(n in 0..6){var words=listOf(emptyList<Int>());repeat(n){words=words.flatMap{p->(0..2).map{p+it}}};val groups=words.groupingBy{p->(0..2).map{c->p.count{it==c}}}.eachCount()
            for((counts,want)in groups)check(multinomial(counts.map{b(it)})==b(want))}
        check(multinomial(listOf(4,4,2,1).map{b(it)})==b(34650))
    }
    condition("Catalan complete balanced bracket words versus unrestricted grid paths"){
        for(n in 0..6){var count=0;for(mask in 0 until(1 shl(2*n))){var balance=0;var valid=true;for(i in 0 until 2*n){balance+=if(mask and(1 shl i)!=0)1 else -1;if(balance<0){valid=false;break}};if(valid && balance==0)count++};check(catalan(n)==b(count))}
        check(choose(b(6),b(3))==b(20) && catalan(3)==b(5))
    }
    condition("Catalan recurrence composite modulus and noninvertible denominator"){
        val values=catalanTable(25);check(values.indices.all{values[it]==catalan(it)})
        for(m in listOf(1,2,4,8,10))check(catalanTable(25,b(m))==values.map{it.mod(b(m))})
        check(catalan(3,b(4))==BigInteger.ONE && choose(b(6),b(3)).mod(b(4))==BigInteger.ZERO)
    }
    condition("derangements and every fixed point count versus permutations"){
        for(n in 0..8){val grouped=arrangements(n).groupingBy{p->p.indices.count{p[it]==it}}.eachCount();check(derangements(n).last()==b(grouped[0]?:0));for(k in -1..n+1)check(fixedPoints(n,k)==b(grouped[k]?:0))}
        check(fixedPoints(4,1)==b(8));check(fixedPoints(3,4)==BigInteger.ZERO)
    }
    condition("Stirling second and Bell versus restricted growth partitions"){
        for(n in 0..7){val grouped=partitions(n).groupingBy{(it.maxOrNull()?:-1)+1}.eachCount();check(stirlingRow(n)==(0..n).map{b(grouped[it]?:0)});check(bell(n)==b(partitions(n).size))}
    }
    condition("unsigned Stirling first versus permutation cycle classes"){
        for(n in 0..7){val grouped=arrangements(n).groupingBy{cycles(it)}.eachCount();check(stirlingRow(n,1)==(0..n).map{b(grouped[it]?:0)})}
    }
    condition("labelled surjections differ from unlabelled partitions"){
        for(n in 0..5)for(k in 1..3){var maps=listOf(emptyList<Int>());repeat(n){maps=maps.flatMap{p->(0 until k).map{p+it}}};val actual=maps.count{it.toSet().size==k};val row=stirlingRow(n);val factor=permutations(b(k),b(k));check(factor*(row.getOrNull(k)?:BigInteger.ZERO)==b(actual))}
    }
    condition("set union all4096 triples and arbitrary35bit empty intersections"){
        val pool=(0..15).map{mask->(0..3).filter{mask and(1 shl it)!=0}.toSet()}
        for(a in pool)for(c in pool)for(d in pool)check(unionCount(listOf(a,c,d))==b((a+c+d).size))
        var maximum=0;var calls=0;check(inclusionExclusion(35){mask->calls++;maximum=maxOf(maximum,mask.bitLength());BigInteger.ZERO}==BigInteger.ZERO && calls==35 && maximum==35)
        check(unionCount(List(35){setOf(1,2)})==b(2))
    }
    condition("divisibility exact LCM intersections composite and duplicate divisors"){
        for(n in 0..100)for(a in 1..10)for(c in 1..10){val expected=(1..n).count{it%a==0 || it%c==0};check(countDivisible(b(n),listOf(b(a),b(c)))==b(expected))}
        check(countDivisible(b(20),listOf(b(4),b(6)))==b(7));check(countDivisible(b(100),listOf(b(2),b(3),b(5)))==b(74));check(countDivisible(b(100),listOf(b(2),b(4),b(2)))==b(50))
    }
    condition("rotation necklaces versus canonical coloring orbits"){
        for(n in 0..6)for(colors in 0..3){var words=listOf(emptyList<Int>());repeat(n){words=words.flatMap{p->(0 until colors).map{p+it}}};val orbits=words.map{p->if(n==0)""else(0 until n).map{r->(p.drop(r)+p.take(r)).joinToString(",")}.minOrNull()!!}.toSet();check(rotationNecklaces(n,b(colors))==b(orbits.size))}
    }
    condition("invalid input and empty object contracts"){
        refuses{choose(b(-1),BigInteger.ZERO)};refuses{pascalRow(-1)};refuses{multiset(BigInteger.ZERO,b(-1))};refuses{catalan(-1)};refuses{derangements(-1)};refuses{stirlingRow(2,3)};refuses{countDivisible(b(1),listOf(BigInteger.ZERO))};refuses{inclusionExclusion(1){b(-1)}};refuses{choose(b(1),b(0),b(0))}
        check(multiset(b(0),b(0))==BigInteger.ONE && multiset(b(0),b(1))==BigInteger.ZERO && distributions(b(0),b(0))==BigInteger.ONE)
    }
    condition("reused checked prime table and complete Lucas digit contract"){
        val t=PrimeBinomial(6,b(7));check(t.lucas(b(10),b(3))==BigInteger.ONE);refuses{PrimeBinomial(7,b(7))};for(n in 0..6)for(k in 0..n)check(t.choose(n,k)==choose(b(n),b(k),b(7)))
    }
    condition("exact huge n counts and Burnside nonuniform orbits modulo nonunit"){
        val n=BigInteger.ONE.shiftLeft(100)+b(7);check(choose(n,b(3))==n*(n-BigInteger.ONE)*(n-b(2))/b(6));check(rotationNecklaces(4,b(2))==b(6));check(rotationNecklaces(4,b(2),b(4))==b(2));check(rotationNecklaces(0,b(0))==BigInteger.ONE)
        val limit=BigInteger.ONE.shiftLeft(120);check(countDivisible(limit,listOf(b(2).pow(80)))==limit/b(2).pow(80))
    }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
