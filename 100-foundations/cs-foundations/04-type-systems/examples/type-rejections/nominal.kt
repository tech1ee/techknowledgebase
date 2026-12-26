interface Named { val name: String }
data class LooksNamed(val name: String)
fun greet(value: Named) = value.name
fun broken() = greet(LooksNamed("Ada"))
