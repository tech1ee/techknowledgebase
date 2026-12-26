"""Owned asyncio HTTP attempt/deadline/effect contracts, not a latency benchmark.

All listeners use ephemeral loopback ports; fake effects live only in a dict.
"""
import asyncio
from dataclasses import dataclass
import json
import sys


@dataclass(frozen=True)
class Reply:
    status: int
    body: bytes


async def exchange(port, key):
    reader, writer = await asyncio.open_connection('127.0.0.1', port)
    try:
        request = (f'POST /owned-fixture HTTP/1.1\r\nHost: lesson.test\r\n'
                   f'X-Fixture-Key: {key}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
        writer.write(request.encode('ascii'))
        await writer.drain()
        header = await reader.readuntil(b'\r\n\r\n')
        lines = header.decode('ascii').split('\r\n')
        status = int(lines[0].split()[1])
        fields = dict(line.split(': ', 1) for line in lines[1:] if ': ' in line)
        size = int(fields['Content-Length'])
        if size > 1024:
            raise ValueError('fixture response exceeds its declared limit')
        return Reply(status, await reader.readexactly(size))
    finally:
        writer.close()
        await writer.wait_closed()


async def first_accepted(primary, backup, *, hedge_delay, deadline, accept):
    """At most two attempts, one absolute loop-time deadline, explicit acceptance.

Callbacks must be cancellation-cooperative. This is not a retry/idempotency
implementation and cannot roll back server effects. Caller owns that policy.
"""
    loop = asyncio.get_running_loop()
    if hedge_delay < 0:
        raise ValueError('negative hedge delay')
    if deadline <= loop.time():
        raise TimeoutError('operation deadline already expired')
    tasks = []
    pending = set()
    failures = []
    launched_backup = False

    def start(callback):
        task = asyncio.create_task(callback())
        tasks.append(task)
        pending.add(task)

    try:
        async with asyncio.timeout_at(deadline):
            start(primary)
            launch_at = loop.time() + hedge_delay
            while pending:
                wait_s = None if launched_backup else max(0, launch_at - loop.time())
                done, _ = await asyncio.wait(pending, timeout=wait_s,
                                             return_when=asyncio.FIRST_COMPLETED)
                for task in done:
                    pending.remove(task)
                    try:
                        reply = task.result()
                    except Exception as error:
                        failures.append(type(error).__name__)
                    else:
                        if accept(reply):
                            return reply
                        failures.append('unacceptable reply ' + str(reply.status))
                # An early failed primary can trigger the sole backup before the
                # hedge timer. No new attempt is created after both are spent.
                if not launched_backup and (not pending or loop.time() >= launch_at):
                    launched_backup = True
                    start(backup)
            raise RuntimeError('all attempts failed: ' + ', '.join(failures))
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


class Service:
    def __init__(self, mode, *, ledger=None, gated=False):
        self.mode = mode
        self.ledger = ledger
        self.started = asyncio.Event()
        self.release = asyncio.Event()
        self.disconnected = asyncio.Event()
        self.gated = gated
        self.requests = 0
        self.effects = 0
        self.active = set()
        self.errors = []
        self.server = None

    async def open(self):
        self.server = await asyncio.start_server(self.handle, '127.0.0.1', 0)
        self.port = self.server.sockets[0].getsockname()[1]
        return self

    async def handle(self, reader, writer):
        task = asyncio.current_task()
        self.active.add(task)
        try:
            header = await reader.readuntil(b'\r\n\r\n')
            lines = header.decode('ascii').split('\r\n')
            fields = dict(line.split(': ', 1) for line in lines[1:] if ': ' in line)
            key = fields['X-Fixture-Key']
            self.requests += 1
            if self.ledger is not None and key not in self.ledger:
                self.ledger[key] = 'OWNED-RECEIPT'
                self.effects += 1  # Fake effect occurs before client cancellation.
            self.started.set()
            if self.mode == 'blocked':
                await reader.read(1)
                self.disconnected.set()
                return
            if self.gated:
                await self.release.wait()
            status = 503 if self.mode == 'fail' else 200
            body = b'OWNED-OK' if status == 200 else b'OWNED-FAIL'
            writer.write((f'HTTP/1.1 {status} Fixture\r\nContent-Length: {len(body)}\r\n'
                          'Connection: close\r\n\r\n').encode('ascii') + body)
            await writer.drain()
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.errors.append(type(error).__name__)
        finally:
            writer.close()
            await writer.wait_closed()
            self.active.discard(task)

    async def close(self):
        self.server.close()
        await self.server.wait_closed()
        for task in list(self.active):
            task.cancel()
        await asyncio.gather(*list(self.active), return_exceptions=True)


async def run():
    checks = []
    observations = {}
    services = []
    accept = lambda reply: reply.status == 200 and reply.body == b'OWNED-OK'

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)

    async def pair(a, b, *, ledger=None, gated=False):
        first = await Service(a, ledger=ledger).open()
        services.append(first)
        second = await Service(b, ledger=ledger, gated=gated).open()
        services.append(second)
        return first, second

    async def operation(a, b, key, delay=.02, budget=2):
        return await first_accepted(lambda: exchange(a.port, key),
                                    lambda: exchange(b.port, key),
                                    hedge_delay=delay,
                                    deadline=asyncio.get_running_loop().time() + budget,
                                    accept=accept)

    try:
        a, b = await pair('success', 'success')
        reply = await operation(a, b, 'fast', delay=1)
        check('fast acceptable primary returns its complete reply', accept(reply))
        check('fast primary does not launch an unnecessary backup', a.requests == 1 and b.requests == 0)

        a, b = await pair('fail', 'success', gated=True)
        operation_task = asyncio.create_task(operation(a, b, 'failed-first', delay=1))
        try:
            await asyncio.wait_for(b.started.wait(), 1)
            check('early failed primary starts the sole backup', a.requests == 1 and b.requests == 1)
            check('first completed HTTP503 does not complete the operation', not operation_task.done())
            b.release.set()
            reply = await operation_task
            check('later acceptable backup can complete the operation', accept(reply))
        finally:
            b.release.set()
            if not operation_task.done():
                operation_task.cancel()
            await asyncio.gather(operation_task, return_exceptions=True)

        ledger = {}
        a, b = await pair('blocked', 'success', ledger=ledger)
        reply = await operation(a, b, 'same-intent')
        await asyncio.wait_for(a.disconnected.wait(), 1)
        check('hedge completes while primary has not returned a reply', accept(reply) and a.requests == b.requests == 1)
        check('loser client is canceled and its stream closes', a.disconnected.is_set())
        check('client cancellation does not undo a prior fake effect', ledger == {'same-intent': 'OWNED-RECEIPT'})
        check('shared fake receipt deduplicates effects but not attempted requests', a.effects + b.effects == 1 and a.requests + b.requests == 2)
        observations['hedged_fake_effect'] = {'attempts': 2, 'effects': a.effects + b.effects,
                                               'scope': 'Single-loop in-memory shared dict,no database transaction,distributed dedup or real business effect.'}

        ledger = {}
        a, b = await pair('blocked', 'blocked', ledger=ledger)
        timed_out = False
        try:
            await operation(a, b, 'deadline-intent', budget=.15)
        except TimeoutError:
            timed_out = True
        await asyncio.wait_for(asyncio.gather(a.disconnected.wait(), b.disconnected.wait()), 1)
        check('one operation deadline bounds two pending attempts', timed_out and a.requests == b.requests == 1)
        check('deadline cleanup closes both pending client streams', a.disconnected.is_set() and b.disconnected.is_set())
        check('operation deadline does not roll back prior fake effect', len(ledger) == 1 and a.effects + b.effects == 1)

        a, b = await pair('fail', 'fail')
        failed = False
        try:
            await operation(a, b, 'both-fail')
        except RuntimeError as error:
            failed = 'all attempts failed' in str(error)
        check('two unacceptable replies report operation failure', failed and a.requests == b.requests == 1)

        a, b = await pair('blocked', 'blocked')
        task = asyncio.create_task(operation(a, b, 'caller-cancel'))
        try:
            await asyncio.wait_for(asyncio.gather(a.started.wait(), b.started.wait()), 1)
            task.cancel()
            canceled = False
            try:
                await task
            except asyncio.CancelledError:
                canceled = True
            await asyncio.wait_for(asyncio.gather(a.disconnected.wait(), b.disconnected.wait()), 1)
            check('caller cancellation propagates rather than becoming a response', canceled)
            check('caller cancellation also closes both attempt streams', a.disconnected.is_set() and b.disconnected.is_set())
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

        calls = 0
        async def never_start():
            nonlocal calls
            calls += 1
            raise AssertionError('expired operation started work')
        expired = False
        try:
            await first_accepted(never_start, never_start, hedge_delay=.02,
                                 deadline=asyncio.get_running_loop().time() - 1, accept=accept)
        except TimeoutError:
            expired = True
        check('already expired deadline launches no attempt', expired and calls == 0)
        check('owned HTTP handlers report no unexpected exceptions', all(not x.errors for x in services))
    finally:
        await asyncio.gather(*(service.close() for service in services))
    check('all owned handler tasks are reaped', all(not x.active for x in services))
    return {'checks': len(checks), 'passed': checks, 'observations': observations,
            'python': sys.version.split()[0], 'scope': 'Actual owned HTTP exchanges and asyncio causal ordering;not a latency benchmark,production retry/idempotency system,TLS/mesh deployment or noncooperative cancellation guarantee.',
            'cleanup': 'All owned ephemeral loopback servers,client streams,attempt tasks and handler tasks closed/reaped. Fake receipts only in memory;no host policy,external target or real effect.'}


if __name__ == '__main__':
    print(json.dumps(asyncio.run(run()), indent=2))
