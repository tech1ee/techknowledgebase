"""Bounded candidate selection with an exact checker for a finite coin task.

No model calls. A candidate is an untrusted list, not executable Python.
"""
from dataclasses import dataclass
from itertools import islice


def validate_problem(denominations, target):
    if type(target) is not int or not 0 <= target <= 10_000:
        raise ValueError("target must be an integer from 0 through 10000")
    if not denominations or any(type(d) is not int or d <= 0 for d in denominations):
        raise ValueError("denominations must be positive integers")
    return frozenset(denominations)


def minimum_count(denominations, target):
    """Exact unbounded-change DP; None means unreachable under this problem."""
    coins = validate_problem(denominations, target)
    unreachable = target + 1
    best = [0] + [unreachable] * target
    for amount in range(1, target + 1):
        best[amount] = min((best[amount - coin] + 1 for coin in coins if coin <= amount),
                           default=unreachable)
    return None if best[target] >= unreachable else best[target]


def feasible(denominations, target, candidate):
    coins = validate_problem(denominations, target)
    return (type(candidate) in (list, tuple)
            and len(candidate) <= target
            and all(type(coin) is int and coin in coins for coin in candidate)
            and sum(candidate) == target)


@dataclass(frozen=True)
class Selection:
    status: str
    candidate: tuple[int, ...] | None
    inspected: int
    optimum: int | None


def select_verified(denominations, target, candidates, budget):
    if type(budget) is not int or budget <= 0:
        raise ValueError("budget must be a positive integer")
    optimum = minimum_count(denominations, target)
    if optimum is None:
        return Selection("problem_unreachable", None, 0, None)
    inspected = 0
    for candidate in islice(candidates, budget):
        inspected += 1
        if feasible(denominations, target, candidate) and len(candidate) == optimum:
            return Selection("verified_optimal", tuple(candidate), inspected, optimum)
    return Selection("no_verified_candidate_within_budget", None, inspected, optimum)


def main():
    denominations, target = (1, 3, 4), 6
    candidates = [(4, 1, 1), (4, 1, 1), (3, 3)]
    assert feasible(denominations, target, candidates[0])
    assert len(candidates[0]) > minimum_count(denominations, target)
    print("A feasible answer can be suboptimal; majority voting favors it here.")
    print(select_verified(denominations, target, candidates, budget=2))
    print(select_verified(denominations, target, candidates, budget=3))


if __name__ == "__main__":
    main()
