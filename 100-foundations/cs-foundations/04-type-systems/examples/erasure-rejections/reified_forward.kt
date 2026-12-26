inline fun <reified T> token() = T::class
fun <T> forward() = token<T>()
