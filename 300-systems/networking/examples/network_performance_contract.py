"""Bounded loopback tool/representation contracts, not a capacity benchmark.

Python 3.14+ with compression.zstd; --iperf names an explicitly installed iperf3.
No system tuning, external target, persistent process or ambient proxy is used.
"""
import argparse
from compression import zstd
import gzip
import http.client
import http.server
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time


def run(iperf):
    checks = []
    observations = {}

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)

    def iperf_case(name, options):
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        # Releasing a reservation is not ownership of the next listener. Confirm
        # the newly spawned PID owns the selected listening port before use.
        with tempfile.TemporaryDirectory(prefix='tech-iperf-case-') as tmp:
            stdout = Path(tmp) / 'server.json'
            stderr = Path(tmp) / 'server.stderr'
            with stdout.open('w') as out, stderr.open('w') as err:
                server = subprocess.Popen([iperf, '-s', '-1', '-B', '127.0.0.1',
                                           '-p', str(port), '-J'], stdout=out, stderr=err)
                try:
                    deadline = time.monotonic() + 15
                    while True:
                        if server.poll() is not None:
                            raise RuntimeError(stderr.read_text() + stdout.read_text())
                        owner = subprocess.run(['/usr/sbin/lsof', '-nP', '-a',
                                                '-p', str(server.pid),
                                                '-iTCP:' + str(port), '-sTCP:LISTEN'],
                                               capture_output=True, text=True, timeout=8)
                        if owner.returncode == 0:
                            break
                        if time.monotonic() > deadline:
                            raise TimeoutError('owned iperf listener did not become ready')
                        time.sleep(.03)
                    client = subprocess.run([iperf, '-c', '127.0.0.1', '-B', '127.0.0.1',
                                             '-p', str(port), '-J', '--get-server-output',
                                             *options], capture_output=True, text=True, timeout=12)
                    client.check_returncode()
                    result = json.loads(client.stdout)
                    check(name + ': client JSON has no tool error', 'error' not in result)
                    server.wait(timeout=5)
                    peer = json.loads(stdout.read_text())
                    check(name + ': one-off server completed without error',
                          server.returncode == 0 and 'error' not in peer)
                    observations[name] = {'options': options, 'client': result, 'server': peer}
                    return result
                finally:
                    if server.poll() is None:
                        server.terminate()
                        try:
                            server.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            server.kill()
                            server.wait(timeout=3)

    for name, options, streams, reverse in [
            ('tcp_forward', ['-n', '131072', '-l', '16384', '-b', '2M'], 1, False),
            ('tcp_reverse', ['-n', '131072', '-l', '16384', '-b', '2M', '-R'], 1, True),
            ('tcp_parallel', ['-n', '131072', '-l', '16384', '-b', '2M', '-P', '2'], 2, False)]:
        r = iperf_case(name, options)
        check(name + ': declared parallel stream count observed', len(r['start']['connected']) == streams)
        check(name + ': declared direction recorded', bool(r['start']['test_start']['reverse']) == reverse)
        check(name + ': sender and receiver both report positive payload',
              r['end']['sum_sent']['bytes'] > 0 and r['end']['sum_received']['bytes'] > 0)
    udp = iperf_case('udp', ['-u', '-b', '128K', '-l', '256', '-t', '1'])
    check('UDP protocol and receiver packet population recorded',
          udp['start']['test_start']['protocol'] == 'UDP' and udp['end']['sum_received']['packets'] > 0)
    check('UDP receiver loss and jitter fields exist',
          {'lost_packets', 'jitter_ms'} <= udp['end']['sum_received'].keys())

    payload = json.dumps({'records': [{'id': i, 'category': 'example', 'value': 'repeated value'}
                                      for i in range(80)]}, separators=(',', ':')).encode()
    compressed = {'gzip': gzip.compress(payload, mtime=0), 'zstd': zstd.compress(payload)}
    counts = {'connections': 0, 'requests': 0}
    lock = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def setup(self):
            super().setup()
            with lock:
                counts['connections'] += 1
                self.connection_number = counts['connections']

        def log_message(self, *_):
            pass

        def do_GET(self):
            with lock:
                counts['requests'] += 1
            requested = self.headers.get('Accept-Encoding', 'identity')
            # Deliberately narrow fixture: one exact encoding token, not a full
            # RFC negotiation implementation (q-values/wildcards are omitted).
            coding = requested if requested in compressed else 'identity'
            body = compressed.get(coding, payload)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Vary', 'Accept-Encoding')
            self.send_header('X-Fixture-Connection', str(self.connection_number))
            if coding != 'identity':
                self.send_header('Content-Encoding', coding)
            if self.path == '/close':
                self.send_header('Connection', 'close')
                self.close_connection = True
            self.end_headers()
            self.wfile.write(body)

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    connections = []
    observed = []

    def fetch(conn, coding, path='/'):
        conn.request('GET', path, headers={'Accept-Encoding': coding})
        response = conn.getresponse()
        raw = response.read()  # Consume the framed response before reusing.
        row = {'status': response.status, 'coding': response.getheader('Content-Encoding'),
               'vary': response.getheader('Vary'), 'wire_length': len(raw),
               'content_length': int(response.getheader('Content-Length')),
               'connection': response.getheader('X-Fixture-Connection')}
        decoded = gzip.decompress(raw) if row['coding'] == 'gzip' else (
            zstd.decompress(raw) if row['coding'] == 'zstd' else raw)
        check('HTTP ' + coding + ': framed bytes and decoded JSON agree',
              row['status'] == 200 and len(raw) == row['content_length'] and decoded == payload)
        observed.append(row)
        return row

    try:
        reused = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
        connections.append(reused)
        a = fetch(reused, 'identity')
        b = fetch(reused, 'gzip')
        c = fetch(reused, 'zstd')
        check('consumed HTTP1.1 responses permit one connection to serve three requests',
              a['connection'] == b['connection'] == c['connection'] and counts['connections'] == 1)
        check('encoding variants advertise their selection dimension',
              all(x['vary'] == 'Accept-Encoding' for x in [a, b, c]) and b['coding'] == 'gzip' and c['coding'] == 'zstd')
        check('chosen repetitive payload shrinks under both tested encodings',
              b['wire_length'] < a['wire_length'] and c['wire_length'] < a['wire_length'])
        check('tiny gzip example expands despite lossless round trip',
              len(gzip.compress(b'x', mtime=0)) > 1 and gzip.decompress(gzip.compress(b'x', mtime=0)) == b'x')
        close = fetch(reused, 'identity', '/close')
        after = fetch(reused, 'identity')
        check('same client object reconnects after server closes its connection',
              close['connection'] == a['connection'] and after['connection'] != close['connection'])
        reused.close()
        for _ in range(2):
            fresh = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
            connections.append(fresh)
            fetch(fresh, 'identity')
            fresh.close()
        check('two separately created clients use two additional connections', counts['connections'] == 4)
        observations['HTTP'] = {'responses': observed, 'counts': dict(counts),
                                'scope': 'Exact token selection,lossless decoding and connection identity. No TLS/DNS/browser negotiation/cache,pool concurrency,throughput or timing claim.'}
    finally:
        for conn in connections:
            conn.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
    return {'checks': len(checks), 'passed': checks, 'observations': observations,
            'iperf_version': subprocess.run([iperf, '--version'], capture_output=True, text=True, check=True).stdout,
            'cleanup': 'All owned one-off iperf processes and HTTP server/listeners/clients/threads/temp logs closed. No host tuning,foreign listener,public traffic or persistent service.',
            'scope': 'Bounded tool semantics and synthetic representation/reuse contracts. Loopback is not a physical/WAN/algorithm-capacity benchmark.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iperf', required=True, help='absolute iperf3 executable;no implicit installation')
    args = parser.parse_args()
    print(json.dumps(run(str(Path(args.iperf).resolve(strict=True))), indent=2))
