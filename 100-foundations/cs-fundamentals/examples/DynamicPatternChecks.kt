package dppstudy

import java.math.BigInteger

fun main() {
    val names=mutableListOf<String>()
    fun condition(name: String,value: Boolean) { check(value) { name };names.add(name) }
    fun b(n: Long)=BigInteger.valueOf(n)
    fun rejects(block: () -> Unit): Boolean = try { block();false } catch(_: IllegalArgumentException) { true }
    condition("five indexed choices",targetWays(List(5){1},b(3))==b(5))
    condition("zero signs double",targetWays(listOf(0,0,1),ONE_TARGET)==b(4))
    condition("empty signed assignment",targetWays(emptyList(),b(0))==b(1))
    condition("huge indexed sum",targetWays(listOf(Int.MAX_VALUE,Int.MAX_VALUE),b(0))==b(2))
    condition("partition",partitionEqual(listOf(1,5,11,5)))
    condition("empty partition",partitionEqual(emptyList()))
    condition("negative partition rejected",rejects { partitionEqual(listOf(-1)) })
    condition("two LCS layouts",lcsLength("abcde","ace")==3 && lcsTable("abcde","ace")==3)
    condition("code point LCS",lcsLength("😀","")==0 && lcsLength("😀","😀")==1)
    condition("unit edit",editDistance("horse","ros")==3 && editDistance("😀","")==1)
    condition("empty LIS",lisQuadratic(emptyList())==0 && lisIndices(emptyList()).isEmpty())
    val input=listOf(3,4,5,1,2)
    condition("actual LIS witness",lisIndices(input).map { input[it] }==listOf(3,4,5))
    condition("strict versus weak",lisIndices(listOf(2,2)).size==1 && lisIndices(listOf(2,2),true).size==2)
    condition("grid count beyond Int",uniquePaths(20,20)==BigInteger("35345263800"))
    condition("blocked grid",gridPaths(listOf(listOf(false,false),listOf(false,true)))==b(0))
    condition("empty grid",uniquePaths(0,2)==b(0) && minPath(emptyList())==null)
    condition("signed path no mutation",minPath(listOf(listOf(b(1),b(-3)),listOf(b(2),b(1))))==b(-1))
    condition("negative nonempty subarray",maxSubarray(listOf(b(-4),b(-2),b(-7)))==b(-2) && maxSubarray(emptyList())==null)
    condition("earliest code point palindrome",longestPalindrome("babad")=="bab" && longestPalindrome("😀a😀")=="😀a😀")
    condition("trie segmentation",wordBreak("leetcode",listOf("leet","code"))==listOf("leet","code") && wordBreak("x",emptyList())==null)
    condition("empty segmentation",wordBreak("",emptyList())==emptyList<String>())
    condition("empty dictionary word rejected",rejects { wordBreak("",listOf("")) })
    var valid=true
    for(n in 0..6)for(mask in 0 until (1 shl n)) {
        val values=List(n) { if(mask and (1 shl it)==0)0 else 1 }
        valid=valid && lisQuadratic(values)==lisIndices(values).size
    }
    condition("bounded LIS crosscheck",valid)
    condition("nonadjacent exact",nonadjacent(listOf(b(2),b(7),b(9),b(3),b(1)))==b(12))
    condition("unordered coin types",coinWays(listOf(1,2,5,2),5)==b(4))
    condition("full versus rolling grid",(0..6).all { h -> (0..6).all { w -> uniquePathsTable(h,w)==uniquePaths(h,w) } })
    condition("ragged grid rejected",rejects { gridPaths(listOf(listOf(false),emptyList())) })
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":[${names.joinToString(",") { "\"$it\"" }}]}")
}
private val ONE_TARGET=BigInteger.ONE
