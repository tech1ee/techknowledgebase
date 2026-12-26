import unittest
from dataclasses import replace
from decimal import Decimal as D
from stack_selection_lab import Trial, example_trials, frontier


class StackSelectionTests(unittest.TestCase):
    def select(self, trials, **kwargs):
        return frontier(trials, required=frozenset({"approved_region", "tenant_filter"}),
                        min_acceptance=kwargs.get("min_acceptance", D("0.75")),
                        max_p95=kwargs.get("max_p95", D("6")))

    def test_real_tradeoff_survives_and_dominated_trial_does_not(self):
        self.assertEqual([t.name for t in self.select(example_trials())], ["small", "large"])

    def test_unknown_capabilities_fail_closed(self):
        self.assertEqual(self.select([example_trials()[-1]]), [])

    def test_failed_tasks_are_in_cost_numerator(self):
        t = example_trials()[0]
        self.assertEqual(t.cost_per_accepted, D("0.10"))
        self.assertNotEqual(t.cost_per_accepted, t.total_cost / t.tasks)

    def test_zero_success_never_passes_even_zero_threshold(self):
        t = replace(example_trials()[0], accepted=0)
        self.assertEqual(t.cost_per_accepted, D("Infinity"))
        self.assertEqual(self.select([t], min_acceptance=D("0")), [])

    def test_latency_and_acceptance_are_hard_constraints(self):
        self.assertEqual(self.select(example_trials(), min_acceptance=D("0.9"), max_p95=D("3")), [])

    def test_mismatched_cohorts_or_counts_rejected(self):
        a, b = example_trials()[:2]
        for changed in [replace(b, cohort="easier-v2"), replace(b, tasks=101)]:
            with self.assertRaises(ValueError): self.select([a, changed])

    def test_identical_outcomes_are_ties_not_dominance(self):
        a = example_trials()[0]
        self.assertEqual(len(self.select([a, replace(a, name="same-results")])), 2)

    def test_bad_measurements_rejected(self):
        a = example_trials()[0]
        for change in [{"accepted":101}, {"tasks":0}, {"total_cost":D("NaN")},
                       {"total_cost":D("-1")}, {"p95_seconds":D("Infinity")},
                       {"p95_seconds":D("0")}]:
            with self.assertRaises(ValueError): replace(a, **change)
        with self.assertRaises(ValueError): self.select([a, a])
        with self.assertRaises(ValueError): self.select([a], min_acceptance=D("NaN"))
        with self.assertRaises(ValueError): self.select([a], max_p95=D("-1"))


if __name__ == "__main__": unittest.main()
