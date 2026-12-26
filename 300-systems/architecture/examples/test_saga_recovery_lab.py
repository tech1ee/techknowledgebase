from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import subprocess
import sys
import unittest
from saga_recovery_lab import Saga, Participant, LostAcknowledgement


class SagaRecovery(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.participant = Participant(self.root / 'effects.sqlite')
        self.saga = Saga(self.root / 'journal.sqlite', self.participant)
        self.saga.start('order-1', 1200)

    def restart(self):
        self.participant = Participant(self.root / 'effects.sqlite')
        self.saga = Saga(self.root / 'journal.sqlite', self.participant)

    def receipts(self, action):
        with sqlite3.connect(self.root / 'effects.sqlite') as db:
            return db.execute('SELECT count(*) FROM receipts WHERE action=?', (action,)).fetchone()[0]

    def reach_compensation(self):
        self.saga.tick('order-1'); self.saga.tick('order-1')
        self.saga.tick('order-1', reject_fulfillment=True)
        self.assertEqual(self.saga.state('order-1')['mode'], 'compensating')

    def test_success_is_terminal_and_repeated_ticks_do_not_repeat_effects(self):
        for _ in range(3): self.saga.tick('order-1')
        self.assertEqual(self.saga.tick('order-1'), 'completed')
        self.assertEqual(self.participant.snapshot('order-1')['fulfilled'], 1)
        self.assertEqual(self.receipts('charge'), 1)

    def test_charge_commits_before_lost_ack_restart_reuses_receipt(self):
        self.saga.tick('order-1')
        with self.assertRaises(LostAcknowledgement): self.saga.tick('order-1', lose_ack=True)
        self.assertEqual(self.participant.snapshot('order-1')['charged'], 1)
        self.assertEqual(self.saga.state('order-1')['position'], 1)
        code = "from pathlib import Path; from saga_recovery_lab import Participant, Saga; import sys; p=Path(sys.argv[1]); s=Saga(p/'journal.sqlite',Participant(p/'effects.sqlite')); s.tick('order-1'); print(s.tick('order-1'))"
        child = subprocess.run([sys.executable, '-c', code, str(self.root)],
                               cwd=Path(__file__).resolve().parent, text=True, capture_output=True, check=True)
        self.assertEqual(child.stdout.strip(), 'completed')
        self.restart()
        self.assertEqual(self.saga.state('order-1')['status'], 'completed')
        self.assertEqual(self.receipts('charge'), 1)

    def test_unknown_outcome_does_not_start_compensation(self):
        self.saga.tick('order-1')
        self.saga.tick('order-1', unavailable=True)
        self.assertEqual(self.saga.state('order-1')['mode'], 'forward')
        self.assertEqual(self.saga.state('order-1')['position'], 1)
        self.assertEqual(self.receipts('release'), 0)

    def test_definitive_rejection_refunds_then_releases(self):
        self.reach_compensation()
        self.saga.tick('order-1')
        state = self.participant.snapshot('order-1')
        self.assertEqual((state['charged'], state['reserved']), (0, 1))
        self.saga.tick('order-1')
        self.assertEqual(self.saga.state('order-1')['status'], 'cancelled')
        self.assertEqual(self.participant.snapshot('order-1')['reserved'], 0)

    def test_refund_commits_before_lost_ack_is_not_doubled(self):
        self.reach_compensation()
        with self.assertRaises(LostAcknowledgement): self.saga.tick('order-1', lose_ack=True)
        self.assertEqual(self.participant.snapshot('order-1')['charged'], 0)
        self.restart(); self.saga.tick('order-1'); self.saga.tick('order-1')
        self.assertEqual(self.receipts('refund'), 1)
        self.assertEqual(self.saga.state('order-1')['status'], 'cancelled')

    def test_compensation_outage_is_durable_attention_not_success(self):
        self.reach_compensation()
        for _ in range(3): self.saga.tick('order-1', unavailable=True)
        self.restart()
        self.assertEqual(self.saga.state('order-1')['status'], 'needs_attention')
        self.assertEqual(self.participant.snapshot('order-1')['charged'], 1)
        self.assertEqual(self.saga.tick('order-1'), 'needs_attention')
        self.saga.resume_after_reconciliation('order-1')
        self.saga.tick('order-1'); self.saga.tick('order-1')
        self.assertEqual(self.saga.state('order-1')['status'], 'cancelled')

    def test_no_stock_rejects_without_charge_or_compensation(self):
        self.saga.tick('order-1')
        self.saga.start('order-2', 900)
        self.assertEqual(self.saga.tick('order-2'), 'cancelled')
        self.assertEqual(self.receipts('charge'), 0)
        self.assertEqual(self.receipts('refund'), 0)

    def test_changed_saga_or_command_intent_rejected(self):
        with self.assertRaises(ValueError): self.saga.start('order-1', 1400)
        self.saga.tick('order-1')
        with self.assertRaises(ValueError): self.participant.apply('order-1', 'reserve', 1400)
        self.assertEqual(self.participant.snapshot('order-1')['amount'], 1200)

    def test_invalid_money_identity_and_action_rejected(self):
        for amount in (True, 0, -1, 1.2):
            with self.assertRaises(ValueError): self.saga.start('bad', amount)
        with self.assertRaises(ValueError): self.saga.start('bad:id', 100)
        with self.assertRaises(ValueError): self.participant.apply('order-1', 'unknown', 1200)

    def test_receipt_and_effect_rollback_together_on_sql_failure(self):
        with sqlite3.connect(self.root / 'effects.sqlite') as db:
            db.execute("CREATE TRIGGER fail_receipt BEFORE INSERT ON receipts BEGIN SELECT RAISE(ABORT, 'injected'); END")
        with self.assertRaises(sqlite3.IntegrityError): self.saga.tick('order-1')
        self.assertIsNone(self.participant.snapshot('order-1'))
        self.assertEqual(self.saga.state('order-1')['position'], 0)
        with sqlite3.connect(self.root / 'effects.sqlite') as db:
            self.assertEqual(db.execute('SELECT available FROM stock').fetchone()[0], 1)


if __name__ == '__main__': unittest.main()
