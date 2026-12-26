import unittest
from io_contract_models import FrameDecoder, frame, CompletionLeases, Token


class Framing(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(FrameDecoder().feed(frame(b'abc')), [b'abc'])
    def test_fragmented_header(self):
        d = FrameDecoder(); wire = frame(b'ab')
        self.assertEqual(d.feed(wire[:2]), []); self.assertEqual(d.feed(wire[2:]), [b'ab'])
    def test_fragmented_payload(self):
        d = FrameDecoder(); wire = frame(b'abc')
        self.assertEqual(d.feed(wire[:5]), []); self.assertEqual(d.feed(wire[5:]), [b'abc'])
    def test_multiple_coalesced(self):
        self.assertEqual(FrameDecoder().feed(frame(b'a') + frame(b'b')), [b'a', b'b'])
    def test_empty_frame_is_not_eof(self):
        self.assertEqual(FrameDecoder().feed(frame(b'')), [b''])
    def test_all_small_fragment_boundaries(self):
        wire = frame(b'hello') + frame(b'world')
        for cut in range(len(wire) + 1):
            d = FrameDecoder(); self.assertEqual(d.feed(wire[:cut]) + d.feed(wire[cut:]), [b'hello', b'world']); d.eof()
    def test_byte_at_a_time(self):
        d = FrameDecoder(); values = []
        for byte in frame(b'hello'): values.extend(d.feed(bytes([byte])))
        self.assertEqual(values, [b'hello'])
    def test_oversize_header_refused(self):
        with self.assertRaises(ValueError): FrameDecoder(2, 6).feed((3).to_bytes(4, 'big'))
    def test_chunk_budget_enforced(self):
        with self.assertRaises(ValueError): FrameDecoder(2, 6).feed(frame(b'a') * 2)
    def test_failed_decoder_cannot_resume(self):
        d = FrameDecoder(2, 6)
        with self.assertRaises(ValueError): d.feed((3).to_bytes(4, 'big'))
        with self.assertRaises(ValueError): d.feed(frame(b'a'))
    def test_eof_clean(self):
        d = FrameDecoder(); d.feed(frame(b'a')); d.eof(); self.assertTrue(d.closed)
    def test_eof_partial_header(self):
        d = FrameDecoder(); d.feed(b'\0')
        with self.assertRaises(ValueError): d.eof()
    def test_eof_partial_body(self):
        d = FrameDecoder(); d.feed(frame(b'ab')[:-1])
        with self.assertRaises(ValueError): d.eof()
    def test_after_eof_refused(self):
        d = FrameDecoder(); d.eof()
        with self.assertRaises(ValueError): d.feed(b'')
    def test_invalid_budget(self):
        with self.assertRaises(ValueError): FrameDecoder(4, 7)
    def test_frame_requires_bytes(self):
        with self.assertRaises(ValueError): frame('text')


class Ownership(unittest.TestCase):
    def test_capacity(self):
        d = CompletionLeases(1); self.assertIsNotNone(d.submit(b'a')); self.assertIsNone(d.submit(b'b'))
    def test_cancel_does_not_free(self):
        d = CompletionLeases(1); t = d.submit(b'a'); d.request_cancel(t); self.assertIsNone(d.submit(b'b'))
    def test_cancel_is_idempotent_request(self):
        d = CompletionLeases(1); t = d.submit(b'a'); self.assertTrue(d.request_cancel(t)); self.assertFalse(d.request_cancel(t))
    def test_success_can_win_cancel_race(self):
        d = CompletionLeases(1); t = d.submit(b'a'); d.request_cancel(t)
        self.assertEqual(d.complete(t, 1), {'payload': b'a', 'result': 1, 'cancel_requested': True})
    def test_negative_error_terminal(self):
        d = CompletionLeases(1); t = d.submit(b'a'); self.assertEqual(d.complete(t, -125)['result'], -125); self.assertIsNotNone(d.submit(b'b'))
    def test_partial_count_terminal_for_one_shot(self):
        d = CompletionLeases(1); t = d.submit(b'abc'); self.assertEqual(d.complete(t, 1)['result'], 1)
    def test_zero_count(self):
        d = CompletionLeases(1); t = d.submit(b'abc'); self.assertEqual(d.complete(t, 0)['result'], 0)
    def test_duplicate_completion_refused(self):
        d = CompletionLeases(1); t = d.submit(b'a'); d.complete(t, 1)
        with self.assertRaises(ValueError): d.complete(t, 1)
    def test_stale_generation_cannot_release_reused_slot(self):
        d = CompletionLeases(1); old = d.submit(b'a'); d.complete(old, 1); new = d.submit(b'b')
        with self.assertRaises(ValueError): d.complete(old, 1)
        self.assertEqual(d.complete(new, 1)['payload'], b'b')
    def test_unknown_token_refused(self):
        with self.assertRaises(ValueError): CompletionLeases(1).request_cancel(Token(object(), 0, 1))
    def test_close_blocks_new_admission(self):
        d = CompletionLeases(1); d.close(); self.assertIsNone(d.submit(b'a'))
    def test_close_retains_inflight(self):
        d = CompletionLeases(1); t = d.submit(b'a'); d.close(); self.assertEqual(d.complete(t, 1)['payload'], b'a')
    def test_invalid_count_does_not_release(self):
        d = CompletionLeases(1); t = d.submit(b'a')
        with self.assertRaises(ValueError): d.complete(t, 2)
        self.assertIsNone(d.submit(b'b')); self.assertEqual(d.complete(t, 1)['result'], 1)
    def test_invalid_capacity(self):
        with self.assertRaises(ValueError): CompletionLeases(0)
    def test_mutable_payload_refused(self):
        with self.assertRaises(ValueError): CompletionLeases(1).submit(bytearray(b'a'))

    def test_other_pool_token_refused(self):
        a, b = CompletionLeases(1), CompletionLeases(1)
        first, second = a.submit(b'a'), b.submit(b'b')
        with self.assertRaises(ValueError): b.complete(first, 1)
        self.assertEqual(b.complete(second, 1)['payload'], b'b')
    def test_payload_limit(self):
        d = CompletionLeases(1, max_payload=2)
        with self.assertRaises(ValueError): d.submit(b'abc')
        self.assertIsNotNone(d.submit(b'ab'))


if __name__ == '__main__': unittest.main()
