"""Identity-based nodes and a list whose empty state is separate from None data."""
class Node:
    def __init__(self, value, next_node=None):
        self.value = value
        self.next = next_node


def cycle_entry(head):
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            cursor = head
            while cursor is not slow:
                cursor = cursor.next
                slow = slow.next
            return cursor
    return None


def reverse(head):
    if cycle_entry(head) is not None:
        raise ValueError('acyclic owned input required')
    previous, current = None, head
    while current is not None:
        following = current.next
        current.next = previous
        previous, current = current, following
    return previous


class LinkedChain:
    def __init__(self):
        self._head = self._tail = None
        self._size = 0

    def __len__(self):
        return self._size

    def add_first(self, value):
        node = Node(value, self._head)
        self._head = node
        if self._tail is None:
            self._tail = node
        self._size += 1

    def add_last(self, value):
        node = Node(value)
        if self._tail is None:
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._size += 1

    def remove_first(self):
        removed = self._head
        if removed is None:
            raise IndexError('empty chain')
        self._head = removed.next
        removed.next = None
        self._size -= 1
        if self._head is None:
            self._tail = None
        return removed.value

    def __getitem__(self, index):
        if type(index) is not int or index < 0 or index >= self._size:
            raise IndexError('invalid chain position')
        current = self._head
        for _ in range(index):
            current = current.next
        return current.value

    def reverse(self):
        old_head = self._head
        self._head = reverse(self._head)
        self._tail = old_head

    def clear(self):
        self._head = self._tail = None
        self._size = 0

    def snapshot(self):
        values = []
        current = self._head
        while current is not None:
            values.append(current.value)
            current = current.next
        return values

    def validate(self):
        assert cycle_entry(self._head) is None
        current, last, count = self._head, None, 0
        while current is not None:
            count += 1
            last, current = current, current.next
        assert count == self._size and last is self._tail
        assert (self._head is None) == (self._tail is None) == (self._size == 0)
        assert self._tail is None or self._tail.next is None


if __name__ == '__main__':
    values = LinkedChain()
    values.add_last(None)
    assert values.remove_first() is None
    assert len(values) == 0
    values.add_last(2)
    values.add_first(1)
    values.reverse()
    values.validate()
    assert values.snapshot() == [2, 1]
    node = Node(7)
    node.next = node
    assert cycle_entry(node) is node
    print('Four linked-list assertions passed.')
