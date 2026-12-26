package binarytrees
fun main(){
 val names=mutableListOf<String>();fun case(name:String,body:()->Unit){check(name !in names);body();names.add(name)}
 fun tree(values:List<Int>):Node?{var r:Node?=null;for(v in values)r=insert(r,v);return r}
 case("empty contracts"){check(height(null)==-1 && inorder(null).isEmpty() && levels(null).isEmpty() && valid(null))}
 case("leaf edge height"){check(height(Node(1))==0)}
 case("inorder sequence"){check(inorder(tree(listOf(4,2,6,1,3)))==listOf(1,2,3,4,6))}
 case("preorder sequence"){check(preorder(tree(listOf(4,2,6,1,3)))==listOf(4,2,1,3,6))}
 case("postorder sequence"){check(postorder(tree(listOf(4,2,6,1,3)))==listOf(1,3,2,6,4))}
 case("level queue snapshot"){check(levels(tree(listOf(4,2,6,1,3,5,7)))==listOf(listOf(4),listOf(2,6),listOf(1,3,5,7)))}
 case("search present and absent"){val r=tree(listOf(4,2,6));check(search(r,2)?.value==2 && search(r,5)==null)}
 case("strict duplicates ignored"){val r=tree(listOf(2,1,3));check(insert(r,2)===r && inorder(r)==listOf(1,2,3))}
 case("global ancestor constraint"){check(!valid(Node(10,Node(5),Node(15,Node(3)))))}
 case("duplicate payload invalid strict BST"){check(!valid(Node(2,Node(2))))}
 case("Int extremes not sentinel bounds"){check(valid(Node(0,Node(Int.MIN_VALUE),Node(Int.MAX_VALUE))))}
 case("sorted sequence is a chain"){check(height(tree((1..40).toList()))==39)}
 case("delete only root"){check(delete(Node(1),1)==null)}
 case("delete one child promotes identity"){val child=Node(3);check(delete(Node(2,null,child),2)===child)}
 case("delete two children successor keeps subtree"){val r=tree(listOf(5,2,8,6,7,9));val d=delete(r,5);check(d===r && d?.value==6 && inorder(d)==listOf(2,6,7,8,9) && valid(d))}
 case("delete absent preserves values"){val r=tree(listOf(2,1,3));check(inorder(delete(r,9))==listOf(1,2,3))}
 case("bounded sorted set oracle"){
  repeat(7776){code0->var code=code0;var r:Node?=null;val expected=sortedSetOf<Int>()
   repeat(5){val op=code%6;val v=op%3-1;code/=6;if(op<3){r=insert(r,v);expected.add(v)}else{r=delete(r,v);expected.remove(v)};check(inorder(r)==expected.toList() && valid(r))}
  }
 }
 case("balance checks descendants"){check(balanced(tree(listOf(4,2,6,1,3,5,7))) && !balanced(tree((1..8).toList())))}
 case("invert twice restores order"){val r=tree(listOf(4,2,6,1));val before=preorder(r);invert(r);check(!valid(r));invert(r);check(preorder(r)==before)}
 case("wrapper replaces root"){val t=BST();t.insert(2);t.insert(3);t.delete(2);check(t.contains(3) && !t.contains(2) && t.root?.value==3)}
 case("node identity differs from payload"){check(Node(1)!==Node(1))}
 case("dropping result does not remove aliases"){val alias=Node(1,Node(2));fun drop(n:Node?):Node?{check(n===alias);return null};check(drop(alias)==null && alias.left?.value==2)}
 println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
