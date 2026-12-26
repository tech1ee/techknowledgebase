"""Sequential stack/queue patterns with explicit order and empty-state contracts."""
from collections import deque


def balanced_brackets(text, *, ignore_other=False):
    stack = []
    pairs = {')': '(', ']': '[', '}': '{'}
    for symbol in text:
        if symbol in '([{':
            stack.append(symbol)
        elif symbol in pairs:
            if not stack or stack.pop() != pairs[symbol]:
                return False
        elif not ignore_other:
            return False
    return not stack


class MinStack:
    def __init__(self):
        self.values = []
        self.minima = []
    def push(self, value):
        self.values.append(value)
        if not self.minima or value <= self.minima[-1]:
            self.minima.append(value)
    def pop(self):
        value = self.values.pop()
        if value == self.minima[-1]:
            self.minima.pop()
        return value
    def top(self):
        return self.values[-1]
    def minimum(self):
        return self.minima[-1]


class TwoStackQueue:
    def __init__(self):
        self.incoming = []
        self.outgoing = []
        self.moved = 0
    def add(self, value):
        self.incoming.append(value)
    def _transfer(self):
        if not self.outgoing:
            while self.incoming:
                self.outgoing.append(self.incoming.pop())
                self.moved += 1
    def remove(self):
        self._transfer()
        return self.outgoing.pop()
    def peek(self):
        self._transfer()
        return self.outgoing[-1]
    def snapshot(self):
        return list(reversed(self.outgoing)) + self.incoming


def next_greater_indices(values):
    answer = [-1] * len(values)
    candidates = []
    for index, value in enumerate(values):
        while candidates and values[candidates[-1]] < value:
            answer[candidates.pop()] = index
        candidates.append(index)
    return answer


def daily_temperatures(values):
    return [0 if target == -1 else target - index
            for index, target in enumerate(next_greater_indices(values))]


def largest_rectangle(heights):
    if any(height < 0 for height in heights):
        raise ValueError('nonnegative heights required')
    stack = []
    best = 0
    for right in range(len(heights) + 1):
        incoming = heights[right] if right < len(heights) else -1
        while stack and heights[stack[-1]] > incoming:
            height = heights[stack.pop()]
            left = stack[-1] if stack else -1
            best = max(best, height * (right - left - 1))
        if right < len(heights):
            stack.append(right)
    return best


def sliding_maximum(values, width):
    if type(width) is not int or not 1 <= width <= len(values):
        raise ValueError('width must select a nonempty window')
    candidates = deque()
    answer = []
    for index, value in enumerate(values):
        oldest = index - width + 1
        while candidates and candidates[0] < oldest:
            candidates.popleft()
        while candidates and values[candidates[-1]] <= value:
            candidates.pop()
        candidates.append(index)
        if index >= width - 1:
            answer.append(values[candidates[0]])
    return answer


if __name__ == '__main__':
    assert balanced_brackets('{[]}') and not balanced_brackets('([)]')
    minimum = MinStack()
    for value in [2, 1, 1]:
        minimum.push(value)
    assert minimum.pop() == 1 and minimum.minimum() == 1
    queue = TwoStackQueue()
    for value in [1, 2, 3]:
        queue.add(value)
    assert queue.remove() == 1
    queue.add(4)
    assert queue.snapshot() == [2, 3, 4]
    assert next_greater_indices([-2, -1]) == [1, -1]
    assert largest_rectangle([2, 1, 5, 6, 2, 3]) == 10
    assert sliding_maximum([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]
    print('Seven stack/queue assertions passed.')
