import java.util.*;
/** Primitive immutable minimum table; every query is nonempty and half-open. */
public final class SparseJava {
 private final int n;
 private final int[][] rows;
 public SparseJava(int[] values) {
  n=values.length;
  rows=new int[n==0?0:32-Integer.numberOfLeadingZeros(n)][];
  if(n>0)rows[0]=values.clone();
  for(int k=1;k<rows.length;k++) {
   int width=1<<k,half=width/2;
   rows[k]=new int[n-width+1];
   for(int i=0;i<rows[k].length;i++)rows[k][i]=Math.min(rows[k-1][i],rows[k-1][i+half]);
  }
 }
 public int query(int left,int right) {
  if(left<0||left>=right||right>n)throw new IllegalArgumentException("Nonempty half-open range required");
  int k=31-Integer.numberOfLeadingZeros(right-left);
  return Math.min(rows[k][left],rows[k][right-(1<<k)]);
 }
 private static void check(boolean valid){if(!valid)throw new AssertionError();}
 private static void reject(Runnable f){try{f.run();}catch(IllegalArgumentException expected){return;}throw new AssertionError("Expected refusal");}
 public static void main(String[] args) {
  List<String> names=new ArrayList<>();
  int[] a={3,1,4,1,5,9,2,6};SparseJava t=new SparseJava(a);
  for(int l=0;l<a.length;l++)for(int r=l+1;r<=a.length;r++){int v=Integer.MAX_VALUE;for(int i=l;i<r;i++)v=Math.min(v,a[i]);check(t.query(l,r)==v);}names.add("every range versus direct minimum");
  a[1]=100;check(t.query(0,3)==1);names.add("copied snapshot");
  check(new SparseJava(new int[]{Integer.MIN_VALUE,Integer.MAX_VALUE}).query(0,1)==Integer.MIN_VALUE);names.add("signed extrema");
  reject(()->new SparseJava(new int[0]).query(0,0));names.add("empty structure");
  reject(()->t.query(1,1));names.add("empty range refusal");
  reject(()->t.query(-1,2));reject(()->t.query(0,9));names.add("invalid endpoints");
  for(int n=1;n<10000;n++){int k=31-Integer.numberOfLeadingZeros(n);check((1L<<k)<=n && n<(1L<<(k+1)));}names.add("integer floor log");
  check(t.rows[3].length==1 && t.query(0,8)==1);names.add("power length and trimmed row");
  System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":[\""+String.join("\",\"",names)+"\"]}");
 }
}
