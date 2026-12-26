import sqlite3
import unittest
from corpus_lifecycle_lab import connect, paragraphs, publish, remove, search


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()

    def tearDown(self):
        self.db.close()

    def test_offsets_round_trip_unicode(self):
        text = "  Café policy.\n\n  Opened: 7 days.  "
        chunks = paragraphs(text)
        self.assertEqual(len(chunks), 2)
        for c in chunks:
            self.assertEqual(text[c.start:c.end], c.text)

    def test_empty_and_oversized_are_not_silently_accepted(self):
        for text, size in [(" \n ", 20), ("long paragraph", 3)]:
            with self.assertRaises(ValueError):
                paragraphs(text, size)

    def test_tenant_filter_precedes_result_exposure(self):
        publish(self.db, "a", "p", "fixture://a", "Secret A.")
        publish(self.db, "b", "p", "fixture://b", "Secret B.")
        self.assertEqual([r[4] for r in search(self.db, "a", "Secret")], ["Secret A."])

    def test_update_removes_old_chunks(self):
        publish(self.db, "a", "p", "fixture://p", "Old.\n\nExtra old.")
        publish(self.db, "a", "p", "fixture://p", "Current.", 1)
        self.assertEqual(search(self.db, "a", "Old"), [])
        self.assertEqual(len(search(self.db, "a", "")), 1)

    def test_stale_update_rejected(self):
        publish(self.db, "a", "p", "fixture://p", "Current.")
        with self.assertRaises(ValueError):
            publish(self.db, "a", "p", "fixture://p", "Stale.", 0)
        self.assertEqual(search(self.db, "a", "Current")[0][1], 1)

    def test_delete_tombstone_blocks_old_worker(self):
        publish(self.db, "a", "p", "fixture://p", "Current.")
        remove(self.db, "a", "p", 1)
        self.assertEqual(search(self.db, "a", ""), [])
        with self.assertRaises(ValueError):
            publish(self.db, "a", "p", "fixture://p", "Resurrected.", 1)

    def test_failed_extraction_preserves_previous_version(self):
        publish(self.db, "a", "p", "fixture://p", "Current.")
        with self.assertRaises(ValueError):
            publish(self.db, "a", "p", "fixture://p", "", 1)
        self.assertEqual(search(self.db, "a", "Current")[0][1], 1)

    def test_failed_insert_rolls_back_manifest_and_chunks(self):
        publish(self.db, "a", "p", "fixture://p", "Current.")
        self.db.execute("CREATE TRIGGER fail BEFORE INSERT ON chunks BEGIN SELECT RAISE(ABORT, 'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            publish(self.db, "a", "p", "fixture://p", "Replacement.", 1)
        self.assertEqual(search(self.db, "a", "Current")[0][1], 1)


if __name__ == "__main__":
    unittest.main()
