package recursions
import java.math.BigInteger
private fun refuse(body:()->Unit){try{body()}catch(_:IllegalArgumentException){return};error("Expected refusal")}
fun main(){
 val names=mutableListOf<String>();fun test(name:String,body:()->Unit){body();check(name !in names);names.add(name)}
 test("recursive sum against widened closed form"){for(n in 0..300)check(sumToN(n)==n.toLong()*(n+1)/2)}
 test("tail sum long run without recursive stack growth"){check(sumTail(1000000)==500000500000L)}
 test("sum rejects negatives and handles empty base"){refuse{sumToN(-1)};refuse{sumTail(-1)};check(sumToN(0)==0L && sumTail(0)==0L)}
 test("factorial independent iterative product"){var expected=BigInteger.ONE;for(n in 0..100){if(n>0)expected*=BigInteger.valueOf(n.toLong());check(factorial(n)==expected)}}
 test("factorial zero and invalid domain"){check(factorial(0)==BigInteger.ONE);refuse{factorial(-2)}}
 test("power agrees with BigInteger pow"){for(b in -5..5)for(n in 0..30){val base=BigInteger.valueOf(b.toLong());check(power(base,n)==base.pow(n))}}
 test("power zero convention and rejected exponent"){check(power(BigInteger.ZERO,0)==BigInteger.ONE);refuse{power(BigInteger.TWO,-1)}}
 test("memo exact values entries misses and depth"){for(n in 2..150){val s=fibonacciMemo(n);check(s.value==fibonacciIterative(n));check(s.entries==2*n-1&&s.misses==n+1&&s.maxActive==n)}}
 test("memo bases and invocation isolation"){check(fibonacciMemo(0)==FibStats(BigInteger.ZERO,1,1,1));check(fibonacciMemo(1)==FibStats(BigInteger.ONE,1,1,1));check(fibonacciMemo(30)==fibonacciMemo(30))}
 test("memo input validation"){refuse{fibonacciMemo(-1)};refuse{fibonacciIterative(-1)}}
 test("iterative large Fibonacci recurrence"){check(fibonacciIterative(100).toString()=="354224848179261915075");check(fibonacciIterative(1000)==fibonacciIterative(999)+fibonacciIterative(998))}
 test("nested scalar empty and mixed groups"){val a=Nested.Group(listOf(Nested.Number(1),Nested.Group(listOf(Nested.Number(2),Nested.Group(emptyList()),Nested.Number(3)))));check(nestedTotal(a)==6L&&nestedTotalIterative(a)==6L);check(nestedTotal(Nested.Group(emptyList()))==0L)}
 test("shared nested alias counted per occurrence"){val shared=Nested.Group(listOf(Nested.Number(1),Nested.Number(2)));val a=Nested.Group(listOf(shared,shared));check(nestedTotal(a)==6L&&nestedTotalIterative(a)==6L)}
 test("deep nested iterator continuation frames"){var a:Nested=Nested.Number(7);repeat(100000){a=Nested.Group(listOf(a))};check(nestedTotalIterative(a)==7L)}
 test("all243 nested leaf combinations direct reference"){for(code in 0 until 243){var number=code;val leaves=List(5){val v=number%3-1;number/=3;v};val a=Nested.Group(listOf(Nested.Number(leaves[0]),Nested.Group(leaves.drop(1).map{Nested.Number(it)})));check(nestedTotal(a)==leaves.sum().toLong());check(nestedTotalIterative(a)==leaves.sum().toLong())}}
 test("exact Fibonacci call budget formula"){check(fibonacciIterative(21)*BigInteger.TWO-BigInteger.ONE==BigInteger.valueOf(21891));check(fibonacciIterative(41)*BigInteger.TWO-BigInteger.ONE==BigInteger.valueOf(331160281))}
 println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
