"""A synthetic price ledger; no current provider prices are encoded here."""
from dataclasses import dataclass
from decimal import Decimal

MILLION = Decimal(1_000_000)


@dataclass(frozen=True)
class Rates:
    input: Decimal
    cache_write: Decimal
    cache_read: Decimal
    output: Decimal

    def __post_init__(self):
        if any(not isinstance(v, Decimal) or not v.is_finite() or v < 0
               for v in (self.input, self.cache_write, self.cache_read, self.output)):
            raise ValueError("rates must be finite, nonnegative Decimal values")


@dataclass(frozen=True)
class Usage:
    uncached: int
    written: int
    read: int
    output: int

    def __post_init__(self):
        if any(type(v) is not int or v < 0 for v in (self.uncached, self.written, self.read, self.output)):
            raise ValueError("usage categories must be disjoint nonnegative integer counts")


def cost(usage: Usage, rates: Rates) -> Decimal:
    return (usage.uncached * rates.input + usage.written * rates.cache_write
            + usage.read * rates.cache_read + usage.output * rates.output) / MILLION


def from_total_input(total: int, writes: int, reads: int, output: int) -> Usage:
    """For an API contract where total input includes disjoint writes and reads."""
    if any(type(v) is not int or v < 0 for v in (total, writes, reads, output)):
        raise ValueError("counts must be nonnegative integers")
    return Usage(total - writes - reads, writes, reads, output)


def cost_per_success(total_cost: Decimal, successes: int) -> Decimal | None:
    if (not total_cost.is_finite() or total_cost < 0
            or type(successes) is not int or successes < 0):
        raise ValueError("nonnegative finite cost and integer successes required")
    return total_cost / successes if successes else None


def main() -> None:
    rates = Rates(*(Decimal(x) for x in ("2", "2.5", "0.2", "8")))
    # A 2,000-token common prefix plus 500 variable input and 300 output tokens.
    cold = cost(Usage(500, 2000, 0, 300), rates)
    warm = cost(Usage(500, 0, 2000, 300), rates)
    no_cache = cost(Usage(2500, 0, 0, 300), rates)
    print("uncached / cold / warm:", no_cache, cold, warm)
    print("ten requests:", cold + 9 * warm, "vs", 10 * no_cache)
    print("cost per success:", cost_per_success(Decimal("10"), 80))


if __name__ == "__main__":
    main()
