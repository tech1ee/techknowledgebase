// src/test/kotlin/StackTest.kt
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class StackTest {
    @Test
    fun newStackStartsEmpty() {
        val stack = Stack<Int>()
        assertTrue(stack.isEmpty())
        assertEquals(0, stack.size)
    }

    @Test
    fun pushingChangesStateAndSize() {
        val stack = Stack<Int>()
        stack.push(42)
        assertFalse(stack.isEmpty())
        assertEquals(1, stack.size)
    }

    @Test
    fun popReturnsValuesInLastInFirstOutOrder() {
        val stack = Stack<Int>()
        stack.push(1)
        stack.push(2)
        stack.push(3)

        assertEquals(3, stack.pop())
        assertEquals(2, stack.pop())
        assertEquals(1, stack.pop())
        assertTrue(stack.isEmpty())
    }

    @Test
    fun peekDoesNotRemoveTheTopValue() {
        val stack = Stack<Int>()
        stack.push(42)

        assertEquals(42, stack.peek())
        assertEquals(1, stack.size)
        assertEquals(42, stack.pop())
    }

    @Test
    fun popAndPeekOnAnEmptyStackFailWithTheDocumentedException() {
        val stack = Stack<Int>()
        assertFailsWith<StackUnderflowException> { stack.pop() }
        assertFailsWith<StackUnderflowException> { stack.peek() }
    }

    @Test
    fun nullableValuesAreNotConfusedWithAnEmptyStack() {
        val stack = Stack<String?>()
        stack.push(null)

        assertEquals(1, stack.size)
        assertNull(stack.peek())
        assertNull(stack.pop())
        assertTrue(stack.isEmpty())
    }
}
