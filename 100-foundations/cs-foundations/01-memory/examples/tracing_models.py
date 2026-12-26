"""Finite tracing/copying/minor-collection and insertion-barrier models.

These are fixed object-ID graphs, not a native collector, safepoint protocol,
concurrent memory model, moving-pointer implementation or performance model.
"""
from collections import deque
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Object:
    size: int = 1
    strong: frozenset = frozenset()
    weak: frozenset = frozenset()


class Heap:
    def __init__(self, objects):
        self.objects = dict(objects)
        for name, item in self.objects.items():
            if not isinstance(name, str) or not name or not isinstance(item, Object) or type(item.size) is not int or item.size <= 0:
                raise ValueError('named positive-sized modeled objects required')
            if not isinstance(item.strong, frozenset) or not isinstance(item.weak, frozenset) or not (item.strong | item.weak) <= self.objects.keys():
                raise ValueError('all modeled edge targets must exist')

    def roots(self, roots):
        roots = frozenset(roots)
        if not roots <= self.objects.keys():
            raise ValueError('known roots required')
        return roots

    def trace(self, roots):
        seen = set()
        pending = deque(sorted(self.roots(roots)))
        while pending:
            name = pending.popleft()
            if name in seen:
                continue
            seen.add(name)
            pending.extend(sorted(self.objects[name].strong - seen))
        return frozenset(seen)

    def unreachable(self, roots):
        return self.objects.keys() - self.trace(roots)

    def rc_retained(self, roots):
        """Naive immediate reference-count peeling; unreachable cycles remain."""
        roots = self.roots(roots)
        counts = {name: int(name in roots) for name in self.objects}
        for item in self.objects.values():
            for target in item.strong:
                counts[target] += 1
        pending = deque(name for name, count in counts.items() if count == 0)
        removed = set()
        while pending:
            name = pending.popleft()
            removed.add(name)
            for target in self.objects[name].strong:
                counts[target] -= 1
                if counts[target] == 0:
                    pending.append(target)
        return frozenset(self.objects.keys() - removed)

    def copy_live(self, roots, capacity):
        """Pack live objects by ID into a fresh modeled space; no mutation."""
        live = self.trace(roots)
        if type(capacity) is not int or capacity < sum(self.objects[name].size for name in live):
            raise ValueError('insufficient modeled to-space')
        forwarding = {}
        cursor = 0
        for name in sorted(live):
            forwarding[name] = cursor
            cursor += self.objects[name].size
        records = {forwarding[name]: {
            'id': name, 'size': self.objects[name].size,
            'strong': tuple(forwarding[target] for target in sorted(self.objects[name].strong)),
            'weak': {target: forwarding.get(target) for target in sorted(self.objects[name].weak)}
        } for name in sorted(live)}
        return {'forwarding': forwarding, 'records': records, 'used': cursor}

    def minor_live(self, young, roots, remembered_targets):
        young = frozenset(young)
        if not young <= self.objects.keys():
            raise ValueError('known young set required')
        starts = self.roots(roots) | self.roots(remembered_targets)
        seen = set()
        pending = deque(sorted(starts & young))
        while pending:
            name = pending.popleft()
            if name in seen:
                continue
            seen.add(name)
            pending.extend(sorted((self.objects[name].strong & young) - seen))
        return frozenset(seen)


class IncrementalMark:
    """Single-threaded schedule illustrating an insertion-update barrier only.

    No allocation/removal, weak processing, SATB, CPU races or real runtime
    protocol. store() mutates this private modeled graph, not the source Heap.
    """
    def __init__(self, heap, roots):
        self.objects = dict(heap.objects)
        self.gray = deque(sorted(heap.roots(roots)))
        self.discovered = set(self.gray)
        self.black = set()

    def step(self):
        if not self.gray:
            return False
        name = self.gray.popleft()
        for target in sorted(self.objects[name].strong - self.discovered):
            self.gray.append(target)
            self.discovered.add(target)
        self.black.add(name)
        return True

    def store(self, owner, targets, *, insertion_barrier):
        targets = frozenset(targets)
        if owner not in self.objects or not targets <= self.objects.keys():
            raise ValueError('existing owner and targets required')
        self.objects[owner] = replace(self.objects[owner], strong=targets)
        if insertion_barrier and owner in self.black:
            for target in sorted(targets - self.discovered):
                self.gray.append(target)
                self.discovered.add(target)

    def finish(self):
        while self.step():
            pass
        return frozenset(self.black)
