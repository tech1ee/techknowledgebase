from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    retry_after_seconds: float


class FixedWindowLimiter:
    def __init__(self, limit: int, window_seconds: float) -> None:
        if limit < 1 or window_seconds <= 0:
            raise ValueError("limit must be >= 1 and window_seconds > 0")
        self.limit = limit
        self.window_seconds = window_seconds
        self._counts: dict[tuple[str, int], int] = {}

    def allow(self, subject: str, now: float) -> RateLimitDecision:
        bucket = int(now // self.window_seconds)
        key = (subject, bucket)
        current = self._counts.get(key, 0)
        if current < self.limit:
            self._counts[key] = current + 1
            return RateLimitDecision(True, 0.0)
        next_window = (bucket + 1) * self.window_seconds
        return RateLimitDecision(False, max(0.0, next_window - now))


class TokenBucketLimiter:
    def __init__(self, refill_per_second: float, burst_capacity: float) -> None:
        if refill_per_second <= 0 or burst_capacity <= 0:
            raise ValueError("refill_per_second and burst_capacity must be > 0")
        self.refill_per_second = refill_per_second
        self.burst_capacity = burst_capacity
        self._state: dict[str, tuple[float, float]] = {}

    def allow(self, subject: str, now: float, cost: float = 1.0) -> RateLimitDecision:
        if cost <= 0:
            raise ValueError("cost must be > 0")
        if cost > self.burst_capacity:
            return RateLimitDecision(False, math.inf)
        tokens, last_ts = self._state.get(subject, (self.burst_capacity, now))
        effective_ts = max(now, last_ts)
        elapsed = effective_ts - last_ts
        tokens = min(self.burst_capacity, tokens + elapsed * self.refill_per_second)
        if tokens >= cost:
            self._state[subject] = (tokens - cost, effective_ts)
            return RateLimitDecision(True, 0.0)
        self._state[subject] = (tokens, effective_ts)
        deficit = cost - tokens
        return RateLimitDecision(False, deficit / self.refill_per_second)


class GCRALimiter:
    def __init__(self, rate_per_second: float, burst_capacity: int) -> None:
        if rate_per_second <= 0 or burst_capacity < 1:
            raise ValueError("rate_per_second must be > 0 and burst_capacity >= 1")
        self.emission_interval = 1.0 / rate_per_second
        self.burst_offset = self.emission_interval * (burst_capacity - 1)
        self._tat: dict[str, float] = {}

    def allow(self, subject: str, now: float) -> RateLimitDecision:
        tat = self._tat.get(subject, now)
        allow_at = tat - self.burst_offset
        if now < allow_at:
            return RateLimitDecision(False, allow_at - now)
        new_tat = max(tat, now) + self.emission_interval
        self._tat[subject] = new_tat
        return RateLimitDecision(True, 0.0)


def simulate_boundary_burst() -> dict[str, int]:
    timestamps = [9.5 + i * 0.04 for i in range(10)] + [10.05 + i * 0.04 for i in range(10)]

    fixed = FixedWindowLimiter(limit=10, window_seconds=10.0)
    bucket = TokenBucketLimiter(refill_per_second=1.0, burst_capacity=10.0)
    gcra = GCRALimiter(rate_per_second=1.0, burst_capacity=10)

    return {
        "fixed_window_admitted_in_1s": sum(1 for t in timestamps if fixed.allow("u1", t).allowed),
        "token_bucket_admitted_in_1s": sum(1 for t in timestamps if bucket.allow("u1", t).allowed),
        "gcra_admitted_in_1s": sum(1 for t in timestamps if gcra.allow("u1", t).allowed),
    }


if __name__ == "__main__":
    summary = simulate_boundary_burst()
    print("20 requests sent across t=9.5s..10.41s (nominal policy: 10 req / 10s):")
    for name, admitted in summary.items():
        print(f"  {name}: {admitted}")
