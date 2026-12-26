from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import tempfile
import unittest
from auth_state_lab import Principal,Store,digest


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'auth.sqlite';self.store=Store(self.path);self.store.init();self.p=Principal('issuer-A','alice','acme');self.store.add_user(self.p)
    def tearDown(self):self.temp.cleanup()
    def test_session_round_trip(self):
        token,_=self.store.login(self.p,0);self.assertEqual(self.store.authenticate(token,1),self.p)
    def test_server_stores_digest_not_bearer(self):
        token,csrf=self.store.login(self.p,0)
        with sqlite3.connect(self.path) as db:
            hashes=db.execute('SELECT hash,csrf_hash FROM sessions').fetchone()
        self.assertEqual(hashes,(digest(token),digest(csrf)));self.assertNotIn(token,hashes)
    def test_unknown_token_denies(self):self.assertIsNone(self.store.authenticate('unknown',0))
    def test_login_issues_distinct_tokens(self):
        first,_=self.store.login(self.p,0);second,_=self.store.login(self.p,0);self.assertNotEqual(first,second)
    def test_logout_is_server_side_and_idempotent(self):
        token,_=self.store.login(self.p,0);self.store.logout(token);self.store.logout(token);self.assertIsNone(self.store.authenticate(token,1))
    def test_new_login_does_not_reactivate_a_logged_out_id(self):
        old,_=self.store.login(self.p,0);self.store.logout(old);new,_=self.store.login(self.p,1)
        self.assertIsNone(self.store.authenticate(old,2));self.assertEqual(self.store.authenticate(new,2),self.p)
    def test_idle_boundary_and_activity(self):
        token,_=self.store.login(self.p,0,idle=10);self.assertEqual(self.store.authenticate(token,9),self.p);self.assertIsNone(self.store.authenticate(token,19))
    def test_absolute_expiry_not_extended_by_activity(self):
        token,_=self.store.login(self.p,0,absolute=20,idle=10)
        for t in [5,10,15]:self.assertEqual(self.store.authenticate(token,t),self.p)
        self.assertIsNone(self.store.authenticate(token,20))
    def test_csrf_required_and_bound_to_session(self):
        token,csrf=self.store.login(self.p,0);other,other_csrf=self.store.login(self.p,0)
        self.assertIsNone(self.store.authenticate(token,1,unsafe=True));self.assertIsNone(self.store.authenticate(token,1,unsafe=True,csrf=other_csrf))
        self.assertEqual(self.store.authenticate(token,1,unsafe=True,csrf=csrf),self.p)
    def test_rejected_csrf_does_not_refresh_idle(self):
        token,_=self.store.login(self.p,0,idle=10);self.assertIsNone(self.store.authenticate(token,9,unsafe=True,csrf='bad'));self.assertIsNone(self.store.authenticate(token,10))
    def test_epoch_revokes_all_sessions_for_that_principal(self):
        tokens=[self.store.login(self.p,0)[0] for _ in range(2)];self.store.revoke_sessions(self.p)
        self.assertTrue(all(self.store.authenticate(t,1) is None for t in tokens));new,_=self.store.login(self.p,1);self.assertEqual(self.store.authenticate(new,2),self.p)
    def test_disabled_user_denied(self):
        token,_=self.store.login(self.p,0);self.store.disable(self.p);self.assertIsNone(self.store.authenticate(token,1))
        with self.assertRaises(PermissionError):self.store.login(self.p,1)
    def test_issuer_is_part_of_identity(self):
        p2=Principal('issuer-B','alice','acme');self.store.add_user(p2);token,_=self.store.login(p2,0);self.store.revoke_sessions(self.p);self.assertEqual(self.store.authenticate(token,1),p2)
    def test_state_survives_new_store_instance(self):
        token,_=self.store.login(self.p,0);self.assertEqual(Store(self.path).authenticate(token,1),self.p)
    def test_invalid_times_rejected(self):
        for now in [-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):self.store.login(self.p,now)
        token,_=self.store.login(self.p,5)
        with self.assertRaises(ValueError):self.store.authenticate(token,4)
    def test_refresh_chain_is_single_use(self):
        _,old=self.store.new_family(self.p,0);new=self.store.renew(old,1);self.assertEqual(new.status,'ok');self.assertEqual(self.store.renew(new.token,2).status,'ok')
    def test_refresh_replay_revokes_descendant_and_persists(self):
        _,old=self.store.new_family(self.p,0);new=self.store.renew(old,1);self.assertEqual(self.store.renew(old,2).status,'replay');self.assertEqual(Store(self.path).renew(new.token,3).status,'inactive')
    def test_refresh_concurrency_is_atomic_and_conservative(self):
        _,old=self.store.new_family(self.p,0)
        with ThreadPoolExecutor(2) as pool:out=list(pool.map(lambda _:Store(self.path).renew(old,1),range(2)))
        self.assertEqual(sorted(x.status for x in out),['ok','replay']);child=next(x.token for x in out if x.status=='ok');self.assertEqual(self.store.renew(child,2).status,'inactive')
    def test_lost_refresh_acknowledgement_is_indistinguishable_from_replay(self):
        _,old=self.store.new_family(self.p,0);lost=self.store.renew(old,1);self.assertEqual(self.store.renew(old,2).status,'replay');self.assertEqual(self.store.renew(lost.token,3).status,'inactive')
    def test_refresh_family_expiry_is_not_sliding(self):
        _,old=self.store.new_family(self.p,0,lifetime=5);new=self.store.renew(old,4);self.assertEqual(self.store.renew(new.token,5).status,'inactive')
    def test_unknown_refresh_does_not_revoke_known_family(self):
        _,old=self.store.new_family(self.p,0);self.assertEqual(self.store.renew('unknown',1).status,'unknown');self.assertEqual(self.store.renew(old,2).status,'ok')
    def test_family_replay_does_not_revoke_another_login(self):
        _,old=self.store.new_family(self.p,0);_,other=self.store.new_family(self.p,0);self.store.renew(old,1);self.store.renew(old,2);self.assertEqual(self.store.renew(other,3).status,'ok')
    def test_disabling_user_blocks_refresh(self):
        _,old=self.store.new_family(self.p,0);self.store.disable(self.p);self.assertEqual(self.store.renew(old,1).status,'inactive')


if __name__=='__main__':unittest.main()
