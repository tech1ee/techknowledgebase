"""Small deterministic models, not a distributed database or a Raft implementation.

Run test_distributed_guarantees_lab.py for legal histories and counterexamples.
All state is in memory. Durability, authenticated membership and fault recovery
must be supplied by a real implementation; this module makes no such claims.
"""
from dataclasses import dataclass
from itertools import combinations
from typing import Mapping


@dataclass(frozen=True)
class Op:
    client: str
    kind: str
    start: int
    end: int
    value: int


def register_witness(ops: list[Op], *, real_time: bool = True,
                     initial: int = 0) -> tuple[int, ...] | None:
    """Find a legal order for at most nine completed single-register operations.

    real_time=False tests sequential consistency for sequential clients.
    Invocation/response positions are observations in a history, not clock values
    collected independently from unsynchronized hosts. None means no witness.
    Pending operations and transactions deliberately fall outside this checker.
    """
    if len(ops) > 9:
        raise ValueError('bounded teaching checker: at most nine operations')
    for op in ops:
        if op.kind not in ('read', 'write') or op.start >= op.end:
            raise ValueError('expected a completed read/write interval')
    for a, b in combinations(ops, 2):
        if a.client == b.client and max(a.start, b.start) < min(a.end, b.end):
            raise ValueError('each modeled client must be sequential')
    predecessors = []
    for b in ops:
        predecessors.append({i for i, a in enumerate(ops)
                             if a.end <= b.start
                             and (real_time or a.client == b.client)})

    def visit(order: tuple[int, ...], value: int) -> tuple[int, ...] | None:
        if len(order) == len(ops):
            return order
        done = set(order)
        for i, op in enumerate(ops):
            if i in done or not predecessors[i] <= done:
                continue
            if op.kind == 'read' and op.value != value:
                continue
            result = visit(order + (i,), op.value if op.kind == 'write' else value)
            if result is not None:
                return result
        return None

    return visit((), initial)


def quorum_pairs(n: int, w: int, r: int):
    if not (1 <= w <= n and 1 <= r <= n):
        raise ValueError('quorum sizes must lie between one and n')
    return [(frozenset(a), frozenset(b))
            for a in combinations(range(n), w)
            for b in combinations(range(n), r)]


def _counts(vector: Mapping[str, int]) -> dict[str, int]:
    if any(not isinstance(k, str) or not k or type(v) is not int or v < 0
           for k, v in vector.items()):
        raise ValueError('nonempty replica IDs and nonnegative integer counts required')
    return {k: v for k, v in vector.items() if v != 0}


def vector_relation(left: Mapping[str, int], right: Mapping[str, int]) -> str:
    a, b = _counts(left), _counts(right)
    keys = a.keys() | b.keys()
    less = any(a.get(k, 0) < b.get(k, 0) for k in keys)
    greater = any(a.get(k, 0) > b.get(k, 0) for k in keys)
    return 'concurrent' if less and greater else ('before' if less else 'after' if greater else 'equal')


def join_counts(left: Mapping[str, int], right: Mapping[str, int]) -> dict[str, int]:
    a, b = _counts(left), _counts(right)
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in a.keys() | b.keys()}


class GCounter:
    """Exactly one serialized writer per replica ID; no ID reuse after state loss."""
    def __init__(self, replica: str):
        if not isinstance(replica, str) or not replica:
            raise ValueError('replica ID required')
        self.replica = replica
        self.counts: dict[str, int] = {}

    def increment(self, amount: int = 1) -> None:
        if type(amount) is not int or amount <= 0:
            raise ValueError('positive integer increment required')
        self.counts[self.replica] = self.counts.get(self.replica, 0) + amount

    def merge(self, other: 'GCounter') -> None:
        self.counts = join_counts(self.counts, other.counts)

    @property
    def value(self) -> int:
        return sum(self.counts.values())


@dataclass(frozen=True)
class LWW:
    timestamp: int
    writer: str
    value: str


def merge_lww(a: LWW, b: LWW) -> LWW:
    """Unique (timestamp, writer) per update; wall time alone is not a total order."""
    if (a.timestamp, a.writer) == (b.timestamp, b.writer) and a.value != b.value:
        raise ValueError('one update identifier must not describe two values')
    return max((a, b), key=lambda x: (x.timestamp, x.writer))


class FencedRegister:
    """Model an atomic resource-side token comparison plus mutation.

    Issuance/authentication are assumed. Equal tokens allow multiple writes by
    the same owner; fencing is not duplicate suppression or operation ordering.
    """
    def __init__(self):
        self.highest = 0
        self.value = None

    def write(self, token: int, value: str) -> bool:
        if type(token) is not int or token <= 0:
            raise ValueError('positive fencing token required')
        if token < self.highest:
            return False
        self.highest, self.value = token, value
        return True


def raft_log_eligible(candidate_last_term: int, candidate_last_index: int,
                      voter_last_term: int, voter_last_index: int) -> bool:
    """Only Raft's log freshness predicate; not a complete RequestVote handler."""
    return (candidate_last_term, candidate_last_index) >= (voter_last_term, voter_last_index)


def raft_direct_commit(current_term: int, entry_term: int,
                       acknowledgers: set[str], voters: set[str]) -> bool:
    """One fixed voting configuration, durable matching entry acknowledgments.

    A previous-term entry may be committed indirectly by committing a later
    current-term entry. This function only models direct replica counting.
    """
    if not voters or not acknowledgers <= voters:
        raise ValueError('acknowledgers must belong to the fixed voting configuration')
    return entry_term == current_term and len(acknowledgers) >= len(voters) // 2 + 1


class FixedEscrow:
    """Static allocation model, not a full bounded-counter CRDT.

    Each owner must serialize and durably retain its own spending. Transfers,
    restarts and receipts are deliberately absent; retries are new purchases.
    """
    def __init__(self, allocations: Mapping[str, int]):
        self.allocations = dict(allocations)
        _counts(self.allocations)
        self.used = {owner: 0 for owner in allocations}

    def spend(self, owner: str, amount: int) -> bool:
        if owner not in self.used or type(amount) is not int or amount <= 0:
            raise ValueError('known owner and positive integer amount required')
        if self.used[owner] + amount > self.allocations[owner]:
            return False
        self.used[owner] += amount
        return True
