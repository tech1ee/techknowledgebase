"""Bounded resilience mechanisms for one asyncio event loop; no remote effects.

A read operation supplies a dependency-specific error classifier. This lab never
infers retry safety from an exception or invents a successful business outcome.
"""
import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass
import math
import random


class DependencyFailure(Exception):
    def __init__(self, message='dependency unavailable', retry_after=0.0):
        if not math.isfinite(retry_after) or retry_after < 0:
            raise ValueError('retry_after must be finite and nonnegative')
        super().__init__(message)
        self.retry_after = retry_after


class AttemptTimeout(DependencyFailure):
    pass


class DeadlineExceeded(Exception):
    pass


class RetryBudgetExhausted(Exception):
    pass


class CircuitOpen(Exception):
    pass


class BulkheadFull(Exception):
    pass


def positive(value):
    if not math.isfinite(value) or value <= 0:
        raise ValueError('expected a finite positive value')


def jitter_delay(base, cap, retry_index, uniform=random.uniform):
    positive(base)
    positive(cap)
    if not isinstance(retry_index, int) or retry_index < 0:
        raise ValueError('retry index must be a nonnegative integer')
    try:
        bound = min(cap, math.ldexp(base, retry_index))
    except OverflowError:
        bound = cap
    return uniform(0.0, bound)


@dataclass
class RetryBudget:
    """Finite shared allowance, deliberately without a production refill policy."""
    remaining: int

    def __post_init__(self):
        if not isinstance(self.remaining, int) or self.remaining < 0:
            raise ValueError('retry allowance must be nonnegative')

    def take(self):
        if not self.remaining:
            raise RetryBudgetExhausted()
        self.remaining -= 1


class Bulkhead:
    """Immediate rejection: no internal waiting queue, one event loop only."""
    def __init__(self, capacity):
        if not isinstance(capacity, int) or capacity <= 0:
            raise ValueError('capacity must be a positive integer')
        self.capacity = capacity
        self.active = 0

    @asynccontextmanager
    async def permit(self):
        if self.active >= self.capacity:
            raise BulkheadFull()
        self.active += 1
        try:
            yield
        finally:
            self.active -= 1


class CircuitBreaker:
    """Consecutive classified failures, one half-open probe, epoch fencing.

    Admission/state updates contain no await. Not thread-safe or fleet-global.
    Old in-flight outcomes cannot change a newer state generation.
    """
    def __init__(self, threshold, cooldown, clock):
        if not isinstance(threshold, int) or threshold <= 0:
            raise ValueError('threshold must be positive')
        positive(cooldown)
        self.threshold, self.cooldown, self.clock = threshold, cooldown, clock
        self.state, self.failures, self.epoch = 'closed', 0, 0
        self.reopen_at = 0.0

    def _open(self):
        self.state = 'open'
        self.epoch += 1
        self.reopen_at = self.clock() + self.cooldown

    def _admit(self):
        if self.state == 'half-open':
            raise CircuitOpen('probe already running')
        if self.state == 'open':
            if self.clock() < self.reopen_at:
                raise CircuitOpen('cooldown')
            self.state = 'half-open'
            self.epoch += 1
        return self.epoch, self.state == 'half-open'

    def _finish(self, ticket, outcome):
        epoch, probe = ticket
        if epoch != self.epoch:
            return
        if probe:
            if outcome == 'success':
                self.state, self.failures = 'closed', 0
                self.epoch += 1
            else:
                # A cancelled/ignored probe gives no recovery evidence.
                self._open()
        elif outcome == 'success':
            self.failures = 0
        elif outcome == 'failure':
            self.failures += 1
            if self.failures >= self.threshold:
                self._open()

    async def call(self, operation):
        ticket = self._admit()
        try:
            result = await operation()
        except DependencyFailure:
            self._finish(ticket, 'failure')
            raise
        except BaseException:
            self._finish(ticket, 'neutral')
            raise
        else:
            self._finish(ticket, 'success')
            return result


async def retry_read(operation, *, max_attempts, total_timeout, attempt_timeout,
                     budget, base_delay=0.01, max_delay=0.1,
                     safe_to_repeat=True, uniform=random.uniform, breaker=None):
    """Retry classified failures under one deadline, including all backoff.

    operation(attempt_number) receives a one-based number. Contract requires
    cooperative cancellation. No response-body ownership or HTTP adapter here.
    """
    if not isinstance(max_attempts, int) or max_attempts <= 0:
        raise ValueError('max_attempts includes the initial call and must be positive')
    for value in (total_timeout, attempt_timeout, base_delay, max_delay):
        positive(value)
    loop = asyncio.get_running_loop()
    end = loop.time() + total_timeout
    overall = asyncio.timeout_at(end)
    try:
        async with overall:
            for attempt in range(1, max_attempts + 1):
                if attempt > 1:
                    budget.take()
                async def timed_attempt():
                    local = asyncio.timeout(attempt_timeout)
                    try:
                        async with local:
                            return await operation(attempt)
                    except TimeoutError as exc:
                        if not local.expired():
                            raise
                        raise AttemptTimeout('attempt deadline') from exc
                try:
                    if breaker is None:
                        return await timed_attempt()
                    return await breaker.call(timed_attempt)
                except DependencyFailure as exc:
                    if not safe_to_repeat or attempt == max_attempts:
                        raise
                    delay = max(exc.retry_after,
                                jitter_delay(base_delay, max_delay, attempt - 1, uniform))
                    if delay >= end - loop.time():
                        raise DeadlineExceeded('no time for another attempt') from exc
                    await asyncio.sleep(delay)
    except TimeoutError as exc:
        if overall.expired():
            raise DeadlineExceeded('operation deadline') from exc
        raise


async def read_with_isolation(operation, *, bulkhead, breaker, budget):
    """Bound logical operations; breaker observes each admitted attempt."""
    async with bulkhead.permit():
        return await retry_read(operation, max_attempts=3, total_timeout=0.5,
                                attempt_timeout=0.1, budget=budget, breaker=breaker)
