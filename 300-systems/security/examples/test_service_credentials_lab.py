from dataclasses import replace
import unittest
from service_credentials_lab import Keys,Request,Verify,sign


class KeyTests(unittest.TestCase):
    def setUp(self):self.k=Keys();self.kid,self.secret=self.k.issue('report-worker',{'reports'},{'read'},10)
    def test_valid_scoped_key(self):self.assertEqual(self.k.use(self.kid,self.secret,1,'reports','read'),'report-worker')
    def test_expiry_boundary(self):self.assertIsNone(self.k.use(self.kid,self.secret,10,'reports','read'))
    def test_wrong_secret_and_unknown_selector(self):self.assertIsNone(self.k.use(self.kid,'bad',1,'reports','read'));self.assertIsNone(self.k.use('unknown',self.secret,1,'reports','read'))
    def test_action_and_service_scope(self):self.assertIsNone(self.k.use(self.kid,self.secret,1,'reports','delete'));self.assertIsNone(self.k.use(self.kid,self.secret,1,'payments','read'))
    def test_revocation(self):self.k.revoke(self.kid);self.assertIsNone(self.k.use(self.kid,self.secret,1,'reports','read'))
    def test_stored_digest_is_not_the_bearer(self):self.assertNotEqual(self.k.records[self.kid].digest,self.secret)
    def test_overlap_rotation_then_old_key_retirement(self):
        new,secret=self.k.issue('report-worker',{'reports'},{'read'},20)
        self.assertIsNotNone(self.k.use(new,secret,1,'reports','read'));self.assertIsNotNone(self.k.use(self.kid,self.secret,1,'reports','read'));self.k.revoke(self.kid)
        self.assertIsNone(self.k.use(self.kid,self.secret,2,'reports','read'));self.assertIsNotNone(self.k.use(new,secret,2,'reports','read'))
    def test_invalid_policy_or_time(self):
        with self.assertRaises(ValueError):self.k.issue('p',{}, {},float('nan'))
        with self.assertRaises(ValueError):self.k.use(self.kid,self.secret,float('nan'),'reports','read')


class SignatureTests(unittest.TestCase):
    def setUp(self):self.secret=b'fixture-not-a-production-key';self.r=Request('POST','/events?mode=1','api.example',100,'nonce-1234',b'{"x":1}');self.v=Verify({'sender':self.secret});self.sig=sign(self.r,self.secret)
    def test_valid_raw_bytes(self):self.assertTrue(self.v.accept('sender',self.r,self.sig,100))
    def test_duplicate_inside_freshness_window_is_rejected(self):self.assertTrue(self.v.accept('sender',self.r,self.sig,100));self.assertFalse(self.v.accept('sender',self.r,self.sig,101))
    def test_past_and_future_are_bounded(self):self.assertFalse(self.v.accept('sender',self.r,self.sig,161));self.assertFalse(self.v.accept('sender',self.r,self.sig,39))
    def test_changed_components_invalidate_signature(self):
        for r in [replace(self.r,method='GET'),replace(self.r,target='/events?mode=2'),replace(self.r,host='other.example'),replace(self.r,timestamp=101),replace(self.r,nonce='nonce-5678'),replace(self.r,body=b'{"x": 1}')]:self.assertFalse(self.v.accept('sender',r,self.sig,100))
    def test_unknown_key_or_wrong_secret_rejected(self):self.assertFalse(self.v.accept('other',self.r,self.sig,100));self.assertFalse(Verify({'sender':b'wrong'}).accept('sender',self.r,self.sig,100))
    def test_bad_signature_format_and_clock(self):
        for sig in ['x','a'*63,'z'*64]:self.assertFalse(self.v.accept('sender',self.r,sig,100))
        self.assertFalse(self.v.accept('sender',self.r,self.sig,float('nan')))
    def test_malformed_components_fail_without_claiming_nonce(self):
        self.assertFalse(self.v.accept('sender',replace(self.r,target='/x\nother'),self.sig,100));self.assertTrue(self.v.accept('sender',self.r,self.sig,100))
    def test_body_is_not_implicitly_decoded_or_reserialized(self):
        r=replace(self.r,body=b'\xff\x00binary');self.assertTrue(self.v.accept('sender',r,sign(r,self.secret),100))
    def test_other_worker_cache_does_not_supply_global_replay_protection(self):
        self.assertTrue(self.v.accept('sender',self.r,self.sig,100));self.assertTrue(Verify({'sender':self.secret}).accept('sender',self.r,self.sig,100))
    def test_new_nonce_can_redeliver_same_business_event(self):
        duplicate=replace(self.r,nonce='nonce-5678')
        self.assertTrue(self.v.accept('sender',self.r,self.sig,100))
        self.assertTrue(self.v.accept('sender',duplicate,sign(duplicate,self.secret),100))
        self.assertEqual(duplicate.body,self.r.body)  # transport replay IDs are not business deduplication



if __name__=='__main__':unittest.main()
