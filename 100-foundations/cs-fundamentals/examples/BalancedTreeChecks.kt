package balancedtrees
fun main(){
 val names=mutableListOf<String>();fun case(name:String,body:()->Unit){check(name !in names);body();names.add(name)}
 for((label,keys)in listOf("LL" to listOf(30,20,10),"RR" to listOf(10,20,30),"LR" to listOf(30,10,20),"RL" to listOf(10,30,20))){
  case("AVL $label insertion"){val t=AVLTree();for(k in keys){t.insert(k);t.validate()};check(t.root?.key==20 && t.values()==listOf(10,20,30))}
 }
 case("AVL middle subtree preserved"){val t=AVLTree();for(k in listOf(50,30,70,20,40,10)){t.insert(k);t.validate()};check(t.values()==listOf(10,20,30,40,50,70))}
 case("AVL sorted workload stays short"){val t=AVLTree();repeat(2000){t.insert(it)};check(t.validate()<=16 && t.values()==(0 until 2000).toList())}
 case("AVL deletion child balance zero"){val t=AVLTree();for(k in listOf(4,2,5,1,3))t.insert(k);t.delete(5);t.validate();check(t.root?.key==2 && t.values()==listOf(1,2,3,4))}
 case("AVL deletion root and one child"){val t=AVLTree();t.insert(2);t.insert(3);t.delete(2);check(t.root?.key==3);t.validate();t.delete(3);check(t.root==null && t.validate()==0)}
 case("AVL two-child deletion"){val t=AVLTree();for(k in listOf(5,2,8,6,7,9))t.insert(k);t.delete(5);t.validate();check(t.values()==listOf(2,6,7,8,9))}
 case("AVL repeated deletion path repairs"){val t=AVLTree();repeat(200){t.insert(it)};for(k in 0 until 200){t.delete(k);t.validate();check(t.values()==(k+1 until 200).toList())}}
 case("AVL duplicate and absent policies"){val t=AVLTree();t.insert(1);t.insert(1);t.delete(9);check(t.values()==listOf(1));t.validate()}
 case("AVL extreme integer keys"){val t=AVLTree();for(k in listOf(0,Int.MIN_VALUE,Int.MAX_VALUE))t.insert(k);t.validate();check(t.values()==listOf(Int.MIN_VALUE,0,Int.MAX_VALUE))}
 case("AVL bounded set-operation oracle"){
  repeat(7776){c0->var c=c0;val t=AVLTree();val e=sortedSetOf<Int>();repeat(5){val op=c%6;val k=op%3-1;c/=6;if(op<3){t.insert(k);e.add(k)}else{t.delete(k);e.remove(k)};t.validate();check(t.values()==e.toList())}}
 }
 case("AVL validator rejects stale height"){val t=AVLTree();t.insert(1);checkNotNull(t.root).height=9;check(runCatching{t.validate()}.isFailure)}
 case("RB empty and black root"){val t=RedBlackTree();check(t.validate()==0);t.insert(1);check(t.root?.color==RedBlackTree.Color.BLACK && t.validate()==1)}
 for((label,keys)in listOf("outer-left" to listOf(30,20,10),"outer-right" to listOf(10,20,30),"inner-left" to listOf(30,10,20),"inner-right" to listOf(10,30,20))){
  case("RB $label repair"){val t=RedBlackTree();for(k in keys){t.insert(k);t.validate()};check(t.root?.key==20 && t.values()==listOf(10,20,30))}
 }
 case("RB red-uncle recoloring trace"){val t=RedBlackTree();for(k in listOf(10,20,30,15,25)){t.insert(k);t.validate()};check(t.root?.key==20 && t.values()==listOf(10,15,20,25,30))}
 case("RB duplicate ignored"){val t=RedBlackTree();repeat(20){t.insert(1)};check(t.values()==listOf(1));t.validate()}
 case("RB all small insertion permutations"){
  fun visit(prefix:List<Int>,rest:List<Int>){if(rest.isEmpty()){val t=RedBlackTree();for(k in prefix){t.insert(k);t.validate()};check(t.values()==(0..5).toList());return};for(k in rest)visit(prefix+k,rest-k)}
  visit(emptyList(),(0..5).toList())
 }
 case("RB sorted and reverse input"){
  for(keys in listOf((0 until 2000).toList(),(1999 downTo 0).toList())){val t=RedBlackTree();for(k in keys)t.insert(k);t.validate();check(t.values()==(0 until 2000).toList())}
 }
 case("RB extreme integer keys"){val t=RedBlackTree();for(k in listOf(0,Int.MIN_VALUE,Int.MAX_VALUE))t.insert(k);t.validate();check(t.values()==listOf(Int.MIN_VALUE,0,Int.MAX_VALUE))}
 case("RB validator rejects parent-link corruption"){val t=RedBlackTree();for(k in listOf(2,1,3))t.insert(k);checkNotNull(t.root?.left).parent=null;check(runCatching{t.validate()}.isFailure)}
 case("RB validator rejects red root"){val t=RedBlackTree();t.insert(1);checkNotNull(t.root).color=RedBlackTree.Color.RED;check(runCatching{t.validate()}.isFailure)}
 println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
