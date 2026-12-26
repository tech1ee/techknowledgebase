open class Animal
class Dog : Animal()
interface Sink<in T> { fun accept(value: T) }
val dogs = object : Sink<Dog> { override fun accept(value: Dog) {} }
val animals: Sink<Animal> = dogs
