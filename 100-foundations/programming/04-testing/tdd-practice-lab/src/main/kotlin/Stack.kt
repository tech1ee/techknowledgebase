// src/main/kotlin/Stack.kt
class StackUnderflowException : NoSuchElementException("Stack is empty")

class Stack<T> {
    private val elements = ArrayDeque<T>()

    val size: Int
        get() = elements.size

    fun isEmpty(): Boolean = elements.isEmpty()

    fun push(element: T) {
        elements.addLast(element)
    }

    fun pop(): T {
        if (elements.isEmpty()) throw StackUnderflowException()
        return elements.removeLast()
    }

    fun peek(): T {
        if (elements.isEmpty()) throw StackUnderflowException()
        return elements.last()
    }
}
