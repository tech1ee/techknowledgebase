"""Units and reset-aware arithmetic for monitoring explanations, not an exporter."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class CounterSample:
    value: float
    monotonic_seconds: float
    reset_epoch: str

    def __post_init__(self):
        if not isfinite(self.value) or self.value < 0 or not isfinite(self.monotonic_seconds):
            raise ValueError('finite nonnegative counter and finite time required')


def rate(before, after):
    elapsed = after.monotonic_seconds - before.monotonic_seconds
    if elapsed <= 0: raise ValueError('sample time must advance')
    if before.reset_epoch != after.reset_epoch or after.value < before.value:
        return None  # Unknown over the reset interval, not zero activity.
    return (after.value - before.value) / elapsed


def cache_hit_fraction(hits, reads):
    if hits < 0 or reads < 0: raise ValueError('counts cannot be negative')
    return hits / (hits + reads) if hits + reads else None


def mean_duration(totals):
    """Pairs are (total_duration_seconds, completed_calls), from comparable intervals."""
    totals = list(totals)
    if any(seconds < 0 or calls < 0 or (calls == 0 and seconds != 0) for seconds, calls in totals):
        raise ValueError('invalid duration/call aggregate')
    calls = sum(n for _, n in totals)
    return sum(seconds for seconds, _ in totals) / calls if calls else None
