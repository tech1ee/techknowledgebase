import tempfile
import unittest
from pathlib import Path
from cellular_models import timer_seconds,cereg_query,upload_bytes,ReceiptStore

class Timers(unittest.TestCase):
    def test_original_timer_is_one_minute(self):self.assertEqual(timer_seconds('10000010','timer3'),60)
    def test_one_hour(self):self.assertEqual(timer_seconds('00100001','timer3'),3600)
    def test_active_two_seconds(self):self.assertEqual(timer_seconds('00000001','timer2'),2)
    def test_same_bits_different_timer(self):self.assertEqual(timer_seconds('00100001','timer2'),60)
    def test_long_timer(self):self.assertEqual(timer_seconds('11000001','timer3',extended_320_hours=True),1152000)
    def test_long_timer_fallback(self):self.assertEqual(timer_seconds('11000001','timer3'),3600)
    def test_context_refused(self):
        with self.assertRaises(ValueError):timer_seconds('11000001','timer3',extended_320_hours=1)
    def test_timer2_default(self):self.assertEqual(timer_seconds('11000010','timer2'),120)
    def test_zero(self):self.assertEqual(timer_seconds('00000000','timer3'),0)
    def test_deactivated(self):self.assertIsNone(timer_seconds('11111111','timer3'))
    def test_short(self):
        with self.assertRaises(ValueError):timer_seconds('1000001','timer3')
    def test_nonbinary(self):
        with self.assertRaises(ValueError):timer_seconds('10000012','timer3')
    def test_unknown_kind(self):
        with self.assertRaises(ValueError):timer_seconds('00000001','active')

class Registration(unittest.TestCase):
    def test_home(self):self.assertTrue(cereg_query('+CEREG: 2,1')['registered_home_or_roaming'])
    def test_roaming(self):self.assertTrue(cereg_query('+CEREG: 2,5')['registered_home_or_roaming'])
    def test_searching(self):self.assertFalse(cereg_query('+CEREG: 2,2')['registered_home_or_roaming'])
    def test_quoted_fields(self):self.assertEqual(cereg_query('+CEREG: 2,1,"ABCD","00001234",9')['optional'],('ABCD','00001234','9'))
    def test_urc_not_query(self):
        with self.assertRaises(ValueError):cereg_query('+CEREG: 1')
    def test_wrong_prefix(self):
        with self.assertRaises(ValueError):cereg_query('OK')
    def test_injected_line(self):
        with self.assertRaises(ValueError):cereg_query('+CEREG: 2,1\r\nOK')
    def test_limit(self):
        with self.assertRaises(ValueError):cereg_query('+CEREG: 2,1,'+'a'*1024)
    def test_disaster_not_general_data(self):self.assertFalse(cereg_query('+CEREG: 7,12')['registered_home_or_roaming'])
    def test_rlos_not_general_data(self):self.assertFalse(cereg_query('+CEREG: 6,11')['registered_home_or_roaming'])
    def test_stat_range(self):
        with self.assertRaises(ValueError):cereg_query('+CEREG: 2,99')

class Receipts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='tech-cell-receipt-');self.path=Path(self.tmp.name)/'readings.sqlite';self.store=ReceiptStore(self.path)
    def tearDown(self):self.store.close();self.tmp.cleanup()
    def test_commit(self):self.assertEqual(self.store.commit('sample-1',{'value':12}),'committed');self.assertEqual(self.store.count(),1)
    def test_lost_response_retry(self):
        self.store.commit('sample-1',{'value':12}) # pretend response was lost after commit
        self.assertEqual(self.store.commit('sample-1',{'value':12}),'already committed');self.assertEqual(self.store.count(),1)
    def test_reopen_survives(self):
        self.store.commit('sample-1',{'value':12});self.store.close();self.store=ReceiptStore(self.path)
        self.assertEqual(self.store.commit('sample-1',{'value':12}),'already committed')
    def test_different_payload_rejected(self):
        self.store.commit('sample-1',{'value':12})
        with self.assertRaises(ValueError):self.store.commit('sample-1',{'value':99})
        self.assertEqual(self.store.count(),1)
    def test_new_sample(self):self.store.commit('sample-1',1);self.store.commit('sample-2',1);self.assertEqual(self.store.count(),2)
    def test_key_order(self):self.store.commit('x',{'b':2,'a':1});self.assertEqual(self.store.commit('x',{'a':1,'b':2}),'already committed')
    def test_invalid_value_no_commit(self):
        with self.assertRaises(ValueError):self.store.commit('x',float('nan'))
        self.assertEqual(self.store.count(),0)
    def test_invalid_key(self):
        with self.assertRaises(ValueError):self.store.commit('',1)
    def test_byte_model(self):self.assertEqual(upload_bytes(20,80,3),300)
    def test_no_attempt(self):self.assertEqual(upload_bytes(20,80,0),0)
    def test_bool_rejected(self):
        with self.assertRaises(ValueError):upload_bytes(True,1,1)
    def test_negative_rejected(self):
        with self.assertRaises(ValueError):upload_bytes(20,80,-1)

if __name__=='__main__':unittest.main()
