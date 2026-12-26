package recursions
import java.math.BigInteger

fun sumToN(n:Int):Long {
    require(n>=0)
    fun visit(k:Int):Long=if(k==0)0 else k.toLong()+visit(k-1)
    return visit(n)
}
private tailrec fun sumLoop(remaining:Int,total:Long):Long =
    if(remaining==0)total else sumLoop(remaining-1,total+remaining)
fun sumTail(n:Int):Long { require(n>=0);return sumLoop(n,0) }
fun factorial(n:Int):BigInteger {
    require(n>=0)
    fun visit(k:Int):BigInteger=if(k==0)BigInteger.ONE else BigInteger.valueOf(k.toLong())*visit(k-1)
    return visit(n)
}
fun power(base:BigInteger,exponent:Int):BigInteger {
    require(exponent>=0)
    fun visit(k:Int):BigInteger {if(k==0)return BigInteger.ONE;val half=visit(k/2);val square=half*half;return if(k%2==0)square else square*base}
    return visit(exponent)
}
data class FibStats(val value:BigInteger,val entries:Int,val misses:Int,val maxActive:Int)
fun fibonacciMemo(n:Int):FibStats {
    require(n>=0);val cache=mutableMapOf<Int,BigInteger>();var entries=0;var misses=0;var maximum=0
    fun visit(k:Int,depth:Int):BigInteger {
        entries++;maximum=maxOf(maximum,depth);cache[k]?.let{return it};misses++
        val value=if(k<2)BigInteger.valueOf(k.toLong())else visit(k-1,depth+1)+visit(k-2,depth+1)
        cache[k]=value;return value
    }
    val value=visit(n,1);return FibStats(value,entries,misses,maximum)
}
fun fibonacciIterative(n:Int):BigInteger {
    require(n>=0);var a=BigInteger.ZERO;var b=BigInteger.ONE
    repeat(n){val next=a+b;a=b;b=next};return a
}
sealed interface Nested {
    data class Number(val value:Int):Nested
    data class Group(val children:List<Nested>):Nested
}
/** A finite acyclic graph is a caller contract; shared children count per occurrence. */
fun nestedTotal(node:Nested):Long = when(node){
    is Nested.Number->node.value.toLong()
    is Nested.Group->node.children.fold(0L){total,child->Math.addExact(total,nestedTotal(child))}
}
fun nestedTotalIterative(node:Nested):Long {
    var total=0L;val stack=ArrayDeque<Iterator<Nested>>();stack.addLast(listOf(node).iterator())
    while(stack.isNotEmpty()){
        val iterator=stack.last()
        if(!iterator.hasNext()){stack.removeLast();continue}
        when(val item=iterator.next()){
            is Nested.Number->total=Math.addExact(total,item.value.toLong())
            is Nested.Group->stack.addLast(item.children.iterator())
        }
    }
    return total
}
