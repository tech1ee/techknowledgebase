import java.util.*;
/** Int-valued leaves, exact long sums, full branching and half-open ranges. */
public final class PersistentJava {
 private static final class Node {final long sum;final Node left,right;Node(long s,Node l,Node r){sum=s;left=l;right=r;}}
 private final int n;private final List<Node> roots=new ArrayList<>();
 public PersistentJava(int[] a){n=a.length;roots.add(build(a,0,n));}
 private Node build(int[] a,int l,int r){if(l==r)return null;if(r-l==1)return new Node(a[l],null,null);int m=l+(r-l)/2;Node x=build(a,l,m),y=build(a,m,r);return new Node(x.sum+y.sum,x,y);}
 private Node root(int version){if(version<0||version>=roots.size())throw new IllegalArgumentException();return roots.get(version);}
 public int set(int version,int index,int value){Node base=root(version);if(index<0||index>=n)throw new IllegalArgumentException();Node result=change(base,0,n,index,value);roots.add(result);return roots.size()-1;}
 private Node change(Node node,int l,int r,int i,int v){if(r-l==1)return new Node(v,null,null);int m=l+(r-l)/2;Node a=i<m?change(node.left,l,m,i,v):node.left;Node b=i>=m?change(node.right,m,r,i,v):node.right;return new Node(a.sum+b.sum,a,b);}
 public long query(int version,int left,int right){Node base=root(version);if(left<0||left>right||right>n)throw new IllegalArgumentException();return left==right?0:query(base,0,n,left,right);}
 private long query(Node node,int l,int r,int ql,int qr){if(ql>=r||qr<=l)return 0;if(ql<=l&&r<=qr)return node.sum;int m=l+(r-l)/2;return query(node.left,l,m,ql,qr)+query(node.right,m,r,ql,qr);}
 private static void check(boolean x){if(!x)throw new AssertionError();}
 private static void refuse(Runnable f){try{f.run();}catch(IllegalArgumentException expected){return;}throw new AssertionError();}
 public static void main(String[] args){List<String> names=new ArrayList<>();int[] a={1,2,3,4};PersistentJava t=new PersistentJava(a);int v=t.set(0,1,9),b=t.set(0,3,-4);
 check(t.query(0,0,4)==10&&t.query(v,0,4)==17&&t.query(b,0,4)==2);names.add("independent branches preserve originals");
 check(t.root(0).right==t.root(v).right&&t.root(0).left!=t.root(v).left);names.add("shared identity and changed ancestors");
 a[0]=99;check(t.query(0,0,1)==1);names.add("input detached");
 PersistentJava extremes=new PersistentJava(new int[]{Integer.MAX_VALUE,Integer.MAX_VALUE,Integer.MIN_VALUE});check(extremes.query(0,0,3)==2147483646L);names.add("exact Long aggregate of Int leaves");
 check(new PersistentJava(new int[0]).query(0,0,0)==0);names.add("empty structure and query");
 refuse(()->t.set(0,-1,2));refuse(()->t.query(-1,0,1));refuse(()->t.query(0,3,2));names.add("bounds and version validation");
 for(int version=0;version<t.roots.size();version++){int[] copy=version==0?new int[]{1,2,3,4}:version==v?new int[]{1,9,3,4}:new int[]{1,2,3,-4};for(int l=0;l<=4;l++)for(int r=l;r<=4;r++){long expected=0;for(int i=l;i<r;i++)expected+=copy[i];check(t.query(version,l,r)==expected);}}names.add("all ranges versus copied arrays");
 int same=t.set(0,0,1);check(same==3&&t.query(same,0,4)==10&&t.root(same)!=t.root(0));names.add("noop registered with new root");
 System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":[\""+String.join("\",\"",names)+"\"]}");}
}
