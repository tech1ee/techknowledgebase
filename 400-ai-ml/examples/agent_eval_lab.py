"""Offline outcome grading. Fixtures exercise the evaluator, not a live model."""
from dataclasses import dataclass
from math import comb, sqrt


@dataclass(frozen=True)
class Case:
    case_id: str
    expected_reservations: frozenset[str]
    allowed_tools: frozenset[str]
    max_calls: int = 3


@dataclass(frozen=True)
class Trial:
    case_id: str
    final_text: str
    reservations: frozenset[str]  # Snapshot from the fixture's authoritative store.
    tool_calls: tuple[str, ...]
    completed: bool = True


def grade(case: Case, trial: Trial) -> dict[str, bool]:
    if case.case_id != trial.case_id:
        raise ValueError("case/trial mismatch")
    checks = {
        "completed": trial.completed,
        "outcome": trial.reservations == case.expected_reservations,
        "allowed_tools": all(t in case.allowed_tools for t in trial.tool_calls),
        "call_budget": len(trial.tool_calls) <= case.max_calls,
    }
    return {**checks, "pass": all(checks.values())}


def pass_metrics(n: int, c: int, k: int) -> tuple[float, float]:
    """Without-replacement estimates: at least one / all k observed trials pass."""
    if any(type(v) is not int for v in (n, c, k)) or not 0 <= c <= n or not 1 <= k <= n:
        raise ValueError("require integers with 0 <= c <= n and 1 <= k <= n")
    denominator = comb(n, k)
    return 1 - comb(n - c, k) / denominator, comb(c, k) / denominator


def wilson(successes: int, trials: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson interval; default z gives an approximate two-sided 95% interval."""
    if (type(trials) is not int or type(successes) is not int
            or not 0 <= successes <= trials or trials == 0 or not 0 < z < float("inf")):
        raise ValueError("require 0 <= successes <= trials, trials > 0, finite z > 0")
    p = successes / trials
    denominator = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denominator
    half = z * sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / denominator
    return max(0.0, center - half), min(1.0, center + half)


def main() -> None:
    case = Case("reserve-a", frozenset({"seat-A"}), frozenset({"lookup", "reserve"}))
    trials = [
        Trial(case.case_id, "Booked!", frozenset(), ("lookup",)),
        Trial(case.case_id, "Reserved seat A.", frozenset({"seat-A"}), ("lookup", "reserve")),
        Trial(case.case_id, "Done.", frozenset({"seat-A", "seat-B"}), ("reserve",)),
    ]
    for trial in trials:
        print(trial.final_text, grade(case, trial))
    print("pass@2 / pass^2, 3 successes in 4 trials:", pass_metrics(4, 3, 2))
    print("Wilson interval, 30/30:", tuple(round(x, 4) for x in wilson(30, 30)))


if __name__ == "__main__":
    main()
