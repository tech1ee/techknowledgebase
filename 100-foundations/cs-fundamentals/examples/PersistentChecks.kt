package persistents
import java.math.BigInteger
private fun refuse(body:()->Unit){try{body()}catch(_:IllegalArgumentException){return};error("Expected refusal")}
private fun ids(n:PersistentTree.Node<BigInteger>?):Set<PersistentTree.Node<BigInteger>> = if(n==null)emptySet()else setOf(n)+ids(n.left)+ids(n.right)
fun main(){
 val names=mutableListOf<String>();fun test(name:String,body:()->Unit){body();check(name !in names);names.add(name)}
 fun tree(a:List<Int>)=PersistentTree(a.map{BigInteger.valueOf(it.toLong())},BigInteger.ZERO){x,y->x+y}
 test("branch versions preserve all prior ranges"){for(x in 0..5)for(y in 0..5)for(z in 0..5){val t=tree(listOf(1,2,3));val copies=mutableListOf(listOf(1,2,3));for((step,action)in listOf(x,y,z).withIndex()){val base=action%copies.size;val i=(action/2)%3;val value=step*5-action;val v=t.set(base,i,BigInteger.valueOf(value.toLong()));val a=copies[base].toMutableList();a[i]=value;copies.add(a);check(v==copies.lastIndex);for(version in copies.indices)for(l in 0..3)for(r in l..3)check(t.fold(version,l,r)==BigInteger.valueOf(copies[version].subList(l,r).sum().toLong()))}}}
 test("identity sharing and exact four-node path"){val t=tree((1..8).toList());val a=t.root(0)!!;val v=t.set(0,2,BigInteger.valueOf(99));val b=t.root(v)!!;check(a.right===b.right && a.left!!.left===b.left!!.left && a.left.right!!.right===b.left.right!!.right);check((ids(b)-ids(a)).size==4);check(ids(a).intersect(ids(b)).size==11)}
 test("empty structure and empty ranges"){val t=tree(emptyList());check(t.fold(0,0,0)==BigInteger.ZERO && t.toList(0).isEmpty());refuse{t.set(0,0,BigInteger.ONE)}}
 test("invalid version and point do not append"){val t=tree(listOf(1,2));refuse{t.set(-1,0,BigInteger.ONE)};refuse{t.set(0,2,BigInteger.ONE)};refuse{t.fold(0,1,0)};check(t.versionsCreated()==1)}
 test("release does not corrupt a live shared branch"){val t=tree(listOf(1,2,3,4));val v=t.set(0,0,BigInteger.TEN);t.release(0);check(t.fold(v,0,4)==BigInteger.valueOf(19));refuse{t.fold(0,0,4)};refuse{t.release(0)}}
 test("released empty root differs from live empty"){val t=tree(emptyList());check(t.toList(0).isEmpty());t.release(0);refuse{t.toList(0)}}
 test("outer source copied"){val a=mutableListOf(1,2,3);val t=tree(a);a[0]=100;check(t.get(0,0)==BigInteger.ONE)}
 test("nullable leaves remain legitimate payloads"){val t=PersistentTree<String?>(listOf(null,"x"),null){a,b->a?:b};val v=t.set(0,1,null);check(t.get(0,0)==null && t.toList(v)==listOf(null,null))}
 test("ordered fold preserves concatenation"){val t=PersistentTree("abcdef".map{it.toString()},""){a,b->a+b};val v=t.set(0,2,"X");check(t.fold(0,1,5)=="bcde" && t.fold(v,1,5)=="bXde")}
 test("exact BigInteger point and aggregate values"){val huge=BigInteger.TEN.pow(100);val t=PersistentTree(List(3){huge},BigInteger.ZERO){a,b->a+b};val v=t.set(0,1,-huge*BigInteger.TEN);check(t.fold(v,0,3)==-huge*BigInteger.valueOf(8))}
 test("noop is a distinct registered version"){val t=tree(listOf(1));val v=t.set(0,0,BigInteger.ONE);check(v==1 && t.root(0)!==t.root(v))}
 test("undo redo and branch cursor regression"){val u=UndoArray(listOf(0,0));u.set(0,1);u.set(1,2);check(u.undo());u.set(1,9);check(u.values()==listOf(1,9) && !u.redo());check(u.undo() && u.values()==listOf(1,0));check(u.undo() && u.values()==listOf(0,0));check(u.redo() && u.values()==listOf(1,0))}
 test("all 243 five-action undo histories"){for(code in 0 until 243){var number=code;val u=UndoArray(listOf(0));val history=mutableListOf(listOf(0));var cursor=0;for(step in 0 until 5){when(number%3){0->{u.set(0,step+1);history.subList(cursor+1,history.size).clear();history.add(listOf(step+1));cursor++};1->{check(u.undo()==(cursor>0));cursor=maxOf(0,cursor-1)};else->{check(u.redo()==(cursor+1<history.size));cursor=minOf(cursor+1,history.lastIndex)}};number/=3;check(u.values()==history[cursor])}}}
 test("invalid undo edit preserves redo branch"){val u=UndoArray(listOf(0));u.set(0,1);u.undo();refuse{u.set(1,2)};check(u.redo() && u.values()==listOf(1))}
 test("prefix kth every rank on243 arrays"){for(code in 0 until 243){var number=code;val a=IntArray(5){val v=number%3-1;number/=3;v};val t=KthSmallest(a);for(l in a.indices)for(r in l+1..a.size){val s=a.sliceArray(l until r).sorted();for(k in s.indices)check(t.query(l,r,k+1)==s[k])}}}
 test("kth duplicates extrema and invalid ranks"){val t=KthSmallest(intArrayOf(Int.MIN_VALUE,Int.MAX_VALUE,Int.MIN_VALUE));check(t.query(0,3,2)==Int.MIN_VALUE);refuse{t.query(0,3,0)};refuse{t.query(0,3,4)};refuse{KthSmallest(intArrayOf()).query(0,0,1)}}
 test("2D every rectangle direct oracle"){val a=Array(3){i->LongArray(3){j->(i*3+j+1).toLong()}};val t=Persistent2DSum(a);for(top in 0..3)for(bottom in top..3)for(left in 0..3)for(right in left..3){var expected=0L;for(i in top until bottom)for(j in left until right)expected+=a[i][j];check(t.query(top,left,bottom,right)==BigInteger.valueOf(expected))}}
 test("2D Long extrema are widened before accumulation"){val a=arrayOf(longArrayOf(Long.MAX_VALUE,Long.MAX_VALUE),longArrayOf(Long.MIN_VALUE,1));val t=Persistent2DSum(a);a[0][0]=0;check(t.query(0,0,2,2)==BigInteger.valueOf(Long.MAX_VALUE))}
 test("2D empty dimensions ragged and invalid rectangles"){check(Persistent2DSum(emptyArray()).query(0,0,0,0)==BigInteger.ZERO);check(Persistent2DSum(arrayOf(longArrayOf())).query(0,0,1,0)==BigInteger.ZERO);refuse{Persistent2DSum(arrayOf(longArrayOf(1),longArrayOf()))};refuse{Persistent2DSum(arrayOf(longArrayOf(1))).query(0,0,2,1)}}
 test("shallow mutable payload remains caller responsibility"){val payload=mutableListOf<Int>();val t=PersistentTree(listOf(payload),emptyList<Int>()){a,b->a+b};payload.add(7);check(t.get(0,0)==listOf(7))}
 println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
