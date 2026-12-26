package divides
import java.math.BigInteger
import kotlin.random.Random

data class SortResult<T>(val values:List<T>,val inversions:Long)
fun <T> mergeSort(values:List<T>,compare:Comparator<T>):SortResult<T> {
 val a=values.toMutableList();val temp=a.toMutableList()
 fun visit(l:Int,r:Int):Long {
  if(r-l<=1)return 0;val m=l+(r-l)/2;var count=visit(l,m)+visit(m,r);var i=l;var j=m;var k=l
  while(i<m&&j<r){if(compare.compare(a[i],a[j])<=0)temp[k++]=a[i++]else{temp[k++]=a[j++];count+=(m-i).toLong()}}
  while(i<m)temp[k++]=a[i++];while(j<r)temp[k++]=a[j++];for(p in l until r)a[p]=temp[p];return count
 }
 val count=visit(0,a.size);return SortResult(a,count)
}
fun lowerBound(a:List<Int>,value:Int,left:Int=0,right:Int=a.size):Int {
 require(left>=0&&left<=right&&right<=a.size);var l=left;var r=right
 while(l<r){val m=l+(r-l)/2;if(a[m]<value)l=m+1 else r=m};return l
}
fun partition3(a:IntArray,left:Int,right:Int,pivot:Int):Pair<Int,Int> {
 require(left>=0&&left<right&&right<=a.size);require((left until right).any{a[it]==pivot})
 fun swap(i:Int,j:Int){val x=a[i];a[i]=a[j];a[j]=x}
 var low=left;var i=left;var high=right
 while(i<high){when{a[i]<pivot->{swap(low,i);low++;i++};a[i]>pivot->{high--;swap(i,high)};else->i++}}
 return low to high
}
data class QuickResult(val values:IntArray,val partitions:Int,val maxActive:Int)
fun quickSort(values:IntArray,seed:Int=0):QuickResult {
 val a=values.copyOf();val random=Random(seed);var partitions=0;var maxActive=0
 fun visit(begin:Int,end:Int,depth:Int){var left=begin;var right=end;maxActive=maxOf(maxActive,depth)
  while(right-left>1){val pivot=a[random.nextInt(left,right)];val(low,high)=partition3(a,left,right,pivot);partitions++
   if(low-left<right-high){visit(left,low,depth+1);left=high}else{visit(high,right,depth+1);right=low}}
 }
 visit(0,a.size,1);return QuickResult(a,partitions,maxActive)
}
fun karatsuba(x:BigInteger,y:BigInteger):BigInteger {
 fun multiply(a:BigInteger,b:BigInteger):BigInteger {
  val n=maxOf(a.bitLength(),b.bitLength());if(minOf(a.bitLength(),b.bitLength())<=32)return a*b
  val half=n/2;val mask=BigInteger.ONE.shiftLeft(half)-BigInteger.ONE;val ah=a.shiftRight(half);val al=a.and(mask);val bh=b.shiftRight(half);val bl=b.and(mask)
  val high=multiply(ah,bh);val low=multiply(al,bl);val cross=multiply(ah+al,bh+bl)-high-low
  return high.shiftLeft(2*half)+cross.shiftLeft(half)+low
 }
 val magnitude=multiply(x.abs(),y.abs());return if(x.signum()*y.signum()<0)-magnitude else magnitude
}
data class Point(val x:Int,val y:Int)
private data class Tagged(val point:Point,val id:Int)
private fun difference(a:Int,b:Int):BigInteger=BigInteger.valueOf(a.toLong())-BigInteger.valueOf(b.toLong())
private fun squared(a:Point,b:Point):BigInteger {val x=difference(a.x,b.x);val y=difference(a.y,b.y);return x*x+y*y}
fun closestSquared(points:List<Point>):BigInteger? {
 val ordered=points.mapIndexed{i,p->Tagged(p,i)}.sortedWith(compareBy<Tagged>{it.point.x}.thenBy{it.point.y}.thenBy{it.id})
 val yOrder=compareBy<Tagged>{it.point.y}.thenBy{it.point.x}.thenBy{it.id}
 fun visit(start:Int,end:Int):Pair<BigInteger?,List<Tagged>> {
  if(end-start<=3){val a=ordered.subList(start,end);var best:BigInteger?=null;for(i in a.indices)for(j in i+1 until a.size){val d=squared(a[i].point,a[j].point);best=best?.min(d)?:d};return best to a.sortedWith(yOrder)}
  val m=start+(end-start)/2;val split=ordered[m].point.x;val(dl,left)=visit(start,m);val(dr,right)=visit(m,end);var best=minOf(dl!!,dr!!)
  val merged=ArrayList<Tagged>(end-start);var i=0;var j=0
  while(i<left.size&&j<right.size){if(yOrder.compare(left[i],right[j])<=0)merged.add(left[i++])else merged.add(right[j++])}
  while(i<left.size)merged.add(left[i++]);while(j<right.size)merged.add(right[j++])
  if(best==BigInteger.ZERO)return best to merged
  val strip=merged.filter{val dx=difference(it.point.x,split);dx*dx<best}
  for(p in strip.indices)for(q in p+1 until minOf(strip.size,p+8)){val dy=difference(strip[q].point.y,strip[p].point.y);if(dy*dy>=best)break;best=best.min(squared(strip[p].point,strip[q].point))}
  return best to merged
 }
 return visit(0,ordered.size).first
}
class MergeSortTree(values:List<Int>) {
 private class Node(val left:Node?,val right:Node?,val sorted:List<Int>)
 private val n=values.size
 private val root:Node?
 init {
  val source=values.toList()
  fun build(l:Int,r:Int):Node? {
   if(l==r)return null;if(r-l==1)return Node(null,null,listOf(source[l]));val m=l+(r-l)/2;val a=build(l,m)!!;val b=build(m,r)!!
   val merged=ArrayList<Int>(r-l);var i=0;var j=0;while(i<a.sorted.size&&j<b.sorted.size){if(a.sorted[i]<=b.sorted[j])merged.add(a.sorted[i++])else merged.add(b.sorted[j++])};while(i<a.sorted.size)merged.add(a.sorted[i++]);while(j<b.sorted.size)merged.add(b.sorted[j++]);return Node(a,b,merged)
  };root=build(0,n)
 }
 fun countLess(left:Int,right:Int,value:Int):Int {
  require(left>=0&&left<=right&&right<=n);if(left==right)return 0
  fun query(node:Node,l:Int,r:Int):Int {if(left>=r||right<=l)return 0;if(left<=l&&r<=right)return lowerBound(node.sorted,value);val m=l+(r-l)/2;return query(node.left!!,l,m)+query(node.right!!,m,r)}
  return query(root!!,0,n)
 }
}
