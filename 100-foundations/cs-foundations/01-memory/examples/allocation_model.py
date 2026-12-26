"""Finite address-ordered first-fit/best-fit arena, not a production allocator.

Offsets and requested/reserved byte counts are modeled. No OS pages, virtual
mapping, compaction, thread safety, native pointers or security authority.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Allocation:
    owner: object
    generation: int
    start: int
    requested: int
    reserved: int


class Arena:
    def __init__(self, capacity, alignment=1, strategy='first'):
        if any(type(x) is not int or x <= 0 for x in (capacity, alignment)) or alignment & (alignment - 1):
            raise ValueError('positive capacity and power-of-two alignment required')
        if capacity % alignment or strategy not in ('first', 'best'):
            raise ValueError('capacity must align and strategy must be first/best')
        self.capacity, self.alignment, self.strategy = capacity, alignment, strategy
        self.owner = object()
        self.generation = 0
        self.free = [(0, capacity)]
        self.live = {}

    def allocate(self, requested):
        if type(requested) is not int or requested <= 0:
            raise ValueError('positive integer byte count required')
        size = (requested + self.alignment - 1) // self.alignment * self.alignment
        candidates = [(index, start, length) for index, (start, length) in enumerate(self.free) if length >= size]
        if not candidates:
            return None
        index, start, length = min(candidates, key=lambda row: (row[2], row[1])) if self.strategy == 'best' else candidates[0]
        self.generation += 1
        result = Allocation(self.owner, self.generation, start, requested, size)
        self.live[result.generation] = result
        self.free[index:index + 1] = [] if length == size else [(start + size, length - size)]
        self.validate()
        return result

    def release(self, allocation):
        if not isinstance(allocation, Allocation) or allocation.owner is not self.owner or self.live.get(allocation.generation) != allocation:
            raise ValueError('current live allocation from this arena required')
        del self.live[allocation.generation]
        ranges = sorted(self.free + [(allocation.start, allocation.reserved)])
        merged = []
        for start, length in ranges:
            if merged and merged[-1][0] + merged[-1][1] == start:
                old_start, old_length = merged[-1]
                merged[-1] = (old_start, old_length + length)
            else:
                merged.append((start, length))
        self.free = merged
        self.validate()

    def statistics(self):
        return {'requested_live': sum(x.requested for x in self.live.values()),
                'reserved_live': sum(x.reserved for x in self.live.values()),
                'internal_slack': sum(x.reserved - x.requested for x in self.live.values()),
                'total_free': sum(length for _, length in self.free),
                'largest_free': max((length for _, length in self.free), default=0)}

    def validate(self):
        ranges = sorted(self.free + [(x.start, x.reserved) for x in self.live.values()])
        cursor = 0
        for start, length in ranges:
            if start != cursor or length <= 0 or start % self.alignment or length % self.alignment:
                raise AssertionError('arena partition/alignment broken')
            cursor += length
        if cursor != self.capacity:
            raise AssertionError('capacity conservation broken')
