import unittest
from vector_search_lab import (
    DOCUMENTS, Document, exact_search, neighbor_recall,
    post_filter_counterexample, reciprocal_rank_fusion,
)


class SearchTests(unittest.TestCase):
    def test_filtered_exact_reference(self):
        found = exact_search(DOCUMENTS, (1, 0), "shop-a", 2)
        self.assertEqual([d.id for d in found], ["local-a", "local-b"])
        self.assertTrue(all(d.tenant == "shop-a" for d in found))

    def test_candidate_budget_can_lose_all_eligible_results(self):
        self.assertEqual(post_filter_counterexample(DOCUMENTS, (1, 0), "shop-a", 2), [])
        found = post_filter_counterexample(DOCUMENTS, (1, 0), "shop-a", 4)
        self.assertEqual(len(found), 2)

    def test_empty_tenant_and_ties(self):
        self.assertEqual(exact_search(DOCUMENTS, (1, 0), "missing", 2), [])
        docs = [Document("b", "a", (1, 0)), Document("a", "a", (1, 0))]
        self.assertEqual([d.id for d in exact_search(docs, (1, 0), "a", 2)], ["a", "b"])

    def test_recall_uses_filtered_reference_and_unique_ids(self):
        self.assertEqual(neighbor_recall(["a", "a", "foreign"], ["a", "b"]), 0.5)
        with self.assertRaises(ValueError):
            neighbor_recall([], [])

    def test_fusion_rewards_agreement_without_comparing_raw_scores(self):
        self.assertEqual(reciprocal_rank_fusion([["sku", "policy"], ["policy", "faq"]]),
                         ["policy", "sku", "faq"])

    def test_duplicates_in_one_list_do_not_inflate_votes(self):
        self.assertEqual(reciprocal_rank_fusion([["a", "a", "b"], ["b"]]),
                         reciprocal_rank_fusion([["a", "b"], ["b"]]))

    def test_invalid_budgets_and_constants(self):
        for k in [0, -1, True, 1.5]:
            with self.assertRaises(ValueError):
                exact_search(DOCUMENTS, (1, 0), "shop-a", k)
        for c in [0, -1, float("nan"), float("inf"), True]:
            with self.assertRaises(ValueError):
                reciprocal_rank_fusion([["a"]], c)


if __name__ == "__main__":
    unittest.main()
