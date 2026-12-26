import concurrent.futures
import tempfile
import unittest
from pathlib import Path
from authenticator_lifecycle_lab import Lifecycle, hotp, step


class OTP(unittest.TestCase):
    def test_hotp_rfc4226_vectors(self):
        expected=['755224','287082','359152','969429','338314','254676','287922','162583','399871','520489']
        self.assertEqual([hotp(b'12345678901234567890', i) for i in range(10)], expected)

    def test_totp_rfc6238_all_algorithms(self):
        rows=[(59,'94287082','46119246','90693936'),(1111111109,'07081804','68084774','25091201'),(1111111111,'14050471','67062674','99943326'),(1234567890,'89005924','91819424','93441116'),(2000000000,'69279037','90698825','38618901'),(20000000000,'65353130','77737706','47863826')]
        keys=[b'12345678901234567890',b'12345678901234567890123456789012',b'1234567890123456789012345678901234567890123456789012345678901234']
        for timestamp,*values in rows:
            for key,alg,value in zip(keys,['sha1','sha256','sha512'],values):
                with self.subTest(timestamp=timestamp,algorithm=alg):
                    self.assertEqual(hotp(key,step(timestamp),8,alg),value)

    def test_leading_zero_is_not_lost(self):
        self.assertEqual(hotp(b'12345678901234567890', step(1111111109),8),'07081804')

    def test_invalid_counter(self):
        for v in [-1,2**64,1.5]:
            with self.assertRaises(ValueError):hotp(b'key',v)

    def test_invalid_time(self):
        for v in [-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):step(v)


class State(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'state.db'
        self.store=Lifecycle(self.path);self.key=b'12345678901234567890';self.now=1234567890

    def tearDown(self):self.tmp.cleanup()

    def code(self,offset=0):return hotp(self.key,step(self.now)+offset)

    def test_current_code_and_replay(self):
        self.assertTrue(self.store.accept_totp('c',self.key,self.code(),self.now))
        self.assertFalse(self.store.accept_totp('c',self.key,self.code(),self.now))

    def test_adjacent_step_policy(self):
        self.assertTrue(self.store.accept_totp('c',self.key,self.code(-1),self.now))
        self.assertFalse(self.store.accept_totp('c',self.key,self.code(-2),self.now))

    def test_zero_window(self):
        self.assertFalse(self.store.accept_totp('c',self.key,self.code(-1),self.now,window=0))

    def test_replay_across_window_shift(self):
        code=self.code()
        self.assertTrue(self.store.accept_totp('c',self.key,code,self.now))
        self.assertFalse(self.store.accept_totp('c',self.key,code,self.now+30))

    def test_credential_scope(self):
        self.assertTrue(self.store.accept_totp('c1',self.key,self.code(),self.now))
        self.assertTrue(self.store.accept_totp('c2',self.key,self.code(),self.now))

    def test_code_shape(self):
        for code in ['1','0000000','１２３４５６',None]:
            self.assertFalse(self.store.accept_totp('c',self.key,code,self.now))

    def test_concurrent_otp_one_winner(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            results=list(ex.map(lambda _:self.store.accept_totp('c',self.key,self.code(),self.now),range(6)))
        self.assertEqual(sum(results),1)

    def test_reopening_preserves_replay(self):
        self.store.accept_totp('c',self.key,self.code(),self.now)
        self.assertFalse(Lifecycle(self.path).accept_totp('c',self.key,self.code(),self.now))

    def test_recovery_is_account_and_purpose_bound(self):
        token=self.store.issue_recovery('alice','reset-password',100)
        self.assertFalse(self.store.consume_recovery(token,'bob','reset-password',101))
        self.assertFalse(self.store.consume_recovery(token,'alice','disable-mfa',101))
        self.assertTrue(self.store.consume_recovery(token,'alice','reset-password',101))

    def test_recovery_expiry_boundary(self):
        token=self.store.issue_recovery('alice','reset',100,ttl=10)
        self.assertFalse(self.store.consume_recovery(token,'alice','reset',110))

    def test_recovery_once_and_epoch(self):
        token=self.store.issue_recovery('alice','reset',100)
        self.assertTrue(self.store.consume_recovery(token,'alice','reset',101))
        self.assertFalse(self.store.consume_recovery(token,'alice','reset',102))
        self.assertEqual(self.store.epoch('alice'),1)

    def test_recovery_one_concurrent_winner(self):
        token=self.store.issue_recovery('alice','reset',100)
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            results=list(ex.map(lambda _:self.store.consume_recovery(token,'alice','reset',101),range(6)))
        self.assertEqual(sum(results),1);self.assertEqual(self.store.epoch('alice'),1)

    def test_digest_storage_does_not_store_bearer(self):
        token=self.store.issue_recovery('alice','reset',100)
        self.assertNotIn(token.encode(),self.path.read_bytes())

    def test_cached_epoch_is_not_current_authority(self):
        token=self.store.issue_recovery('alice','reset',100);cached=self.store.epoch('alice')
        self.store.consume_recovery(token,'alice','reset',101)
        self.assertEqual(cached,0);self.assertEqual(self.store.epoch('alice'),1)

if __name__=='__main__':unittest.main()
