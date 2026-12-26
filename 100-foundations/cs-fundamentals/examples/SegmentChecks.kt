package segments
fun main(){
 val names=mutableListOf<String>();fun case(name:String,body:()->Unit){check(name !in names);body();names.add(name)}
 case("empty sum identity and rejected point"){val t=SumTree(intArrayOf());check(t.sum(0,0)==0L);check(runCatching{t.set(0,1)}.exceptionOrNull()is IllegalArgumentException);t.validate()}
 case("half-open singleton and empty"){val t=SumTree(intArrayOf(7));check(t.sum(0,1)==7L && t.sum(1,1)==0L)}
 case("sum uses Long for Int leaves"){val t=SumTree(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE,Int.MAX_VALUE));check(t.sum(0,3)==3L*Int.MAX_VALUE);t.set(0,Int.MIN_VALUE);check(t.sum(0,3)==Int.MIN_VALUE.toLong()+2L*Int.MAX_VALUE)}
 case("source Int array not retained"){val a=intArrayOf(1,2);val t=SumTree(a);a[0]=99;check(t.sum(0,2)==3L);t.set(1,4);check(a[1]==2)}
 case("all small sum ranges and assignments"){
  for(n in 0..16){val a=IntArray(n){it-3};val t=SumTree(a);for(step in 0 until maxOf(1,n)){if(n>0){a[step]=-step;t.set(step,-step)};t.validate();for(l in 0..n)for(r in l..n)check(t.sum(l,r)==a.slice(l until r).sumOf{it.toLong()})}}
 }
 case("ordered noncommutative query"){
  for(n in 1..17){val text=(0 until n).map{('A'.code+it).toChar().toString()};val t=SegmentTree(text,""){a,b->a+b};for(l in 0..n)for(r in l..n)check(t.prod(l,r)==text.subList(l,r).joinToString(""));t.validate()}
 }
 case("ordered noncommutative replacement"){val t=SegmentTree(listOf("a","b","c","d","e"),""){a,b->a+b};t.set(2,"X");check(t.prod(1,5)=="bXde" && t.all()=="abXde")}
 case("minimum neutral does not introduce zero"){val t=SegmentTree(listOf(5,8,6),Int.MAX_VALUE,::minOf);check(t.prod(1,3)==6 && t.prod(1,1)==Int.MAX_VALUE)}
 case("gcd with safe Int magnitude"){
  fun gcd(a:Long,b:Long):Long{var x=kotlin.math.abs(a);var y=kotlin.math.abs(b);while(y!=0L){val old=x%y;x=y;y=old};return x}
  val t=SegmentTree(listOf(Int.MIN_VALUE.toLong(),0L,6L),0L,::gcd);check(t.prod(0,1)==2147483648L && t.prod(0,3)==2L)
 }
 case("mean summary retains sum and count"){
  data class Stats(val sum:Long,val count:Int)
  val t=SegmentTree(listOf(0,0,9).map{Stats(it.toLong(),1)},Stats(0,0)){a,b->Stats(a.sum+b.sum,a.count+b.count)}
  val result=t.prod(0,3);check(result.sum.toDouble()/result.count==3.0)
 }
 case("invalid ranges rejected"){val t=SumTree(intArrayOf(1,2));for((l,r)in listOf(-1 to 1,0 to 3,2 to 1))check(runCatching{t.sum(l,r)}.exceptionOrNull()is IllegalArgumentException);check(t.sum(0,2)==3L)}
 case("empty lazy tree"){val t=LazyAffineSum(longArrayOf());t.rangeAssign(0,0,5);check(t.sum(0,0)==0L);t.validate()}
 case("zero assignment is a real pending tag"){val t=LazyAffineSum(longArrayOf(1,2,3,4));t.rangeAssign(0,4,0);check(t.sum(0,4)==0L && t.sum(1,3)==0L);t.validate()}
 case("assignment then addition chronology"){val t=LazyAffineSum(longArrayOf(1,2));t.rangeAssign(0,2,4);t.rangeAdd(0,2,3);check(t.sum(0,2)==14L && t.sum(0,1)==7L);t.validate()}
 case("addition then assignment chronology"){val t=LazyAffineSum(longArrayOf(1,2));t.rangeAdd(0,2,3);t.rangeAssign(0,2,4);check(t.sum(0,2)==8L && t.sum(0,1)==4L);t.validate()}
 case("partial update under pending root"){val t=LazyAffineSum(longArrayOf(1,2,3,4));t.rangeAssign(0,4,5);t.affine(1,3,2,1);check(t.sum(0,4)==32L && t.sum(1,3)==22L);t.validate()}
 case("negative modular affine mapping"){val t=LazyAffineSum(longArrayOf(1,-2,3));t.affine(0,3,-2,-1);check(t.sum(0,1)==LazyAffineSum.MOD-3 && t.sum(1,2)==3L && t.sum(2,3)==LazyAffineSum.MOD-7);t.validate()}
 case("Long extreme tags normalized safely"){
  val t=LazyAffineSum(longArrayOf(Long.MIN_VALUE,Long.MAX_VALUE));t.affine(0,2,Long.MAX_VALUE,Long.MIN_VALUE);t.validate()
  val mod=java.math.BigInteger.valueOf(LazyAffineSum.MOD);val a=java.math.BigInteger.valueOf(Long.MAX_VALUE);val b=java.math.BigInteger.valueOf(Long.MIN_VALUE)
  val expected=listOf(Long.MIN_VALUE,Long.MAX_VALUE).fold(java.math.BigInteger.ZERO){acc,v->acc+a*java.math.BigInteger.valueOf(v)+b}.mod(mod).toLong();check(t.sum(0,2)==expected)
 }
 case("bounded affine naive-array oracle"){
  val ranges=listOf(0 to 3,0 to 1,1 to 3);val tags=listOf(1L to 2L,0L to 0L,0L to 4L,2L to 1L)
  repeat(1728){c0->var c=c0;val t=LazyAffineSum(longArrayOf(1,2,3));val a=longArrayOf(1,2,3)
   repeat(3){val op=c%12;c/=12;val(l,r)=ranges[op/4];val(f,b)=tags[op%4];t.affine(l,r,f,b);for(i in l until r)a[i]=(f*a[i]+b)%LazyAffineSum.MOD;t.validate();for(q in 0..3)for(s in q..3)check(t.sum(q,s)==a.slice(q until s).sum()%LazyAffineSum.MOD)}
  }
 }
 case("invalid lazy update does not mutate"){val t=LazyAffineSum(longArrayOf(1,2));check(runCatching{t.rangeAssign(0,3,99)}.exceptionOrNull()is IllegalArgumentException);check(t.sum(0,2)==3L)}
 println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
