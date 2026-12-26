import unittest
from tracing_models import Heap, Object, IncrementalMark


def obj(*strong, size=1, weak=()):
    return Object(size, frozenset(strong), frozenset(weak))


class Reachability(unittest.TestCase):
    def test_root_chain(self):
        self.assertEqual(Heap({'a': obj('b'), 'b': obj(), 'c': obj()}).trace(['a']), {'a', 'b'})
    def test_unreachable_cycle(self):
        self.assertEqual(Heap({'a': obj('b'), 'b': obj('a')}).unreachable([]), {'a', 'b'})
    def test_rooted_cycle(self):
        self.assertEqual(Heap({'a': obj('b'), 'b': obj('a')}).trace(['a']), {'a', 'b'})
    def test_weak_does_not_keep_target(self):
        self.assertEqual(Heap({'a': obj(weak=['b']), 'b': obj()}).trace(['a']), {'a'})
    def test_diamond_shared_identity(self):
        self.assertEqual(Heap({'a': obj('b', 'c'), 'b': obj('d'), 'c': obj('d'), 'd': obj(size=9)}).copy_live(['a'], 12)['used'], 12)
    def test_empty_heap(self):
        self.assertEqual(Heap({}).trace([]), set())
    def test_unknown_root_refused(self):
        with self.assertRaises(ValueError): Heap({}).trace(['missing'])
    def test_dangling_modeled_edge_refused(self):
        with self.assertRaises(ValueError): Heap({'a': obj('missing')})
    def test_nonpositive_size_refused(self):
        with self.assertRaises(ValueError): Heap({'a': obj(size=0)})
    def test_naive_rc_collects_acyclic_garbage(self):
        self.assertEqual(Heap({'a': obj('b'), 'b': obj()}).rc_retained([]), set())
    def test_naive_rc_retains_unreachable_cycle(self):
        h = Heap({'a': obj('b'), 'b': obj('a')})
        self.assertEqual(h.trace([]), set()); self.assertEqual(h.rc_retained([]), {'a', 'b'})
    def test_weak_back_edge_breaks_naive_count_cycle(self):
        self.assertEqual(Heap({'a': obj('b'), 'b': obj(weak=['a'])}).rc_retained([]), set())
    def test_rooted_rc_chain(self):
        self.assertEqual(Heap({'a': obj('b'), 'b': obj()}).rc_retained(['a']), {'a', 'b'})


class Relocation(unittest.TestCase):
    def test_forwarding_preserves_shared_target(self):
        h = Heap({'a': obj('b', size=3), 'b': obj(size=5), 'c': obj('b', size=2)})
        copied = h.copy_live(['a', 'c'], 10)
        self.assertEqual(copied['records'][0]['strong'], (3,)); self.assertEqual(copied['records'][8]['strong'], (3,))
    def test_cycle_rewrites_both_edges(self):
        copied = Heap({'a': obj('b', size=3), 'b': obj('a', size=2)}).copy_live(['a'], 5)
        self.assertEqual(copied['records'][0]['strong'], (3,)); self.assertEqual(copied['records'][3]['strong'], (0,))
    def test_dead_weak_target_clears(self):
        copied = Heap({'a': obj(weak=['b']), 'b': obj()}).copy_live(['a'], 1)
        self.assertEqual(copied['records'][0]['weak'], {'b': None})
    def test_live_weak_target_relocated(self):
        copied = Heap({'a': obj(weak=['b']), 'b': obj()}).copy_live(['a', 'b'], 2)
        self.assertEqual(copied['records'][0]['weak'], {'b': 1})
    def test_capacity_refusal_preserves_source(self):
        h = Heap({'a': obj('b', size=3), 'b': obj(size=2)})
        with self.assertRaises(ValueError): h.copy_live(['a'], 4)
        self.assertEqual(h.trace(['a']), {'a', 'b'})
    def test_unreachable_bytes_need_no_to_space(self):
        self.assertEqual(Heap({'a': obj(), 'dead': obj(size=100)}).copy_live(['a'], 1)['used'], 1)


class PartialAndIncremental(unittest.TestCase):
    def test_remembered_old_to_young_retains(self):
        h = Heap({'old': obj('young'), 'young': obj()})
        self.assertEqual(h.minor_live({'young'}, {'old'}, {'young'}), {'young'})
    def test_missing_remembered_edge_can_miss_live_young(self):
        h = Heap({'old': obj('young'), 'young': obj()})
        self.assertIn('young', h.trace({'old'})); self.assertEqual(h.minor_live({'young'}, {'old'}, set()), set())
    def test_young_chain_followed(self):
        h = Heap({'a': obj('b'), 'b': obj(), 'old': obj()})
        self.assertEqual(h.minor_live({'a', 'b'}, {'a'}, set()), {'a', 'b'})
    def test_minor_does_not_claim_old_reclamation(self):
        h = Heap({'old': obj(), 'young': obj()})
        self.assertEqual(h.minor_live({'young'}, set(), set()), set()); self.assertIn('old', h.objects)
    def test_extra_remembered_target_can_retain_garbage(self):
        h = Heap({'young': obj()})
        self.assertEqual(h.trace(set()), set()); self.assertEqual(h.minor_live({'young'}, set(), {'young'}), {'young'})
    def test_missing_insertion_barrier_misses_new_edge(self):
        h = Heap({'a': obj(), 'b': obj()}); marker = IncrementalMark(h, {'a'})
        marker.step(); marker.store('a', {'b'}, insertion_barrier=False)
        self.assertEqual(marker.finish(), {'a'}); self.assertEqual(Heap(marker.objects).trace({'a'}), {'a', 'b'})
    def test_insertion_barrier_shades_new_target(self):
        marker = IncrementalMark(Heap({'a': obj(), 'b': obj()}), {'a'})
        marker.step(); marker.store('a', {'b'}, insertion_barrier=True)
        self.assertEqual(marker.finish(), {'a', 'b'})
    def test_store_before_scan_needs_no_black_owner_barrier(self):
        marker = IncrementalMark(Heap({'a': obj(), 'b': obj()}), {'a'})
        marker.store('a', {'b'}, insertion_barrier=False); self.assertEqual(marker.finish(), {'a', 'b'})
    def test_marker_does_not_mutate_original_heap(self):
        h = Heap({'a': obj(), 'b': obj()}); marker = IncrementalMark(h, {'a'})
        marker.store('a', {'b'}, insertion_barrier=True); self.assertEqual(h.trace({'a'}), {'a'})


if __name__ == '__main__': unittest.main()
