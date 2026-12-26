import java.util.*;
/** Teaching implementations plus actual JVM library-contract checks. */
public final class SortingJava {
 private SortingJava() {}
 public static void quickSort(int[] a){quick(a,0,a.length);}
 private static void quick(int[] a,int left,int right){
  while(right-left>1){int pivot=a[right-1],boundary=left;for(int i=left;i<right-1;i++)if(a[i]<=pivot){int v=a[i];a[i]=a[boundary];a[boundary++]=v;}int v=a[boundary];a[boundary]=a[right-1];a[right-1]=v;
   if(boundary-left<right-boundary-1){quick(a,left,boundary);left=boundary+1;}else{quick(a,boundary+1,right);right=boundary;}}
 }
 public static <T> T[] mergeSort(T[] source,Comparator<? super T> order){T[] a=source.clone(),buffer=source.clone();merge(a,buffer,0,a.length,order);return a;}
 private static <T> void merge(T[] a,T[] temp,int left,int right,Comparator<? super T> order){if(right-left<=1)return;int middle=left+(right-left)/2;merge(a,temp,left,middle,order);merge(a,temp,middle,right,order);int i=left,j=middle,k=left;
  while(i<middle&&j<right)temp[k++]=order.compare(a[i],a[j])<=0?a[i++]:a[j++];while(i<middle)temp[k++]=a[i++];while(j<right)temp[k++]=a[j++];for(k=left;k<right;k++)a[k]=temp[k];}
 private static final class Row {final int key;final String id;Row(int key,String id){this.key=key;this.id=id;}}
 private static void check(boolean x){if(!x)throw new AssertionError();}
 public static void main(String[] args){List<String> names=new ArrayList<>();
  for(int code=0;code<729;code++){int v=code;int[] a=new int[6];for(int i=0;i<a.length;i++){a[i]=v%3-1;v/=3;}int[] expected=a.clone();Arrays.sort(expected);quickSort(a);check(Arrays.equals(a,expected));}names.add("Lomuto quicksort all729 duplicate arrays");
  int[] equal=new int[3000];quickSort(equal);check(equal.length==3000);names.add("smaller-side control stack on equal data");
  Row[] rows={new Row(2,"a"),new Row(1,"b"),new Row(2,"c"),new Row(1,"d")};Row[] sorted=mergeSort(rows,Comparator.comparingInt(r->r.key));check(sorted[0]==rows[1]&&sorted[1]==rows[3]&&sorted[2]==rows[0]&&sorted[3]==rows[2]);check(rows[0].id.equals("a"));names.add("stable tagged merge preserves exact identities");
  Row[] singleton={rows[0]};check(mergeSort(singleton,Comparator.comparingInt(r->r.key))!=singleton);names.add("singleton result detached");
  int[] extremes={Integer.MAX_VALUE,0,Integer.MIN_VALUE};quickSort(extremes);check(extremes[0]==Integer.MIN_VALUE&&extremes[2]==Integer.MAX_VALUE);names.add("signed primitive comparisons");
  Row[] nativeRows=rows.clone();Arrays.sort(nativeRows,Comparator.comparingInt(r->r.key));check(nativeRows[0]==rows[1]&&nativeRows[1]==rows[3]&&nativeRows[2]==rows[0]);names.add("Arrays object sort stable by comparator equality");
  List<Row> list=new ArrayList<>(Arrays.asList(rows));list.sort(Comparator.comparingInt(r->r.key));check(list.get(0)==rows[1]&&list.get(1)==rows[3]);names.add("List sort retains equal-key order");
  Comparator<Integer> safe=Integer::compare;int bad=Integer.sum(Integer.MIN_VALUE,-Integer.MAX_VALUE);check(bad>0&&safe.compare(Integer.MIN_VALUE,Integer.MAX_VALUE)<0);names.add("subtraction comparator overflow counterexample");
  double[] doubles={Double.NaN,0.0,-0.0,Double.POSITIVE_INFINITY,-1.0,Double.NaN};Arrays.sort(doubles);check(doubles[0]==-1.0&&Double.doubleToRawLongBits(doubles[1])==Double.doubleToRawLongBits(-0.0)&&Double.doubleToRawLongBits(doubles[2])==0&&Double.isNaN(doubles[4])&&Double.isNaN(doubles[5]));names.add("native Double NaN and signed-zero order");
  String[] people={"20:Amy","20:Ann","19:Zoe","20:Bob"};Arrays.sort(people,Comparator.comparingInt((String s)->Integer.parseInt(s.substring(0,2))).thenComparing(s->s.substring(3),Comparator.reverseOrder()));check(Arrays.equals(people,new String[]{"19:Zoe","20:Bob","20:Ann","20:Amy"}));names.add("mixed directions compare complete names");
  System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":[\""+String.join("\",\"",names)+"\"]}");}
}
