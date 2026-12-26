import unittest
from itertools import product
from inference_accounting_lab import kv_bytes, latency, paged_token_slots, speculative_marginal, weight_payload_bytes


class AccountingTests(unittest.TestCase):
    def test_weight_units_and_rounding(self):
        self.assertEqual(weight_payload_bytes(70_000_000_000, 4), 35_000_000_000)
        self.assertEqual(weight_payload_bytes(3, 4), 2)

    def test_gqa_and_mha_cache(self):
        self.assertEqual(kv_bytes(32, 8, 128, 2, [8192]), 2**30)
        self.assertEqual(kv_bytes(32, 32, 128, 2, [8192]), 4 * 2**30)
        self.assertEqual(kv_bytes(32, 8, 128, 2, [4096, 4096]), 2**30)

    def test_paging_retains_tail_waste(self):
        self.assertEqual(paged_token_slots([17, 31], 16), 64)
        self.assertEqual(paged_token_slots([0, 16], 16), 16)

    def test_speculative_exact_on_finite_grid_including_zero_mass(self):
        distributions = [(a / 4, b / 4, (4 - a - b) / 4)
                         for a in range(5) for b in range(5 - a)]
        for p, q in product(distributions, repeat=2):
            with self.subTest(p=p, q=q):
                actual, rejection = speculative_marginal(p, q)
                for expected, value in zip(p, actual):
                    self.assertAlmostEqual(expected, value)
                self.assertGreaterEqual(rejection, 0)
                self.assertLessEqual(rejection, 1)

    def test_draft_can_be_wrong_but_correction_preserves_target(self):
        corrected, rejection = speculative_marginal((.2, .3, .5), (.6, .3, .1))
        self.assertAlmostEqual(rejection, .4)
        for a, b in zip(corrected, (.2, .3, .5)):
            self.assertAlmostEqual(a, b)

    def test_latency_denominator_excludes_first_token(self):
        result = latency(0, [.3, .36, .42], .44)
        self.assertAlmostEqual(result.ttft_seconds, .3)
        self.assertAlmostEqual(result.mean_after_first_seconds, .06)
        self.assertAlmostEqual(result.total_seconds, .44)

    def test_single_token_has_no_intertoken_mean(self):
        self.assertIsNone(latency(0, [.3], .31).mean_after_first_seconds)

    def test_invalid_inputs(self):
        calls = [lambda: weight_payload_bytes(True, 4), lambda: kv_bytes(0, 8, 128, 2, [1]),
                 lambda: kv_bytes(32, 8, 128, 2, [-1]), lambda: paged_token_slots([1], 0),
                 lambda: speculative_marginal((.2, .3), (.5, .5)),
                 lambda: speculative_marginal((1,), (.5, .5)),
                 lambda: speculative_marginal((float('nan'),), (1,)),
                 lambda: latency(0, [], 1), lambda: latency(0, [.3, .2], .4)]
        for call in calls:
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
