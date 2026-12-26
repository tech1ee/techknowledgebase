class Box<T>(var value: T)
val strings = Box("text")
val widened: Box<Any> = strings
