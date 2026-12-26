import unittest
from fractions import Fraction
from virtualization_models import Page, TranslationFault, nested_translate, UIDMapping, cpu_ceiling


class Translation(unittest.TestCase):
    def setUp(self):
        self.guest = {1: Page(7, True, True)}
        self.host = {7: Page(90, True, True)}
    def test_offset_preserved(self):
        self.assertEqual(nested_translate(self.guest, self.host, 4096 + 37), 90*4096 + 37)
    def test_last_byte(self):
        self.assertEqual(nested_translate(self.guest, self.host, 8191), 91*4096 - 1)
    def test_guest_missing_stage(self):
        with self.assertRaises(TranslationFault) as error: nested_translate(self.guest, self.host, 0)
        self.assertEqual(error.exception.stage, 'guest')
    def test_second_stage_missing(self):
        with self.assertRaises(TranslationFault) as error: nested_translate(self.guest, {}, 4096)
        self.assertEqual(error.exception.stage, 'second stage')
    def test_guest_write_denied(self):
        with self.assertRaises(TranslationFault) as error: nested_translate({1: Page(7)}, self.host, 4096, 'write')
        self.assertEqual((error.exception.stage, error.exception.reason), ('guest', 'permission'))
    def test_second_stage_write_denied(self):
        with self.assertRaises(TranslationFault) as error: nested_translate(self.guest, {7: Page(90)}, 4096, 'write')
        self.assertEqual((error.exception.stage, error.exception.reason), ('second stage', 'permission'))
    def test_both_write_allowed(self):
        self.assertEqual(nested_translate(self.guest, self.host, 4096, 'write'), 90*4096)
    def test_two_guest_pages_alias(self):
        g = {1: Page(7), 2: Page(7)}
        self.assertEqual(nested_translate(g, self.host, 4096+8), nested_translate(g, self.host, 8192+8))
    def test_second_stage_remap(self):
        self.assertEqual(nested_translate(self.guest, {7: Page(12)}, 4096), 12*4096)
    def test_explicit_page_geometry(self):
        self.assertEqual(nested_translate(self.guest, self.host, 16384+37, page_bytes=16384), 90*16384+37)
    def test_bad_page_geometry(self):
        with self.assertRaises(ValueError): nested_translate(self.guest, self.host, 4096, page_bytes=3000)
    def test_negative_address(self):
        with self.assertRaises(ValueError): nested_translate(self.guest, self.host, -1)
    def test_unknown_access(self):
        with self.assertRaises(ValueError): nested_translate(self.guest, self.host, 4096, 'execute')


class Identity(unittest.TestCase):
    def test_root_remapped(self):
        self.assertEqual(UIDMapping([(0, 100000, 65536)]).outside(0), 100000)
    def test_interior_offset(self):
        self.assertEqual(UIDMapping([(0, 100000, 65536)]).outside(1000), 101000)
    def test_last_mapped_uid(self):
        self.assertEqual(UIDMapping([(0, 100000, 65536)]).outside(65535), 165535)
    def test_end_exclusive(self):
        self.assertIsNone(UIDMapping([(0, 100000, 65536)]).outside(65536))
    def test_identity_mapping_possible(self):
        self.assertEqual(UIDMapping([(0, 0, 1)]).outside(0), 0)
    def test_no_mapping_not_host_root(self):
        self.assertIsNone(UIDMapping([]).outside(0))
    def test_inside_overlap(self):
        with self.assertRaises(ValueError): UIDMapping([(0, 100, 3), (2, 200, 3)])
    def test_outside_overlap(self):
        with self.assertRaises(ValueError): UIDMapping([(0, 100, 3), (9, 102, 3)])
    def test_separate_ranges(self):
        self.assertEqual(UIDMapping([(0, 100, 2), (5, 200, 2)]).outside(6), 201)
    def test_zero_range_refused(self):
        with self.assertRaises(ValueError): UIDMapping([(0, 100, 0)])


class Resources(unittest.TestCase):
    def test_no_quota_affinity_bound(self):
        self.assertEqual(cpu_ceiling(4, [None]), 4)
    def test_half_cpu(self):
        self.assertEqual(cpu_ceiling(4, [(50000, 100000)]), Fraction(1, 2))
    def test_parent_tighter(self):
        self.assertEqual(cpu_ceiling(8, [(200000, 100000), (100000, 100000)]), 1)
    def test_child_tighter(self):
        self.assertEqual(cpu_ceiling(8, [(100000, 100000), (50000, 100000)]), Fraction(1, 2))
    def test_quotas_not_added(self):
        self.assertEqual(cpu_ceiling(8, [(200000, 100000), (300000, 100000)]), 2)
    def test_affinity_tighter(self):
        self.assertEqual(cpu_ceiling(1, [(200000, 100000)]), 1)
    def test_zero_period_refused(self):
        with self.assertRaises(ValueError): cpu_ceiling(4, [(100000, 0)])
    def test_nonpositive_cpu_count(self):
        with self.assertRaises(ValueError): cpu_ceiling(0, [])


if __name__ == '__main__': unittest.main()
