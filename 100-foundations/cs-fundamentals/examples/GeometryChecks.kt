package geometrystudy

import java.math.BigInteger

fun main() {
    val names = mutableListOf<String>()
    fun condition(name: String, value: Boolean) { check(value) { name }; names.add(name) }
    val a=GPoint(0,0); val b=GPoint(4,0); val c=GPoint(4,2); val d=GPoint(0,2)
    condition("positive orientation",turn(a,b,c).signum()>0)
    condition("negative orientation",turn(c,b,a).signum()<0)
    condition("zero orientation",turn(a,b,GPoint(2,0))==BigInteger.ZERO)
    condition("closed endpoint",onSegment(a,b,b))
    condition("outside collinear",!onSegment(a,b,GPoint(5,0)))
    condition("point segment",onSegment(a,a,a)&&!onSegment(a,a,b))
    condition("signed closing edge",twiceArea(listOf(a,b,c,d))==BigInteger.valueOf(16))
    condition("reverse area",twiceArea(listOf(d,c,b,a))==BigInteger.valueOf(-16))
    condition("empty hull",hull(emptyList()).isEmpty())
    condition("duplicate singleton",hull(listOf(a,a))==listOf(a))
    condition("collinear extremes",hull(listOf(a,b,GPoint(2,0)))==listOf(a,b))
    condition("keep collinear",hull(listOf(a,b,GPoint(2,0)),true)==listOf(a,GPoint(2,0),b))
    condition("rectangle canonical",hull(listOf(c,a,b,d,GPoint(2,1),a))==listOf(a,b,c,d))
    val huge=BigInteger.TEN.pow(100)
    condition("beyond Long determinant",turn(a,GPoint(huge,BigInteger.ONE),GPoint(huge-BigInteger.ONE,BigInteger.ONE))==BigInteger.ONE)
    condition("squared distance",distanceSquared(a,c)==BigInteger.valueOf(20))
    val grid=(0L..2L).flatMap { x -> (0L..2L).map { y -> GPoint(x,y) } }
    var valid=true
    for (mask in 0 until (1 shl grid.size)) {
        val p=grid.filterIndexed { i,_ -> mask and (1 shl i)!=0 }
        val h=hull(p)
        if (h.size>=3) {
            valid=valid && h.indices.all { i -> turn(h[(i+h.size-1)%h.size],h[i],h[(i+1)%h.size]).signum()>0 }
            valid=valid && h.indices.all { i -> p.all { q -> turn(h[i],h[(i+1)%h.size],q).signum()>=0 } }
        }
    }
    condition("512 hull subsets",valid)
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":[${names.joinToString(",") { "\"$it\"" }}]}")
}
