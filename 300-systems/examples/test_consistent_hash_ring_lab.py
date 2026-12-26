import unittest

from consistent_hash_ring_lab import ConsistentHashRing, run_demo


class TestConsistentHashRingLab(unittest.TestCase):
    def test_minimal_key_movement_on_scale_out(self) -> None:
        results = run_demo()
        self.assertGreater(results["modulo_moved_fraction"], 0.70)
        self.assertGreater(results["ring_moved_fraction"], 0.18)
        self.assertLess(results["ring_moved_fraction"], 0.32)

    def test_virtual_nodes_reduce_distribution_skew(self) -> None:
        results = run_demo()
        self.assertLess(results["skew_128_vnodes"], 0.12)
        self.assertLess(results["skew_128_vnodes"], results["skew_1_vnode"])

    def test_remove_node_moves_only_departing_keys(self) -> None:
        ring = ConsistentHashRing(["n1", "n2", "n3", "n4"], vnodes_per_node=64)
        keys = [f"k:{i}" for i in range(4000)]
        before = {k: ring.get_node(k) for k in keys}
        ring.remove_node("n4")
        after = {k: ring.get_node(k) for k in keys}
        for key in keys:
            if before[key] != "n4":
                self.assertEqual(before[key], after[key])
            else:
                self.assertNotEqual(after[key], "n4")


if __name__ == "__main__":
    unittest.main()
