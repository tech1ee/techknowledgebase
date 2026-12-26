import unittest
from decimal import Decimal as D
from cost_ledger_lab import Rates, Usage, cost, from_total_input, cost_per_success


class CostTests(unittest.TestCase):
    def setUp(self):
        self.rates = Rates(D('2'), D('2.5'), D('0.2'), D('8'))

    def test_cold_and_warm_accounting(self):
        self.assertEqual(cost(Usage(500, 2000, 0, 300), self.rates), D('.0084'))
        self.assertEqual(cost(Usage(500, 0, 2000, 300), self.rates), D('.0038'))

    def test_output_is_still_billed_on_cache_hit(self):
        self.assertEqual(cost(Usage(0, 0, 2000, 300), self.rates), D('.0028'))

    def test_total_adapter_does_not_double_count(self):
        self.assertEqual(from_total_input(2500, 0, 2000, 300), Usage(500, 0, 2000, 300))
        with self.assertRaises(ValueError):
            from_total_input(100, 80, 80, 0)

    def test_ten_request_example(self):
        cold = cost(Usage(500, 2000, 0, 300), self.rates)
        warm = cost(Usage(500, 0, 2000, 300), self.rates)
        self.assertEqual(cold + 9 * warm, D('.0426'))

    def test_reject_malformed_counts(self):
        for bad in [-1, 1.5, True]:
            with self.assertRaises(ValueError):
                Usage(bad, 0, 0, 0)

    def test_reject_invalid_rates(self):
        for bad in [D('-1'), D('NaN'), D('Infinity')]:
            with self.assertRaises(ValueError):
                Rates(bad, D('0'), D('0'), D('0'))

    def test_zero_success_has_no_finite_unit_cost(self):
        self.assertIsNone(cost_per_success(D('10'), 0))
        self.assertEqual(cost_per_success(D('10'), 80), D('.125'))


if __name__ == "__main__":
    unittest.main()
