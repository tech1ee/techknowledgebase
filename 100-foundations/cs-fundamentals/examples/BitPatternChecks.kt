package bitpatterns
import java.math.BigInteger
private fun rejects(body:()->Unit):Boolean=try {body();false}catch(_:IllegalArgumentException){true}
fun main() {
    val names=mutableListOf<String>()
    fun verify(name:String,value:Boolean){check(value){name};names.add(name)}
    verify("truth table example",(5 and 3)==1&&(5 or 3)==7&&(5 xor 3)==6)
    verify("arithmetic negative shift floors",(-3 shr 1)==-2&&-3/2==-1)
    verify("logical negative shift",(-8 ushr 1)==2147483644)
    verify("raw Int distance masking",(1 shl 32)==1&&(1 shl -1)==Int.MIN_VALUE)
    verify("raw Long distance masking",(1L shl 64)==1L&&(1L shl 32)==4294967296L)
    verify("full mask expression counterexample",((1 shl 32)-1)==0&&(1 shl 31)==Int.MIN_VALUE)
    verify("full width safe mask",BitOps.fullMask(32)==-1&&BitOps.logicalRight(-1,32)==0)
    verify("empty low mask",BitOps.fullMask(0)==0&&BitOps.fullMask(5)==31)
    verify("positive power domain",BitOps.isPowerOfTwo(1)&&BitOps.isPowerOfTwo(1024)&&!BitOps.isPowerOfTwo(0)&&!BitOps.isPowerOfTwo(Int.MIN_VALUE))
    verify("negative even",BitOps.isEven(-8)&&!BitOps.isEven(-3))
    verify("sign only lowest mask",BitOps.lowestSetBit(Int.MIN_VALUE)==Int.MIN_VALUE)
    verify("clear sign only",BitOps.clearLowestSetBit(Int.MIN_VALUE)==0)
    verify("negative population",BitOps.countSetBits(-1)==32&&BitOps.countSetBits(Int.MIN_VALUE)==1)
    verify("position and shift domain",rejects{BitOps.getBit(1,32)}&&rejects{BitOps.toggleBit(1,-1)}&&rejects{BitOps.logicalRight(1,33)})
    verify("read sign bit",BitOps.getBit(Int.MIN_VALUE,31)==1)
    verify("toggle involution",BitOps.toggleBit(BitOps.toggleBit(17,31),31)==17)
    var fields=true
    for(n in 0 until 256)for(p in 0 until 8){val unit=1 shl p;val old=(n/unit)%2
        if(BitOps.getBit(n,p)!=old||BitOps.setBit(n,p)!=n+(1-old)*unit||BitOps.clearBit(n,p)!=n-old*unit||BitOps.toggleBit(n,p)!=n+(1-2*old)*unit||BitOps.countSetBits(n)!=Integer.bitCount(n))fields=false}
    verify("all byte fields and populations",fields)
    verify("Kotlin infix before equality",6 and 1==0)
    verify("pair singleton",singleNumber(intArrayOf(2,3,2,4,4))==3)
    verify("signed pair singleton",singleNumber(intArrayOf(-1,Int.MIN_VALUE,-1))==Int.MIN_VALUE)
    verify("empty singleton rejected",rejects{singleNumber(intArrayOf())})
    verify("correct modulo three trace result",singleNumber2(intArrayOf(2,2,3,2))==3)
    verify("negative triple singleton",singleNumber2(intArrayOf(-1,-1,Int.MIN_VALUE,-1))==Int.MIN_VALUE)
    verify("two singletons",singleNumber3(intArrayOf(1,2,1,3,2,5)).contentEquals(intArrayOf(3,5)))
    verify("sign only split nonzero",singleNumber3(intArrayOf(Int.MIN_VALUE,0,7,7)).contentEquals(intArrayOf(Int.MIN_VALUE,0)))
    verify("zero distinguishing xor rejected",rejects{singleNumber3(intArrayOf(1,1))})
    var choices=true
    for(n in 0..7){val values=IntArray(n){it};val result=subsets(values,1 shl n)
        if(result.size!=1 shl n||result.toSet().size!=result.size)choices=false
        for((mask,group)in result.withIndex())if(group.sumOf{1 shl it}!=mask)choices=false}
    verify("all indexed subsets",choices)
    verify("empty and duplicate indexed subsets",subsets(intArrayOf(),1)==listOf(emptyList<Int>())&&subsets(intArrayOf(5,5),4)==listOf(emptyList(),listOf(5),listOf(5),listOf(5,5)))
    verify("subset count before raw shift",rejects{subsets(IntArray(31),Int.MAX_VALUE)}&&rejects{subsets(intArrayOf(1,2),3)})
    fun matrix(rows:List<List<Int?>>)=rows.map{row->row.map{it?.let{v->BigInteger.valueOf(v.toLong())}}}
    val rows=matrix(listOf(listOf(0,10,15,20),listOf(10,0,35,25),listOf(15,35,0,30),listOf(20,25,30,0)))
    val tour=travellingSalesman(rows,64)!!
    verify("TSP optimum and edge certificate",tour.cost==BigInteger.valueOf(80)&&tour.vertices.first()==0&&tour.vertices.last()==0&&tour.vertices.dropLast(1).toSet()==setOf(0,1,2,3)&&tour.vertices.zipWithNext().fold(BigInteger.ZERO){sum,(a,b)->sum+rows[a][b]!!}==tour.cost)
    verify("missing closing edge",travellingSalesman(matrix(listOf(listOf(0,1),listOf(null,0))),8)==null)
    verify("empty and stay put tours",travellingSalesman(emptyList(),0)==Tour(BigInteger.ZERO,emptyList())&&travellingSalesman(listOf(listOf(null)),0)==Tour(BigInteger.ZERO,listOf(0)))
    val huge=BigInteger.TEN.pow(100)
    verify("exact large tour cost",travellingSalesman(listOf(listOf(BigInteger.ZERO,huge),listOf(huge,BigInteger.ZERO)),8)!!.cost==huge*BigInteger.TWO)
    verify("signed asymmetric tour",travellingSalesman(matrix(listOf(listOf(0,-3),listOf(1,0))),8)!!.cost==BigInteger.valueOf(-2))
    verify("TSP shape and logical state budget",rejects{travellingSalesman(rows,63)}&&rejects{travellingSalesman(listOf(emptyList()),0)}&&rejects{travellingSalesman(List(40){List(40){BigInteger.ZERO}},10)})
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
