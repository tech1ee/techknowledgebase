import itertools
import unittest
from distributed_guarantees_lab import (
    Op, register_witness, quorum_pairs, vector_relation, join_counts, GCounter,
    LWW, merge_lww, FencedRegister, raft_log_eligible, raft_direct_commit, FixedEscrow,
)


class RegisterHistories(unittest.TestCase):
    def test_completed_write_excludes_later_stale_read(self):
        h = [Op('a', 'write', 0, 1, 1), Op('b', 'read', 2, 3, 0)]
        self.assertIsNone(register_witness(h))
        self.assertEqual(register_witness(h, real_time=False), (1, 0))

    def test_overlapping_write_allows_old_or_new_read(self):
        for value in (0, 1):
            h = [Op('a', 'write', 0, 4, 1), Op('b', 'read', 1, 3, value)]
            self.assertIsNotNone(register_witness(h))

    def test_same_client_cannot_forget_own_completed_write(self):
        h = [Op('a', 'write', 0, 1, 1), Op('a', 'read', 2, 3, 0)]
        self.assertIsNone(register_witness(h, real_time=False))

    def test_new_old_inversion_has_no_linearization(self):
        h = [Op('w', 'write', 0, 9, 1), Op('r1', 'read', 1, 2, 1),
             Op('r2', 'read', 3, 4, 0)]
        self.assertIsNone(register_witness(h))

    def test_two_atomic_reads_and_writes_do_not_make_atomic_increment(self):
        h = [Op('a', 'read', 0, 1, 0), Op('b', 'read', 2, 3, 0),
             Op('a', 'write', 4, 5, 1), Op('b', 'write', 6, 7, 1),
             Op('c', 'read', 8, 9, 1)]
        self.assertIsNotNone(register_witness(h))
        self.assertEqual(h[-1].value, 1)  # Two intended increments, one survives.

    def test_bad_histories_and_bounded_search(self):
        for h in ([Op('a', 'read', 2, 1, 0)],
                  [Op('a', 'read', 0, 4, 0), Op('a', 'read', 1, 3, 0)],
                  [Op(str(i), 'read', i * 2, i * 2 + 1, 0) for i in range(10)]):
            with self.assertRaises(ValueError): register_witness(h)
        self.assertEqual(register_witness([]), ())


class QuorumAndVersions(unittest.TestCase):
    def test_intersection_equivalence_for_all_small_sizes(self):
        for n in range(1, 7):
            for w in range(1, n + 1):
                for r in range(1, n + 1):
                    self.assertEqual(all(a & b for a, b in quorum_pairs(n, w, r)), w + r > n)

    def test_sloppy_membership_breaks_original_universe_assumption(self):
        home = {'a', 'b', 'c'}
        write, read = {'a', 'spare'}, {'b', 'c'}
        self.assertGreater(len(write) + len(read), len(home))
        self.assertFalse(write & read)

    def test_partial_write_new_old_inversion(self):
        replicas = {'a': 1, 'b': 0, 'c': 0}  # Writer has reached only a.
        self.assertEqual(max(replicas[x] for x in ('a', 'b')), 1)
        self.assertEqual(max(replicas[x] for x in ('b', 'c')), 0)
        replicas['b'] = 1  # Read-back to quorum before returning the first read.
        self.assertEqual(max(replicas[x] for x in ('b', 'c')), 1)

    def test_vector_missing_components_equal_before_after_concurrent(self):
        self.assertEqual(vector_relation({'a': 1}, {'a': 1, 'b': 0}), 'equal')
        self.assertEqual(vector_relation({'a': 1}, {'a': 1, 'b': 1}), 'before')
        self.assertEqual(vector_relation({'a': 2}, {'a': 1}), 'after')
        self.assertEqual(vector_relation({'a': 2}, {'b': 1}), 'concurrent')
        with self.assertRaises(ValueError): vector_relation({'a': -1}, {})

    def test_lww_equal_timestamp_has_deterministic_tie_break(self):
        a, b = LWW(100, 'a', 'red'), LWW(100, 'b', 'blue')
        self.assertEqual(merge_lww(a, b), merge_lww(b, a))
        self.assertEqual(merge_lww(a, b), b)
        with self.assertRaises(ValueError): merge_lww(a, LWW(100, 'a', 'blue'))

    def test_clock_skew_can_discard_a_later_real_world_write(self):
        earlier = LWW(500, 'fast-clock', 'old')
        later = LWW(400, 'slow-clock', 'new')
        self.assertEqual(merge_lww(earlier, later).value, 'old')

    def test_deleting_presence_without_metadata_resurrects(self):
        current, offline = set(), {'item'}
        self.assertEqual(current | offline, {'item'})
        tombstones = {'item'}
        self.assertEqual((current | offline) - tombstones, set())


class MergeAndRights(unittest.TestCase):
    def test_gcounter_concurrent_increments_and_duplicate_delivery(self):
        a, b = GCounter('a'), GCounter('b')
        a.increment(5); b.increment(3)
        a.merge(b); a.merge(b); b.merge(a)
        self.assertEqual((a.value, b.value), (8, 8))

    def test_join_laws_on_all_small_vectors(self):
        states = [{'a': a, 'b': b} for a in range(3) for b in range(3)]
        for a, b, c in itertools.product(states, repeat=3):
            self.assertEqual(join_counts(a, a), join_counts(a, {}))
            self.assertEqual(join_counts(a, b), join_counts(b, a))
            self.assertEqual(join_counts(join_counts(a, b), c), join_counts(a, join_counts(b, c)))

    def test_counter_rejects_decrements_and_nonintegers(self):
        for identity in ('', 7, None):
            with self.assertRaises(ValueError): GCounter(identity)
        a = GCounter('a')
        for amount in (0, -1, True, 1.5):
            with self.assertRaises(ValueError): a.increment(amount)

    def test_two_writers_reusing_replica_id_lose_an_increment(self):
        a, b = GCounter('same-id'), GCounter('same-id')
        a.increment(); b.increment(); a.merge(b)
        self.assertEqual(a.value, 1)  # Violated the one-writer-per-component assumption.

    def test_local_balance_checks_do_not_enforce_global_bound(self):
        initial = 150
        self.assertGreaterEqual(initial - 100, 0)
        self.assertEqual(initial - 100 - 100, -50)

    def test_static_rights_preserve_bound_but_reject_with_remote_stock(self):
        stock = FixedEscrow({'east': 60, 'west': 40})
        self.assertTrue(stock.spend('east', 60))
        self.assertFalse(stock.spend('east', 1))
        self.assertEqual(sum(stock.allocations.values()) - sum(stock.used.values()), 40)
        self.assertTrue(stock.spend('west', 40))
        self.assertFalse(stock.spend('west', 1))
        self.assertEqual(sum(stock.used.values()), 100)


class Leadership(unittest.TestCase):
    def test_fence_rejects_resumed_old_holder_after_new_owner_writes(self):
        resource = FencedRegister()
        self.assertTrue(resource.write(33, 'old owner first write'))
        self.assertTrue(resource.write(34, 'new owner'))
        self.assertFalse(resource.write(33, 'late old owner'))
        self.assertEqual(resource.value, 'new owner')

    def test_fence_alone_does_not_know_that_a_lease_expired(self):
        resource = FencedRegister()
        self.assertTrue(resource.write(33, 'late but no newer token observed'))
        self.assertTrue(resource.write(33, 'same owner again'))
        with self.assertRaises(ValueError): resource.write(0, 'invalid')

    def test_raft_term_precedes_log_length(self):
        self.assertTrue(raft_log_eligible(4, 3, 3, 100))
        self.assertFalse(raft_log_eligible(3, 100, 4, 3))
        self.assertFalse(raft_log_eligible(4, 2, 4, 3))

    def test_raft_majority_alone_cannot_directly_commit_previous_term(self):
        voters = {'a', 'b', 'c'}
        self.assertTrue(raft_direct_commit(4, 4, {'a', 'b'}, voters))
        self.assertFalse(raft_direct_commit(4, 3, {'a', 'b'}, voters))
        self.assertFalse(raft_direct_commit(4, 4, {'a'}, voters))
        with self.assertRaises(ValueError): raft_direct_commit(4, 4, {'spare'}, voters)


if __name__ == '__main__':
    unittest.main()
