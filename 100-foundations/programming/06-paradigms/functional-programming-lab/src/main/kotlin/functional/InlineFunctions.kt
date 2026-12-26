package functional

inline fun <reified T : Any> Any?.asInstanceOrNull(): T? = this as? T

inline fun callbackPair(
    noinline after: () -> Unit,
    crossinline task: () -> Unit
): Runnable = Runnable {
    task()
    after()
}
