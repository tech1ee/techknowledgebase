import java.util.*;
public final class SearchingJava {
 private SearchingJava(){}
 public static int lowerBound(int[] a,int target){int low=0,high=a.length;while(low<high){int middle=low+(high-low)/2;if(a[middle]<target)low=middle+1;else high=middle;}return low;}
 public static int upperBound(int[] a,int target){int low=0,high=a.length;while(low<high){int middle=low+(high-low)/2;if(a[middle]<=target)low=middle+1;else high=middle;}return low;}
 public static int exactFirst(int[] a,int target){int p=lowerBound(a,target);return p<a.length&&a[p]==target?p:-1;}
 private static void check(boolean x){if(!x)throw new AssertionError();}
 private static final class CountingLinked extends LinkedList<Integer>{
  private static final long serialVersionUID=1L;
  int movements;
  @Override public ListIterator<Integer> listIterator(int index){ListIterator<Integer> base=super.listIterator(index);return new ListIterator<Integer>(){
   public boolean hasNext(){return base.hasNext();}public Integer next(){movements++;return base.next();}public boolean hasPrevious(){return base.hasPrevious();}public Integer previous(){movements++;return base.previous();}public int nextIndex(){return base.nextIndex();}public int previousIndex(){return base.previousIndex();}public void remove(){base.remove();}public void set(Integer value){base.set(value);}public void add(Integer value){base.add(value);}};}
 }
 public static void main(String[] args){List<String> names=new ArrayList<>();
  int[] a={1,2,2,2,4};for(int target=0;target<=5;target++){int low=0,upper=0;for(int v:a){if(v<target)low++;if(v<=target)upper++;}check(lowerBound(a,target)==low&&upperBound(a,target)==upper);}names.add("own lower upper duplicate boundaries");
  check(exactFirst(a,2)==1&&exactFirst(a,3)==-1&&exactFirst(new int[0],3)==-1);names.add("guarded membership and empty sentinel");
  int miss=Arrays.binarySearch(new int[]{1,3,5,7,9},4);check(miss==-3&&-(miss+1)==2);names.add("Arrays native miss encoding");
  check(Arrays.binarySearch(a,2)>=1&&Arrays.binarySearch(a,2)<=3);names.add("native equal hit not promised first");
  int[] extremes={Integer.MIN_VALUE,0,Integer.MAX_VALUE};check(lowerBound(extremes,Integer.MAX_VALUE)==2&&upperBound(extremes,Integer.MAX_VALUE)==3);names.add("full signed Int array keys");
  CountingLinked linked=new CountingLinked();for(int i=0;i<10000;i++)linked.add(i);linked.movements=0;int[] comparisons={0};int result=Collections.binarySearch(linked,9999,(x,y)->{comparisons[0]++;return Integer.compare(x,y);});check(result==9999&&comparisons[0]<=15&&linked.movements>=9000);names.add("linked search logarithmic comparisons linear movement");
  record Item(int key,String id){};Item[] records={new Item(1,"a"),new Item(2,"b"),new Item(2,"c")};int p=Arrays.binarySearch(records,new Item(2,"other"),Comparator.comparingInt(Item::key));check(p>=1&&records[p].key()==2);names.add("comparison equivalence differs from object equality");
  int low=2000000000,high=2000000000;check(low+(high-low)/2==2000000000&&Integer.sum(low,high)<0);names.add("synthetic midpoint sum overflow without giant allocation");
  int insertion=Integer.MAX_VALUE;int encoded=-(insertion+1);check(encoded==Integer.MIN_VALUE&&-(encoded+1)==insertion);names.add("extreme insertion decoding");
  System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":[\""+String.join("\",\"",names)+"\"]}");}
}
