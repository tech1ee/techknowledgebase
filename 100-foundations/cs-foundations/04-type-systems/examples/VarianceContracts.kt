private var checks = 0
private fun verify(condition: Boolean, label: String) { check(condition) {label}; checks++ }
private inline fun <reified T : Throwable> refuses(label: String, action: () -> Unit) {
    try { action() } catch (failure: Throwable) { verify(failure is T, label); return }
    error("Expected ${T::class.simpleName}: $label")
}
open class Animal(val name: String)
class Dog(name: String) : Animal(name) { fun bark() = "woof:$name" }
class Cat(name: String) : Animal(name)
interface Source<out T> { fun next(): T }
interface Sink<in T> { fun accept(value: T); fun label(): String }
class CountingSource<out T>(private val item: T) : Source<T> {
    var calls: Int = 0
        private set
    override fun next(): T { calls++; return item }
    fun visit(action: (T) -> Unit) { action(item) }
    fun provider(): () -> T = { item }
}
class RecordingSink<in T>(private val action: (T) -> Unit) : Sink<T> {
    override fun accept(value: T) = action(value)
    override fun label() = "owned sink"
    fun callback(): (T) -> Unit = { value -> accept(value) }
}
class Cell<T>(private var item: T) : Source<T>, Sink<T> {
    override fun next(): T = item
    override fun accept(value: T) { item = value }
    override fun label() = "cell"
}
// Explicit compiler-check suppression used only for the bounded counterexample.
class EscapeBox<out T>(private var item: T) {
    fun read(): T = item
    fun replace(value: @UnsafeVariance T) { item = value }
}
fun <T> appendFrom(destination: MutableList<in T>, source: List<T>) {
    for (item in source) destination.add(item)
}
fun main() {
    val dog = Dog("Ada")
    val source = CountingSource(dog)
    val animals: Source<Animal> = source
    verify(animals.next() === dog, "covariant dog source satisfies animal result requirement")
    verify(source.calls == 1, "covariant source can mutate unrelated internal state")
    animals.next()
    verify(source.calls == 2, "out annotation did not promise immutable object")
    val visited = mutableListOf<Animal>()
    source.visit { visited += it }
    verify(visited.single() === dog, "covariant T can occur inside callback parameter through double-negative position")
    val provider: () -> Animal = source.provider()
    verify(provider() === dog, "nested positive function result preserves covariance")

    val received = mutableListOf<Animal>()
    val allSink: RecordingSink<Animal> = RecordingSink { received += it }
    val dogsOnly: Sink<Dog> = allSink
    dogsOnly.accept(dog)
    verify(received.single() === dog, "contravariant animal sink satisfies dog input requirement")
    verify(dogsOnly.label() == "owned sink", "consumer can return values unrelated to contravariant T")
    val callback: (Dog) -> Unit = allSink.callback()
    callback(Dog("second"))
    verify(received.size == 2, "consumer can return a callback whose argument has negative position")

    val acceptsAnyAnimal: (Animal) -> Dog = { animal -> Dog(animal.name) }
    val needsDog: (Dog) -> Animal = acceptsAnyAnimal
    verify(needsDog(dog).name == "Ada", "function accepts broader argument and returns narrower result")

    val cell = Cell(dog)
    val readView: Source<Animal> = cell
    val writeView: Sink<Dog> = cell
    writeView.accept(Dog("replacement"))
    verify(readView.next().name == "replacement", "one invariant cell can expose distinct safe variant interfaces")

    val actualDogs = mutableListOf(dog)
    val produced: MutableList<out Animal> = actualDogs
    val read: Animal = produced[0]
    verify(read === dog, "out projection permits promised upper-bound read")
    produced.clear()
    verify(actualDogs.isEmpty(), "projected mutable view can still clear backing collection")
    val actualAnimals = mutableListOf<Animal>(Cat("first"))
    val consumesDogs: MutableList<in Dog> = actualAnimals
    consumesDogs.add(dog)
    val unknown: Any? = consumesDogs[0]
    verify(unknown is Cat, "in projection input bound does not make existing reads Dog")
    verify(actualAnimals[1] === dog, "in projection safely accepts Dog into Animal storage")
    val destination = mutableListOf<Animal>(Cat("existing"))
    appendFrom(destination, listOf(dog))
    verify(destination.size == 2 && destination[0] is Cat && destination[1] === dog, "explicit append helper preserves old entries and adds producer items")

    val order: Comparable<Animal> = object : Comparable<Animal> {
        override fun compareTo(other: Animal) = "m".compareTo(other.name)
    }
    val dogOrder: Comparable<Dog> = order
    verify(dogOrder.compareTo(Dog("z")) < 0, "Comparable consumes its argument and supports contravariant use")

    val escape = EscapeBox(dog)
    val widened: EscapeBox<Animal> = escape
    verify(escape.read().bark() == "woof:Ada", "bounded unsafe-variance fixture begins with valid Dog")
    widened.replace(Cat("intruder"))
    refuses<ClassCastException>("UnsafeVariance can break assumed element type through widened alias") { escape.read().bark() }
    println("{\"checks\":$checks,\"result\":\"OK\"}")
}
