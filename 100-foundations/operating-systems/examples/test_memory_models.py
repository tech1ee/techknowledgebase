import itertools
import unittest
from memory_models import AddressSpace,MissingMapping,ProtectionFault,split,radix_table_pages,faults,working_set

TRACE=(1,2,3,4,1,2,5,1,2,3,4,5)
class Addresses(unittest.TestCase):
    def test_split(self):self.assertEqual(split(0x1234,4096),(1,0x234))
    def test_zero(self):self.assertEqual(split(0,4096),(0,0))
    def test_boundary(self):self.assertEqual(split(4096,4096),(1,0))
    def test_other_page_size(self):self.assertEqual(split(0x4123,16384),(1,0x123))
    def test_translation(self):
        space=AddressSpace(4096);space.map(1,17);self.assertEqual(space.translate(0x1234),0x11234)
    def test_two_contexts(self):
        a=AddressSpace(4096);b=AddressSpace(4096);a.map(1,17);b.map(1,42)
        self.assertNotEqual(a.translate(0x1234),b.translate(0x1234))
    def test_alias(self):
        a=AddressSpace(4096);a.map(1,17);a.map(2,17);self.assertEqual(a.translate(4096),a.translate(8192))
    def test_writable(self):
        a=AddressSpace(4096);a.map(0,1,writable=True);self.assertEqual(a.translate(1,write=True),4097)
    def test_protection(self):
        a=AddressSpace(4096);a.map(0,1)
        with self.assertRaises(ProtectionFault):a.translate(0,write=True)
    def test_missing(self):
        with self.assertRaises(MissingMapping):AddressSpace(4096).translate(0)
    def test_duplicate_refused(self):
        a=AddressSpace(4096);a.map(0,1)
        with self.assertRaises(ValueError):a.map(0,2)
    def test_bad_size(self):
        with self.assertRaises(ValueError):split(0,3000)
    def test_zero_size(self):
        with self.assertRaises(ValueError):split(0,0)
    def test_negative(self):
        with self.assertRaises(ValueError):split(-1,4096)
    def test_boolean_address(self):
        with self.assertRaises(ValueError):split(True,4096)
    def test_boolean_permission(self):
        with self.assertRaises(ValueError):AddressSpace(4096).map(0,1,writable=1)

class Radix(unittest.TestCase):
    def test_empty_allocated_root(self):self.assertEqual(radix_table_pages([]),1)
    def test_one_mapping(self):self.assertEqual(radix_table_pages([0]),4)
    def test_adjacent_mappings(self):self.assertEqual(radix_table_pages([0,1]),4)
    def test_new_leaf_table(self):self.assertEqual(radix_table_pages([0,512]),5)
    def test_new_top_branch(self):self.assertEqual(radix_table_pages([0,1<<27]),7)
    def test_deduplicated(self):self.assertEqual(radix_table_pages([0,0]),4)
    def test_outside_tree(self):
        with self.assertRaises(ValueError):radix_table_pages([1<<36])
    def test_bounded_levels(self):
        with self.assertRaises(ValueError):radix_table_pages([0],levels=0)
    def test_negative_page(self):
        with self.assertRaises(ValueError):radix_table_pages([-1])

class Replacement(unittest.TestCase):
    def test_fifo_anomaly(self):self.assertEqual((faults(TRACE,3,'FIFO'),faults(TRACE,4,'FIFO')),(9,10))
    def test_lru(self):self.assertEqual((faults(TRACE,3,'LRU'),faults(TRACE,4,'LRU')),(10,8))
    def test_opt(self):self.assertEqual((faults(TRACE,3,'OPT'),faults(TRACE,4,'OPT')),(7,6))
    def test_hit_trace(self):self.assertEqual(faults([1,1,1],1,'FIFO'),1)
    def test_empty(self):self.assertEqual(faults([],1,'OPT'),0)
    def test_lru_stack_property_small_exhaustive(self):
        for trace in itertools.product(range(3),repeat=6):
            values=[faults(trace,n,'LRU')for n in range(1,4)]
            self.assertEqual(values,sorted(values,reverse=True))
    def test_opt_lower_bound_small_exhaustive(self):
        for trace in itertools.product(range(3),repeat=5):
            for n in (1,2,3):
                optimum=faults(trace,n,'OPT')
                self.assertLessEqual(optimum,faults(trace,n,'FIFO'));self.assertLessEqual(optimum,faults(trace,n,'LRU'))
    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):faults(TRACE,0,'FIFO')
    def test_invalid_policy(self):
        with self.assertRaises(ValueError):faults(TRACE,3,'Linux')
    def test_invalid_reference(self):
        with self.assertRaises(ValueError):faults([True],3,'FIFO')
    def test_working_set(self):self.assertEqual(working_set([1,2,3,2,4],3),frozenset((2,3,4)))
    def test_short_working_set(self):self.assertEqual(working_set([1,1],5),frozenset((1,)))
    def test_invalid_window(self):
        with self.assertRaises(ValueError):working_set([1],0)

if __name__=='__main__':unittest.main()
