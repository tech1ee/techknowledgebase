"""Observe Linux descriptor/readiness and namespace/nftables contracts in an owned VM.

No host routes, sysctls, firewall, public listeners or production identifiers.
"""
import errno
import fcntl
import json
import os
from pathlib import Path
import platform
import select
import socket
import subprocess
import sys
import tempfile

PASSED = []
OBSERVED = {}


def check(condition, name):
    if not condition:
        raise AssertionError(name)
    PASSED.append(name)


def run(*args, input=None, ok=True):
    p = subprocess.run(args, input=input, text=True, capture_output=True, timeout=15)
    if ok and p.returncode:
        raise RuntimeError(p.stderr + p.stdout)
    return p


def drain(sock):
    """Drain a nonblocking stream until EAGAIN or EOF; return bytes and EOF flag."""
    chunks = []
    while True:
        try:
            data = sock.recv(4096)
        except BlockingIOError:
            return b''.join(chunks), False
        if not data:
            return b''.join(chunks), True
        chunks.append(data)


def descriptors_and_readiness():
    left, right = socket.socketpair()
    with left, right:
        duplicate = os.dup(left.fileno())
        try:
            flags = fcntl.fcntl(duplicate, fcntl.F_GETFL)
            fcntl.fcntl(duplicate, fcntl.F_SETFL, flags | os.O_NONBLOCK)
            check(bool(fcntl.fcntl(left, fcntl.F_GETFL) & os.O_NONBLOCK),
                  'duplicated descriptors share O_NONBLOCK on the open file description')
            check(not os.get_inheritable(duplicate),
                  'Python os.dup creates a non-inheritable descriptor')
            left.close()
            right.sendall(b'x')
            check(os.read(duplicate, 1) == b'x',
                  'closing one descriptor preserves a socket with another live reference')
        finally:
            os.close(duplicate)

    left, right = socket.socketpair()
    with left, right, select.epoll() as ep:
        left.setblocking(False)
        ep.register(left, select.EPOLLIN | select.EPOLLET)
        right.sendall(b'abc')
        check(bool(ep.poll(1)), 'edge-triggered poll observes initial readable transition')
        check(left.recv(1) == b'a', 'a successful read may consume only part of a stream')
        check(ep.poll(0) == [], 'edge triggering need not repeat an event for unread bytes')
        data, eof = drain(left)
        check(data == b'bc' and not eof, 'nonblocking drain reaches EAGAIN after remaining bytes')
        right.sendall(b'd')
        check(bool(ep.poll(1)), 'new data produces another edge after the drain')
        check(drain(left) == (b'd', False), 'same drain handles later progress without EOF')
        right.shutdown(socket.SHUT_WR)
        check(bool(ep.poll(1)) and drain(left) == (b'', True),
              'read readiness can represent orderly EOF rather than payload')

    left, right = socket.socketpair()
    with left, right, select.epoll() as ep:
        left.setblocking(False)
        ep.register(left, select.EPOLLIN)
        right.sendall(b'abc')
        ep.poll(1)
        left.recv(1)
        check(bool(ep.poll(0)), 'level triggering reports a still-readable stream again')
    with tempfile.TemporaryFile() as regular, select.epoll() as ep:
        try:
            ep.register(regular, select.EPOLLIN)
        except OSError as e:
            check(e.errno == errno.EPERM, 'Linux epoll refuses an ordinary regular file')
        else:
            raise AssertionError('expected EPERM')

    with socket.socket() as listener, socket.socket() as client:
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        listener.setblocking(False)
        port = listener.getsockname()[1]
        client.setblocking(False)
        result = client.connect_ex(('127.0.0.1', port))
        check(result in (0, errno.EINPROGRESS), 'nonblocking connect returns immediate or pending status')
        with select.epoll() as ep:
            ep.register(client, select.EPOLLOUT)
            check(bool(ep.poll(2)) and client.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR) == 0,
                  'writable connect is confirmed by SO_ERROR success')
        accepted, _ = listener.accept()
        with accepted:
            check(not (fcntl.fcntl(accepted, fcntl.F_GETFL) & os.O_NONBLOCK),
                  'Linux accept does not inherit listener O_NONBLOCK')
        with socket.socket() as rival:
            rival.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                rival.bind(('127.0.0.1', port))
            except OSError as e:
                check(e.errno == errno.EADDRINUSE, 'SO_REUSEADDR does not steal this live listener address')
            else:
                raise AssertionError('unexpected conflicting bind')
    with socket.socket() as reservation, socket.socket() as failed:
        # Bound but not listening: port remains reserved against other binders.
        reservation.bind(('127.0.0.1', 0))
        failed.setblocking(False)
        result = failed.connect_ex(reservation.getsockname())
        with select.epoll() as ep:
            ep.register(failed, select.EPOLLOUT)
            ep.poll(2)
            error = failed.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
            check(result == errno.EINPROGRESS and error == errno.ECONNREFUSED,
                  'writable nonblocking connect can carry ECONNREFUSED')
            check(failed.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR) == 0,
                  'reading SO_ERROR consumes the pending socket error')
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
        reported = s.getsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF)
        OBSERVED['SO_SNDBUF'] = {'requested': 65536, 'reported': reported}
        check(reported == 131072, 'tested Linux doubles SO_SNDBUF for bookkeeping')

    child = '''import errno,json,os,resource
soft,hard=resource.getrlimit(resource.RLIMIT_NOFILE)
resource.setrlimit(resource.RLIMIT_NOFILE,(64,hard))
fds=[]
try:
 while True:fds.append(os.open('/dev/null',os.O_RDONLY))
except OSError as e:print(json.dumps({'errno':e.errno,'soft':64,'opened':len(fds)}))
finally:
 for fd in fds:os.close(fd)
'''
    result = json.loads(run(sys.executable, '-c', child).stdout)
    OBSERVED['child_fd_limit'] = result
    check(result['errno'] == errno.EMFILE and result['opened'] > 0,
          'a child-only descriptor limit produces EMFILE and does not tune the parent')


def nft(ns, source, ok=True):
    return run('ip', 'netns', 'exec', ns, 'nft', '-f', '-', input=source, ok=ok)


def namespaces_and_firewall():
    names = ['oslesson-a', 'oslesson-b']
    servers = []
    server_source = '''import socket,sys
with socket.socket() as s:
 s.bind(('127.0.0.1',int(sys.argv[1])))
 s.listen(4)
 print(s.getsockname()[1],flush=True)
 for line in sys.stdin:
  if line.strip()=='stop':break
'''
    try:
        for name in names:
            run('ip', 'netns', 'add', name)
            run('ip', '-n', name, 'link', 'set', 'lo', 'up')
        check(run('ip', '-n', names[0], '-j', 'link', 'show', 'lo').returncode == 0,
              'new namespace owns a separately configured loopback interface')
        for index, name in enumerate(names):
            port_arg = '0' if index == 0 else str(port)
            p = subprocess.Popen(['ip', 'netns', 'exec', name, sys.executable, '-u', '-c', server_source, port_arg],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            servers.append(p)
            line = p.stdout.readline().strip()
            if not line:
                raise RuntimeError(p.stderr.read())
            actual = int(line)
            if index == 0:
                port = actual
            check(actual == port, 'namespace ' + name + ' binds the same loopback TCP port independently')
        with socket.socket() as host:
            host.settimeout(0.5)
            try:
                host.connect(('127.0.0.1', port))
            except ConnectionRefusedError:
                check(True, 'a namespace listener is absent from the parent loopback stack')
            else:
                raise AssertionError('listener unexpectedly in parent namespace')

        table = 'lesson'
        source = f'''table inet {table} {{
 chain early {{ type filter hook input priority 0; policy accept; tcp dport {port} counter accept; }}
 chain later {{ type filter hook input priority 10; policy accept; tcp dport {port} counter drop; }}
}}
'''
        nft(names[0], source)
        probe = '''import socket,sys
with socket.socket() as s:
 s.settimeout(.25)
 try:s.connect(('127.0.0.1',int(sys.argv[1])))
 except TimeoutError:print('timeout')
 else:print('connected')
'''
        result = run('ip', 'netns', 'exec', names[0], sys.executable, '-c', probe, str(port)).stdout.strip()
        check(result == 'timeout', 'later base-chain drop overrides an earlier base-chain accept')
        rules = json.loads(run('ip', 'netns', 'exec', names[0], 'nft', '-j', 'list', 'table', 'inet', table).stdout)
        counters = [e['counter']['packets'] for obj in rules['nftables'] if 'rule' in obj
                    for e in obj['rule']['expr'] if 'counter' in e]
        OBSERVED['nft_input_counters'] = counters
        check(len(counters) == 2 and all(n > 0 for n in counters),
              'both base chains count the dropped connection attempt')
        nft(names[0], f'delete chain inet {table} later\n')
        result = run('ip', 'netns', 'exec', names[0], sys.executable, '-c', probe, str(port)).stdout.strip()
        check(result == 'connected', 'removing the owned later drop permits the same listener')
        before = run('ip', 'netns', 'exec', names[0], 'nft', 'list', 'ruleset').stdout
        invalid = nft(names[0], 'add table inet transaction_candidate\nadd rule inet transaction_candidate missing counter accept\n', ok=False)
        after = run('ip', 'netns', 'exec', names[0], 'nft', 'list', 'ruleset').stdout
        check(invalid.returncode != 0 and before == after,
              'an invalid nft batch leaves the previous ruleset intact')
        candidate = 'add table inet checked_only\n'
        run('ip', 'netns', 'exec', names[0], 'nft', '-c', '-f', '-', input=candidate)
        result = run('ip', 'netns', 'exec', names[0], 'nft', 'list', 'table', 'inet', 'checked_only', ok=False)
        check(result.returncode != 0, 'nft check-only validates without installing the candidate table')
        other = run('ip', 'netns', 'exec', names[1], 'nft', 'list', 'ruleset').stdout.strip()
        check(not other, 'firewall tables remain separate between the two network namespaces')
    finally:
        for p in servers:
            if p.poll() is None:
                p.communicate('stop\n', timeout=5)
        for name in reversed(names):
            run('ip', 'netns', 'del', name, ok=False)


def main():
    if platform.system() != 'Linux' or os.environ.get('TECH_OWNED_OS_LAB') != '1':
        raise SystemExit('only run through owned disposable Linux VM wrapper')
    interfaces = json.loads(run('ip', '-j', 'link').stdout)
    if [x['ifname'] for x in interfaces] != ['lo']:
        raise SystemExit('fixture requires fresh network-none container')
    run('ip', 'link', 'set', 'lo', 'up')
    descriptors_and_readiness()
    namespaces_and_firewall()
    print(json.dumps({'checks': len(PASSED), 'passed': PASSED, 'observations': OBSERVED,
                      'kernel': platform.release(), 'python': sys.version,
                      'nft': run('nft', '--version').stdout.strip(),
                      'scope': 'Actual Linux descriptors,epoll,owned loopback sockets and nftables/netns in disposable VM. No host/global tuning,external traffic,physical NIC/eBPF/XDP,performance benchmark,production firewall or hostile isolation claim.',
                      'cleanup': 'Socket/file/epoll contexts closed;child descriptor limit isolated;namespace servers stopped and owned namespaces removed.'}, indent=2))


if __name__ == '__main__':
    main()
