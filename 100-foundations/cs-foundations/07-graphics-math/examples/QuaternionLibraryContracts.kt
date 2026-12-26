import dev.romainguy.kotlin.math.*
import kotlin.math.abs
fun near(a: Float3,b: Float3) = abs(a.x-b.x)<1e-5f && abs(a.y-b.y)<1e-5f && abs(a.z-b.z)<1e-5f
fun main() {
    var checks=0
    fun verify(value:Boolean){check(value);checks++}
    val identity=Quaternion()
    verify(identity.toFloatArray().toList()==listOf(0f,0f,0f,1f))
    val q=Quaternion.fromAxisAngle(Float3(0f,0f,1f),90f)
    verify(near(q*Float3(1f,0f,0f),Float3(0f,1f,0f)))
    val q4=Quaternion(Float4(.1f,.2f,.3f,.4f))
    verify(q4.toFloatArray().toList()==listOf(.1f,.2f,.3f,.4f))
    verify(Quaternion(.1f,.2f,.3f,.4f)==q4)
    val a=Quaternion.fromAxisAngle(Float3(1f,0f,0f),40f)
    val b=Quaternion.fromAxisAngle(Float3(0f,1f,0f),70f)
    val v=Float3(1f,2f,3f)
    verify(near((b*a)*v,b*(a*v)))
    verify(!near((a*b)*v,(b*a)*v))
    verify(near(conjugate(q)*(q*v),v))
    verify(near((q*2f)*v,q*v)) // Operator uses inverse, not just conjugate.
    verify(near(Quaternion.fromAxisAngle(Float3(0f,0f,5f),90f)*v,q*v))
    verify(near((rotation(q)*Float4(v,0f)).xyz,q*v))
    verify(near(slerp(q,-q,.5f)*v,q*v))
    val bad=nlerp(q,-q,.5f)
    verify(bad.x.isNaN()&&bad.y.isNaN()&&bad.z.isNaN()&&bad.w.isNaN())
    verify(near(slerp(identity,q,.5f)*Float3(1f,0f,0f),Float3(.70710677f,.70710677f,0f)))
    verify(abs(angle(identity,q)-1.5707964f)<1e-5f)
    verify(near(Quaternion.fromRotation(Float3(1f,0f,0f),Float3(-1f,0f,0f))*Float3(1f,0f,0f),Float3(-1f,0f,0f)))
    verify(near(normalize(q)*v,q*v))
    println("{\"Kotlin_library_checks\":$checks,\"component_order\":\"xyzw\",\"raw_nlerp_antipodal_NaN\":true,\"scaled_operator_uses_inverse\":true}")
}
