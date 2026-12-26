open class Animal
class Dog : Animal()
val narrow: (Dog) -> Animal = { Animal() }
val wide: (Animal) -> Dog = narrow
