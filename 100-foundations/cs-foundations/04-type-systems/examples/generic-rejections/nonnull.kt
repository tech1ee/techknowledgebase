class Box<T : Any>(val value: T)
val invalid = Box<String?>(null)
