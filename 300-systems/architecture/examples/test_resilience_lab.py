import asyncio
import unittest
from resilience_lab import (AttemptTimeout, Bulkhead, BulkheadFull, CircuitBreaker,
    CircuitOpen, DeadlineExceeded, DependencyFailure, RetryBudget,
    RetryBudgetExhausted, jitter_delay, retry_read)


class Clock:
    now = 0.0
    def __call__(self): return self.now


async def fail(): raise DependencyFailure()
async def ok(): return 'ok'


class MathTests(unittest.TestCase):
    def test_jitter_bound_and_cap(self):
        self.assertEqual([jitter_delay(1, 4, i, lambda lo, hi: hi) for i in range(6)], [1,2,4,4,4,4])
        self.assertEqual(jitter_delay(1,4,100000,lambda lo, hi: lo), 0)

    def test_subnormal_base_reaches_cap_without_overflow(self):
        self.assertEqual(jitter_delay(5e-324,1e308,3000,lambda lo,hi:hi),1e308)

    def test_invalid_configuration(self):
        for create in [lambda: RetryBudget(-1),lambda: Bulkhead(0),lambda: CircuitBreaker(0,1,Clock()),lambda: CircuitBreaker(1,float('nan'),Clock()),lambda: jitter_delay(0,1,0),lambda: DependencyFailure(retry_after=-1)]:
            with self.assertRaises(ValueError):create()

    def test_amplification_attempts_and_availability(self):
        self.assertEqual(3**5,243)
        self.assertEqual(4**2,16)  # Three retries means four attempts.
        self.assertAlmostEqual((1-0.999**30)*30*24,21.289703,places=5)


class ResilienceTests(unittest.IsolatedAsyncioTestCase):
    async def invoke(self, op, **kwargs):
        config=dict(max_attempts=3,total_timeout=0.5,attempt_timeout=0.1,budget=RetryBudget(10),uniform=lambda lo,hi:0)
        config.update(kwargs)
        return await retry_read(op,**config)

    async def test_transient_failure_recovers(self):
        attempts=[];budget=RetryBudget(2)
        async def op(n):
            attempts.append(n)
            if n<3:raise DependencyFailure()
            return 7
        self.assertEqual(await self.invoke(op,budget=budget),7)
        self.assertEqual(attempts,[1,2,3]);self.assertEqual(budget.remaining,0)

    async def test_unsafe_operation_is_not_repeated(self):
        calls=[]
        async def op(n):calls.append(n);raise DependencyFailure()
        with self.assertRaises(DependencyFailure):await self.invoke(op,safe_to_repeat=False)
        self.assertEqual(calls,[1])

    async def test_programming_error_not_retried(self):
        calls=[]
        async def op(n):calls.append(n);raise ValueError('bad input')
        with self.assertRaises(ValueError):await self.invoke(op)
        self.assertEqual(calls,[1])

    async def test_budget_blocks_only_extra_attempts(self):
        calls=[]
        async def op(n):calls.append(n);raise DependencyFailure()
        with self.assertRaises(RetryBudgetExhausted):await self.invoke(op,budget=RetryBudget(0))
        self.assertEqual(calls,[1])

    async def test_server_delay_exceeds_deadline(self):
        calls=[]
        async def op(n):calls.append(n);raise DependencyFailure(retry_after=20)
        with self.assertRaises(DeadlineExceeded):await self.invoke(op)
        self.assertEqual(calls,[1])

    async def test_attempt_timeout_has_bounded_attempts(self):
        calls=[]
        async def op(n):calls.append(n);await asyncio.Event().wait()
        with self.assertRaises(AttemptTimeout):await self.invoke(op,attempt_timeout=0.005)
        self.assertEqual(calls,[1,2,3])

    async def test_overall_deadline_stops_current_attempt(self):
        cleaned=[]
        async def op(n):
            try:await asyncio.Event().wait()
            finally:cleaned.append(n)
        with self.assertRaises(DeadlineExceeded):await self.invoke(op,total_timeout=0.005)
        self.assertEqual(cleaned,[1])

    async def test_external_cancellation_is_preserved(self):
        entered=asyncio.Event();calls=[]
        async def op(n):calls.append(n);entered.set();await asyncio.Event().wait()
        task=asyncio.create_task(self.invoke(op));await entered.wait();task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        self.assertEqual(calls,[1])

    async def test_timeout_exception_from_operation_not_reclassified(self):
        async def op(n):raise TimeoutError('application-owned timeout')
        with self.assertRaisesRegex(TimeoutError,'application-owned'):await self.invoke(op)

    async def test_invalid_attempt_count(self):
        with self.assertRaises(ValueError):await self.invoke(lambda n:ok(),max_attempts=0)

    async def test_breaker_counts_consecutive_classified_failures(self):
        b=CircuitBreaker(2,10,Clock())
        with self.assertRaises(DependencyFailure):await b.call(fail)
        await b.call(ok)
        with self.assertRaises(DependencyFailure):await b.call(fail)
        self.assertEqual(b.state,'closed')
        with self.assertRaises(DependencyFailure):await b.call(fail)
        with self.assertRaises(CircuitOpen):await b.call(ok)

    async def test_breaker_ignores_programming_errors(self):
        b=CircuitBreaker(1,10,Clock())
        async def invalid():raise ValueError()
        with self.assertRaises(ValueError):await b.call(invalid)
        self.assertEqual(b.state,'closed');self.assertEqual(b.failures,0)

    async def test_single_probe_and_recovery(self):
        clock=Clock();b=CircuitBreaker(1,10,clock)
        with self.assertRaises(DependencyFailure):await b.call(fail)
        clock.now=10;entered=asyncio.Event();release=asyncio.Event()
        async def probe():entered.set();await release.wait();return 9
        task=asyncio.create_task(b.call(probe));await entered.wait()
        with self.assertRaises(CircuitOpen):await b.call(ok)
        release.set();self.assertEqual(await task,9);self.assertEqual(b.state,'closed')

    async def test_failed_probe_reopens(self):
        clock=Clock();b=CircuitBreaker(1,10,clock)
        with self.assertRaises(DependencyFailure):await b.call(fail)
        clock.now=10
        with self.assertRaises(DependencyFailure):await b.call(fail)
        self.assertEqual(b.reopen_at,20);self.assertEqual(b.state,'open')

    async def test_cancelled_probe_does_not_stick_half_open(self):
        clock=Clock();b=CircuitBreaker(1,10,clock)
        with self.assertRaises(DependencyFailure):await b.call(fail)
        clock.now=10;entered=asyncio.Event()
        async def probe():entered.set();await asyncio.Event().wait()
        task=asyncio.create_task(b.call(probe));await entered.wait();task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        self.assertEqual(b.state,'open')

    async def test_old_success_cannot_close_new_open_generation(self):
        b=CircuitBreaker(1,10,Clock());entered=asyncio.Event();release=asyncio.Event()
        async def old():entered.set();await release.wait();return 'late'
        task=asyncio.create_task(b.call(old));await entered.wait()
        with self.assertRaises(DependencyFailure):await b.call(fail)
        release.set();await task;self.assertEqual(b.state,'open')

    async def test_bulkhead_rejects_and_releases_after_cancellation(self):
        b=Bulkhead(1);entered=asyncio.Event()
        async def held():
            async with b.permit():entered.set();await asyncio.Event().wait()
        task=asyncio.create_task(held());await entered.wait()
        with self.assertRaises(BulkheadFull):
            async with b.permit():self.fail('must not enter')
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        async with b.permit():self.assertEqual(b.active,1)
        self.assertEqual(b.active,0)

    async def test_breaker_order_changes_observation_unit(self):
        inner=CircuitBreaker(2,10,Clock());calls=[]
        async def op(n):calls.append(n);return await inner.call(fail)
        with self.assertRaises(CircuitOpen):await self.invoke(op)
        self.assertEqual(inner.failures,2);self.assertEqual(calls,[1,2,3])
        outer=CircuitBreaker(2,10,Clock())
        with self.assertRaises(DependencyFailure):await outer.call(lambda:self.invoke(lambda n:fail()))
        self.assertEqual(outer.failures,1);self.assertEqual(outer.state,'closed')

    async def test_attempt_timeout_recorded_inside_breaker(self):
        b=CircuitBreaker(1,10,Clock());calls=[]
        async def op(n):calls.append(n);await asyncio.Event().wait()
        with self.assertRaises(CircuitOpen):
            await self.invoke(op,breaker=b,attempt_timeout=0.005)
        self.assertEqual(calls,[1]);self.assertEqual(b.state,'open')

    async def test_local_timeout_does_not_undo_prior_effect(self):
        effects=[]
        async def op(n):effects.append('committed');await asyncio.Event().wait()
        with self.assertRaises(AttemptTimeout):await self.invoke(op,max_attempts=1,attempt_timeout=0.005)
        self.assertEqual(effects,['committed'])


if __name__=='__main__':unittest.main()
