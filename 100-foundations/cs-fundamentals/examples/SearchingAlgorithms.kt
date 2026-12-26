package searchings
fun firstTrueIndex(length:Int,predicate:(Int)->Boolean):Int {
 require(length>=0);var low=0;var high=length
 while(low<high){val middle=low+(high-low)/2;if(predicate(middle))high=middle else low=middle+1};return low
}
fun lowerBound(a:IntArray,target:Int):Int=firstTrueIndex(a.size){a[it]>=target}
fun upperBound(a:IntArray,target:Int):Int=firstTrueIndex(a.size){a[it]>target}
fun firstMatch(a:IntArray,target:Int):Int {val p=lowerBound(a,target);return if(p<a.size&&a[p]==target)p else -1}
fun lastMatch(a:IntArray,target:Int):Int {val p=upperBound(a,target)-1;return if(p>=0&&a[p]==target)p else -1}
fun linearFirst(a:IntArray,target:Int):Int {for(i in a.indices)if(a[i]==target)return i;return -1}
fun sortedLinearFirst(a:IntArray,target:Int):Int {for(i in a.indices){if(a[i]==target)return i;if(a[i]>target)return -1};return -1}
fun binaryAny(a:IntArray,target:Int):Int {var low=0;var high=a.lastIndex;while(low<=high){val middle=low+(high-low)/2;when{a[middle]==target->return middle;a[middle]<target->low=middle+1;else->high=middle-1}};return -1}
fun recursiveAny(a:IntArray,target:Int):Int {
 fun visit(left:Int,right:Int):Int {if(left==right)return -1;val m=left+(right-left)/2;return when{a[m]==target->m;a[m]<target->visit(m+1,right);else->visit(left,m)}};return visit(0,a.size)
}
/** Full signed Long average; no high-low or low+high overflow. */
fun midpointFloor(low:Long,high:Long):Long {require(low<=high);return (low and high)+((low xor high)shr 1)}
fun midpointCeil(low:Long,high:Long):Long=midpointFloor(low,high)+((low xor high)and 1L)
fun firstTrue(low:Long,high:Long,predicate:(Long)->Boolean):Long? {
 require(low<=high);if(!predicate(high))return null;var left=low;var right=high
 while(left<right){val middle=midpointFloor(left,right);if(predicate(middle))right=middle else left=middle+1};return left
}
fun lastTrue(low:Long,high:Long,predicate:(Long)->Boolean):Long? {
 require(low<=high);if(!predicate(low))return null;var left=low;var right=high
 while(left<right){val middle=midpointCeil(left,right);if(predicate(middle))left=middle else right=middle-1};return left
}
fun minRate(piles:IntArray,hours:Long):Int? {
 require(hours>=0&&piles.all{it>0});if(piles.isEmpty())return 0;if(hours<piles.size.toLong())return null
 fun feasible(rate:Long):Boolean {var used=0L;for(pile in piles){val p=pile.toLong();val needed=p/rate+if(p%rate==0L)0 else 1;if(needed>hours-used)return false;used+=needed};return true}
 return firstTrue(1,piles.max().toLong(),::feasible)!!.toInt()
}
fun minCapacity(weights:IntArray,days:Long):Long? {
 require(days>=0&&weights.all{it>0});if(weights.isEmpty())return 0;if(days==0L)return null
 val total=weights.sumOf{it.toLong()}
 fun feasible(capacity:Long):Boolean {var used=1L;var load=0L;for(weight in weights){if(weight.toLong()>capacity)return false;if(weight.toLong()>capacity-load){used++;load=0};load+=weight;if(used>days)return false};return true}
 return firstTrue(weights.max().toLong(),total,::feasible)
}
fun exponentialLowerBound(a:IntArray,target:Int):Int {
 if(a.isEmpty()||a[0]>=target)return 0;var bound=1;var left=1
 while(bound<a.size&&a[bound]<target){left=bound+1;bound=if(bound>a.size/2)a.size else bound*2}
 var right=if(bound<a.size)bound+1 else a.size
 while(left<right){val middle=left+(right-left)/2;if(a[middle]<target)left=middle+1 else right=middle};return left
}
fun interpolationAny(a:IntArray,target:Int):Int {
 var left=0;var right=a.lastIndex
 while(left<=right&&target>=a[left]&&target<=a[right]){if(a[left]==a[right])return left
  val offset=(target.toLong()-a[left].toLong())*(right-left).toLong()/(a[right].toLong()-a[left].toLong());val middle=left+offset.toInt()
  if(a[middle]==target)return middle;if(a[middle]<target)left=middle+1 else right=middle-1
 };return -1
}
fun rotatedAny(a:IntArray,target:Int,allowDuplicates:Boolean=false):Int {
 var left=0;var right=a.lastIndex
 while(left<=right){val middle=left+(right-left)/2;if(a[middle]==target)return middle
  if(allowDuplicates&&a[left]==a[middle]&&a[middle]==a[right]){left++;right--;continue}
  if(a[left]<=a[middle]){if(target>=a[left]&&target<a[middle])right=middle-1 else left=middle+1}else{if(target>a[middle]&&target<=a[right])left=middle+1 else right=middle-1}
 };return -1
}
fun rotatedMin(a:IntArray):Int? {
 if(a.isEmpty())return null;var left=0;var right=a.lastIndex
 while(left<right){val middle=left+(right-left)/2;when{a[middle]>a[right]->left=middle+1;a[middle]<a[right]->right=middle;else->right--}};return a[left]
}
fun weakPeak(a:IntArray):Int? {if(a.isEmpty())return null;var left=0;var right=a.lastIndex;while(left<right){val m=left+(right-left)/2;if(a[m]<a[m+1])left=m+1 else right=m};return left}
fun matrixCoordinate(index:Long,rows:Int,columns:Int):Pair<Int,Int> {require(rows>=0&&columns>0);val size=rows.toLong()*columns.toLong();require(index>=0&&index<size);return (index/columns).toInt() to (index%columns).toInt()}
class MatrixIndex(matrix:Array<IntArray>) {
 private val rows=Array(matrix.size){matrix[it].copyOf()}
 private val columns=if(rows.isEmpty())0 else rows[0].size
 init {require(rows.all{it.size==columns});var previous=0;var present=false;for(row in rows)for(value in row){require(!present||previous<=value){"Global row-major order required"};previous=value;present=true}}
 fun contains(target:Int):Boolean {
  val size=rows.size.toLong()*columns.toLong();if(size==0L)return false
  val p=firstTrue(0,size-1){index->val(r,c)=matrixCoordinate(index,rows.size,columns);rows[r][c]>=target}?:return false
  val(r,c)=matrixCoordinate(p,rows.size,columns);return rows[r][c]==target
 }
}
