from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from delegation_state_lab import Pending,challenge,DevicePoll


class DelegationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'pending.db';self.p=Pending(self.path);self.p.init();self.tx=self.p.begin('browser-A','issuer-A','client-A','https://client.example/cb',0)
    def tearDown(self):self.temp.cleanup()
    def consume(self,**kw):
        args=dict(state=self.tx.state,browser='browser-A',issuer='issuer-A',redirect='https://client.example/cb',now=1);args.update(kw);return self.p.consume(**args)
    def test_rfc7636_known_vector(self):self.assertEqual(challenge('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk'),'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM')
    def test_verifier_bounds_and_alphabet(self):
        for value in ['a'*42,'a'*129,'='*43,'a'*42+'+']:
            with self.assertRaises(ValueError):challenge(value)
    def test_fresh_state_nonce_and_verifier(self):
        other=self.p.begin('browser-A','issuer-A','client-A','https://client.example/cb',0);self.assertNotEqual(self.tx.state,other.state);self.assertNotEqual(self.tx.nonce,other.nonce);self.assertNotEqual(self.tx.verifier,other.verifier);self.assertEqual(len(challenge(other.verifier)),43)
    def test_valid_callback_retrieves_original_transaction(self):self.assertEqual(self.consume(),self.tx)
    def test_state_is_single_use(self):self.assertIsNotNone(self.consume());self.assertIsNone(self.consume())
    def test_unknown_state_denied(self):self.assertIsNone(self.consume(state='unknown'))
    def test_wrong_browser_cannot_complete_another_transaction(self):self.assertIsNone(self.consume(browser='browser-B'));self.assertIsNotNone(self.consume())
    def test_issuer_mixup_denied(self):self.assertIsNone(self.consume(issuer='issuer-B'))
    def test_redirect_exactness(self):
        self.assertIsNone(self.consume(redirect='https://client.example.evil/cb'));self.assertIsNone(self.consume(redirect='https://client.example/cb/'))
    def test_expiry_boundary(self):self.assertIsNone(self.consume(now=60))
    def test_two_tabs_remain_independent(self):
        other=self.p.begin('browser-A','issuer-A','client-A','https://client.example/cb',0);self.assertIsNotNone(self.consume());self.assertIsNotNone(self.consume(state=other.state))
    def test_concurrent_callback_has_one_winner(self):
        with ThreadPoolExecutor(2) as pool:out=list(pool.map(lambda _:Pending(self.path).consume(self.tx.state,'browser-A','issuer-A','https://client.example/cb',1),range(2)))
        self.assertEqual(sum(x is not None for x in out),1)
    def test_pending_survives_store_reopen(self):self.assertEqual(Pending(self.path).consume(self.tx.state,'browser-A','issuer-A','https://client.example/cb',1),self.tx)
    def test_invalid_clock(self):
        with self.assertRaises(ValueError):self.consume(now=float('nan'))


class PollTests(unittest.TestCase):
    def test_pending_does_not_busy_poll(self):
        p=DevicePoll(0,100);self.assertFalse(p.request_at(4));p.response('authorization_pending',5);self.assertFalse(p.request_at(9));self.assertTrue(p.request_at(10))
    def test_slow_down_persists_added_five_seconds(self):
        p=DevicePoll(0,100);p.response('slow_down',5);self.assertEqual(p.interval,10);p.response('authorization_pending',15);self.assertFalse(p.request_at(24));self.assertTrue(p.request_at(25))
    def test_transport_timeout_backs_off(self):
        p=DevicePoll(0,100);p.response('transport_timeout',5);self.assertEqual(p.next,15)
    def test_terminal_outcomes_stop(self):
        for status in ['success','access_denied','expired_token','unknown_error']:
            p=DevicePoll(0,100);p.response(status,5);self.assertFalse(p.request_at(10))
    def test_expiry_stops_before_another_poll(self):self.assertFalse(DevicePoll(0,5).request_at(5))
    def test_early_response_and_invalid_config_rejected(self):
        with self.assertRaises(ValueError):DevicePoll(0,100).response('authorization_pending',1)
        with self.assertRaises(ValueError):DevicePoll(0,0)


if __name__=='__main__':unittest.main()
