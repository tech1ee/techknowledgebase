import java.util.*;
import java.util.concurrent.PriorityBlockingQueue;
import java.math.BigInteger;
/** Java 17 library contracts, no reflective layout or timing assertions. */
public final class HeapJava{
 static final List<String> names=new ArrayList<>();
 static void check(boolean value){if(!value)throw new AssertionError();}
 static void test(String name,Runnable body){check(!names.contains(name));body.run();names.add(name);}
 static final class Task{int priority;Task(int p){priority=p;}}
 record StableTask(int priority,long sequence,String payload){}
 public static void main(String[] args){
  test("natural order minimum",()->{var q=new PriorityQueue<Integer>(List.of(5,2,8));check(q.poll()==2);});
  test("reverse order safe extremes",()->{var q=new PriorityQueue<Integer>(Comparator.reverseOrder());q.add(Integer.MIN_VALUE);q.add(Integer.MAX_VALUE);check(q.poll()==Integer.MAX_VALUE);});
  test("subtraction comparator overflows",()->{Comparator<Integer> bad=(a,b)->b-a;check(bad.compare(Integer.MIN_VALUE,Integer.MAX_VALUE)<0);});
  test("poll and peek empty nullable",()->{var q=new PriorityQueue<Integer>();check(q.poll()==null&&q.peek()==null);});
  test("remove head empty throws",()->{try{new PriorityQueue<Integer>().remove();throw new AssertionError();}catch(NoSuchElementException expected){}});
  test("remove value absent is false",()->check(!new PriorityQueue<Integer>().remove(Integer.valueOf(3))));
  test("null entries refused",()->{try{new PriorityQueue<Integer>().offer(null);throw new AssertionError();}catch(NullPointerException expected){}});
  test("natural ordering requires comparable",()->{try{new PriorityQueue<Object>().offer(new Object());throw new AssertionError();}catch(ClassCastException expected){}});
  test("ordered draining and nonmutating iteration",()->{var q=new PriorityQueue<Integer>(List.of(5,1,3,2,4));var observed=new ArrayList<Integer>();for(int v:q)observed.add(v);check(q.size()==5&&new HashSet<>(observed).equals(Set.of(1,2,3,4,5)));var sorted=new ArrayList<Integer>();while(!q.isEmpty())sorted.add(q.poll());check(sorted.equals(List.of(1,2,3,4,5)));});
  test("explicit stable tie order",()->{var q=new PriorityQueue<StableTask>(Comparator.comparingInt(StableTask::priority).thenComparingLong(StableTask::sequence));q.add(new StableTask(1,1,"second"));q.add(new StableTask(1,0,"first"));check(q.poll().payload().equals("first"));});
  test("mutable priority not automatically repaired",()->{var a=new Task(1);var b=new Task(2);var q=new PriorityQueue<Task>(Comparator.comparingInt(t->t.priority));q.add(a);q.add(b);b.priority=0;check(q.peek()==a);check(q.remove(b));q.add(b);check(q.peek()==b);});
  test("Integer median widened before sum",()->{int a=Integer.MAX_VALUE,b=Integer.MAX_VALUE;check(((long)a+b)/2.0==Integer.MAX_VALUE);check((a+b)/2.0==-1.0);});
  test("full Int squared distance exceeds signed long",()->{long x=Integer.MIN_VALUE;check(x*x+x*x==Long.MIN_VALUE);BigInteger b=BigInteger.valueOf(x);check(b.multiply(b).add(b.multiply(b)).equals(BigInteger.ONE.shiftLeft(63)));});
  test("blocking queue initial capacity not a bound",()->{var q=new PriorityBlockingQueue<Integer>(1);q.offer(2);q.offer(1);check(q.size()==2&&q.remainingCapacity()==Integer.MAX_VALUE&&q.poll()==1);});
  test("equal priority items remain distinct",()->{var q=new PriorityQueue<StableTask>(Comparator.comparingInt(StableTask::priority));q.offer(new StableTask(1,0,"a"));q.offer(new StableTask(1,1,"b"));check(q.size()==2);var output=Set.of(q.poll().payload(),q.poll().payload());check(output.equals(Set.of("a","b")));});
  System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+String.join(",",names.stream().map(s->"\""+s+"\"").toList())+"]}");
 }
}
