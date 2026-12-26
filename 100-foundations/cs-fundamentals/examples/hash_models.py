"""Small deterministic hash-table and probability models, not benchmarks."""
from fractions import Fraction
from itertools import combinations


def collision_probability(buckets: int, keys: int) -> Fraction:
    if type(buckets) is not int or buckets <= 0 or type(keys) is not int or keys < 0:
        raise ValueError('positive bucket count and nonnegative key count required')
    if keys > buckets:
        return Fraction(1)
    distinct = Fraction(1)
    for used in range(keys):
        distinct *= Fraction(buckets - used, buckets)
    return 1 - distinct


class ChainedTable:
    """Generic-key teaching table with cached full hashes and separate presence.
    Equality/hash must remain stable for stored keys. This fixed-capacity variant
    intentionally allows load > 1; its lookup cost depends on chain length.
    """
    def __init__(self, capacity=4):
        if type(capacity) is not int or capacity <= 0:
            raise ValueError('positive capacity required')
        self.buckets = [[] for _ in range(capacity)]
        self.size = 0

    def _find(self, key):
        full = hash(key)
        bucket = self.buckets[full % len(self.buckets)]
        for position, (saved, existing, value) in enumerate(bucket):
            if saved == full and (existing is key or existing == key):
                return bucket, position, True
        return bucket, -1, False

    def put(self, key, value):
        bucket, position, found = self._find(key)
        if found:
            saved, existing, old = bucket[position]
            bucket[position] = saved, existing, value
            return old
        bucket.append((hash(key), key, value))
        self.size += 1
        return None

    def get(self, key, default=None):
        bucket, position, found = self._find(key)
        return bucket[position][2] if found else default

    def contains(self, key):
        return self._find(key)[2]

    def remove(self, key):
        bucket, position, found = self._find(key)
        if not found:
            return None
        self.size -= 1
        return bucket.pop(position)[2]


class LinearProbe:
    """Fixed-capacity exact-int-key model with tombstones and bounded probing."""
    EMPTY = object()
    DELETED = object()
    def __init__(self, capacity=5):
        if type(capacity) is not int or capacity <= 0:
            raise ValueError('positive capacity required')
        self.slots = [self.EMPTY] * capacity
        self.size = 0
    def _locate(self, key):
        if type(key) is not int:
            raise ValueError('this model accepts exact integer keys')
        first_deleted = None
        for step in range(len(self.slots)):
            index = (key + step) % len(self.slots)
            entry = self.slots[index]
            if entry is self.EMPTY:
                return False, index if first_deleted is None else first_deleted, step + 1
            if entry is self.DELETED:
                if first_deleted is None:
                    first_deleted = index
            elif entry[0] == key:
                return True, index, step + 1
        return False, first_deleted, len(self.slots)
    def put(self, key, value):
        found, index, probes = self._locate(key)
        if index is None:
            raise OverflowError('probe table is full')
        self.slots[index] = (key, value)
        if not found:
            self.size += 1
        return probes
    def lookup(self, key):
        found, index, probes = self._locate(key)
        return found, self.slots[index][1] if found else None, probes
    def remove(self, key):
        found, index, probes = self._locate(key)
        if not found:
            return False, None, probes
        value = self.slots[index][1]
        self.slots[index] = self.DELETED
        self.size -= 1
        return True, value, probes


PRIME = 17

def affine(key, a, b, slots):
    return ((a * key + b) % PRIME) % slots


def seeds():
    return ((a,b) for a in range(1, PRIME) for b in range(PRIME))


def universal_pair_collisions(first, second, slots):
    if not 0 <= first < PRIME or not 0 <= second < PRIME or first == second or not 1 <= slots <= PRIME:
        raise ValueError('distinct universe keys and valid slot count required')
    values = list(seeds())
    return Fraction(sum(affine(first,a,b,slots) == affine(second,a,b,slots)
                        for a,b in values),len(values))


class StaticPerfectMap:
    """FKS-style finite demonstration on keys 0..16, with exhaustive seed search.
    It is not the general expected-linear randomized construction algorithm.
    Store full keys: perfect placement of members does not establish membership.
    """
    def __init__(self, entries):
        entries = list(entries)
        for key, _ in entries:
            self._key(key)
        if len({key for key,_ in entries}) != len(entries):
            raise ValueError('duplicate static key')
        self.size = len(entries)
        self.buckets = []
        self.first = None
        if not entries:
            return
        for a,b in seeds():
            groups = [[]for _ in entries]
            for entry in entries:
                groups[affine(entry[0],a,b,len(entries))].append(entry)
            if sum(len(group)**2 for group in groups) <= 4*len(entries):
                self.first = a,b
                break
        else:
            raise AssertionError('finite first-level family exhausted')
        for group in groups:
            if not group:
                self.buckets.append(None)
                continue
            slots = len(group)**2
            for a,b in seeds():
                positions = [affine(key,a,b,slots)for key,_ in group]
                if len(set(positions)) == len(group):
                    table = [None]*slots
                    for position,entry in zip(positions,group):table[position]=entry
                    self.buckets.append((a,b,tuple(table)))
                    break
            else:
                raise AssertionError('finite second-level family exhausted')
    @staticmethod
    def _key(key):
        if type(key) is not int or not 0 <= key < PRIME:
            raise ValueError('finite demonstration keys must be integers 0..16')
    def lookup(self,key):
        self._key(key)
        if not self.size:return False,None
        a,b=self.first
        bucket=self.buckets[affine(key,a,b,self.size)]
        if bucket is None:return False,None
        a,b,table=bucket
        entry=table[affine(key,a,b,len(table))]
        if entry is None or entry[0]!=key:return False,None
        return True,entry[1]
    def secondary_slots(self):
        return sum(len(bucket[2])for bucket in self.buckets if bucket is not None)


if __name__ == '__main__':
    assert collision_probability(365,23)>Fraction(1,2)
    assert collision_probability(10000,100)<Fraction(1,2)
    probe=LinearProbe(5)
    probe.put(0,'a');probe.put(5,'b');probe.remove(0)
    assert probe.lookup(5)[:2]==(True,'b')
    perfect=StaticPerfectMap([(0,None),(4,'b'),(8,'c'),(12,'d')])
    assert perfect.lookup(0)==(True,None)
    assert perfect.lookup(16)==(False,None)
    assert perfect.secondary_slots()<=4*perfect.size
    print('Six hash-model assertions passed.')
