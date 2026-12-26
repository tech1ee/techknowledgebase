import unittest
from bluetooth_bytes import advertising_fields, service_uuids16, heart_rate, short_att_value_budget, AdField, HeartRate


class AdvertisingBoundaries(unittest.TestCase):
    def test_known_flags_and_complete_service(self):
        fields = advertising_fields(bytes.fromhex('02010603030d18'))
        self.assertEqual(fields[0], AdField(1, b'\x06'))
        self.assertEqual(service_uuids16(fields[1]), (0x180d,))

    def test_two_little_endian_service_uuids(self):
        self.assertEqual(service_uuids16(AdField(3, bytes.fromhex('0d180f18'))), (0x180d, 0x180f))

    def test_local_name_is_data_not_identity(self):
        self.assertEqual(advertising_fields(b'\x05\x09Demo')[0].data, b'Demo')

    def test_unknown_type_is_preserved(self):
        self.assertEqual(advertising_fields(b'\x03\xfeAB'), (AdField(0xfe, b'AB'),))

    def test_empty(self):
        self.assertEqual(advertising_fields(b''), ())

    def test_zero_padding(self):
        self.assertEqual(advertising_fields(bytes.fromhex('020106000000')), (AdField(1, b'\x06'),))

    def test_nonzero_after_terminator_is_outside_model(self):
        with self.assertRaises(ValueError): advertising_fields(bytes.fromhex('00020106'))

    def test_length_one_has_empty_data(self):
        self.assertEqual(advertising_fields(bytes.fromhex('01ff')), (AdField(255, b''),))

    def test_type_byte_cannot_be_missing(self):
        with self.assertRaises(ValueError): advertising_fields(b'\x01')

    def test_each_truncated_complete_field_fails(self):
        raw = bytes.fromhex('05030d180f18')
        for end in range(1, len(raw)):
            with self.subTest(end=end), self.assertRaises(ValueError): advertising_fields(raw[:end])

    def test_odd_uuid_bytes_are_refused(self):
        with self.assertRaises(ValueError): service_uuids16(AdField(3, b'\x0d'))

    def test_wrong_ad_type_is_not_a_uuid_list(self):
        with self.assertRaises(ValueError): service_uuids16(AdField(9, b'ab'))

    def test_model_bound(self):
        with self.assertRaises(ValueError): advertising_fields(b'\0'*513)

    def test_parsed_data_is_a_snapshot(self):
        raw = bytearray(b'\x02\xffA'); fields = advertising_fields(raw); raw[-1] = 66
        self.assertEqual(fields[0].data, b'A')


class HeartRateBoundaries(unittest.TestCase):
    def test_eight_bit_heart_rate(self):
        self.assertEqual(heart_rate(bytes.fromhex('0048')), HeartRate(72, None, None, ()))

    def test_sixteen_bit_little_endian(self):
        self.assertEqual(heart_rate(bytes.fromhex('012c01')).bpm, 300)

    def test_contact_detected_when_supported(self):
        self.assertIs(heart_rate(bytes.fromhex('0648')).contact, True)

    def test_supported_contact_not_detected(self):
        self.assertIs(heart_rate(bytes.fromhex('0448')).contact, False)

    def test_contact_bit_without_support_does_not_invent_contact(self):
        self.assertIsNone(heart_rate(bytes.fromhex('0248')).contact)

    def test_energy_is_kilojoules_not_calories(self):
        self.assertEqual(heart_rate(bytes.fromhex('08483412')).energy_kj, 0x1234)

    def test_rr_interval_unit(self):
        self.assertEqual(heart_rate(bytes.fromhex('104800040002')).rr_seconds, (1, .5))

    def test_optional_fields_are_in_declared_order(self):
        self.assertEqual(heart_rate(bytes.fromhex('1f2c0134120004')), HeartRate(300, True, 4660, (1,)))

    def test_empty(self):
        with self.assertRaises(ValueError): heart_rate(b'')

    def test_truncated_sixteen_bit(self):
        with self.assertRaises(ValueError): heart_rate(bytes.fromhex('012c'))

    def test_truncated_energy(self):
        with self.assertRaises(ValueError): heart_rate(bytes.fromhex('084834'))

    def test_rr_missing(self):
        with self.assertRaises(ValueError): heart_rate(bytes.fromhex('1048'))

    def test_rr_odd_length(self):
        with self.assertRaises(ValueError): heart_rate(bytes.fromhex('104801'))

    def test_extra_data_without_flag(self):
        with self.assertRaises(ValueError): heart_rate(bytes.fromhex('004800'))

    def test_reserved_flag_is_not_invented(self):
        with self.assertRaises(ValueError): heart_rate(bytes.fromhex('2048'))

    def test_large_value_outside_model(self):
        with self.assertRaises(ValueError): heart_rate(b'\0'*513)


class AttBudget(unittest.TestCase):
    def test_default_budget(self): self.assertEqual(short_att_value_budget(23), 20)
    def test_larger_budget(self): self.assertEqual(short_att_value_budget(247), 244)
    def test_attribute_limit(self): self.assertEqual(short_att_value_budget(517), 512)
    def test_invalid_budget(self):
        for value in [22, 518, True, 23.0]:
            with self.subTest(value=value), self.assertRaises(ValueError): short_att_value_budget(value)


if __name__ == '__main__': unittest.main()
