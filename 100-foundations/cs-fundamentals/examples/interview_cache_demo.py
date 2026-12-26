"""Single-threaded LRU teaching model; stable, hashable keys and arbitrary values.
The Boolean lookup tag separates a cached None from a miss. No TTL policy.
"""
from collections import OrderedDict

class TeachingLRU:
    def __init__(self, capacity):
        if type(capacity) is not int or capacity < 0:
            raise ValueError("capacity must be a nonnegative integer")
        self.capacity = capacity
        self._data = OrderedDict()

    def get(self, key):
        try:
            value = self._data[key]
        except KeyError:
            return False, None
        self._data.move_to_end(key)
        return True, value

    def put(self, key, value):
        self._data[key] = value
        self._data.move_to_end(key)
        if len(self._data) > self.capacity:
            self._data.popitem(last=False)

    def order(self):
        return tuple(self._data)

if __name__ == "__main__":
    cache = TeachingLRU(2)
    cache.put("a", None)
    cache.put("b", 2)
    assert cache.order() == ("a", "b")
    assert cache.get("a") == (True, None)
    assert cache.order() == ("b", "a")
    cache.put("c", 3)
    assert cache.get("b") == (False, None)
    assert cache.order() == ("a", "c")
    cache.put("a", 4)
    assert cache.order() == ("c", "a")
    assert cache.get("a") == (True, 4)
    assert cache.get("missing") == (False, None)
    assert cache.order() == ("c", "a")
    zero = TeachingLRU(0)
    zero.put("x", 1)
    assert zero.get("x") == (False, None)
    assert zero.order() == ()
    print("11 LRU demonstration assertions passed")
