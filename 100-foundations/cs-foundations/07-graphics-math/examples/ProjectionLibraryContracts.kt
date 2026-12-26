import dev.romainguy.kotlin.math.*
import kotlin.math.abs
fun main() {
    var checks=0
    fun verify(value:Boolean){check(value);checks++}
    fun near(a:Float,b:Float)=abs(a-b)<1e-5f
    val p=perspective(fov=90f,ratio=1f,near=1f,far=9f)
    val n=p*Float4(0f,0f,1f,1f);val f=p*Float4(0f,0f,9f,1f)
    verify(n.w==1f)
    verify(near(n.z/n.w,-1f))
    verify(near(f.z/f.w,1f))
    verify((p*Float4(0f,0f,-1f,1f)).w == -1f)
    verify(near(p.y.y,1f))
    verify(near(perspective(90f,2f,1f,9f).x.x,.5f))
    val side=p*Float4(1f,0f,2f,1f)
    verify(near(side.x/side.w,.5f))
    val o=ortho(-2f,2f,-1f,1f,1f,9f)
    verify(near((o*Float4(0f,0f,-1f,1f)).z,-1f))
    verify(near((o*Float4(0f,0f,-9f,1f)).z,1f))
    verify((o*Float4(0f,0f,-3f,1f)).w==1f)
    val converted=p*scale(Float3(1f,1f,-1f))
    verify(near((converted*Float4(0f,0f,-1f,1f)).z,-1f))
    verify((converted*Float4(0f,0f,-1f,1f)).w==1f)
    val recovered=inverse(p)*n
    verify(near(recovered.z/recovered.w,1f))
    val invalid=perspective(90f,1f,1f,1f)
    verify(!invalid.z.z.isFinite()&&!invalid.w.z.isFinite())
    println("{\"Kotlin_library_checks\":$checks,\"perspective_positive_Z_forward\":true,\"perspective_depth_range\":\"negative_one_to_one\",\"ortho_negative_Z_forward\":true,\"equal_near_far_not_rejected\":true}")
}
