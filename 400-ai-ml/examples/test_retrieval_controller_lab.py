import unittest
from retrieval_controller_lab import (
    Evidence, Search, Finish, SearchUnavailable, FIXTURE, run, planner, retrieve,
)


class ControllerTests(unittest.TestCase):
    def call(self, choose=planner, search=retrieve, **options):
        return run(choose, search, tenant="shop-a", required=frozenset({"old_rule", "new_rule"}),
                   expected_versions={"old": "v1", "new": "v2"}, **options)

    def test_completes_with_both_versions(self):
        result = self.call()
        self.assertEqual(result.status, "ready")
        self.assertFalse(result.missing)
        self.assertEqual(result.queries, ("old policy", "new policy"))

    def test_repeated_query_stops_after_one_backend_call(self):
        calls = []
        def search(query, tenant):
            calls.append(query)
            return []
        result = self.call(lambda state: Search("  OLD  policy "), search)
        self.assertEqual(result.status, "repeated_query")
        self.assertEqual(calls, ["old policy"])

    def test_budget_prevents_second_search(self):
        result = self.call(max_searches=1)
        self.assertEqual(result.status, "budget_exhausted")
        self.assertEqual(result.queries, ("old policy",))

    def test_empty_evidence_is_not_service_outage(self):
        def choose(state):
            return Search("policy") if not state.attempted_queries else Finish(())
        self.assertEqual(self.call(choose, lambda q, t: []).status, "insufficient_evidence")
        def outage(q, t):
            raise SearchUnavailable()
        self.assertEqual(self.call(choose, outage).status, "retrieval_unavailable")

    def test_unauthorized_and_stale_evidence_never_reaches_planner(self):
        bad = [Evidence("old", "shop-b", "v1", frozenset({"old_rule"}), "private"),
               Evidence("new", "shop-a", "v1", frozenset({"new_rule"}), "stale")]
        seen = []
        def choose(state):
            seen.extend(state.evidence)
            return Search("policy") if not state.attempted_queries else Finish(())
        result = self.call(choose, lambda q, t: bad)
        self.assertEqual(result.status, "insufficient_evidence")
        self.assertEqual(seen, [])

    def test_unknown_citation_is_rejected(self):
        self.assertEqual(self.call(lambda state: Finish(("invented",))).status, "invalid_citation")

    def test_completion_checks_cited_subset(self):
        def choose(state):
            return Search("old new") if not state.attempted_queries else Finish(("old",))
        result = self.call(choose)
        self.assertEqual(result.status, "insufficient_evidence")
        self.assertEqual(result.missing, frozenset({"new_rule"}))

    def test_same_source_version_with_conflicting_content_stops(self):
        def choose(state):
            return Search("one" if not state.attempted_queries else "two")
        def search(query, tenant):
            return [FIXTURE[0] if query == "one" else
                    Evidence("old", "shop-a", "v1", frozenset({"old_rule"}), "changed")]
        self.assertEqual(self.call(choose, search).status, "source_conflict")

    def test_invalid_plan_and_budget(self):
        self.assertEqual(self.call(lambda state: object()).status, "invalid_plan")
        self.assertEqual(self.call(lambda state: Search(" ")).status, "invalid_plan")
        for value in [-1, True, 1.5]:
            with self.assertRaises(ValueError):
                self.call(max_searches=value)


if __name__ == "__main__":
    unittest.main()
