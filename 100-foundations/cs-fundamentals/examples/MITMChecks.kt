package mitmpatterns
import java.math.BigInteger
private fun ints(vararg xs:Long)=xs.map{BigInteger.valueOf(it)}
private fun rejects(body:()->Unit):Boolean=try{body();false}catch(_:IllegalArgumentException){true}
private fun certified(values:List<BigInteger>,s:Subset):Boolean = s.indices==s.indices.distinct().sorted()&&s.indices.all{it in values.indices}&&s.indices.fold(BigInteger.ZERO){sum,i->sum+values[i]}==s.total
fun main() {
    val names=mutableListOf<String>()
    fun verify(name:String,value:Boolean){check(value){name};names.add(name)}
    val example=ints(5,8,3,1,7,2);val closest=minAbsDifference(example,BigInteger.valueOf(15),16)
    verify("original closest objective",closest.difference==BigInteger.ZERO)
    verify("original closest witness",certified(example,closest.subset)&&closest.subset.indices==listOf(0,3,4,5))
    verify("ceiling neighbor",minAbsDifference(ints(4),BigInteger.valueOf(3),3).subset.total==BigInteger.valueOf(4))
    verify("floor neighbor",minAbsDifference(ints(4),BigInteger.ONE,3).subset.total==BigInteger.ZERO)
    verify("empty closest",minAbsDifference(emptyList(),BigInteger.valueOf(-7),2)==Closest(BigInteger.valueOf(7),Subset(BigInteger.ZERO,emptyList())))
    val huge=BigInteger.TEN.pow(100)
    verify("difference not narrowed",minAbsDifference(emptyList(),huge,2).difference==huge)
    verify("signed exact sums",minAbsDifference(listOf(-huge,huge+BigInteger.valueOf(3)),BigInteger.TWO,4).difference==BigInteger.ONE)
    verify("negative compensation",maxSubsetSum(ints(8,-5),BigInteger.valueOf(4),4)!!.total==BigInteger.valueOf(3))
    verify("negative feasible optimum",maxSubsetSum(ints(-5,-2),BigInteger.valueOf(-3),4)!!.total==BigInteger.valueOf(-5))
    verify("infeasible is absent",maxSubsetSum(ints(1,2),BigInteger.valueOf(-1),4)==null)
    verify("empty infeasible",maxSubsetSum(emptyList(),BigInteger.valueOf(-1),2)==null)
    verify("empty feasible",maxSubsetSum(emptyList(),BigInteger.ZERO,2)==Subset(BigInteger.ZERO,emptyList()))
    val original=ints(1,3,5,7,2,4);val best=maxSubsetSum(original,BigInteger.valueOf(12),16)!!
    verify("original maximum witness",best.total==BigInteger.valueOf(12)&&certified(original,best))
    verify("exact zero identity",exactSubset(emptyList(),BigInteger.ZERO,2)==Subset(BigInteger.ZERO,emptyList()))
    verify("exact missing",exactSubset(ints(2,4),BigInteger.valueOf(3),4)==null)
    verify("duplicate sum provenance",certified(ints(0,0,0),exactSubset(ints(0,0,0),BigInteger.ZERO,6)!!))
    verify("equal original",canPartition(ints(1,5,11,5),8))
    verify("odd total impossible",!canPartition(ints(-1,0),4))
    verify("signed equal total",canPartition(ints(-5,-1,-3,-3),8))
    verify("empty equal groups",canPartition(emptyList(),2))
    verify("zero and huge equal groups",canPartition(ints(0),3)&&canPartition(listOf(huge,huge),4))
    verify("both half budgets",rejects{minAbsDifference(ints(1,2,3,4),BigInteger.ZERO,7)}&&rejects{maxSubsetSum(emptyList(),BigInteger.ZERO,1)})
    verify("index limit before shifted count",rejects{minAbsDifference(List(62){BigInteger.ZERO},BigInteger.ZERO,Long.MAX_VALUE)})
    val mutable=ints(3,1,-2,4).toMutableList();val before=mutable.toList();minAbsDifference(mutable,BigInteger.ZERO,8)
    verify("caller input unchanged",mutable==before)
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
