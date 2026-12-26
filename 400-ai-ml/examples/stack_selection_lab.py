"""Synthetic stack comparison: requirements first, comparable trials second.

Run with Python 3.10+. No service access, models, or dependencies.
Costs are invented USD totals for the complete trial, including failed tasks.
"""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Trial:
    name: str
    cohort: str  # Immutable dataset + harness + acceptance-rule identifier.
    tasks: int
    accepted: int
    total_cost: Decimal
    p95_seconds: Decimal
    capabilities: frozenset[str]

    def __post_init__(self):
        if not self.cohort or not self.name:
            raise ValueError("A trial needs a name and cohort")
        if self.tasks <= 0 or not 0 <= self.accepted <= self.tasks:
            raise ValueError("Invalid task counts")
        if not self.total_cost.is_finite() or self.total_cost < 0:
            raise ValueError("Cost must be finite and nonnegative")
        if not self.p95_seconds.is_finite() or self.p95_seconds <= 0:
            raise ValueError("Latency must be finite and positive")

    @property
    def acceptance(self) -> Decimal:
        return Decimal(self.accepted) / Decimal(self.tasks)

    @property
    def cost_per_accepted(self) -> Decimal:
        return (self.total_cost / self.accepted if self.accepted
                else Decimal("Infinity"))


def frontier(trials: list[Trial], *, required: frozenset[str],
             min_acceptance: Decimal, max_p95: Decimal) -> list[Trial]:
    """Return nondominated feasible trials, not an automatically chosen winner.

    Absence of positive capability evidence is NOT a pass. The lab does not
    establish capability truth: callers supply reviewed evidence. All trials
    must refer to the same tasks, acceptance rules, and measurement conditions.
    """
    if not min_acceptance.is_finite() or not 0 <= min_acceptance <= 1:
        raise ValueError("Invalid acceptance threshold")
    if not max_p95.is_finite() or max_p95 <= 0:
        raise ValueError("Invalid latency threshold")
    if len({t.name for t in trials}) != len(trials):
        raise ValueError("Duplicate trial name")
    if len({(t.cohort, t.tasks) for t in trials}) > 1:
        raise ValueError("Trials must use the same comparison cohort")
    feasible = [t for t in trials if required <= t.capabilities
                and t.accepted > 0 and t.acceptance >= min_acceptance
                and t.p95_seconds <= max_p95]

    def dominates(a: Trial, b: Trial) -> bool:
        weak = (a.acceptance >= b.acceptance
                and a.cost_per_accepted <= b.cost_per_accepted
                and a.p95_seconds <= b.p95_seconds)
        strict = (a.acceptance > b.acceptance
                  or a.cost_per_accepted < b.cost_per_accepted
                  or a.p95_seconds < b.p95_seconds)
        return weak and strict

    return [b for b in feasible if not any(dominates(a, b) for a in feasible)]


def example_trials() -> list[Trial]:
    capabilities = frozenset({"approved_region", "tenant_filter"})
    return [
        Trial("small", "fixture-v1", 100, 80, Decimal("8"), Decimal("2"), capabilities),
        Trial("large", "fixture-v1", 100, 95, Decimal("38"), Decimal("5"), capabilities),
        Trial("wasteful", "fixture-v1", 100, 80, Decimal("16"), Decimal("3"), capabilities),
        Trial("unverified", "fixture-v1", 100, 99, Decimal("4"), Decimal("1"), frozenset()),
    ]


if __name__ == "__main__":
    chosen = frontier(example_trials(), required=frozenset({"approved_region", "tenant_filter"}),
                      min_acceptance=Decimal("0.75"), max_p95=Decimal("6"))
    for t in chosen:
        print(f"{t.name}: accepted={t.acceptance:.0%}, "
              f"USD/accepted={t.cost_per_accepted:.2f}, p95={t.p95_seconds}s")
