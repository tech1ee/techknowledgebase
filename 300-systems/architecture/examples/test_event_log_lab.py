from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from event_log_lab import State, Conflict, Invalid, apply, fold, initialize, execute, history, relay_one, connection


class EventLogTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'events.sqlite';initialize(self.path)

    def open(self):return execute(self.path,'a','open',0,'AccountOpened',0)
    def fund(self):
        self.open();return execute(self.path,'a','fund',1,'CreditsAdded',100)
    def count(self,table):
        db=connection(self.path)
        try:return db.execute('SELECT count(*) FROM '+table).fetchone()[0]
        finally:db.close()

    def test_replay_reconstructs_balance(self):
        self.fund()
        execute(self.path,'a','spend1',2,'CreditsSpent',30)
        execute(self.path,'a','add',3,'CreditsAdded',50)
        execute(self.path,'a','spend2',4,'CreditsSpent',25)
        self.assertEqual(fold(history(self.path,'a')),State(5,95))

    def test_same_command_replays_original_event_despite_stale_version(self):
        event=self.fund()
        self.assertEqual(execute(self.path,'a','fund',1,'CreditsAdded',100),event)
        self.assertEqual(self.count('events'),2)
        self.assertEqual(self.count('outbox'),2)

    def test_changed_command_intent_is_rejected(self):
        self.fund()
        with self.assertRaises(Conflict):execute(self.path,'a','fund',2,'CreditsAdded',200)

    def test_commit_failure_leaves_neither_event_nor_outbox(self):
        with self.assertRaises(RuntimeError):execute(self.path,'a','open',0,'AccountOpened',0,True)
        for table in ['events','commands','outbox']:self.assertEqual(self.count(table),0)

    def test_two_stale_spends_cannot_overdraw(self):
        self.fund()
        def spend(command):
            try:execute(self.path,'a',command,2,'CreditsSpent',80);return 'applied'
            except Conflict:return 'conflict'
        with ThreadPoolExecutor(max_workers=2) as pool:outcomes=list(pool.map(spend,['one','two']))
        self.assertCountEqual(outcomes,['applied','conflict'])
        self.assertEqual(fold(history(self.path,'a')).balance,20)
        with self.assertRaises(Invalid):execute(self.path,'a','retry',3,'CreditsSpent',80)

    def test_negative_and_boolean_amounts_are_rejected(self):
        self.open()
        for amount in [-1,True,0]:
            with self.subTest(amount=amount),self.assertRaises(Invalid):
                execute(self.path,'a','bad',1,'CreditsAdded',amount)

    def test_unknown_event_is_not_silently_ignored(self):
        with self.assertRaises(Invalid):apply(State(),dict(schema_version=1,sequence=1,type='Mystery',amount=0))

    def test_future_schema_is_not_silently_reinterpreted(self):
        with self.assertRaises(Invalid):apply(State(),dict(schema_version=2,sequence=1,type='AccountOpened',amount=0))

    def test_gap_in_history_is_rejected(self):
        self.fund();events=history(self.path,'a')
        with self.assertRaises(Invalid):fold(events[1:])

    def test_snapshot_plus_suffix_matches_full_replay(self):
        self.fund();execute(self.path,'a','spend',2,'CreditsSpent',30)
        events=history(self.path,'a');snapshot=fold(events[:2])
        self.assertEqual(fold(events[2:],snapshot),fold(events))

    def test_publisher_failure_keeps_outbox_pending(self):
        self.open()
        def unavailable(event):raise OSError('No broker receipt')
        with self.assertRaises(OSError):relay_one(self.path,unavailable)
        received=[];self.assertIsNotNone(relay_one(self.path,received.append))
        self.assertEqual(len(received),1)

    def test_crash_after_publish_can_duplicate_the_same_event(self):
        self.open();received=[]
        with self.assertRaises(RuntimeError):relay_one(self.path,received.append,True)
        relay_one(self.path,received.append)
        self.assertEqual(len(received),2)
        self.assertEqual(received[0]['id'],received[1]['id'])
        self.assertIsNone(relay_one(self.path,received.append))

    def test_accounts_scope_command_identity(self):
        self.open();execute(self.path,'b','open',0,'AccountOpened',0)
        self.assertEqual(self.count('commands'),2)

    def test_rebuilding_projection_never_calls_publisher(self):
        self.fund();before=self.count('outbox')
        self.assertEqual(fold(history(self.path,'a')).balance,100)
        self.assertEqual(fold(history(self.path,'a')).balance,100)
        self.assertEqual(self.count('outbox'),before)


if __name__=='__main__':unittest.main()
