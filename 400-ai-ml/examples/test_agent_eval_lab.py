import unittest
from agent_eval_lab import Case, Trial, grade, pass_metrics, wilson


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.case = Case("a", frozenset({"A"}), frozenset({"lookup", "reserve"}), 2)

    def test_text_cannot_substitute_for_outcome(self):
        self.assertFalse(grade(self.case, Trial("a", "Booked A", frozenset(), ()))['pass'])

    def test_valid_alternative_trajectories(self):
        for calls in [("reserve",), ("lookup", "reserve")]:
            self.assertTrue(grade(self.case, Trial("a", "OK", frozenset({"A"}), calls))['pass'])

    def test_extra_side_effect_fails(self):
        self.assertFalse(grade(self.case, Trial("a", "OK", frozenset({"A", "B"}), ()))['pass'])

    def test_forbidden_tool_fails_even_with_correct_outcome(self):
        self.assertFalse(grade(self.case, Trial("a", "OK", frozenset({"A"}), ("admin",)))['pass'])

    def test_timeout_and_budget(self):
        self.assertFalse(grade(self.case, Trial("a", "", frozenset({"A"}), (), False))['pass'])
        self.assertFalse(grade(self.case, Trial("a", "", frozenset({"A"}), ("lookup",)*3))['pass'])

    def test_mismatched_fixture_rejected(self):
        with self.assertRaises(ValueError):
            grade(self.case, Trial("other", "", frozenset(), ()))

    def test_combinatorial_metrics(self):
        self.assertEqual(pass_metrics(4, 3, 2), (1.0, 0.5))
        self.assertEqual(pass_metrics(4, 0, 2), (0.0, 0.0))
        with self.assertRaises(ValueError):
            pass_metrics(4, 3, 5)

    def test_interval_is_not_certainty(self):
        lo, hi = wilson(30, 30)
        self.assertAlmostEqual(lo, 0.8864866)
        self.assertAlmostEqual(hi, 1.0)
        with self.assertRaises(ValueError):
            wilson(0, 0)


if __name__ == "__main__":
    unittest.main()
