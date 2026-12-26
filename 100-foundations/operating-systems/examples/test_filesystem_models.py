import unittest
from filesystem_models import ReplacementCut, pointer_capacity, extent_lookup


class Persistence(unittest.TestCase):
    def test_before_rename_keeps_old(self):
        self.assertEqual(ReplacementCut().outcomes(), {b"old"})
    def test_synced_unpublished_keeps_old(self):
        self.assertEqual(ReplacementCut(True).outcomes(), {b"old"})
    def test_rename_without_barriers_can_expose_unknown_data(self):
        self.assertEqual(ReplacementCut(False, True).outcomes(), {b"old", b"new", None})
    def test_file_barrier_alone_does_not_publish_durably(self):
        self.assertEqual(ReplacementCut(True, True).outcomes(), {b"old", b"new"})
    def test_directory_barrier_alone_does_not_persist_payload(self):
        self.assertEqual(ReplacementCut(False, True, True).outcomes(), {b"new", None})
    def test_both_barriers_publish_new(self):
        self.assertEqual(ReplacementCut(True, True, True).outcomes(), {b"new"})
    def test_data_writeback_without_name_keeps_old(self):
        self.assertEqual(ReplacementCut(False, True).recover(data_writeback=True), b"old")
    def test_name_writeback_without_data_unknown(self):
        self.assertIsNone(ReplacementCut(False, True).recover(name_writeback=True))
    def test_selected_both_writebacks_new(self):
        self.assertEqual(ReplacementCut(False, True).recover(data_writeback=True, name_writeback=True), b"new")
    def test_unpublished_data_never_changes_binding(self):
        self.assertEqual(ReplacementCut(True).recover(name_writeback=True), b"old")
    def test_directory_before_publication_rejected(self):
        with self.assertRaises(ValueError): ReplacementCut(False, False, True)
    def test_nonboolean_events_rejected(self):
        with self.assertRaises(ValueError): ReplacementCut(1)
    def test_nonboolean_writeback_rejected(self):
        with self.assertRaises(ValueError): ReplacementCut().recover(data_writeback=1)


class Addressing(unittest.TestCase):
    def test_direct_only(self):
        self.assertEqual(pointer_capacity(4096, 4, levels=0), 49152)
    def test_single_indirect_addition(self):
        self.assertEqual(pointer_capacity(4096, 4, levels=1) - 49152, 4194304)
    def test_double_indirect_addition(self):
        self.assertEqual(pointer_capacity(4096, 4, levels=2) - pointer_capacity(4096, 4, levels=1), 4294967296)
    def test_triple_indirect_addition(self):
        self.assertEqual(pointer_capacity(4096, 4) - pointer_capacity(4096, 4, levels=2), 4398046511104)
    def test_pointer_width_changes_fanout(self):
        self.assertEqual(pointer_capacity(4096, 8, direct=0, levels=1), 2097152)
    def test_fractional_fanout_rejected(self):
        with self.assertRaises(ValueError): pointer_capacity(4096, 3)
    def test_noninteger_geometry_rejected(self):
        with self.assertRaises(ValueError): pointer_capacity(True, 4)
    def test_negative_levels_rejected(self):
        with self.assertRaises(ValueError): pointer_capacity(4096, 4, levels=-1)
    def test_extent_first(self):
        self.assertEqual(extent_lookup([(2, 40, 3)], 2), 40)
    def test_extent_last(self):
        self.assertEqual(extent_lookup([(2, 40, 3)], 4), 42)
    def test_extent_end_is_exclusive(self):
        self.assertIsNone(extent_lookup([(2, 40, 3)], 5))
    def test_gap_is_hole(self):
        self.assertIsNone(extent_lookup([(0, 20, 2), (4, 90, 2)], 3))
    def test_second_extent(self):
        self.assertEqual(extent_lookup([(0, 20, 2), (4, 90, 2)], 5), 91)
    def test_empty_is_hole(self):
        self.assertIsNone(extent_lookup([], 0))
    def test_overlap_rejected_even_after_matching_extent(self):
        with self.assertRaises(ValueError): extent_lookup([(0, 20, 3), (2, 90, 1)], 0)
    def test_negative_physical_rejected(self):
        with self.assertRaises(ValueError): extent_lookup([(0, -1, 3)], 0)
    def test_zero_length_rejected(self):
        with self.assertRaises(ValueError): extent_lookup([(0, 10, 0)], 0)
    def test_negative_lookup_rejected(self):
        with self.assertRaises(ValueError): extent_lookup([], -1)


class Writes(unittest.TestCase):
    def test_partial_writes_complete(self):
        from filesystem_native_lab import write_all
        chunks = []
        def partial(fd, data):
            chunks.append(bytes(data[:2])); return min(2, len(data))
        write_all(1, b'abcde', write=partial)
        self.assertEqual(b''.join(chunks), b'abcde')
    def test_interruption_retries_without_losing_bytes(self):
        from filesystem_native_lab import write_all
        calls = []
        def interrupted(fd, data):
            calls.append(bytes(data))
            if len(calls) == 1: raise InterruptedError()
            return len(data)
        write_all(1, b'abc', write=interrupted)
        self.assertEqual(calls, [b'abc', b'abc'])
    def test_zero_progress_refused(self):
        from filesystem_native_lab import write_all
        with self.assertRaises(OSError): write_all(1, b'a', write=lambda fd, data: 0)
    def test_negative_progress_refused(self):
        from filesystem_native_lab import write_all
        with self.assertRaises(OSError): write_all(1, b'a', write=lambda fd, data: -1)
    def test_impossible_progress_refused(self):
        from filesystem_native_lab import write_all
        with self.assertRaises(OSError): write_all(1, b'a', write=lambda fd, data: 2)
    def test_empty_payload_makes_no_call(self):
        from filesystem_native_lab import write_all
        def forbidden(fd, data): raise AssertionError('unexpected write')
        write_all(1, b'', write=forbidden)
    def test_io_error_propagates(self):
        from filesystem_native_lab import write_all
        def broken(fd, data): raise OSError(5, 'injected I/O failure')
        with self.assertRaises(OSError): write_all(1, b'a', write=broken)


if __name__ == '__main__': unittest.main()
