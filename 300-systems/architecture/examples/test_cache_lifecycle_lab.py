import asyncio,itertools,unittest
from cache_lifecycle_lab import Cache,Busy,Superseded,scoped_key,bounded_jitter,misses

class CacheTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):self.now=0.;self.c=Cache(lambda:self.now);self.calls=0
    async def asyncTearDown(self):await self.c.close()
    async def load(self):self.calls+=1;return 'value'
    async def test_fresh_hit_avoids_second_load(self):
        await self.c.get('k',self.load,ttl=5);self.assertEqual(await self.c.get('k',self.load,ttl=5),'value');self.assertEqual(self.calls,1)
    async def test_falsey_values_are_hits(self):
        for i,value in enumerate([None,False,0,'',[]]):
            async def load():return value
            await self.c.get(i,load,ttl=5)
            async def forbidden():raise AssertionError('falsey cache miss')
            self.assertEqual(await self.c.get(i,forbidden,ttl=5),value)
    async def test_exact_fresh_deadline_is_expired(self):
        await self.c.get('k',self.load,ttl=5);self.now=5;await self.c.get('k',self.load,ttl=5);self.assertEqual(self.calls,2)
    async def test_zero_ttl_does_not_mean_eternal(self):
        await self.c.get('k',self.load,ttl=0);await self.c.get('k',self.load,ttl=0);self.assertEqual(self.calls,2)
    async def test_coalesces_many_waiters(self):
        started=asyncio.Event();release=asyncio.Event()
        async def load():self.calls+=1;started.set();await release.wait();return 'one'
        tasks=[asyncio.create_task(self.c.get('k',load,ttl=5)) for _ in range(20)]
        await started.wait();release.set();self.assertEqual(await asyncio.gather(*tasks),['one']*20);self.assertEqual(self.calls,1)
    async def test_waiter_cancellation_does_not_cancel_shared_load(self):
        started=asyncio.Event();release=asyncio.Event()
        async def load():self.calls+=1;started.set();await release.wait();return 'one'
        a=asyncio.create_task(self.c.get('k',load,ttl=5));await started.wait();b=asyncio.create_task(self.c.get('k',load,ttl=5));await asyncio.sleep(0);a.cancel()
        with self.assertRaises(asyncio.CancelledError):await a
        release.set();self.assertEqual(await b,'one');self.assertEqual(self.calls,1)
    async def test_invalidation_refuses_old_fill_and_old_waiter_result(self):
        started=asyncio.Event();release=asyncio.Event()
        async def load():started.set();await release.wait();return 'old'
        task=asyncio.create_task(self.c.get('k',load,ttl=5));await started.wait();self.c.invalidate('k');release.set()
        with self.assertRaises(Superseded):await task
        self.assertNotIn('k',self.c.entries)
    async def test_new_generation_does_not_join_old_work(self):
        started=asyncio.Event();release=asyncio.Event()
        async def old():started.set();await release.wait();return 'old'
        task=asyncio.create_task(self.c.get('k',old,ttl=5));await started.wait();self.c.invalidate('k')
        self.assertEqual(await self.c.get('k',self.load,ttl=5),'value');release.set()
        with self.assertRaises(Superseded):await task
        self.assertEqual(self.c.entries['k'].value,'value')
    async def test_stale_response_returns_while_refresh_is_blocked(self):
        await self.c.get('k',self.load,ttl=5,stale=5);self.now=5;started=asyncio.Event();release=asyncio.Event()
        async def refresh():started.set();await release.wait();return 'new'
        self.assertEqual(await self.c.get('k',refresh,ttl=5,stale=5),'value');await started.wait();release.set()
        await asyncio.gather(*self.c.tasks.values());self.assertEqual(self.c.entries['k'].value,'new')
    async def test_stale_requests_share_one_refresh(self):
        await self.c.get('k',self.load,ttl=5,stale=5);self.now=5;release=asyncio.Event()
        async def refresh():self.calls+=1;await release.wait();return 'new'
        self.assertEqual(await asyncio.gather(*(self.c.get('k',refresh,ttl=5,stale=5) for _ in range(20))),['value']*20)
        self.assertEqual(self.calls,2);release.set();await asyncio.gather(*self.c.tasks.values())
    async def test_failed_refresh_does_not_extend_hard_expiry(self):
        await self.c.get('k',self.load,ttl=5,stale=5);self.now=6
        async def broken():raise OSError('origin unavailable')
        self.assertEqual(await self.c.get('k',broken,ttl=5,stale=5),'value');await asyncio.gather(*self.c.tasks.values(),return_exceptions=True);await asyncio.sleep(0)
        self.assertEqual(self.c.entries['k'].stale_until,10);self.assertIn('OSError',self.c.failures);self.now=10
        with self.assertRaises(OSError):await self.c.get('k',broken,ttl=5,stale=5)
    async def test_stale_can_be_forbidden_per_read(self):
        await self.c.get('k',self.load,ttl=5,stale=5);self.now=6
        async def new():return 'current'
        self.assertEqual(await self.c.get('k',new,ttl=5,stale=5,allow_stale=False),'current')
    async def test_distinct_key_loads_are_bounded(self):
        release=asyncio.Event();started=asyncio.Event()
        async def load():started.set();await release.wait();return 1
        a=asyncio.create_task(self.c.get('a',load,ttl=5));await started.wait();b=asyncio.create_task(self.c.get('b',load,ttl=5));await asyncio.sleep(0)
        with self.assertRaises(Busy):await self.c.get('c',load,ttl=5)
        release.set();await asyncio.gather(a,b)
    async def test_stale_survives_refresh_budget_rejection(self):
        await self.c.get('stale',self.load,ttl=5,stale=5);self.now=6;release=asyncio.Event()
        async def blocked():await release.wait();return 1
        tasks=[asyncio.create_task(self.c.get(k,blocked,ttl=5)) for k in ['a','b']];await asyncio.sleep(0)
        self.assertEqual(await self.c.get('stale',self.load,ttl=5,stale=5),'value');release.set();await asyncio.gather(*tasks)
    async def test_loader_cancellation_releases_slot(self):
        started=asyncio.Event();release=asyncio.Event()
        async def load():started.set();await release.wait();return 1
        waiter=asyncio.create_task(self.c.get('k',load,ttl=5));await started.wait();task=next(iter(self.c.tasks.values()));task.cancel()
        with self.assertRaises(asyncio.CancelledError):await waiter
        await asyncio.sleep(0);self.assertFalse(self.c.tasks)
    async def test_owned_timeout_bounds_load(self):
        await self.c.close();self.c=Cache(lambda:self.now,load_timeout=.02)
        async def blocked():await asyncio.Event().wait()
        with self.assertRaises(TimeoutError):await self.c.get('k',blocked,ttl=5)
    async def test_close_cancels_work_and_refuses_new_read(self):
        await self.c.close()
        with self.assertRaises(RuntimeError):await self.c.get('k',self.load,ttl=5)
    async def test_invalid_durations_refused(self):
        for value in [-1,float('nan'),float('inf'),True]:
            with self.subTest(value=value),self.assertRaises(ValueError):await self.c.get('k',self.load,ttl=value)

class PolicyTests(unittest.TestCase):
    def test_fifo_belady_trace(self):
        trace=[1,2,3,4,1,2,5,1,2,3,4,5];self.assertEqual((misses(trace,3,'fifo'),misses(trace,4,'fifo')),(9,10))
    def test_lru_trace(self):
        trace=[1,2,3,4,1,2,5,1,2,3,4,5];self.assertEqual((misses(trace,3,'lru'),misses(trace,4,'lru')),(10,8))
    def test_lru_nonincreasing_misses_in_finite_trace_domain(self):
        for trace in itertools.product(range(3),repeat=6):self.assertGreaterEqual(misses(trace,1,'lru'),misses(trace,2,'lru'))
    def test_key_scope_and_delimiter_collision(self):
        self.assertNotEqual(scoped_key('a:b','c','x','en',1,1),scoped_key('a','b:c','x','en',1,1));self.assertNotEqual(scoped_key('t','u','x','en',1,1),scoped_key('t','u','x','en',2,1))
    def test_jitter_stays_below_freshness_budget(self):
        self.assertEqual(bounded_jitter(100,.2,0),100);self.assertEqual(bounded_jitter(100,.2,1),80)
    def test_invalid_jitter_refused(self):
        for args in [(0,.2,0),(100,1,0),(100,.2,2)]:
            with self.subTest(args=args),self.assertRaises(ValueError):bounded_jitter(*args)
if __name__=='__main__':unittest.main()
