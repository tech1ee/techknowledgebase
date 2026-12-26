from dataclasses import replace
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import tempfile,unittest
from mobile_outbox_lab import Client,Server

class MobileOutbox(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.local=Path(self.tmp.name)/'local.db';self.remote=Path(self.tmp.name)/'server.db';self.c=Client(self.local);self.s=Server(self.remote)
    def tearDown(self):self.tmp.cleanup()
    def seed(self):self.c.edit('one','t','n','first');return self.c.operation('one')
    def test_local_edit_is_visible_and_pending(self):
        self.seed();self.assertEqual(self.c.read('t','n'),{'body':'first','local':1,'server':0,'pending':1,'conflicts':0})
    def test_row_and_outbox_fail_together(self):
        with self.assertRaises(RuntimeError):self.c.edit('one','t','n','first',True)
        self.assertIsNone(self.c.read('t','n'))
        with self.assertRaises(KeyError):self.c.operation('one')
    def test_reopen_preserves_pending_intent(self):
        e=self.seed();self.assertEqual(Client(self.local).operation('one'),e)
    def test_same_server_operation_retries_without_new_version(self):
        e=self.seed();self.assertEqual(self.s.apply(e,'t'),('accepted',1));self.assertEqual(self.s.apply(e,'t'),('accepted',1))
    def test_receipt_survives_server_reopening(self):
        e=self.seed();self.s.apply(e,'t');self.assertEqual(Server(self.remote).apply(e,'t'),('accepted',1))
    def test_operation_reuse_cannot_change_body(self):
        e=self.seed();self.s.apply(e,'t')
        with self.assertRaises(ValueError):self.s.apply(replace(e,body='other'),'t')
    def test_wrong_tenant_is_refused(self):
        e=self.seed()
        with self.assertRaises(PermissionError):self.s.apply(e,'other')
    def test_lost_acknowledgement_can_be_reconciled(self):
        e=self.seed();self.s.apply(e,'t');self.assertEqual(self.c.read('t','n')['pending'],1)
        self.c.decision('one',*self.s.apply(e,'t'));self.assertEqual(self.c.read('t','n')['pending'],0)
    def test_old_ack_does_not_clear_newer_edit(self):
        e=self.seed();decision=self.s.apply(e,'t');self.c.edit('two','t','n','newer');self.c.decision('one',*decision)
        row=self.c.read('t','n');self.assertEqual((row['body'],row['pending'],row['local'],row['server']),('newer',1,2,1))
    def test_queued_newer_edit_can_have_stale_base(self):
        e=self.seed();self.c.edit('two','t','n','newer');self.s.apply(e,'t')
        self.assertEqual(self.s.apply(self.c.operation('two'),'t'),('conflict',1))
    def test_conflict_is_visible_not_silently_success(self):
        e=self.seed();self.c.edit('two','t','n','newer');self.s.apply(e,'t');self.c.decision('two',*self.s.apply(self.c.operation('two'),'t'))
        self.assertEqual(self.c.read('t','n')['conflicts'],1);self.assertEqual(self.c.read('t','n')['body'],'newer')
    def test_new_operation_after_current_ack_uses_new_base(self):
        e=self.seed();self.c.decision('one',*self.s.apply(e,'t'));self.c.edit('two','t','n','second');self.assertEqual(self.c.operation('two').base_version,1);self.assertEqual(self.s.apply(self.c.operation('two'),'t'),('accepted',2))
    def test_tenant_scopes_local_identity(self):
        self.seed();self.assertIsNone(self.c.read('other','n'))
    def test_concurrent_retries_return_one_receipt_version(self):
        e=self.seed()
        with ThreadPoolExecutor(max_workers=6) as p:rs=list(p.map(lambda _:self.s.apply(e,'t'),range(6)))
        self.assertEqual(rs,[('accepted',1)]*6)
    def test_unknown_acknowledgement_is_refused(self):
        with self.assertRaises(KeyError):self.c.decision('missing','accepted',1)
    def test_rejected_decision_is_stable_on_retry(self):
        e=self.seed();self.s.apply(e,'t');stale=replace(e,operation='stale',body='different');self.assertEqual(self.s.apply(stale,'t'),('conflict',1));self.assertEqual(self.s.apply(stale,'t'),('conflict',1))

if __name__=='__main__':unittest.main()
