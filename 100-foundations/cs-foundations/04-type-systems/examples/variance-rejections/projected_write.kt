open class Animal
class Cat : Animal()
fun append(values: MutableList<out Animal>) { values.add(Cat()) }
