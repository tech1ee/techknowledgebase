package heaps
import java.util.PriorityQueue
fun main(){
 val names=mutableListOf<String>();fun case(name:String,body:()->Unit){check(name !in names);body();names.add(name)}
 case("empty heap failures"){val h=MinHeap();h.validate();check(runCatching{h.peek()}.exceptionOrNull()is NoSuchElementException);check(runCatching{h.pop()}.exceptionOrNull()is NoSuchElementException)}
 case("singleton removal"){val h=MinHeap(intArrayOf(7));check(h.pop()==7 && h.size==0)}
 case("heap build copies input"){val a=intArrayOf(4,10,3,5,1);val h=MinHeap(a);a[0]=-99;check(h.peek()==1)}
 case("right child chosen before larger left"){val h=MinHeap(intArrayOf(1,5,2,8,9,6,3));check(h.pop()==1 && h.peek()==2);h.validate()}
 case("left only child"){val h=MinHeap(intArrayOf(1,3,2));check(List(3){h.pop()}==listOf(1,2,3))}
 case("duplicates and Int extremes"){val a=intArrayOf(Int.MIN_VALUE,Int.MAX_VALUE,0,0);val h=MinHeap(a);check(List(4){h.pop()}==a.sorted())}
 case("build empty replaces old heap"){val h=MinHeap(intArrayOf(2,1));h.build(intArrayOf());check(h.size==0);h.validate()}
 case("bounded mixed heap oracle"){
  repeat(4096){c0->var c=c0;val h=MinHeap();val e=mutableListOf<Int>();repeat(6){val op=c%4;c/=4;if(op<3){h.push(op-1);e.add(op-1)}else if(e.isNotEmpty()){val m=e.min();e.remove(m);check(h.pop()==m)}else check(runCatching{h.pop()}.isFailure);h.validate();check(h.snapshot().sorted()==e.sorted())}}
 }
 case("Floyd comparison budget"){
  for(n in 0..1024){val h=MinHeap(IntArray(n){n-it});var x=n/2;var budget=0L;while(x>0){budget+=x;x/=2};check(h.comparisons<=2*budget);h.validate()}
 }
 case("heap is not sorted output"){val h=MinHeap(intArrayOf(1,3,2,7,4,5));check(h.snapshot()!=h.snapshot().sorted())}
 case("top k zero empty and beyond size"){check(topKLargest(intArrayOf(2,1,2),0).isEmpty());check(topKLargest(intArrayOf(),2).isEmpty());check(topKLargest(intArrayOf(2,1,2),9)==listOf(2,2,1))}
 case("top k invalid negative"){check(runCatching{topKLargest(intArrayOf(1),-1)}.exceptionOrNull()is IllegalArgumentException)}
 case("top k sample sorted result"){check(topKLargest(intArrayOf(5,2,9,1,7,8,3),3)==listOf(9,8,7))}
 case("rank duplicates and bounds"){check(kthLargest(intArrayOf(9,9,7),2)==9);check(runCatching{kthLargest(intArrayOf(1),0)}.isFailure);check(runCatching{kthLargest(intArrayOf(1),2)}.isFailure)}
 case("median empty"){check(runCatching{MedianFinder().median()}.exceptionOrNull()is NoSuchElementException)}
 case("median widened before addition"){val m=MedianFinder();m.add(Int.MAX_VALUE);m.add(Int.MAX_VALUE);check(m.median()==Int.MAX_VALUE.toDouble());m.validate()}
 case("median signed extremes"){val m=MedianFinder();m.add(Int.MIN_VALUE);m.add(Int.MAX_VALUE);check(m.median()== -0.5);m.validate()}
 case("median all bounded prefixes"){
  repeat(3125){c0->var c=c0;val m=MedianFinder();val a=mutableListOf<Int>();repeat(5){val v=c%5-2;c/=5;m.add(v);a.add(v);val s=a.sorted();val n=s.size;val expected=if(n%2==1)s[n/2].toDouble()else(s[n/2-1].toLong()+s[n/2].toLong())/2.0;check(m.median()==expected);m.validate()}}
 }
 case("merge empty duplicate and source preservation"){val a=listOf(listOf(1,4),emptyList(),listOf(1,3));check(mergeSorted(a)==listOf(1,1,3,4));check(a[0]==listOf(1,4))}
 case("merge rejects unsorted"){check(runCatching{mergeSorted(listOf(listOf(2,1)))}.exceptionOrNull()is IllegalArgumentException)}
 case("scheduling total waiting"){check(totalWaitingShortestFirst(intArrayOf(3,1,2))==4L)}
 case("scheduling widens durations"){check(totalWaitingShortestFirst(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE,Int.MAX_VALUE))==3L*Int.MAX_VALUE)}
 case("scheduling negative rejected"){check(runCatching{totalWaitingShortestFirst(intArrayOf(-1))}.exceptionOrNull()is IllegalArgumentException)}
 case("distance bounded coordinates widened"){check(distanceSquared(1_000_000_000,-1_000_000_000)==2_000_000_000_000_000_000L)}
 case("distance full Int requires bigger domain"){check(runCatching{distanceSquared(Int.MIN_VALUE,Int.MIN_VALUE)}.isFailure)}
 case("safe reverse comparator extremes"){val q=PriorityQueue<Int>(compareByDescending{it});q.offer(Int.MIN_VALUE);q.offer(Int.MAX_VALUE);check(q.poll()==Int.MAX_VALUE)}
 case("bad subtraction comparator counterexample"){val bad=Comparator<Int>{a,b->b-a};check(bad.compare(Int.MIN_VALUE,Int.MAX_VALUE)<0)}
 case("explicit secondary key controls ties"){
  data class Task(val priority:Int,val sequence:Long,val id:String)
  val q=PriorityQueue<Task>(compareBy<Task>{it.priority}.thenBy{it.sequence});q.offer(Task(1,1,"second"));q.offer(Task(1,0,"first"));check(q.poll().id=="first")
 }
 case("mutated priority needs reinsert"){
  class Task(var priority:Int)
  val a=Task(1);val b=Task(2);val q=PriorityQueue<Task>(compareBy{it.priority});q.offer(a);q.offer(b);b.priority=0;check(q.peek()===a);check(q.remove(b));q.offer(b);check(q.peek()===b)
 }
 println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
