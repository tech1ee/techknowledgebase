open class Animal
class Dog : Animal()
interface Source<out T> { fun next(): T }
val animals = object : Source<Animal> { override fun next() = Animal() }
val dogs: Source<Dog> = animals
