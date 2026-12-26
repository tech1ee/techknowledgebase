"""Actual TCP lifecycle observations in a fresh no-network Linux container."""
import json
import os
import platform
import socket
import struct
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

def read_deadline(connection, count, deadline):
    chunks = []
    while count:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('operation deadline expired')
        connection.settimeout(remaining)
        data = connection.recv(count)
        if not data:
            raise EOFError('incomplete stream')
        chunks.append(data)
        count -= len(data)
    return b''.join(chunks)

@contextmanager
def pair():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen()
        with socket.create_connection(listener.getsockname(), timeout=2) as client:
            peer, _ = listener.accept()
            with peer:
                peer.settimeout(2)
                yield (listener, client, peer)

def run():
    if platform.system() != 'Linux' or os.environ.get('TECH_OWNED_TCP_LAB') != '1':
        raise RuntimeError('requires explicitly owned isolated Linux container')
    interfaces = json.loads(subprocess.check_output(['ip', '-j', 'link'], text=True))
    if {x['ifname'] for x in interfaces} != {'lo'}:
        raise RuntimeError('requires --network none,initial interface set only loopback')
    passed = []
    observations = {}

    def check(name, value):
        if not value:
            raise AssertionError(name)
        passed.append(name)

    def states():
        return subprocess.check_output(['ss', '-tanH'], text=True)

    def wait_state(state, local, remote):
        end = time.monotonic() + 3
        while time.monotonic() < end:
            for line in states().splitlines():
                fields = line.split()
                if len(fields) >= 5 and fields[0] == state and fields[3].endswith(':' + str(local)) and fields[4].endswith(':' + str(remote)):
                    return line
            time.sleep(0.01)
        raise AssertionError((state, states()))
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen()
        server_port = listener.getsockname()[1]
        client = socket.create_connection(listener.getsockname(), timeout=2)
        peer = None
        try:
            client_port = client.getsockname()[1]
            observations['before_accept'] = wait_state('ESTAB', client_port, server_port)
            check('TCP establishes before application accept or business handling', True)
            peer, _ = listener.accept()
            peer.settimeout(2)
            check('listener and accepted connection are separate sockets', peer.fileno() != listener.fileno())
            listener.close()
            client.sendall(b'hello')
            check('closing listener does not close already accepted connection', read_deadline(peer, 5, time.monotonic() + 2) == b'hello')
            client.shutdown(socket.SHUT_WR)
            assert peer.recv(1) == b''
            observations['half_close'] = wait_state('CLOSE-WAIT', server_port, client_port)
            check('peer FIN creates CLOSE-WAIT while local direction remains open', True)
            peer.sendall(b'reply')
            check('half-closed sender can still receive reverse-direction data', read_deadline(client, 5, time.monotonic() + 2) == b'reply')
            peer.close()
            assert client.recv(1) == b''
            client.close()
            observations['time_wait'] = wait_state('TIME-WAIT', client_port, server_port)
            check('active closer retains TIME-WAIT after orderly exchange', True)
        finally:
            client.close()
            if peer is not None:
                peer.close()
    with pair() as (_, client, peer):
        client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        check('TCP_NODELAY can be set without proving a latency improvement', client.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY) == 1)
        cc = client.getsockopt(socket.IPPROTO_TCP, socket.TCP_CONGESTION, 64).split(b'\x00')[0].decode()
        available = Path('/proc/sys/net/ipv4/tcp_available_congestion_control').read_text().split()
        observations['congestion'] = {'selected': cc, 'available': available}
        check('actual congestion controller is observable per tested kernel', cc in available)
        peer.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
        peer.close()
        try:
            client.recv(1)
        except ConnectionResetError:
            check('abortive close reports reset rather than orderly EOF', True)
        else:
            raise AssertionError('expected reset')
    with socket.socket() as unused:
        unused.bind(('127.0.0.1', 0))
        address = unused.getsockname()
    try:
        with socket.create_connection(address, timeout=1):
            pass
    except ConnectionRefusedError:
        check('closed local listening endpoint gives active refusal', True)
    else:
        raise AssertionError('expected refusal')
    with pair() as (_, client, peer):
        client.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)
        peer.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
        client.setblocking(False)
        accepted = 0
        blocked = False
        chunk = b'x' * 4096
        for _ in range(4096):
            try:
                accepted += client.send(chunk)
            except BlockingIOError:
                blocked = True
                break
        check('paused reader can expose bounded nonblocking send backpressure', blocked and accepted > 0)
        client.setblocking(True)
        client.shutdown(socket.SHUT_WR)
        received = 0
        while (data := peer.recv(65536)):
            received += len(data)
        check('resumed receiver observes accepted stream prefix', received == accepted)
        observations['buffer_prefix_bytes'] = accepted

    def dripping(use_deadline):
        with pair() as (_, client, peer):
            stop = threading.Event()

            def sender():
                try:
                    for _ in range(4):
                        if stop.wait(0.3):
                            return
                        peer.sendall(b'x')
                except (OSError, TimeoutError):
                    pass
            thread = threading.Thread(target=sender)
            thread.start()
            start = time.monotonic()
            try:
                if use_deadline:
                    try:
                        read_deadline(client, 4, start + 0.7)
                    except TimeoutError:
                        return (True, time.monotonic() - start)
                    return (False, time.monotonic() - start)
                client.settimeout(0.8)
                data = b''.join((client.recv(1) for _ in range(4)))
                return (data == b'xxxx', time.monotonic() - start)
            finally:
                stop.set()
                thread.join(3)
                assert not thread.is_alive()
    complete, elapsed = dripping(False)
    check('per-read timeout is not one total-operation deadline', complete and elapsed > 0.8)
    stopped, elapsed = dripping(True)
    check('absolute deadline stops a multi-read operation', stopped)
    observations['deadline_wait_seconds'] = elapsed
    return {'checks': len(passed), 'passed': passed, 'observations': observations, 'kernel': platform.release(), 'python': sys.version, 'scope': 'Actual IPv4 loopback sockets and ss in owned --network none --cap-drop ALL container/VM. Controlled drip is a timeout semantic fixture,not a latency benchmark. Buffer count and congestion selection are observations,not universal defaults. No packet loss/congestion benchmark,QUIC,Internet,sysctl change or business-effect certification.', 'cleanup': 'Sockets and sender threads closed;container lifecycle managed by outer owned runner.'}
if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
