package intervals
private val names=ArrayList<String>()
private fun condition(name:String,value:Boolean){check(value){name};names.add(name)}
private fun rejected(block:()->Unit):Boolean=try{block();false}catch(_:IllegalArgumentException){true}
fun main(){
    condition("canonical closed union",merge(arrayOf(intArrayOf(1,3),intArrayOf(2,6),intArrayOf(8,10))).contentDeepEquals(arrayOf(intArrayOf(1,6),intArrayOf(8,10))))
    condition("running maximum for nesting",merge(arrayOf(intArrayOf(1,10),intArrayOf(2,3),intArrayOf(4,5))).contentDeepEquals(arrayOf(intArrayOf(1,10))))
    condition("closed endpoint contact merges",merge(arrayOf(intArrayOf(1,2),intArrayOf(2,3))).contentDeepEquals(arrayOf(intArrayOf(1,3))))
    condition("closed singleton retained",merge(arrayOf(intArrayOf(2,2))).contentDeepEquals(arrayOf(intArrayOf(2,2))))
    condition("empty closed union",merge(emptyArray()).isEmpty())
    val rows=arrayOf(intArrayOf(3,5),intArrayOf(1,4));val output=merge(rows)
    condition("readonly input order and endpoints",rows.contentDeepEquals(arrayOf(intArrayOf(3,5),intArrayOf(1,4))))
    output[0][1]=99
    condition("owned result endpoints",rows[1][1]==4)
    val owned=arrayOf(intArrayOf(3,5),intArrayOf(1,4));val aliases=mergeInPlaceOwned(owned)
    condition("explicit owned result alias",aliases[0]===owned[0])
    condition("owned sort and endpoint mutation",owned.contentDeepEquals(arrayOf(intArrayOf(1,5),intArrayOf(3,5))))
    val bad=arrayOf(intArrayOf(3,5),intArrayOf(2,1))
    condition("validate before owned writes",rejected{mergeInPlaceOwned(bad)}&&bad.contentDeepEquals(arrayOf(intArrayOf(3,5),intArrayOf(2,1))))
    condition("shape guard",rejected{merge(arrayOf(intArrayOf(1)))})
    condition("extreme closed endpoints",merge(arrayOf(intArrayOf(Int.MIN_VALUE,Int.MAX_VALUE),intArrayOf(0,0))).contentDeepEquals(arrayOf(intArrayOf(Int.MIN_VALUE,Int.MAX_VALUE))))
    val calendar=arrayOf(intArrayOf(0,30),intArrayOf(5,10),intArrayOf(15,20))
    condition("original room example",minMeetingRooms(calendar)==2)
    val quiet=arrayOf(intArrayOf(0,10),intArrayOf(1,2),intArrayOf(11,12))
    condition("allocated heap quiet tail",minMeetingRooms(quiet)==2)
    condition("active heap retains peak",minMeetingRoomsActive(quiet)==2)
    condition("sweep quiet tail",minMeetingRoomsSweep(quiet)==2)
    val contact=arrayOf(intArrayOf(1,2),intArrayOf(2,3))
    condition("half open room reuse",minMeetingRooms(contact)==1&&minMeetingRoomsSweep(contact)==1)
    condition("empty booking allocated policy",minMeetingRooms(arrayOf(intArrayOf(5,5)))==0)
    condition("empty booking sweep policy",minMeetingRoomsSweep(arrayOf(intArrayOf(5,5)))==0)
    condition("all empty bookings",minMeetingRoomsActive(arrayOf(intArrayOf(0,0),intArrayOf(2,2)))==0)
    condition("single booking",minMeetingRooms(arrayOf(intArrayOf(-5,8)))==1)
    val before=calendar.map{it.clone()}.toTypedArray();minMeetingRooms(calendar);minMeetingRoomsSweep(calendar)
    condition("room inputs preserved",calendar.contentDeepEquals(before))
    condition("room shape guard",rejected{minMeetingRooms(arrayOf(intArrayOf(1)))})
    condition("room endpoint guard",rejected{minMeetingRoomsSweep(arrayOf(intArrayOf(5,1)))})
    condition("nested resource depth",minMeetingRooms(arrayOf(intArrayOf(0,10),intArrayOf(1,9),intArrayOf(2,8)))==3)
    condition("disjoint room reuse",minMeetingRooms(arrayOf(intArrayOf(0,1),intArrayOf(2,3),intArrayOf(4,5)))==1)
    condition("extreme half open endpoints",minMeetingRooms(arrayOf(intArrayOf(Int.MIN_VALUE,0),intArrayOf(0,Int.MAX_VALUE)))==1)
    var exact=true
    for(seed in 0 until 200){
        val spans=Array(6){i->val a=(seed*7+i*3)%13-6;val b=(seed*11+i*5)%13-6;intArrayOf(minOf(a,b),maxOf(a,b))}
        val expected=spans.maxOfOrNull{row->spans.count{it[0]<=row[0]&&row[0]<it[1]}}?:0
        exact=exact&&minMeetingRooms(spans)==expected&&minMeetingRoomsActive(spans)==expected&&minMeetingRoomsSweep(spans)==expected
    }
    condition("independent sampled endpoint depth",exact)
    check(names.size==28&&names.toSet().size==28)
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":[${names.joinToString(","){"\"$it\""}}]}")
}
