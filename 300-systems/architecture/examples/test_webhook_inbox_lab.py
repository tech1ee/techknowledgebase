import concurrent.futures
import json
from pathlib import Path
import tempfile
import unittest
from webhook_inbox_lab import Endpoint, Rejected, Conflict, signature, initialize, accept, process_one, connect


class InboxTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'inbox.sqlite'
        initialize(self.path)
        self.endpoint = Endpoint('endpoint-a', 'tenant-a', (b'a' * 32,))
        self.now = 2000000000

    def body(self, event_id='evt-1', **fields):
        event = dict(id=event_id, type='order.snapshot', order_id='order-1', revision=1, status='confirmed')
        event.update(fields)
        return json.dumps(event, separators=(',', ':')).encode()

    def send(self, event_id='evt-1', *, raw=None, timestamp=None, endpoint=None, mac=None, **kwargs):
        raw = raw if raw is not None else self.body(event_id)
        endpoint = endpoint or self.endpoint
        timestamp = str(self.now) if timestamp is None else timestamp
        mac = mac if mac is not None else signature(endpoint.keys[0], event_id, timestamp, raw)
        return accept(self.path, endpoint, event_id, timestamp, mac, raw, self.now, **kwargs)

    def rows(self, table):
        db = connect(self.path)
        try:return [dict(row) for row in db.execute('SELECT * FROM '+table)]
        finally:db.close()

    def test_receipt_survives_reopen_before_processing(self):
        self.assertEqual(self.send(), 'accepted')
        self.assertEqual(self.rows('inbox')[0]['state'], 'pending')
        self.assertEqual(self.rows('orders'), [])
        self.assertEqual(process_one(self.path), 'applied')
        self.assertEqual(self.rows('orders')[0]['status'], 'confirmed')

    def test_no_acknowledgement_before_commit(self):
        with self.assertRaises(RuntimeError):self.send(fail_before_commit=True)
        self.assertEqual(self.rows('inbox'), [])
        self.assertEqual(self.send(), 'accepted')

    def test_duplicate_delivery_applies_once(self):
        self.send();self.assertEqual(self.send(), 'duplicate')
        self.assertEqual(process_one(self.path), 'applied')
        self.assertIsNone(process_one(self.path))
        self.assertEqual(len(self.rows('orders')), 1)

    def test_same_id_changed_content_conflicts_even_with_valid_signature(self):
        self.send()
        with self.assertRaises(Conflict):self.send(raw=self.body(status='shipped'))

    def test_altered_raw_bytes_fail_even_when_json_meaning_is_equal(self):
        raw=self.body();mac=signature(self.endpoint.keys[0], 'evt-1', str(self.now), raw)
        with self.assertRaises(Rejected):self.send(raw=raw+b' ', mac=mac)

    def test_stale_timestamp_is_rejected(self):
        with self.assertRaises(Rejected):self.send(timestamp=str(self.now-301))

    def test_future_timestamp_is_rejected(self):
        with self.assertRaises(Rejected):self.send(timestamp=str(self.now+31))

    def test_malformed_signature_and_timestamp_are_rejected(self):
        for mac in ['', 'v1,!', 'v1,YQ==', 'v2,'+'a'*44]:
            with self.subTest(mac=mac), self.assertRaises(Rejected):self.send(mac=mac)
        with self.assertRaises(Rejected):self.send(timestamp='NaN')

    def test_rotation_accepts_a_configured_old_key(self):
        rotated=Endpoint('endpoint-a','tenant-a',(b'b'*32,b'a'*32))
        raw=self.body();old=signature(b'a'*32,'evt-1',str(self.now),raw)
        self.assertEqual(self.send(endpoint=rotated,mac=old),'accepted')

    def test_wrong_endpoint_key_is_rejected(self):
        raw=self.body();wrong=signature(b'b'*32,'evt-1',str(self.now),raw)
        with self.assertRaises(Rejected):self.send(mac=wrong)

    def test_scoped_event_ids_do_not_collide(self):
        other=Endpoint('endpoint-b','tenant-b',(b'b'*32,))
        self.send();self.send(endpoint=other)
        process_one(self.path);process_one(self.path)
        self.assertEqual({r['tenant'] for r in self.rows('orders')},{'tenant-a','tenant-b'})

    def test_payload_cannot_select_tenant(self):
        self.send(raw=self.body(tenant='tenant-b'));process_one(self.path)
        self.assertEqual(self.rows('orders')[0]['tenant'],'tenant-a')

    def test_concurrent_deliveries_create_one_receipt(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.send(),range(2)))
        self.assertCountEqual(results,['accepted','duplicate'])
        self.assertEqual(len(self.rows('inbox')),1)

    def test_concurrent_workers_apply_one_effect(self):
        self.send()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:process_one(self.path),range(2)))
        self.assertCountEqual(results,['applied',None])

    def test_failure_rolls_back_effect_and_completion_together(self):
        self.send()
        with self.assertRaises(RuntimeError):process_one(self.path,fail_after_effect=True)
        self.assertEqual(self.rows('orders'),[])
        self.assertEqual(self.rows('inbox')[0]['state'],'pending')
        self.assertEqual(process_one(self.path),'applied')

    def test_older_snapshot_cannot_replace_newer_revision(self):
        self.send('evt-new',raw=self.body('evt-new',revision=3,status='shipped'))
        self.send('evt-old',raw=self.body('evt-old',revision=1,status='confirmed'))
        self.assertEqual(process_one(self.path),'applied')
        self.assertEqual(process_one(self.path),'stale')
        self.assertEqual(self.rows('orders')[0]['revision'],3)

    def test_same_revision_same_state_is_not_a_second_change(self):
        self.send();self.send('evt-2',raw=self.body('evt-2'))
        process_one(self.path)
        self.assertEqual(process_one(self.path),'already-current')

    def test_conflicting_same_revision_is_quarantined(self):
        self.send();self.send('evt-2',raw=self.body('evt-2',status='shipped'))
        process_one(self.path);process_one(self.path)
        self.assertEqual(self.rows('inbox')[1]['state'],'failed')
        self.assertEqual(self.rows('orders')[0]['status'],'confirmed')

    def test_poison_event_does_not_block_the_next_valid_event(self):
        self.send('bad',raw=self.body('bad',type='unknown'))
        self.send('good',raw=self.body('good'))
        self.assertEqual(process_one(self.path),'Unsupported or invalid snapshot')
        self.assertEqual(process_one(self.path),'applied')

    def test_body_bounds_and_mismatched_id_are_rejected(self):
        with self.assertRaises(Rejected):self.send(raw=b'x'*65537)
        with self.assertRaises(Rejected):self.send(raw=self.body('different'))
        with self.assertRaises(Rejected):self.send(raw=b'{')


if __name__ == '__main__':unittest.main()
