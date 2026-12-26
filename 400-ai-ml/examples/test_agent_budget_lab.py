import tempfile
from pathlib import Path
import unittest
from agent_budget_lab import connect, create_budget, reserve, mark_unknown, settle, used


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        path = str(Path(self.temp.name) / 'budget.sqlite')
        self.a, self.b = connect(path), connect(path)
        create_budget(self.a, 't', 100)

    def tearDown(self):
        self.a.close(); self.b.close(); self.temp.cleanup()

    def test_two_connections_cannot_each_spend_the_same_balance(self):
        self.assertTrue(reserve(self.a, 't', 'a', 60))
        self.assertFalse(reserve(self.b, 't', 'b', 60))

    def test_unknown_usage_keeps_reservation(self):
        reserve(self.a, 't', 'a', 60)
        mark_unknown(self.b, 't', 'a')
        self.assertEqual(used(self.a, 't'), 60)
        self.assertFalse(reserve(self.b, 't', 'b', 60))

    def test_reconciliation_releases_only_unused_units(self):
        reserve(self.a, 't', 'a', 60)
        mark_unknown(self.a, 't', 'a')
        settle(self.b, 't', 'a', 35)
        self.assertTrue(reserve(self.a, 't', 'b', 60))
        self.assertEqual(used(self.b, 't'), 95)

    def test_duplicate_intent_does_not_admit_another_call(self):
        reserve(self.a, 't', 'a', 60)
        self.assertFalse(reserve(self.b, 't', 'a', 60))
        with self.assertRaises(ValueError):
            reserve(self.b, 't', 'a', 50)

    def test_settlement_is_idempotent_and_conflicts_fail(self):
        reserve(self.a, 't', 'a', 60)
        settle(self.a, 't', 'a', 35)
        settle(self.b, 't', 'a', 35)
        with self.assertRaises(ValueError):
            settle(self.b, 't', 'a', 36)
        self.assertEqual(used(self.a, 't'), 35)

    def test_upper_bound_violation_is_not_hidden(self):
        reserve(self.a, 't', 'a', 60)
        with self.assertRaises(ValueError):
            settle(self.a, 't', 'a', 61)
        self.assertEqual(used(self.a, 't'), 60)

    def test_tasks_have_separate_budgets(self):
        create_budget(self.a, 'other', 100)
        reserve(self.a, 't', 'a', 100)
        self.assertTrue(reserve(self.b, 'other', 'a', 100))

    def test_invalid_counts_and_unknown_task(self):
        for value in [-1, 0, True, 1.5]:
            with self.assertRaises(ValueError):
                reserve(self.a, 't', 'a', value)
        with self.assertRaises(ValueError):
            reserve(self.a, 'missing', 'a', 1)


if __name__ == '__main__':
    unittest.main()
