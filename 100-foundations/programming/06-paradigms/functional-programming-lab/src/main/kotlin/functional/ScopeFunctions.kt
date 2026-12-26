package functional

data class RawProfile(val name: String)
data class Profile(val name: String)

fun toProfile(raw: RawProfile?): Profile? =
    raw?.let { input -> Profile(input.name.trim()) }

fun <T> observeAndReturn(value: T, observe: (T) -> Unit): T =
    value.also(observe)
