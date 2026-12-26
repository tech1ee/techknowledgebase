fun <T> identity(value: T): T = value
val invalid = identity<Int>("text")
