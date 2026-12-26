"""Tests demonstrate both useful behavior and deliberately limited guarantees."""
import unittest
from retrieval_lab import retrieve, recall_at_k, validate_answer


class RetrievalLabTests(unittest.TestCase):
    def test_relevant_document_first(self):
        self.assertEqual(retrieve("unopened return", "shop-a")[0].id, "returns-v2")

    def test_other_tenant_excluded_even_when_relevant(self):
        self.assertNotIn("private-v1", [d.id for d in retrieve("unopened return 90", "shop-a")])
        self.assertEqual(retrieve("unopened return 90", "shop-b")[0].id, "private-v1")

    def test_unknown_tenant_and_empty_query_have_no_hits(self):
        self.assertEqual(retrieve("return", "unknown"), [])
        self.assertEqual(retrieve("", "shop-a"), [])

    def test_unmatched_vocabulary_has_no_hits(self):
        self.assertEqual(retrieve("warranty", "shop-a"), [])
        # The corpus has a return rule, but lexical overlap misses this paraphrase.
        self.assertEqual(retrieve("money back", "shop-a"), [])

    def test_recall_deduplicates_and_respects_k(self):
        self.assertEqual(recall_at_k(["a", "a", "b"], {"a", "b"}, 2), 0.5)
        self.assertEqual(recall_at_k(["a", "b"], {"a", "b"}, 2), 1.0)

    def test_invalid_metric_inputs(self):
        with self.assertRaises(ValueError):
            recall_at_k([], set(), 1)
        with self.assertRaises(ValueError):
            recall_at_k([], {"a"}, 0)
        with self.assertRaises(ValueError):
            retrieve("return", "shop-a", 0)

    def test_citation_membership(self):
        good = {"text": "Return within 30 days.", "source_ids": ["returns-v2"]}
        self.assertEqual(validate_answer(good, {"returns-v2"}), good)
        with self.assertRaises(ValueError):
            validate_answer({"text": "Return.", "source_ids": ["private-v1"]}, {"returns-v2"})

    def test_schema_rejection(self):
        for bad in [None, {}, {"text": "", "source_ids": []},
                    {"text": "Return.", "source_ids": "returns-v2"},
                    {"text": "Return.", "source_ids": [7]},
                    {"text": "Return.", "source_ids": ["returns-v2"], "extra": True}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_answer(bad, {"returns-v2"})

    def test_valid_schema_does_not_prove_truth(self):
        false_answer = {"text": "Return within 900 days.", "source_ids": ["returns-v2"]}
        # Deliberate passing counterexample: this validator cannot verify meaning.
        self.assertEqual(validate_answer(false_answer, {"returns-v2"}), false_answer)


if __name__ == "__main__":
    unittest.main()
