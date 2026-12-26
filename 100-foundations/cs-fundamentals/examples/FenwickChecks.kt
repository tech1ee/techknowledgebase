package fenwicks
import java.math.BigInteger
fun main(){
 val names=mutableListOf<String>();fun case(name:String,body:()->Unit){check(name !in names);body();names.add(name)}
 case("lowbit matches public JVM operation"){for(i in 1..1000)check((i and -i)==Integer.lowestOneBit(i))}
 case("parent-index guard avoids signed wrap"){val i=1 shl 30;val step=Integer.lowestOneBit(i);val n=Int.MAX_VALUE-1;check(step>n-i && Integer.sum(i,step)<0)}
 case("zero point safely maps to internal one"){val t=Fenwick(2);t.add(0,4);check(t.prefix(1)==4L);t.validate()}
 case("empty prefix and rejected point"){val t=Fenwick(0);check(t.prefix(0)==0L && t.sum(0,0)==0L);check(runCatching{t.add(0,1)}.exceptionOrNull()is IllegalArgumentException)}
 case("linear build internal block totals"){val t=Fenwick(intArrayOf(3,2,-1,6,5,4,-3,3));t.validate();check(t.prefix(4)==10L && t.prefix(8)==19L)}
 case("set differs from add"){val t=Fenwick(intArrayOf(3,2));t.set(0,5);check(t.prefix(2)==7L);t.add(0,5);check(t.prefix(2)==12L)}
 case("assignment delta widens before subtraction"){val t=Fenwick(intArrayOf(Int.MAX_VALUE));t.set(0,Int.MIN_VALUE);check(t.prefix(1)==Int.MIN_VALUE.toLong());t.validate()}
 case("Int leaf overflow refused before mutation"){val t=Fenwick(intArrayOf(Int.MAX_VALUE));check(runCatching{t.add(0,1)}.exceptionOrNull()is ArithmeticException);check(t.prefix(1)==Int.MAX_VALUE.toLong())}
 case("large Int leaf sum is exact Long"){val t=Fenwick(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE,Int.MAX_VALUE));check(t.prefix(3)==3L*Int.MAX_VALUE)}
 case("input ownership and fresh construction"){val a=intArrayOf(1,2);val t=Fenwick(a);a[0]=99;check(t.prefix(2)==3L);t.set(1,4);check(a[1]==2);check(Fenwick(intArrayOf(1,2)).prefix(2)==3L)}
 case("bounded point replacement oracle"){
  repeat(729){c0->var c=c0;val a=intArrayOf(1,2,3);val t=Fenwick(a);repeat(3){val op=c%9;c/=9;val i=op/3;val v=listOf(-2,0,3)[op%3];a[i]=v;t.set(i,v);t.validate();for(l in 0..3)for(r in l..3)check(t.sum(l,r)==a.slice(l until r).sumOf{it.toLong()})}}
 }
 case("invalid point and range preserve state"){val t=Fenwick(intArrayOf(1,2));check(runCatching{t.add(-1,99)}.isFailure);check(runCatching{t.sum(0,3)}.isFailure);check(runCatching{t.sum(2,1)}.isFailure);check(t.prefix(2)==3L)}
 case("range moments recover original Long extremes"){val t=RangeAddSum(longArrayOf(Long.MAX_VALUE,Long.MIN_VALUE));check(t.sum(0,2)==BigInteger.valueOf(-1))}
 case("range addition cancellation and right edge"){val t=RangeAddSum(5);t.add(1,4,7);check((0 until 5).map{t.sum(it,it+1).toInt()}==listOf(0,7,7,7,0));t.add(0,5,2);check(t.sum(0,5).toInt()==31)}
 case("range moments beyond fixed width"){val t=RangeAddSum(longArrayOf(Long.MAX_VALUE,Long.MIN_VALUE));val delta=BigInteger.TEN.pow(100);t.add(0,2,delta);check(t.sum(0,2)==delta*BigInteger.TWO-BigInteger.ONE)}
 case("range moments bounded naive oracle"){
  val ranges=listOf(0 to 3,0 to 1,1 to 3);val deltas=listOf(-2L,0L,4L)
  repeat(729){c0->var c=c0;val a=longArrayOf(1,2,3);val t=RangeAddSum(a);repeat(3){val op=c%9;c/=9;val(l,r)=ranges[op/3];val d=deltas[op%3];t.add(l,r,d);for(i in l until r)a[i]+=d;for(q in 0..3)for(s in q..3)check(t.sum(q,s)==BigInteger.valueOf(a.slice(q until s).sum()))}}
 }
 case("empty ranges and invalid moment update"){val t=RangeAddSum(0);t.add(0,0,99);check(t.sum(0,0)==BigInteger.ZERO);check(runCatching{t.add(0,1,1)}.isFailure)}
 case("frequency selection skips zero blocks"){val f=Frequencies(intArrayOf(0,2,0,3));check((1L..5L).map{f.select(it)}==listOf(1,1,3,3,3))}
 case("frequency updates preserve nonnegative domain"){val f=Frequencies(intArrayOf(1,2,0));f.add(0,-1);f.set(2,3);check((1L..5L).map{f.select(it)}==listOf(1,1,2,2,2));check(runCatching{f.add(1,-3)}.isFailure);check(f.prefix(3)==5L);f.validate()}
 case("invalid ranks and negative frequency rejected"){check(runCatching{Frequencies(intArrayOf(-1))}.isFailure);val f=Frequencies(intArrayOf(0,2));for(k in listOf(0L,-1L,3L))check(runCatching{f.select(k)}.isFailure);check(runCatching{Frequencies(intArrayOf()).select(1)}.isFailure)}
 case("all small frequency selection against expanded list"){
  repeat(256){c0->var c=c0;val counts=IntArray(4){val v=c%4;c/=4;v};val f=Frequencies(counts);val expanded=counts.indices.flatMap{i->List(counts[i]){i}};for((rank,index)in expanded.withIndex())check(f.select(rank.toLong()+1)==index)}
 }
 case("inversions duplicates signed and empty"){check(inversionCount(intArrayOf(3,1,2))==2L);check(inversionCount(intArrayOf(2,2,1))==2L);check(inversionCount(intArrayOf(-1,-2,-3))==3L);check(inversionCount(intArrayOf())==0L)}
 case("inversions independent pair oracle"){
  for(n in 0..6){var possibilities=1;repeat(n){possibilities*=3};repeat(possibilities){c0->var c=c0;val a=IntArray(n){val v=c%3-1;c/=3;v};var expected=0L;for(i in a.indices)for(j in i+1 until n)if(a[i]>a[j])expected++;check(inversionCount(a)==expected)}}
 }
 case("inversion count exceeds Int"){val n=100000;check(inversionCount(IntArray(n){n-it})==n.toLong()*(n-1)/2)}
 case("2D exact all small rectangle oracle"){
  val a=Array(3){r->LongArray(4){c->(r*4+c-5).toLong()}};val t=Fenwick2D(3,4);for(r in 0..2)for(c in 0..3)t.add(r,c,BigInteger.valueOf(a[r][c]));for(x1 in 0..3)for(x2 in x1..3)for(y1 in 0..4)for(y2 in y1..4){var expected=0L;for(r in x1 until x2)for(c in y1 until y2)expected+=a[r][c];check(t.rectangle(x1,y1,x2,y2)==BigInteger.valueOf(expected))}
 }
 case("2D empty and invalid cell"){val t=Fenwick2D(0,3);check(t.prefix(0,3)==BigInteger.ZERO);check(runCatching{t.add(0,0,BigInteger.ONE)}.isFailure)}
 println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
