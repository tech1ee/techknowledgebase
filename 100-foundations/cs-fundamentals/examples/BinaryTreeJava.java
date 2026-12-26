import java.util.*;
/** Java 17 strict integer BST; unbalanced, identity nodes, recursive mutation. */
public final class BinaryTreeJava {
 static final class Node {int value;Node left,right;Node(int v){value=v;}}
 static Node insert(Node n,int v){if(n==null)return new Node(v);if(v<n.value)n.left=insert(n.left,v);else if(v>n.value)n.right=insert(n.right,v);return n;}
 static Node search(Node n,int v){while(n!=null){if(n.value==v)return n;n=v<n.value?n.left:n.right;}return null;}
 static Node delete(Node n,int v){if(n==null)return null;if(v<n.value)n.left=delete(n.left,v);else if(v>n.value)n.right=delete(n.right,v);else{if(n.left==null)return n.right;if(n.right==null)return n.left;Node s=n.right;while(s.left!=null)s=s.left;n.value=s.value;n.right=delete(n.right,s.value);}return n;}
 static List<Integer> inorder(Node n){List<Integer> r=new ArrayList<>();Deque<Node>s=new ArrayDeque<>();while(n!=null||!s.isEmpty()){while(n!=null){s.addLast(n);n=n.left;}n=s.removeLast();r.add(n.value);n=n.right;}return r;}
 static boolean valid(Node n,Integer low,Integer high){if(n==null)return true;if(low!=null&&n.value<=low||high!=null&&n.value>=high)return false;return valid(n.left,low,n.value)&&valid(n.right,n.value,high);}
 static void require(boolean b){if(!b)throw new AssertionError();}
 static final List<String> names=new ArrayList<>();
 static void test(String n,Runnable body){require(!names.contains(n));body.run();names.add(n);}
 public static void main(String[] args){
  test("empty",()->require(inorder(null).isEmpty() && valid(null,null,null)));
  test("insert and search",()->{Node r=null;for(int v:new int[]{4,2,6,1,3})r=insert(r,v);require(inorder(r).equals(List.of(1,2,3,4,6))&&search(r,3)!=null&&search(r,5)==null);});
  test("duplicate ignored",()->{Node r=insert(null,1);require(insert(r,1)==r && inorder(r).size()==1);});
  test("global bound",()->{Node r=insert(null,10);r.right=new Node(15);r.right.left=new Node(3);require(!valid(r,null,null));});
  test("extreme integers",()->{Node r=insert(null,0);insert(r,Integer.MIN_VALUE);insert(r,Integer.MAX_VALUE);require(valid(r,null,null));});
  test("delete only root",()->require(delete(new Node(1),1)==null));
  test("delete one child",()->{Node r=insert(null,2);insert(r,3);Node child=r.right;require(delete(r,2)==child);});
  test("delete two children",()->{Node r=null;for(int v:new int[]{5,2,8,6,7,9})r=insert(r,v);r=delete(r,5);require(inorder(r).equals(List.of(2,6,7,8,9))&&valid(r,null,null));});
  test("delete absent",()->{Node r=insert(null,1);require(delete(r,9)==r);});
  test("bounded TreeSet oracle",()->{for(int code0=0;code0<7776;code0++){int code=code0;Node r=null;Set<Integer> oracle=new TreeSet<>();for(int i=0;i<5;i++){int op=code%6,v=op%3-1;code/=6;if(op<3){r=insert(r,v);oracle.add(v);}else{r=delete(r,v);oracle.remove(v);}require(inorder(r).equals(new ArrayList<>(oracle))&&valid(r,null,null));}}});
  System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+String.join(",",names.stream().map(s->"\""+s+"\"").toList())+"]}");
 }
}
