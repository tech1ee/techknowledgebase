import unittest
from itertools import product
from storage_models import Runs, MISSING, TOMBSTONE, Bloom, inner_hash_join, WalPage, ring_owner, distributed_top_k


class StorageTests(unittest.TestCase):
    def test_falsey_values_survive_flush(self):
        for value in [0, False, '', None, []]:
            db = Runs(); db.put('k', value); db.flush()
            self.assertEqual(db.get('k'), value)
            self.assertIs(db.get('absent'), MISSING)

    def test_newest_wins_and_delete_survives_old_data(self):
        db = Runs(); db.put('k', 1); db.flush(); db.put('k', 2); db.flush()
        self.assertEqual(db.get('k'), 2)
        db.delete('k'); db.flush()
        self.assertIs(db.get('k'), MISSING)
        db.compact_all(); self.assertIs(db.get('k'), MISSING)
        db.put('k', 3); self.assertEqual(db.get('k'), 3)

    def test_partial_tombstone_removal_resurrects_data(self):
        db = Runs(); db.put('k', 1); db.flush(); db.delete('k'); db.flush()
        self.assertIs(db.runs[0]['k'], TOMBSTONE)
        db.runs[0].pop('k')  # Deliberately broken partial compaction.
        self.assertEqual(db.get('k'), 1)

    def test_compaction_matches_reference_history(self):
        for actions in product(['put0', 'put1', 'delete'], repeat=5):
            db = Runs(); expected = MISSING
            for action in actions:
                if action == 'delete': db.delete('k'); expected = MISSING
                else: expected = int(action[-1]); db.put('k', expected)
                db.flush()
            before = db.get('k'); db.compact_all()
            self.assertIs(db.get('k'), MISSING) if expected is MISSING else self.assertEqual(db.get('k'), expected)
            self.assertEqual(db.get('k'), before)

    def test_bloom_capacity_units(self):
        b = Bloom(1_000_000, .01)
        self.assertEqual(b.bits, 9585059)
        self.assertEqual(len(b.data), 1198133)
        self.assertEqual(b.hashes, 7)

    def test_bloom_no_false_negatives(self):
        b = Bloom(500, .01)
        keys = [str(i).encode() for i in range(500)]
        for key in keys: b.add(key)
        for key in keys: self.assertTrue(b.might_contain(key))

    def test_bloom_positive_is_not_proof(self):
        b = Bloom(1, .5); b.add(b'present')
        self.assertTrue(any(b.might_contain(str(i).encode()) for i in range(100)))

    def test_bloom_input_contract(self):
        for n, p in [(0, .1), (1, 0), (1, 1)]:
            with self.assertRaises(ValueError): Bloom(n, p)
        with self.assertRaises(TypeError): Bloom(1, .1).add('string')

    def test_hash_join_duplicate_and_null_semantics(self):
        left = [(1, 'a'), (1, 'b'), (None, 'null-left'), (2, 'c')]
        right = [(1, 'x'), (1, 'y'), (None, 'null-right'), (3, 'z')]
        oracle = [(k, a, b) for k, a in left for j, b in right if k is not None and j is not None and k == j]
        self.assertEqual(inner_hash_join(left, right), oracle)
        self.assertEqual(len(oracle), 4)

    def test_hash_join_empty(self):
        self.assertEqual(inner_hash_join([(1, 'a')], []), [])
        self.assertEqual(inner_hash_join([], [(1, 'b')]), [])

    def test_memory_can_change_before_log_flush(self):
        p = WalPage(); p.change_in_memory(10)
        self.assertEqual(p.durable_lsn, 0)
        with self.assertRaises(RuntimeError): p.flush_page()
        p.flush_log(10); self.assertEqual(p.flush_page(), 10)

    def test_commit_ack_requires_commit_record(self):
        p = WalPage(); p.change_in_memory(10); p.flush_log(10)
        with self.assertRaises(RuntimeError): p.acknowledge_durable_commit(11)
        p.flush_log(11); self.assertEqual(p.acknowledge_durable_commit(11), 11)

    def test_log_positions_cannot_retreat(self):
        p = WalPage(10, 10)
        with self.assertRaises(ValueError): p.change_in_memory(10)
        with self.assertRaises(ValueError): p.flush_log(9)

    def test_ring_addition_moves_only_to_new_owner(self):
        span = 2 ** 256
        old = [(span // 4, 'A'), (span // 2, 'B'), (3 * span // 4, 'C')]
        new = sorted(old + [(span // 3, 'D')]); moved = 0
        for i in range(1000):
            a, b = ring_owner(str(i), old), ring_owner(str(i), new)
            if a != b: self.assertEqual(b, 'D'); moved += 1
        self.assertGreater(moved, 0); self.assertLess(moved, 1000)

    def test_ring_wrap_and_input_contract(self):
        self.assertEqual(ring_owner('anything', [(0, 'only')]), 'only')
        for tokens in [[], [(2, 'A'), (1, 'B')], [(1, 'A'), (1, 'B')], [(-1, 'A')], [(2 ** 256, 'A')]]:
            with self.assertRaises(ValueError): ring_owner('k', tokens)

    def test_top_k_matches_global_sort_including_ties(self):
        shards = [[(i % 4, i) for i in range(s, 50, 3)] for s in range(3)]
        for k in [0, 1, 5, 50, 100]:
            self.assertEqual(distributed_top_k(shards, k), sorted(sum(shards, []), reverse=True)[:k])
        with self.assertRaises(ValueError): distributed_top_k(shards, -1)

    def test_uniform_keys_do_not_imply_uniform_work(self):
        tokens = [(2 ** 254, 'A'), (2 ** 255, 'B'), (3 * 2 ** 254, 'C')]
        load = dict.fromkeys(['A', 'B', 'C'], 0)
        for i in range(1000): load[ring_owner(str(i), tokens)] += 1
        load[ring_owner('hot-tenant', tokens)] += 100_000
        self.assertGreater(max(load.values()) / sum(load.values()), .99)


if __name__ == '__main__': unittest.main()
