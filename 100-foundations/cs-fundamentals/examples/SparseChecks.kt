package sparses
import java.math.BigInteger
private fun refuse(body: () -> Unit) { try { body() } catch (_: IllegalArgumentException) { return }; error("Expected refusal") }
fun main() {
 val names=mutableListOf<String>()
 fun test(name: String, body: () -> Unit) { body(); check(name !in names); names.add(name) }
 test("minimum all intervals") { val a=listOf(3,1,4,1,5,9,2,6);val t=SparseTable(a,::minOf); for(l in a.indices)for(r in l+1..a.size)check(t.overlap(l,r)==a.subList(l,r).min()) }
 test("maximum and signed extremes") { val a=listOf(Int.MIN_VALUE,0,Int.MAX_VALUE);val t=SparseTable(a,::maxOf);check(t.overlap(0,3)==Int.MAX_VALUE);check(t.overlap(0,1)==Int.MIN_VALUE) }
 test("trimmed storage count") { val t=SparseTable((0 until 19).toList(),::minOf);check(t.storedCells()==19L+18+16+12+4) }
 test("copied source snapshot") { val a=mutableListOf(3,1,4);val t=SparseTable(a,::minOf);val d=DisjointSparseTable(a,::minOf);a[1]=100;check(t.overlap(0,3)==1 && d.query(0,3)==1) }
 test("empty and invalid endpoints") { for(a in listOf(emptyList(),listOf(1,2))){val t=SparseTable(a,::minOf);val d=DisjointSparseTable(a,::minOf);refuse{t.overlap(0,0)};refuse{d.query(0,a.size+1)};refuse{t.ordered(-1,1)}} }
 test("ordered exact BigInteger sums") { val a=listOf(BigInteger.TEN.pow(80),BigInteger.valueOf(-3),BigInteger.TEN.pow(80));val t=SparseTable(a){x,y->x+y};check(t.ordered(0,3)==BigInteger.TEN.pow(80)*BigInteger.TWO-BigInteger.valueOf(3)) }
 test("overlap duplicates sum and XOR") { check(SparseTable(listOf(1,2,3)){a,b->a+b}.overlap(0,3)==8);check(SparseTable(listOf(1,2,3)){a,b->a xor b}.overlap(0,3)==2) }
 test("idempotent nonassociative counterexample") { val t=SparseTable(listOf(0.0,0.0,8.0)){a,b->(a+b)/2};check(t.overlap(0,3)==2.0);check((0.0+8.0)/2==4.0) }
 test("noncommutative idempotent projections") { check(SparseTable(listOf("a","b","c")){a,_->a}.overlap(0,3)=="a");check(SparseTable(listOf("a","b","c")){_,b->b}.overlap(0,3)=="c") }
 test("nullable summaries without unsafe casts") { check(SparseTable<String?>(listOf(null,null)){a,_->a}.overlap(0,2)==null);check(DisjointSparseTable<String?>(listOf(null,null)){a,_->a}.query(0,2)==null) }
 test("signed GCD magnitude includes Int minimum") { val a=listOf(Int.MIN_VALUE,0,-12).map{BigInteger.valueOf(it.toLong()).abs()};val t=SparseTable(a){x,y->x.gcd(y)};check(t.overlap(0,1)==BigInteger.ONE.shiftLeft(31));check(t.overlap(0,3)==BigInteger.valueOf(4)) }
 test("ordered and disjoint string all intervals") { for(n in 1..40){val a=List(n){"$it,"};val t=SparseTable(a){x,y->x+y};val d=DisjointSparseTable(a){x,y->x+y};for(l in 0 until n)for(r in l+1..n){val expected=a.subList(l,r).joinToString("");check(t.ordered(l,r)==expected);check(d.query(l,r)==expected)}} }
 test("disjoint Long sums every interval") { for(n in 1..40){val a=List(n){it.toLong()*it-7};val d=DisjointSparseTable(a){x,y->x+y};for(l in 0 until n)for(r in l+1..n)check(d.query(l,r)==a.subList(l,r).sum())} }
 test("logarithm and singleton boundaries") { for(n in listOf(1,2,3,4,7,8,9,16,17,31,32,33)){val t=DisjointSparseTable((0 until n).toList(),::maxOf);check(t.query(0,n)==n-1);check(t.query(n-1,n)==n-1)} }
 test("2D every rectangle independent minimum") { val a=arrayOf(intArrayOf(8,3,-1,7),intArrayOf(2,9,6,0),intArrayOf(4,5,-2,1));val t=Min2D(a);for(top in 0..2)for(bottom in top+1..3)for(left in 0..3)for(right in left+1..4){var v=Int.MAX_VALUE;for(i in top until bottom)for(j in left until right)v=minOf(v,a[i][j]);check(t.query(top,left,bottom,right)==v)} }
 test("2D snapshot and invalid shapes") { val a=arrayOf(intArrayOf(1,2));val t=Min2D(a);a[0][0]=9;check(t.query(0,0,1,2)==1);refuse{Min2D(arrayOf(intArrayOf(1),intArrayOf()))};refuse{Min2D(emptyArray()).query(0,0,1,1)} }
 test("LCA ancestor oracle on 120 rooted trees") { var count=0;fun visit(par:MutableList<Int>){if(par.size==6){val t=LCA(par.toIntArray());check(t.eulerLength()==11);for(u in par.indices)for(v in par.indices){val ancestors=mutableSetOf<Int>();var a=u;while(a!=-1){ancestors.add(a);a=par[a]};var b=v;while(b !in ancestors)b=par[b];check(t.query(u,v)==b)};count++;return};for(p in par.indices){par.add(p);visit(par);par.removeAt(par.lastIndex)}};visit(mutableListOf(-1));check(count==120) }
 test("LCA long chain avoids recursion") { val par=IntArray(20000){it-1};val t=LCA(par);check(t.query(19999,1234)==1234);check(t.eulerLength()==39999) }
 test("LCA invalid parents vertex and alternate root") { for(p in listOf(intArrayOf(),intArrayOf(-1,-1),intArrayOf(-1,2,1),intArrayOf(-1,1),intArrayOf(-1,9)))refuse{LCA(p)};check(LCA(intArrayOf(1,-1,1)).query(0,2)==1);check(LCA(intArrayOf(-1)).query(0,0)==0);refuse{LCA(intArrayOf(-1)).query(-1,0)} }
 test("sliding maximum all widths") { val a=intArrayOf(1,3,-1,-3,5,3,6,7);for(k in 1..a.size)check(slidingMax(a,k).contentEquals(IntArray(a.size-k+1){a.sliceArray(it until it+k).max()}));refuse{slidingMax(a,0)};refuse{slidingMax(intArrayOf(),1)} }
 println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
