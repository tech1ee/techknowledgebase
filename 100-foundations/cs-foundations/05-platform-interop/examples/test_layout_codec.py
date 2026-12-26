import unittest,struct
from layout_codec import Packet,encode,decode,WIRE
GOLD=bytes.fromhex('01 00 00 00 2a 00 03')
class LayoutProtocolTests(unittest.TestCase):
    def test_golden_encode(self):self.assertEqual(encode(Packet(42,3)),GOLD)
    def test_golden_decode(self):self.assertEqual(decode(GOLD),Packet(42,3))
    def test_lower_domain_boundary(self):self.assertEqual(decode(encode(Packet(0,0))),Packet(0,0))
    def test_upper_domain_boundary(self):self.assertEqual(decode(encode(Packet(1000,3))),Packet(1000,3))
    def test_all_defined_flag_combinations(self):
        for flags in range(4):self.assertEqual(decode(encode(Packet(1,flags))).flags,flags)
    def test_negative_count(self):
        with self.assertRaises(ValueError):Packet(-1,0)
    def test_excess_count_before_encoding(self):
        with self.assertRaises(ValueError):Packet(1001,0)
    def test_reserved_flags_before_encoding(self):
        with self.assertRaises(ValueError):Packet(0,4)
    def test_negative_flags(self):
        with self.assertRaises(ValueError):Packet(0,-1)
    def test_boolean_count_is_not_accepted_as_integer(self):
        with self.assertRaises(ValueError):Packet(True,0)
    def test_boolean_flags_are_not_accepted_as_integer(self):
        with self.assertRaises(ValueError):Packet(0,True)
    def test_float_count_refused(self):
        with self.assertRaises(ValueError):Packet(1.0,0)
    def test_non_packet_encode(self):
        with self.assertRaises(TypeError):encode((42,3))
    def test_non_buffer_decode(self):
        with self.assertRaises(TypeError):decode('010000002a0003')
    def test_all_truncated_lengths(self):
        for n in range(7):
            with self.assertRaises(ValueError):decode(GOLD[:n])
    def test_trailing_bytes_refused(self):
        with self.assertRaises(ValueError):decode(GOLD+b'\x00')
    def test_wrong_version_refused(self):
        with self.assertRaisesRegex(ValueError,'version'):decode(b'\x02'+GOLD[1:])
    def test_wire_reserved_flags_refused(self):
        with self.assertRaises(ValueError):decode(WIRE.pack(1,42,4))
    def test_wire_count_outside_domain_refused(self):
        with self.assertRaises(ValueError):decode(WIRE.pack(1,1001,0))
    def test_mutable_input_does_not_alias_packet(self):
        source=bytearray(GOLD);packet=decode(source);source[4]=0
        self.assertEqual(packet,Packet(42,3))
    def test_memoryview_uses_byte_count(self):
        self.assertEqual(decode(memoryview(GOLD)),Packet(42,3))
    def test_endianness_changes_meaning(self):
        little=struct.pack('<BIH',1,1,0)
        with self.assertRaises(ValueError):decode(little)
if __name__=='__main__':unittest.main()
