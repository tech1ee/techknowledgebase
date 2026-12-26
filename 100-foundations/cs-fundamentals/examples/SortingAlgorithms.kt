package sortings

fun <T> insertionSort(values:List<T>,order:Comparator<T>):List<T> {
 val a=values.toMutableList();for(i in 1 until a.size){val value=a[i];var j=i;while(j>0&&order.compare(a[j-1],value)>0){a[j]=a[j-1];j--};a[j]=value};return a
}
fun <T> bubbleSort(values:List<T>,order:Comparator<T>):List<T> {
 val a=values.toMutableList();for(end in a.lastIndex downTo 1){var changed=false;for(i in 0 until end)if(order.compare(a[i],a[i+1])>0){val v=a[i];a[i]=a[i+1];a[i+1]=v;changed=true};if(!changed)break};return a
}
fun <T> selectionSort(values:List<T>,order:Comparator<T>):List<T> {
 val a=values.toMutableList();for(i in a.indices){var smallest=i;for(j in i+1 until a.size)if(order.compare(a[j],a[smallest])<0)smallest=j;val v=a[i];a[i]=a[smallest];a[smallest]=v};return a
}
/** Relative indices avoid left+right overflow; child index computed only for a parent. */
fun heapRange(a:IntArray,left:Int=0,right:Int=a.size) {
 require(left>=0&&left<=right&&right<=a.size);val n=right-left
 fun swap(i:Int,j:Int){val v=a[left+i];a[left+i]=a[left+j];a[left+j]=v}
 fun sift(start:Int,size:Int){var i=start;while(i<size/2){var child=2*i+1;if(child+1<size&&a[left+child]<a[left+child+1])child++;if(a[left+i]>=a[left+child])break;swap(i,child);i=child}}
 for(i in n/2-1 downTo 0)sift(i,n);for(end in n-1 downTo 1){swap(0,end);sift(0,end)}
}
fun <T> countingSort(values:List<T>,maxSpan:Int=1000000,key:(T)->Int):List<T> {
 require(maxSpan>0);if(values.isEmpty())return emptyList();val a=values.toList();val keys=a.map(key);val low=keys.min();val high=keys.max();val span=high.toLong()-low.toLong()+1
 require(span<=maxSpan.toLong()){"Key span exceeds the explicit allocation budget"};val count=IntArray(span.toInt())
 for(k in keys)count[(k.toLong()-low).toInt()]++;for(i in 1 until count.size)count[i]+=count[i-1]
 val output=a.toMutableList();for(i in a.indices.reversed()){val index=(keys[i].toLong()-low).toInt();count[index]--;output[count[index]]=a[i]};return output
}
fun <T> radixInt32(values:List<T>,key:(T)->Int):List<T> {
 var pairs=values.map{it to key(it)}
 for(shift in listOf(0,8,16,24)){val count=IntArray(256);for((_,k)in pairs)count[((k xor Int.MIN_VALUE) ushr shift)and 255]++;for(i in 1 until 256)count[i]+=count[i-1]
  val output=pairs.toMutableList();for(pair in pairs.asReversed()){val digit=((pair.second xor Int.MIN_VALUE) ushr shift)and 255;count[digit]--;output[count[digit]]=pair};pairs=output
 };return pairs.map{it.first}
}
fun <T> naturalMergeSort(values:List<T>,order:Comparator<T>):List<T> {
 val a=values.toList();var runs=mutableListOf<List<T>>();var i=0
 while(i<a.size){var j=i+1;if(j<a.size&&order.compare(a[j],a[i])<0){while(j<a.size&&order.compare(a[j],a[j-1])<0)j++;runs.add(a.subList(i,j).reversed())}else{while(j<a.size&&order.compare(a[j],a[j-1])>=0)j++;runs.add(a.subList(i,j).toList())};i=j}
 while(runs.size>1){val next=mutableListOf<List<T>>();for(k in runs.indices step 2){if(k+1==runs.size){next.add(runs[k]);continue};val left=runs[k];val right=runs[k+1];val merged=ArrayList<T>();var x=0;var y=0
  while(x<left.size&&y<right.size){if(order.compare(left[x],right[y])<=0)merged.add(left[x++])else merged.add(right[y++])};while(x<left.size)merged.add(left[x++]);while(y<right.size)merged.add(right[y++]);next.add(merged)};runs=next
 };return runs.firstOrNull()?:emptyList()
}
data class IntroResult(val values:IntArray,val heapFallbacks:Int,val partitions:Int)
fun introSort(values:IntArray,depthLimit:Int?=null,cutoff:Int=16):IntroResult {
 require(cutoff>0);val a=values.copyOf();val initial=depthLimit?:if(a.isEmpty())0 else 2*(31-Integer.numberOfLeadingZeros(a.size));require(initial>=0);var fallbacks=0;var partitions=0
 fun swap(i:Int,j:Int){val v=a[i];a[i]=a[j];a[j]=v}
 fun visit(begin:Int,end:Int,depth:Int){var left=begin;var right=end;var budget=depth
  while(right-left>cutoff){if(budget==0){heapRange(a,left,right);fallbacks++;return};budget--;partitions++;val pivot=a[left];var low=left;var scan=left;var high=right
   while(scan<high){when{a[scan]<pivot->{swap(low,scan);low++;scan++};a[scan]>pivot->{high--;swap(scan,high)};else->scan++}}
   if(low-left<right-high){visit(left,low,budget);left=high}else{visit(high,right,budget);right=low}
  };for(i in left+1 until right){val value=a[i];var j=i;while(j>left&&a[j-1]>value){a[j]=a[j-1];j--};a[j]=value}
 };visit(0,a.size,initial);return IntroResult(a,fallbacks,partitions)
}
/** Lomuto returns the final pivot position; Hoare returns a split boundary. */
fun lomuto(a:IntArray,left:Int,right:Int):Int {
 require(left>=0&&left<right&&right<=a.size);val pivot=a[right-1];var low=left
 for(i in left until right-1)if(a[i]<=pivot){val v=a[low];a[low]=a[i];a[i]=v;low++};val v=a[low];a[low]=a[right-1];a[right-1]=v;return low
}
fun hoare(a:IntArray,left:Int,right:Int):Int {
 require(left>=0&&right-left>=2&&right<=a.size);val pivot=a[left];var i=left-1;var j=right
 while(true){do{i++}while(a[i]<pivot);do{j--}while(a[j]>pivot);if(i>=j)return j+1;val v=a[i];a[i]=a[j];a[j]=v}
}
