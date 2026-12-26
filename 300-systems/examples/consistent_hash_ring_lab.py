from __future__ import annotations

import bisect
import hashlib
import statistics
from collections import Counter


def stable_hash32(key: str) -> int:
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


class ConsistentHashRing:
    def __init__(self, nodes: list[str] | None = None, vnodes_per_node: int = 128) -> None:
        if vnodes_per_node < 1:
            raise ValueError("vnodes_per_node must be >= 1")
        self.vnodes_per_node = vnodes_per_node
        self._positions: list[int] = []
        self._owners: dict[int, str] = {}
        self._nodes: set[str] = set()
        for node in nodes or []:
            self.add_node(node)

    def add_node(self, node: str) -> None:
        if node in self._nodes:
            return
        self._nodes.add(node)
        for vnode_idx in range(self.vnodes_per_node):
            token = stable_hash32(f"{node}#vnode-{vnode_idx}")
            while token in self._owners:
                token = (token + 1) & 0xFFFFFFFF
            bisect.insort(self._positions, token)
            self._owners[token] = node

    def remove_node(self, node: str) -> None:
        if node not in self._nodes:
            return
        self._nodes.remove(node)
        kept_positions = []
        for token in self._positions:
            if self._owners[token] == node:
                del self._owners[token]
            else:
                kept_positions.append(token)
        self._positions = kept_positions

    def get_node(self, key: str) -> str:
        if not self._positions:
            raise RuntimeError("Hash ring has no nodes")
        key_hash = stable_hash32(key)
        idx = bisect.bisect_left(self._positions, key_hash)
        if idx == len(self._positions):
            idx = 0
        return self._owners[self._positions[idx]]


def modulo_shard(key: str, nodes: list[str]) -> str:
    return nodes[stable_hash32(key) % len(nodes)]


def run_demo() -> dict[str, float]:
    keys = [f"user:{i}" for i in range(20000)]
    initial_nodes = ["shard-a", "shard-b", "shard-c"]
    expanded_nodes = initial_nodes + ["shard-d"]

    mod_before = {k: modulo_shard(k, initial_nodes) for k in keys}
    mod_after = {k: modulo_shard(k, expanded_nodes) for k in keys}
    mod_moved = sum(1 for k in keys if mod_before[k] != mod_after[k]) / len(keys)

    ring_low = ConsistentHashRing(initial_nodes, vnodes_per_node=1)
    dist_low = Counter(ring_low.get_node(k) for k in keys)
    skew_low = statistics.pstdev(dist_low.values()) / (len(keys) / len(initial_nodes))

    ring = ConsistentHashRing(initial_nodes, vnodes_per_node=128)
    ring_before = {k: ring.get_node(k) for k in keys}
    dist_high = Counter(ring_before.values())
    skew_high = statistics.pstdev(dist_high.values()) / (len(keys) / len(initial_nodes))

    ring.add_node("shard-d")
    ring_after = {k: ring.get_node(k) for k in keys}
    ring_moved = sum(1 for k in keys if ring_before[k] != ring_after[k]) / len(keys)

    return {
        "modulo_moved_fraction": mod_moved,
        "ring_moved_fraction": ring_moved,
        "skew_1_vnode": skew_low,
        "skew_128_vnodes": skew_high,
    }


if __name__ == "__main__":
    results = run_demo()
    print(f"Naive modulo (3 -> 4 shards) keys moved:       {results['modulo_moved_fraction']:.1%}")
    print(f"Consistent ring (3 -> 4 shards) keys moved:    {results['ring_moved_fraction']:.1%}")
    print(f"Shard load relative std dev (1 vnode/node):    {results['skew_1_vnode']:.1%}")
    print(f"Shard load relative std dev (128 vnodes/node): {results['skew_128_vnodes']:.1%}")
