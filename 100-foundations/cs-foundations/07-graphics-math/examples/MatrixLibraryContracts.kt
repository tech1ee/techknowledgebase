import dev.romainguy.kotlin.math.*
import kotlin.math.abs

fun near(a: Float4,b: Float4): Boolean =
    abs(a.x-b.x)<1e-5f && abs(a.y-b.y)<1e-5f && abs(a.z-b.z)<1e-5f && abs(a.w-b.w)<1e-5f

fun main() {
    var checks=0
    fun verify(value: Boolean) { check(value); checks++ }
    val t=translation(Float3(2f,0f,3f))
    val r=rotation(Float3(0f,1f,0f),45f)
    val s=scale(Float3(1.2f))
    val m=t*r*s
    val p=Float4(.5f,.8f,0f,1f)
    verify(near(m*p,Float4(2.424264f,.96f,2.575736f,1f)))
    verify(near(inverse(m)*(m*p),p))
    verify(t.toFloatArrayColumn().slice(12..14)==listOf(2f,0f,3f))
    verify(listOf(3,7,11).map { t.toFloatArray()[it] }==listOf(2f,0f,3f))
    verify(Mat4.of(*t.toFloatArray())==t)
    verify(near(t*Float4(1f,2f,3f,0f),Float4(1f,2f,3f,0f)))
    verify(!near((r*t)*p,(t*r)*p))
    val camera=lookAt(Float3(0f,0f,3f),Float3(0f),Float3(0f,1f,0f))
    verify(near(camera*Float4(0f,0f,0f,1f),Float4(0f,0f,3f,1f)))
    verify(near(inverse(camera)*Float4(0f,0f,0f,1f),Float4(0f,0f,-3f,1f)))
    val a=rotation(Float3(0f,0f,1f),45f)*scale(Float3(2f,1f,1f))
    val tangent=(a*Float4(1f,1f,0f,0f)).xyz
    val good=(transpose(inverse(a))*Float4(1f,-1f,0f,0f)).xyz
    val shortcut=(normal(a)*Float4(1f,-1f,0f,0f)).xyz
    verify(abs(dot(tangent,good))<1e-5f)
    verify(abs(dot(tangent,shortcut))>.1f)
    val badAxis=rotation(Float3(0f,2f,0f),45f)*Float4(1f,0f,0f,0f)
    verify(abs(length(badAxis.xyz)-1f)>.1f)
    println("{\"Kotlin_library_checks\":$checks,\"lookAt_returns_camera_pose_observed\":true,\"normal_shortcut_dot\":${dot(tangent,shortcut)},\"correct_normal_dot\":${dot(tangent,good)}}")
}
