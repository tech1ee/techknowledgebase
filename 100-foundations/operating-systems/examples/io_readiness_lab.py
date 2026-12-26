"""Bounded owned-socket readiness and cooperative thread-lifetime observations.

Uses the local DefaultSelector backend, not a claim of Linux epoll/io_uring.
No network service, packet capture, device tuning or foreign descriptor use.
"""
import asyncio
import json
import platform
import selectors
import socket
import threading
import time
from io_contract_models import FrameDecoder, frame


def run():
    checks = []
    observations = {}
    def check(value, description):
        if not value:
            raise AssertionError(description)
        checks.append(description)

    receiver, sender = socket.socketpair()
    try:
        receiver.setblocking(False)
        sender.setblocking(False)
        with selectors.DefaultSelector() as selector:
            observations['selector'] = type(selector).__name__
            selector.register(receiver, selectors.EVENT_READ, 'owned reader')
            check(selector.select(0) == [], 'empty socket has no immediate read readiness')
            check(sender.send(b'abcde') == 5, 'small owned payload accepted')
            check(bool(selector.select(1)), 'read readiness follows local send')
            check(receiver.recv(2) == b'ab', 'read may intentionally consume only part of buffered stream')
            check(bool(selector.select(0)), 'remaining data retains level readiness on local backend')
            check(receiver.recv(99) == b'cde', 'second read receives remaining bytes')
            try:
                receiver.recv(1)
            except BlockingIOError:
                check(True, 'drained live stream returns would-block, not EOF')
            else:
                raise AssertionError('empty nonblocking read unexpectedly completed')
            check(selector.select(0) == [], 'no read readiness after drain while peer remains open')

            decoder = FrameDecoder(32, 64)
            wire = frame(b'hello') + frame(b'world')
            # Deliberately fragment the header, then coalesce the remaining data.
            check(sender.send(wire[:2]) == 2, 'fragmented header prefix accepted')
            check(bool(selector.select(1)), 'header fragment is readable without being a complete frame')
            check(decoder.feed(receiver.recv(2)) == [], 'readable header fragment is not a whole message')
            check(sender.send(wire[2:]) == len(wire) - 2, 'remaining two-frame stream accepted')
            ready = selector.select(1)
            check(bool(ready), 'remaining stream becomes readable')
            frames = []
            while True:
                try:
                    data = receiver.recv(3)
                except BlockingIOError:
                    break
                if not data:
                    raise AssertionError('unexpected early EOF')
                frames.extend(decoder.feed(data))
            check(frames == [b'hello', b'world'], 'bounded parser reconstructs two frames across small reads')
            sender.shutdown(socket.SHUT_WR)
            check(bool(selector.select(1)), 'peer write shutdown makes EOF readable')
            check(receiver.recv(1) == b'', 'zero-length stream read denotes EOF')
            decoder.eof()
            check(bool(selector.select(0)), 'EOF remains ready until application retires read interest')
            selector.unregister(receiver)
            check(selector.select(0) == [], 'unregistered EOF does not create a repeated event loop wakeup')
            check(receiver.send(b'R') == 1, 'opposite direction survives peer write-half shutdown')
            check(sender.recv(1) == b'R', 'half-closed peer can still receive')
    finally:
        receiver.close()
        sender.close()
    check(receiver.fileno() == -1 and sender.fileno() == -1, 'first owned socket pair closed')

    reader, writer = socket.socketpair()
    try:
        reader.setblocking(False)
        writer.setblocking(False)
        writer.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)
        total = 0
        chunk = b'x' * 8192
        blocked = False
        while total < 4 * 1024 * 1024:
            try:
                count = writer.send(chunk)
            except BlockingIOError:
                blocked = True
                break
            if count <= 0:
                raise AssertionError('nonpositive send progress')
            total += count
        check(blocked, 'bounded nonblocking sends reach backpressure with receiver idle')
        received = 0
        while True:
            try:
                data = reader.recv(8192)
            except BlockingIOError:
                break
            if not data:
                raise AssertionError('unexpected backpressure fixture EOF')
            received += len(data)
        check(received == total, 'receiver drains exactly the accepted stream bytes')
        with selectors.DefaultSelector() as selector:
            selector.register(writer, selectors.EVENT_WRITE)
            check(bool(selector.select(1)), 'write readiness resumes after receiver drain')
        check(writer.send(b'Z') == 1 and reader.recv(1) == b'Z', 'new write progresses after backpressure release')
        observations['backpressure_accepted_bytes'] = total
    finally:
        reader.close()
        writer.close()
    check(reader.fileno() == -1 and writer.fileno() == -1, 'backpressure socket pair closed')

    async def cancellation():
        started, release, finished = threading.Event(), threading.Event(), threading.Event()
        def worker():
            started.set()
            try:
                if not release.wait(3):
                    raise TimeoutError('owned worker release not delivered')
                return 7
            finally:
                finished.set()
        task = asyncio.create_task(asyncio.to_thread(worker))
        try:
            deadline = time.monotonic() + 2
            while not started.is_set() and time.monotonic() < deadline:
                await asyncio.sleep(0)
            check(started.is_set(), 'owned thread entered before cancellation request')
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                check(True, 'awaiting task observes cancellation')
            else:
                raise AssertionError('expected task cancellation')
            check(not finished.is_set(), 'cancelled awaiter did not terminate running worker thread')
        finally:
            release.set()
            check(await asyncio.to_thread(finished.wait, 3), 'cooperative release lets owned worker finish')
            if not task.done():
                await task
    asyncio.run(cancellation())
    return {'platform': platform.platform(), 'python': platform.python_version(),
            'checks': len(checks), 'assertions': checks, 'observations': observations,
            'scope': 'Owned local sockets/readiness/framing/backpressure and actual asyncio-to-thread cancellation. No Linux epoll/io_uring, TCP segmentation, DMA, device polling or throughput benchmark.',
            'cleanup': 'Both owned socket pairs and selector objects closed; cancelled awaiter observed, cooperative worker released/finished and asyncio executor shutdown completed. No service, device, VM, foreign descriptor or global setting touched.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
