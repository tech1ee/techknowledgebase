package hashtables

private data class CollisionKey(val id: Int) { override fun hashCode(): Int = 0 }
private class MutableKey(var number: Int) {
    override fun hashCode(): Int = number
    override fun equals(other: Any?): Boolean = other is MutableKey && number == other.number
}

@OptIn(kotlin.ExperimentalStdlibApi::class)
fun main() {
    val names=mutableListOf<String>()
    fun case(name:String,body:()->Unit){check(name !in names);body();names.add(name)}
    case("empty contains differs from nullable get") { val a=ChainedTable<String,Int?>(); check(a["x"]==null && !a.containsKey("x") && a.size==0) }
    case("stored null is present") { val a=ChainedTable<String,Int?>();a.put("x",null);check(a["x"]==null && a.containsKey("x") && a.size==1) }
    case("null key and value supported") { val a=ChainedTable<String?,Int?>();a.put(null,null);check(a.containsKey(null));a.remove(null);check(a.size==0 && !a.containsKey(null)) }
    case("false and zero values are not absence") { val a=ChainedTable<Int,Boolean>();a.put(0,false);check(a.containsKey(0)&&a[0]==false) }
    case("update preserves size and returns old value") { val a=ChainedTable<Int,Int>();a.put(1,10);check(a.put(1,20)==10 && a.size==1 && a[1]==20) }
    case("remove absent leaves size") { val a=ChainedTable<Int,Int>();a.put(1,1);check(a.remove(2)==null && a.size==1) }
    case("remove stored null updates membership") { val a=ChainedTable<Int,Int?>();a.put(1,null);check(a.remove(1)==null && !a.containsKey(1) && a.size==0) }
    case("all collisions remain distinct") { val a=ChainedTable<CollisionKey,Int>(4,64);repeat(30){a.put(CollisionKey(it),it)};repeat(30){check(a[CollisionKey(it)]==it)};a.validate() }
    case("collision removal preserves neighbors") { val a=ChainedTable<CollisionKey,Int>();repeat(3){a.put(CollisionKey(it),it)};check(a.remove(CollisionKey(1))==1 && a[CollisionKey(0)]==0 && a[CollisionKey(2)]==2) }
    case("negative and minimum Int hashes") { val a=ChainedTable<Int,Int>();a.put(-1,7);a.put(Int.MIN_VALUE,8);check(a[-1]==7 && a[Int.MIN_VALUE]==8);a.validate();check(Math.abs(Int.MIN_VALUE)==Int.MIN_VALUE) }
    case("resize remaps bucket but preserves full hash") { val a=ChainedTable<Int,Int>(4,8);a.put(0,0);a.put(1,1);a.put(6,6);check(a.bucketKeys()[2].contains(6));a.put(3,3);check(a.capacity==8 && a.bucketKeys()[6].contains(6) && a[6]==6 && a.resizes==1) }
    case("repeated updates do not resize") { val a=ChainedTable<Int,Int>(4,4);repeat(3){a.put(it,it)};repeat(20){a.put(1,it)};check(a.capacity==4 && a.size==3 && a.resizes==0) }
    case("bounded full insertion refused without change") { val a=ChainedTable<Int,Int>(4,4);repeat(3){a.put(it,it)};val before=a.bucketKeys();check(runCatching{a.put(9,9)}.exceptionOrNull() is IllegalStateException);check(a.size==3 && a.bucketKeys()==before && !a.containsKey(9)) }
    case("constructor invalid capacity refused") { check(runCatching{ChainedTable<Int,Int>(0)}.exceptionOrNull() is IllegalArgumentException);check(runCatching{ChainedTable<Int,Int>(3)}.exceptionOrNull() is IllegalArgumentException);check(runCatching{ChainedTable<Int,Int>(8,4)}.exceptionOrNull() is IllegalArgumentException) }
    case("bounded operation oracle against standard map") {
        for(code0 in 0 until 6561){var code=code0;val a=ChainedTable<Int,Int?>();val expected=mutableMapOf<Int,Int?>()
            repeat(4){step->val operation=code%9;val key=operation%3-1
                when(operation/3){0->{val v=if(step%2==0)null else step;check(a.put(key,v)==expected.put(key,v))};1->check(a.remove(key)==expected.remove(key));2->check(a[key]==expected[key])}
                code/=9;a.validate();check(a.size==expected.size);for(k in -1..1)check(a.containsKey(k)==expected.containsKey(k) && a[k]==expected[k])
            }
        }
    }
    case("standard nullable map presence") { val a=hashMapOf<String,Int?>("x" to null);check(a.containsKey("x") && a["x"]==null && a.getOrDefault("missing",7)==7) }
    case("standard getOrPut treats null as missing") { val a=mutableMapOf<String,Int?>("x" to null);check(a.getOrPut("x"){7}==7 && a["x"]==7) }
    case("Kotlin24 missing-only factory preserves null") { val a=mutableMapOf<String,Int?>("x" to null);var calls=0;check(a.getOrPutIfMissing("x"){calls++;7}==null && calls==0);check(a.getOrPutIfMissing("y"){calls++;null}==null && a.containsKey("y") && calls==1) }
    case("Kotlin24 null-sensitive factory overwrites null") { val a=mutableMapOf<String,Int?>("x" to null);var calls=0;check(a.getOrPutIfNull("x"){calls++;7}==7 && calls==1);check(a.getOrPutIfNull("x"){calls++;9}==7 && calls==1) }
    case("mutable key violation is observable not supported") { val key=MutableKey(0);val a=hashMapOf(key to "saved");key.number=1;check(a[key]==null && a.size==1);key.number=0;check(a[key]=="saved") }
    case("equal immutable keys find same mapping") { data class Key(val id:Int);val a=hashMapOf(Key(1) to "value");check(a[Key(1)]=="value" && a.size==1) }
    case("insertion order differs from sorted order") { val a=linkedMapOf(2 to "b",1 to "a");check(a.keys.toList()==listOf(2,1));check(a.toSortedMap().keys.toList()==listOf(1,2)) }
    case("hash collision is not equality") { check("Aa".hashCode()=="BB".hashCode() && "Aa"!="BB");val a=hashMapOf("Aa" to 1,"BB" to 2);check(a["Aa"]==1 && a["BB"]==2) }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
