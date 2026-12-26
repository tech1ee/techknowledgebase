import random
import unittest
from allocation_model import Arena


class AllocationContracts(unittest.TestCase):
    def test_exact_capacity(self):
        a = Arena(16); block = a.allocate(16)
        self.assertIsNotNone(block); self.assertIsNone(a.allocate(1)); self.assertEqual(a.statistics()['total_free'], 0)
    def test_external_fragmentation_despite_total_space(self):
        a = Arena(32); blocks = [a.allocate(8) for _ in range(4)]
        a.release(blocks[0]); a.release(blocks[2])
        self.assertEqual(a.statistics()['total_free'], 16); self.assertEqual(a.statistics()['largest_free'], 8)
        self.assertIsNone(a.allocate(12))
    def test_coalescing_restores_large_request(self):
        a = Arena(32); blocks = [a.allocate(8) for _ in range(4)]
        for index in (0, 2, 1): a.release(blocks[index])
        self.assertEqual(a.statistics()['largest_free'], 24); self.assertEqual(a.allocate(20).start, 0)
    def test_internal_alignment_slack(self):
        a = Arena(32, 8); block = a.allocate(9)
        self.assertEqual((block.requested, block.reserved), (9, 16)); self.assertEqual(a.statistics()['internal_slack'], 7)
    def test_alignment_at_every_allocation(self):
        a = Arena(64, 8); blocks = [a.allocate(n) for n in (1, 9, 3)]
        self.assertEqual([x.start for x in blocks], [0, 8, 24])
    def test_first_and_best_choose_different_holes(self):
        starts = []
        for policy in ('first', 'best'):
            a = Arena(64, strategy=policy); blocks = [a.allocate(n) for n in (24, 8, 16, 16)]
            a.release(blocks[0]); a.release(blocks[2]); starts.append(a.allocate(12).start)
        self.assertEqual(starts, [0, 32])
    def test_best_fit_tie_uses_lower_address(self):
        a = Arena(32, strategy='best'); blocks = [a.allocate(8) for _ in range(4)]
        a.release(blocks[2]); a.release(blocks[0]); self.assertEqual(a.allocate(4).start, 0)
    def test_best_fit_not_universal_winner(self):
        outcomes = []
        for policy in ('first', 'best'):
            a = Arena(64, strategy=policy); blocks = [a.allocate(n) for n in (24, 8, 16, 16)]
            a.release(blocks[0]); a.release(blocks[2]); small = a.allocate(12)
            self.assertIsNotNone(a.allocate(16))
            outcomes.append((small.start, a.allocate(12) is not None))
        self.assertEqual(outcomes, [(0, True), (32, False)])  # A different request sequence favors first fit.
    def test_release_order_converges_to_one_range(self):
        for order in ((0, 1, 2), (2, 0, 1), (1, 2, 0)):
            a = Arena(24); blocks = [a.allocate(8) for _ in range(3)]
            for index in order: a.release(blocks[index])
            self.assertEqual(a.free, [(0, 24)])
    def test_failure_preserves_state(self):
        a = Arena(16); a.allocate(12); before = a.statistics()
        self.assertIsNone(a.allocate(8)); self.assertEqual(a.statistics(), before)
    def test_double_release_refused(self):
        a = Arena(16); block = a.allocate(8); a.release(block)
        with self.assertRaises(ValueError): a.release(block)
    def test_reused_offset_has_new_identity(self):
        a = Arena(16); old = a.allocate(8); a.release(old); new = a.allocate(8)
        self.assertEqual(old.start, new.start); self.assertNotEqual(old.generation, new.generation)
        with self.assertRaises(ValueError): a.release(old)
        self.assertEqual(a.statistics()['reserved_live'], 8)
    def test_foreign_arena_refused(self):
        a, b = Arena(16), Arena(16)
        with self.assertRaises(ValueError): b.release(a.allocate(8))
    def test_deterministic_mixed_trace_preserves_partition(self):
        rng = random.Random(71)
        for policy in ('first', 'best'):
            a = Arena(128, 8, policy); live = []
            for _ in range(200):
                if live and rng.random() < .5: a.release(live.pop(rng.randrange(len(live))))
                else:
                    block = a.allocate(rng.randint(1, 40))
                    if block: live.append(block)
                a.validate(); stats = a.statistics()
                self.assertEqual(stats['reserved_live'] + stats['total_free'], 128)
            for block in live: a.release(block)
            self.assertEqual(a.free, [(0, 128)])
    def test_invalid_size(self):
        with self.assertRaises(ValueError): Arena(16).allocate(0)
    def test_invalid_alignment(self):
        with self.assertRaises(ValueError): Arena(24, 3)
    def test_invalid_strategy(self):
        with self.assertRaises(ValueError): Arena(16, strategy='magic')


if __name__ == '__main__': unittest.main()
