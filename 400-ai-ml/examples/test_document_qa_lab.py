from dataclasses import replace
import unittest
from document_qa_lab import answer_return_window, citation_is_current, connect, publish, remove, search


class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.pages = ["Policy title\n\nUnopened return window: 30 days.", "Opened return window: 7 days."]
        publish(self.db, "a", "policy", b"source", self.pages, parser="fixture-v1")

    def tearDown(self):
        self.db.close()

    def test_page_and_character_offsets_reproduce_quote(self):
        for c in search(self.db, "a", "return"):
            self.assertEqual(self.pages[c.page - 1][c.start:c.end], c.quote)
            self.assertTrue(citation_is_current(self.db, "a", c))

    def test_authorization_filter_applies_before_limit(self):
        publish(self.db, "b", "private", b"private", ["Opened return window: 99 days."], parser="fixture-v1")
        results = search(self.db, "a", "opened", limit=1)
        self.assertEqual(results[0].quote, "Opened return window: 7 days.")
        self.assertFalse(citation_is_current(self.db, "b", results[0]))

    def test_narrow_answer_distinguishes_opened_from_unopened(self):
        self.assertEqual(answer_return_window(self.db, "a", opened=True)["days"], 7)
        self.assertEqual(answer_return_window(self.db, "a", opened=False)["days"], 30)

    def test_missing_and_conflicting_evidence(self):
        self.assertEqual(answer_return_window(self.db, "unknown", opened=True)["status"], "insufficient_evidence")
        publish(self.db, "a", "other", b"other", ["Opened return window: 9 days."], parser="fixture-v1")
        self.assertEqual(answer_return_window(self.db, "a", opened=True)["status"], "conflicting_evidence")

    def test_citation_invalid_after_revision(self):
        c = search(self.db, "a", "opened")[0]
        publish(self.db, "a", "policy", b"new", ["Opened return window: 5 days."], parser="fixture-v1", expected_revision=1)
        self.assertFalse(citation_is_current(self.db, "a", c))
        self.assertEqual(answer_return_window(self.db, "a", opened=True)["days"], 5)

    def test_deletion_removes_searchability_and_validity(self):
        c = search(self.db, "a", "opened")[0]
        remove(self.db, "a", "policy", 1)
        self.assertEqual(search(self.db, "a", "opened"), [])
        self.assertFalse(citation_is_current(self.db, "a", c))

    def test_tampered_quote_page_hash_and_offsets_rejected(self):
        c = search(self.db, "a", "opened")[0]
        for changed in [replace(c, quote="Opened return window: 90 days."), replace(c, page=1),
                        replace(c, source_hash="fake"), replace(c, start=1)]:
            self.assertFalse(citation_is_current(self.db, "a", changed))

    def test_stale_publication_does_not_replace_current_source(self):
        with self.assertRaises(ValueError):
            publish(self.db, "a", "policy", b"stale", ["Wrong"], parser="fixture-v1")
        self.assertEqual(answer_return_window(self.db, "a", opened=True)["days"], 7)

    def test_empty_extraction_not_published(self):
        with self.assertRaises(ValueError):
            publish(self.db, "a", "blank", b"scanned", ["", " "], parser="fixture-v1")
        self.assertEqual(self.db.execute("SELECT count(*) FROM documents").fetchone()[0], 1)

    def test_fts_syntax_is_not_executed_as_user_grammar(self):
        self.assertEqual(search(self.db, "a", '" OR * :'), [])
        self.assertEqual(search(self.db, "a", "???"), [])

    def test_same_bytes_new_parser_change_extraction_identity(self):
        before = self.db.execute("SELECT source_hash,extraction_hash FROM documents").fetchone()
        publish(self.db, "a", "policy", b"source", self.pages, parser="fixture-v2", expected_revision=1)
        after = self.db.execute("SELECT source_hash,extraction_hash FROM documents").fetchone()
        self.assertEqual(before[0], after[0])
        self.assertNotEqual(before[1], after[1])

    def test_valid_citation_does_not_verify_an_unrelated_answer(self):
        c = search(self.db, "a", "opened")[0]
        self.assertTrue(citation_is_current(self.db, "a", c))
        unsupported_answer = "Opened returns are allowed for 90 days."
        self.assertNotIn("90", c.quote)
        self.assertIn("90", unsupported_answer)


if __name__ == "__main__":
    unittest.main()
