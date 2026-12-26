import unittest
from reasoning_verifier_lab import feasible, minimum_count, select_verified


class VerifierTests(unittest.TestCase):
    def test_greedy_is_feasible_but_suboptimal(self):
        self.assertTrue(feasible((1, 3, 4), 6, (4, 1, 1)))
        self.assertEqual(minimum_count((1, 3, 4), 6), 2)

    def test_budget_does_not_claim_impossibility(self):
        result = select_verified((1, 3, 4), 6, [(4, 1, 1), (3, 3)], 1)
        self.assertEqual(result.status, "no_verified_candidate_within_budget")
        self.assertIsNone(result.candidate)
        self.assertEqual(result.optimum, 2)

    def test_later_correct_candidate(self):
        result = select_verified((1, 3, 4), 6, [(4, 1, 1), (3, 3)], 2)
        self.assertEqual((result.status, result.candidate, result.inspected),
                         ("verified_optimal", (3, 3), 2))

    def test_generator_not_consumed_past_budget(self):
        def candidates():
            yield (4, 1, 1)
            raise AssertionError("exceeded candidate budget")
        self.assertEqual(select_verified((1, 3, 4), 6, candidates(), 1).inspected, 1)

    def test_unknown_coin_wrong_sum_and_bool_rejected(self):
        for candidate in [(6,), (3,), (True, 1, 4), {3, 3}, "3+3", (-1, 3, 4)]:
            with self.subTest(candidate=candidate):
                self.assertFalse(feasible((1, 3, 4), 6, candidate))

    def test_zero_target_has_empty_optimal_solution(self):
        result = select_verified((3, 4), 0, [()], 1)
        self.assertEqual((result.candidate, result.optimum), ((), 0))

    def test_unreachable_problem(self):
        result = select_verified((4, 6), 3, [(3,)], 1)
        self.assertEqual(result.status, "problem_unreachable")
        self.assertEqual(result.inspected, 0)

    def test_invalid_problem_and_budget(self):
        for coins, target in [((), 1), ((0, 1), 2), ((True,), 1), ((1,), -1), ((1,), 10_001)]:
            with self.subTest(coins=coins, target=target), self.assertRaises(ValueError):
                minimum_count(coins, target)
        for budget in [0, -1, True, 1.5]:
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                select_verified((1,), 1, [(1,)], budget)

    def test_source_failure_is_not_an_incorrect_answer(self):
        def broken():
            raise OSError("candidate source unavailable")
            yield ()
        with self.assertRaises(OSError):
            select_verified((1,), 1, broken(), 1)


if __name__ == "__main__":
    unittest.main()
