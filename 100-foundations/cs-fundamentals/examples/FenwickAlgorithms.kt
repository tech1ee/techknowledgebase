package fenwicks
import java.math.BigInteger

/** Exact Int leaves, Long aggregates; public points zero-based, prefixes exclusive. */
class Fenwick(initial:IntArray){
    private val values=initial.copyOf()
    val size=values.size
    private val data=LongArray(Math.addExact(size,1))
    init{
        for(i in 1..size){data[i]+=values[i-1].toLong();val step=i and -i;if(step<=size-i)data[i+step]+=data[i]}
    }
    constructor(size:Int):this(IntArray(size.also{require(it>=0)}))
    fun value(index:Int):Int{require(index in 0 until size);return values[index]}
    fun set(index:Int,value:Int){
        require(index in 0 until size);val delta=value.toLong()-values[index].toLong();values[index]=value
        var i=index+1
        while(true){data[i]+=delta;val step=i and -i;if(step>size-i)break;i+=step}
    }
    fun add(index:Int,delta:Int){val replacement=Math.addExact(value(index),delta);set(index,replacement)}
    fun prefix(end:Int):Long{
        require(end in 0..size);var i=end;var sum=0L
        while(i>0){sum+=data[i];i-=i and -i}
        return sum
    }
    fun sum(left:Int,right:Int):Long{require(left>=0 && left<=right && right<=size);return prefix(right)-prefix(left)}
    internal fun selectAssumingNonnegative(rank:Long):Int{
        require(rank>=1 && rank<=prefix(size));var remaining=rank;var index=0;var step=Integer.highestOneBit(size)
        while(step>0){
            if(step<=size-index){val candidate=index+step;if(data[candidate]<remaining){remaining-=data[candidate];index=candidate}}
            step=step ushr 1
        }
        check(index in 0 until size);return index
    }
    fun validate(){for(i in 1..size)check(data[i]==values.slice((i-(i and -i)) until i).sumOf{it.toLong()})}
}

class Frequencies(initial:IntArray){
    init{require(initial.all{it>=0})}
    private val tree=Fenwick(initial)
    fun set(index:Int,count:Int){require(count>=0);tree.set(index,count)}
    fun add(index:Int,delta:Int){val count=Math.addExact(tree.value(index),delta);require(count>=0);tree.set(index,count)}
    fun select(rank:Long):Int=tree.selectAssumingNonnegative(rank)
    fun prefix(end:Int):Long=tree.prefix(end)
    fun validate()=tree.validate()
}

/** Arbitrary-precision additive helper; no implicit fixed-width overflow. */
private class BigFenwick(values:List<BigInteger>){
    val size=values.size
    private val data=Array(Math.addExact(size,1)){BigInteger.ZERO}
    init{for(i in 1..size){data[i]+=values[i-1];val step=i and -i;if(step<=size-i)data[i+step]+=data[i]}}
    fun add(index:Int,delta:BigInteger){
        require(index in 0 until size);var i=index+1
        while(true){data[i]+=delta;val step=i and -i;if(step>size-i)break;i+=step}
    }
    fun prefix(end:Int):BigInteger{
        require(end in 0..size);var i=end;var result=BigInteger.ZERO
        while(i>0){result+=data[i];i-=i and -i};return result
    }
}

class RangeAddSum(initial:LongArray){
    private val n=initial.size
    private val first:BigFenwick
    private val moment:BigFenwick
    init{
        val difference=initial.mapIndexed{i,v->BigInteger.valueOf(v)-(if(i==0)BigInteger.ZERO else BigInteger.valueOf(initial[i-1]))}
        first=BigFenwick(difference);moment=BigFenwick(difference.mapIndexed{i,v->v*BigInteger.valueOf(i.toLong())})
    }
    constructor(size:Int):this(LongArray(size.also{require(it>=0)}))
    private fun checkRange(left:Int,right:Int){require(left>=0 && left<=right && right<=n)}
    fun add(left:Int,right:Int,delta:BigInteger){
        checkRange(left,right);if(left==right)return
        first.add(left,delta);moment.add(left,delta*BigInteger.valueOf(left.toLong()))
        if(right<n){first.add(right,-delta);moment.add(right,-delta*BigInteger.valueOf(right.toLong()))}
    }
    fun add(left:Int,right:Int,delta:Long)=add(left,right,BigInteger.valueOf(delta))
    fun prefix(end:Int):BigInteger{checkRange(0,end);return BigInteger.valueOf(end.toLong())*first.prefix(end)-moment.prefix(end)}
    fun sum(left:Int,right:Int):BigInteger{checkRange(left,right);return prefix(right)-prefix(left)}
}

/** Dense exact 2D point-add/rectangle-sum helper. Public rectangles are half-open. */
class Fenwick2D(private val rows:Int,private val columns:Int){
    private val data:Array<Array<BigInteger>>
    init{require(rows>=0 && columns>=0);data=Array(Math.addExact(rows,1)){Array(Math.addExact(columns,1)){BigInteger.ZERO}}}
    fun add(x:Int,y:Int,delta:BigInteger){
        require(x in 0 until rows && y in 0 until columns);var i=x+1
        while(true){var j=y+1
            while(true){data[i][j]+=delta;val step=j and -j;if(step>columns-j)break;j+=step}
            val step=i and -i;if(step>rows-i)break;i+=step
        }
    }
    fun prefix(x:Int,y:Int):BigInteger{
        require(x in 0..rows && y in 0..columns);var result=BigInteger.ZERO;var i=x
        while(i>0){var j=y;while(j>0){result+=data[i][j];j-=j and -j};i-=i and -i};return result
    }
    fun rectangle(x1:Int,y1:Int,x2:Int,y2:Int):BigInteger{
        require(x1>=0 && x1<=x2 && x2<=rows && y1>=0 && y1<=y2 && y2<=columns)
        return prefix(x2,y2)-prefix(x1,y2)-prefix(x2,y1)+prefix(x1,y1)
    }
}

fun inversionCount(values:IntArray):Long{
    val ordered=values.toSortedSet().toIntArray();val frequencies=Frequencies(IntArray(ordered.size));var total=0L
    for(i in values.indices.reversed()){val rank=ordered.binarySearch(values[i]);check(rank>=0);total+=frequencies.prefix(rank);frequencies.add(rank,1)}
    return total
}
