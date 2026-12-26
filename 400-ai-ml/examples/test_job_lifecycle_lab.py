import tempfile
import sqlite3
import unittest
from pathlib import Path
from job_lifecycle_lab import connect, submit, claim, complete, cancel_queued, status


class JobTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = str(Path(self.directory.name) / "jobs.sqlite")
        self.a = connect(self.path)
        self.b = connect(self.path)
        self.job = submit(self.a, "a", "request", {"x": 1})

    def tearDown(self):
        self.a.close()
        self.b.close()
        self.directory.cleanup()

    def test_duplicate_submission_and_parameter_mismatch(self):
        self.assertEqual(submit(self.b, "a", "request", {"x": 1}), self.job)
        with self.assertRaises(ValueError):
            submit(self.b, "a", "request", {"x": 2})
        self.assertEqual(status(self.a, "a", self.job), "queued")

    def test_active_lease_cannot_be_claimed_again(self):
        self.assertIsNotNone(claim(self.a, 100, 10))
        self.assertIsNone(claim(self.b, 109, 10))

    def test_stale_worker_cannot_commit_after_reclaim(self):
        old = claim(self.a, 100, 10)
        new = claim(self.b, 110, 10)
        self.assertFalse(complete(self.a, old, 111, "wrong"))
        self.assertTrue(complete(self.b, new, 111, "right"))
        self.assertEqual(self.a.execute("SELECT value FROM results").fetchall(), [("right",)])

    def test_expired_owner_cannot_commit_before_reclaim(self):
        lease = claim(self.a, 100, 10)
        self.assertFalse(complete(self.a, lease, 110, "too late"))

    def test_lost_ack_and_reopen_do_not_duplicate_effect(self):
        lease = claim(self.a, 100)
        self.assertTrue(complete(self.a, lease, 101, "one result"))
        self.assertFalse(complete(self.b, lease, 102, "duplicate"))
        c = connect(self.path)
        try:
            self.assertEqual(status(c, "a", self.job), "succeeded")
            self.assertEqual(c.execute("SELECT COUNT(*) FROM results").fetchone()[0], 1)
        finally:
            c.close()

    def test_cancel_before_claim_and_tenant_scope(self):
        self.assertFalse(cancel_queued(self.b, "b", self.job))
        self.assertIsNone(status(self.b, "b", self.job))
        self.assertTrue(cancel_queued(self.b, "a", self.job))
        self.assertIsNone(claim(self.a, 100))

    def test_running_job_is_not_claimed_cancelled(self):
        claim(self.a, 100)
        self.assertFalse(cancel_queued(self.b, "a", self.job))
        self.assertEqual(status(self.b, "a", self.job), "running")

    def test_result_failure_rolls_back_status(self):
        lease = claim(self.a, 100)
        self.a.execute("CREATE TRIGGER reject_result BEFORE INSERT ON results BEGIN SELECT RAISE(ABORT, 'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            complete(self.a, lease, 101, "rejected")
        self.assertEqual(status(self.b, "a", self.job), "running")
        self.assertEqual(self.b.execute("SELECT COUNT(*) FROM results").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
