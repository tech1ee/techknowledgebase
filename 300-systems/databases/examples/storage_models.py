"""Small executable storage models; not a database or a performance simulator."""
from dataclasses import dataclass
from hashlib import sha256
from math import ceil, log

TOMBSTONE = object()
MISSING = object()


class Runs:
    """Newest run first; no snapshots, concurrency, persistence, or partial compaction."""
    def __init__(self):
        self.mem = {}
        self.runs = []

    def put(self, key, value):
        self.mem[key] = value

    def delete(self, key):
        self.mem[key] = TOMBSTONE

    def flush(self):
        if self.mem:
            self.runs.insert(0, self.mem)
            self.mem = {}

    def get(self, key):
        for run in [self.mem, *self.runs]:
            if key in run:
                value = run[key]
                return MISSING if value is TOMBSTONE else value
        return MISSING

    def compact_all(self):
        # Include every older run before dropping a deletion marker.
        merged = {}
        for run in reversed(self.runs):
            merged.update(run)
        self.runs = [{k: v for k, v in merged.items() if v is not TOMBSTONE}]


class Bloom:
    """Deterministic educational Bloom filter. Keys are bytes; no deletion."""
    def __init__(self, expected_items, false_positive_rate):
        if expected_items <= 0 or not 0 < false_positive_rate < 1:
            raise ValueError('positive capacity and probability strictly between 0 and 1 required')
        self.bits = ceil(-expected_items * log(false_positive_rate) / log(2) ** 2)
        self.hashes = max(1, round(self.bits / expected_items * log(2)))
        self.data = bytearray(ceil(self.bits / 8))

    def positions(self, key):
        if not isinstance(key, bytes):
            raise TypeError('keys must be bytes')
        for i in range(self.hashes):
            digest = sha256(i.to_bytes(4, 'big') + key).digest()
            yield int.from_bytes(digest, 'big') % self.bits

    def add(self, key):
        for p in self.positions(key):
            self.data[p // 8] |= 1 << (p % 8)

    def might_contain(self, key):
        return all(self.data[p // 8] & (1 << (p % 8)) for p in self.positions(key))


def inner_hash_join(left, right):
    """Rows are (key, payload); SQL-style equality: NULL (None) never matches."""
    buckets = {}
    for key, payload in right:
        if key is not None:
            buckets.setdefault(key, []).append(payload)
    return [(key, lvalue, rvalue)
            for key, lvalue in left if key is not None
            for rvalue in buckets.get(key, [])]


@dataclass
class WalPage:
    """Order constraints only: LSNs represent completed records in one log stream."""
    page_lsn: int = 0
    durable_lsn: int = 0

    def change_in_memory(self, lsn):
        if lsn <= self.page_lsn:
            raise ValueError('page update LSN must advance')
        self.page_lsn = lsn

    def flush_log(self, lsn):
        if lsn < self.durable_lsn:
            raise ValueError('durable log position cannot retreat')
        self.durable_lsn = lsn

    def flush_page(self):
        if self.durable_lsn < self.page_lsn:
            raise RuntimeError('write-ahead rule violated')
        return self.page_lsn

    def acknowledge_durable_commit(self, commit_lsn):
        if self.durable_lsn < commit_lsn:
            raise RuntimeError('commit record is not durable')
        return commit_lsn


def ring_owner(key, tokens):
    """Sorted distinct (integer token, owner) pairs on a 256-bit ring."""
    from bisect import bisect_left
    if (not tokens or tokens != sorted(tokens)
            or len({t for t, _ in tokens}) != len(tokens)
            or any(not isinstance(t, int) or not 0 <= t < 2 ** 256 for t, _ in tokens)):
        raise ValueError('sorted distinct nonempty token list required')
    point = int.from_bytes(sha256(key.encode()).digest(), 'big')
    i = bisect_left([t for t, _ in tokens], point)
    return tokens[i % len(tokens)][1]


def distributed_top_k(shards, k):
    """Rows (score, globally_unique_id); descending total order, fixed snapshot."""
    if k < 0:
        raise ValueError('k must be nonnegative')
    candidates = [row for shard in shards for row in sorted(shard, reverse=True)[:k]]
    return sorted(candidates, reverse=True)[:k]
