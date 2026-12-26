package walkthroughstudy

import java.math.BigInteger
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.PI
import stringpatternstudy.PrefixHashes
import stringstudy.zSearch
import dpostudy.MonotoneHull
import dpostudy.zeta
import numberstudy.crt
import flowstudy.FlowNetwork
import flowstudy.Edge
import flowstudy.verify
import geometrystudy.GPoint
import geometrystudy.hull
import geometrystudy.twiceArea

fun main() {
    val names = mutableListOf<String>()
    fun test(name: String, pass: Boolean) { check(pass) { name }; names.add(name) }
    fun big(n: Long) = BigInteger.valueOf(n)
    fun rejects(f: () -> Unit): Boolean = try { f(); false } catch (_: IllegalArgumentException) { true }
    fun close(a: Array<Complex>,b: Array<Complex>) = a.size == b.size && a.indices.all { abs(a[it].real-b[it].real)<1e-7 && abs(a[it].imaginary-b[it].imaginary)<1e-7 }
    test("matrix representable optimum", matrixChain(intArrayOf(2000,2000,2000,1)) == big(8_000_000))
    test("matrix beyond Long", matrixChain(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE,Int.MAX_VALUE)) == big(Int.MAX_VALUE.toLong()).pow(3))
    test("matrix empty and domain", matrixChain(intArrayOf()) == BigInteger.ZERO && rejects { matrixChain(intArrayOf(0,1)) })
    test("palindrome cuts and empty", minCuts("aab") == 1 && minCuts("") == 0 && minCuts("abba") == 0)
    test("tour no numeric sentinel", tsp(arrayOf(intArrayOf(0,600_000_000),intArrayOf(600_000_000,0))) == 1_200_000_000L)
    test("tour signed costs and singleton", tsp(arrayOf(intArrayOf(0,-3),intArrayOf(-2,0))) == -5L && tsp(arrayOf(intArrayOf(7))) == 0L)
    test("tour allocation guard", rejects { tsp(arrayOf(intArrayOf(0,1),intArrayOf(1,0)),7) } && rejects { tsp(arrayOf(intArrayOf(0,1))) })
    val edges = listOf(0 to 1,0 to 2,1 to 3)
    test("weighted tree states", independentTreeSum(longArrayOf(10,5,6,3),edges) == big(13) && independentTreeSum(longArrayOf(-2,-3),listOf(0 to 1)) == BigInteger.ZERO)
    test("weighted tree wide sum", independentTreeSum(longArrayOf(Long.MAX_VALUE,-1,Long.MAX_VALUE),listOf(0 to 1,1 to 2)) == big(Long.MAX_VALUE)*big(2))
    test("tree diameter empty and edge count", treeDiameter(0,emptyList()) == 0 && treeDiameter(4,edges) == 3)
    test("tree precondition guard", rejects { HeavyLight(longArrayOf(1,2,3),listOf(0 to 1,0 to 1)) } && rejects { CentroidIndex(4,listOf(0 to 1,1 to 2,2 to 0)) })
    val a = Array(8) { Complex((it*3-7).toDouble(),(it%3).toDouble()) }
    val direct = Array(8) { k -> a.indices.fold(Complex(0.0)) { sum,j -> val angle=2*PI*k*j/8; sum+a[j]*Complex(cos(angle),sin(angle)) } }
    test("FFT independent complex DFT", close(fft(a),direct))
    test("FFT inverse normalizes once", close(fft(fft(a),true),a))
    test("canonical convolution", convolutionReal(doubleArrayOf(1.0,2.0,3.0),doubleArrayOf(4.0,5.0)).zip(listOf(4.0,13.0,22.0,15.0)).all { (x,y) -> abs(x-y)<1e-8 })
    test("signed coefficient rounding regression", convolutionReal(doubleArrayOf(-2.0),doubleArrayOf(1.0)).single() == -2.0)
    test("FFT ownership and guards", fft(emptyArray()).isEmpty() && rejects { fft(Array(3) { Complex(1.0) }) } && rejects { fft(arrayOf(Complex(Double.NaN))) })
    val values = longArrayOf(Long.MIN_VALUE,3,Long.MAX_VALUE,-7)
    test("NTT roundtrip canonicalizes Long endpoints", ntt(ntt(values),true).toList() == values.map { Math.floorMod(it,NTT_MOD) })
    test("NTT modular signed convolution", convolutionMod(longArrayOf(-2,3),longArrayOf(4,-1)).toList() == listOf(NTT_MOD-8,14L,NTT_MOD-3))
    test("NTT field versus integers", convolutionMod(longArrayOf(NTT_MOD-1),longArrayOf(2)).single() == NTT_MOD-2)
    test("NTT guards and ownership", rejects { ntt(longArrayOf(1,2,3)) } && ntt(LongArray(0)).isEmpty() && values[0] == Long.MIN_VALUE)
    val h = HeavyLight(longArrayOf(10,20,30,40,50,60),listOf(0 to 1,0 to 2,1 to 3,1 to 4,2 to 5))
    test("HLD inclusive vertex path", h.pathSum(3,5) == big(160) && h.pathSum(1,1) == big(20))
    h.set(1,-20)
    test("HLD update and symmetry", h.pathSum(5,3) == big(120) && h.pathSum(3,5) == big(120))
    val positions=h.positions;positions[0] = -1
    test("HLD ownership and invalid update", h.positions[0] >= 0 && rejects { h.set(6,99) } && h.pathSum(3,5) == big(120))
    val c = CentroidIndex(7,(1..6).map { it-1 to it })
    test("centroid balance certificate", c.balanceCertificates.all { (n,part) -> 2*part<=n })
    test("centroid empty active set", c.nearest(0) == null)
    c.activate(6);c.activate(6)
    test("centroid nearest distinct stream state", c.nearest(0) == 6 && c.nearest(6) == 0)
    test("centroid exact-distance pair count", (0..7).all { k -> c.countPairs(k) == if (k==0) 0L else maxOf(0,7-k).toLong() })
    val n=6000;val chain=(1 until n).map { it-1 to it };val longH=HeavyLight(LongArray(n) { 1 },chain);val longC=CentroidIndex(n,chain);longC.activate(n-1)
    test("iterative component and chain traversals", longH.pathSum(0,n-1)==big(n.toLong()) && longC.nearest(0)==n-1 && treeDiameter(n,chain)==n-1)
    val hashes=PrefixHashes("zaagjrburjefckql")
    test("shared matching exactness", hashes.substringHash(0,8)==hashes.substringHash(8,16) && !hashes.equalRanges(0,8,8,16) && zSearch("a$","a")==listOf(0))
    val hull=MonotoneHull();hull.add(big(2),big(5));hull.add(big(2),big(1));hull.add(big(1),big(4))
    test("shared exact optimization and CRT", hull.query(big(0))==big(1) && zeta(listOf(big(1),big(2),big(3),big(4)))==listOf(big(1),big(3),big(4),big(10)) && crt(listOf(big(2) to big(4),big(6) to big(8)))!!.residue==big(6))
    val network=FlowNetwork(4,listOf(Edge(0,1,big(10)),Edge(0,2,big(5)),Edge(1,3,big(10)),Edge(2,3,big(10))));val flow=network.solve(0,3)
    test("shared flow certificate", flow.value==big(15) && verify(network,0,3,flow) && network.solve(0,3).value==flow.value)
    val polygon=hull(listOf(GPoint(0,0),GPoint(4,0),GPoint(2,3)))
    val hit=segmentIntersection(GPoint(0,0),GPoint(1,1),GPoint(0,1),GPoint(1,0))
    test("exact geometry composition and rational crossing", twiceArea(polygon).signum()>0 && locateWalk(polygon,GPoint(2,1))==Location.INSIDE && locateWalk(polygon,GPoint(0,0))==Location.BOUNDARY && hit.points.single()==RationalPoint(big(1),big(1),big(2)))
    test("collinear overlap and degenerate point", segmentIntersection(GPoint(0,0),GPoint(3,0),GPoint(1,0),GPoint(4,0)).kind=="overlap" && segmentIntersection(GPoint(1,0),GPoint(1,0),GPoint(0,0),GPoint(3,0)).kind=="point")
    test("line versus segment domain", rejects { lineIntersection(GPoint(0,0),GPoint(0,0),GPoint(0,1),GPoint(1,1)) } && lineIntersection(GPoint(0,0),GPoint(1,0),GPoint(2,-1),GPoint(2,1))==RationalPoint(big(2),big(0),big(1)) && segmentIntersection(GPoint(0,0),GPoint(1,0),GPoint(2,-1),GPoint(2,1)).kind=="empty" && locateWalk(polygon.reversed(),GPoint(2,1))==Location.INSIDE)
    test("rational reconstruction preserves invariant", rejects { RationalPoint(big(0),big(0),big(0)) } && rejects { RationalPoint(big(1),big(1),big(2)).copy(denominator=BigInteger.ZERO) })
    check(names.size==35 && names.toSet().size==35)
    println("{\"named_Kotlin_conditions\":35,\"names\":["+names.joinToString(",") { "\"$it\"" }+"]}")
}
