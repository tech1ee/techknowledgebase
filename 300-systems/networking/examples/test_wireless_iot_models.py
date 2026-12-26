import unittest
from wireless_iot_models import Record, encode, decode, text, uri, lora_airtime_s, average_current_ma


class NdefBoundaries(unittest.TestCase):
    def setUp(self):
        self.hello = bytes.fromhex('d101085402656e48656c6c6f')
        self.link = bytes.fromhex('d1010c55046578616d706c652e6f7267')

    def test_known_text_bytes(self):
        self.assertEqual(text(decode(self.hello)[0]), ('en', 'Hello'))

    def test_known_uri_bytes(self):
        self.assertEqual(uri(decode(self.link)[0]), 'https://example.org')

    def test_encoder_matches_known_text_bytes(self):
        self.assertEqual(encode([Record(1, b'T', b'\x02enHello')]), self.hello)

    def test_multiple_record_boundaries(self):
        records = decode(encode([decode(self.hello)[0], decode(self.link)[0]]))
        self.assertEqual([text(records[0])[1], uri(records[1])], ['Hello', 'https://example.org'])

    def test_short_and_long_length_boundary(self):
        for size in (255, 256):
            with self.subTest(size=size):
                record = Record(2, b'application/octet-stream', b'x'*size)
                raw = encode([record]); self.assertEqual(bool(raw[0] & 0x10), size == 255)
                self.assertEqual(decode(raw), [record])

    def test_identifier_field_survives(self):
        record = Record(2, b'text/plain', b'body', b'owned-id')
        self.assertEqual(decode(encode([record])), [record])

    def test_each_truncated_known_message_prefix_fails(self):
        for end in range(len(self.hello)):
            with self.subTest(end=end), self.assertRaises(ValueError):
                decode(self.hello[:end])

    def test_missing_message_begin(self):
        with self.assertRaises(ValueError): decode(bytes([0x51]) + self.hello[1:])

    def test_missing_message_end(self):
        with self.assertRaises(ValueError): decode(bytes([0x91]) + self.hello[1:])

    def test_repeated_message_begin(self):
        raw = bytes([0x91]) + self.hello[1:] + self.link
        with self.assertRaises(ValueError): decode(raw)

    def test_trailing_message_is_not_ignored(self):
        with self.assertRaises(ValueError): decode(self.hello + self.link)

    def test_chunking_is_explicitly_refused(self):
        with self.assertRaises(ValueError): decode(bytes([0xf1]) + self.hello[1:])

    def test_huge_declared_length_does_not_allocate(self):
        with self.assertRaises(ValueError): decode(bytes.fromhex('c101ffffffff54'))

    def test_reserved_tnf_is_refused(self):
        with self.assertRaises(ValueError): decode(bytes.fromhex('d70000'))

    def test_empty_tnf_has_no_hidden_payload(self):
        with self.assertRaises(ValueError): decode(bytes.fromhex('d0000178'))

    def test_unknown_type_cannot_claim_a_type(self):
        with self.assertRaises(ValueError): decode(bytes.fromhex('d5010078'))

    def test_encoder_checks_bound_before_copying_payload(self):
        with self.assertRaises(ValueError): encode([Record(2, b'text/plain', b'x'*4096)])

    def test_message_limit(self):
        with self.assertRaises(ValueError): decode(self.hello, limit=4)

    def test_language_bounds(self):
        with self.assertRaises(ValueError): text(Record(1, b'T', b'\x3fen'))

    def test_reserved_text_status(self):
        with self.assertRaises(ValueError): text(Record(1, b'T', b'\x40hello'))

    def test_invalid_utf8_is_not_silently_replaced(self):
        with self.assertRaises(UnicodeError): text(Record(1, b'T', b'\x02en\xff'))

    def test_utf16_with_bom(self):
        self.assertEqual(text(Record(1, b'T', b'\x82en' + 'Hello'.encode('utf-16'))), ('en', 'Hello'))

    def test_utf16_without_declared_bom_is_outside_model(self):
        with self.assertRaises(ValueError): text(Record(1, b'T', b'\x82en\x00H'))

    def test_uri_prefix_is_not_fabricated(self):
        with self.assertRaises(ValueError): uri(Record(1, b'U', b'\xffexample.org'))

    def test_uri_content_is_not_an_access_policy(self):
        self.assertEqual(uri(Record(1, b'U', b'\x00file:///owned-demo')), 'file:///owned-demo')


class RadioAndPowerArithmetic(unittest.TestCase):
    def test_sf7_known_symbol_count(self):
        self.assertAlmostEqual(lora_airtime_s(20, sf=7), .056576)

    def test_sf12_known_symbol_count_with_de(self):
        self.assertAlmostEqual(lora_airtime_s(20, sf=12, low_data_rate_opt=True), 1.318912)

    def test_application_size_omits_lorawan_overhead(self):
        self.assertGreater(lora_airtime_s(33, sf=7), lora_airtime_s(20, sf=7))

    def test_bandwidth_changes_symbol_time(self):
        self.assertAlmostEqual(lora_airtime_s(20, sf=7, bandwidth_hz=250000)*2, lora_airtime_s(20, sf=7))

    def test_coding_rate_can_cost_more_airtime(self):
        self.assertGreater(lora_airtime_s(20, sf=7, coding_rate=4), lora_airtime_s(20, sf=7, coding_rate=1))

    def test_invalid_payload(self):
        with self.assertRaises(ValueError): lora_airtime_s(256, sf=7)

    def test_boolean_is_not_a_payload_size(self):
        with self.assertRaises(ValueError): lora_airtime_s(True, sf=7)

    def test_unsupported_sf(self):
        with self.assertRaises(ValueError): lora_airtime_s(20, sf=6)

    def test_supplied_complete_cycle_average(self):
        self.assertAlmostEqual(average_current_ma([(59, .01), (1, 20)]), 20.59/60)

    def test_receive_wait_is_not_free(self):
        baseline = average_current_ma([(59, .01), (1, 20)])
        self.assertGreater(average_current_ma([(58, .01), (1, 20), (1, 10)]), baseline)

    def test_nonfinite_current_is_not_an_average(self):
        with self.assertRaises(ValueError): average_current_ma([(1, float('nan'))])

    def test_zero_duration_is_invalid(self):
        with self.assertRaises(ValueError): average_current_ma([(0, 1)])


if __name__ == '__main__':
    unittest.main()
