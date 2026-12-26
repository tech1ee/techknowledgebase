"""Generate only owned loopback traffic and test packet-recording boundaries.

Run through linux_packet_runtime.py in its disposable Linux VM. Private TLS
keys and traffic secrets are temporary and never exported with the captures.
"""
from pathlib import Path
import contextlib
import hashlib
import json
import os
import platform
import signal
import socket
import ssl
import subprocess
import tempfile
import threading
import time

CHECKS = []
OBSERVATIONS = {}


def command(*args, ok=True):
    result = subprocess.run(args, capture_output=True, text=True, timeout=30)
    if ok and result.returncode:
        raise RuntimeError(str(args[:3]) + ': ' + result.stderr[-1500:])
    return result


def check(name, condition):
    if not condition:
        raise AssertionError(name + ': ' + json.dumps(OBSERVATIONS))
    CHECKS.append(name)


def fields(path, expression, *names, extra=()):
    args = ['tshark', '-n', '-r', str(path), *extra, '-Y', expression, '-T', 'fields']
    for name in names:
        args.extend(['-e', name])
    return command(*args).stdout.strip().splitlines()


@contextlib.contextmanager
def capture(path, expression, snaplen=0):
    logpath = path.with_suffix('.capture-log')
    with logpath.open('w+') as log:
        process = subprocess.Popen(['tcpdump', '--immediate-mode', '-i', 'lo', '-nn', '-U', '-s', str(snaplen), '-w', str(path), '-Z', 'root', expression], stdout=subprocess.DEVNULL, stderr=log)
        try:
            deadline = time.monotonic() + 8
            while 'listening on lo' not in logpath.read_text():
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError('capture did not become ready: ' + logpath.read_text())
                time.sleep(.02)
            yield
            # Let the capture reader drain the kernel buffer before its final stats.
            time.sleep(.2)
        finally:
            process.send_signal(signal.SIGINT)
            process.wait(timeout=8)
            if process.returncode != 0:
                raise RuntimeError(logpath.read_text())
            OBSERVATIONS[path.name + '_capture_stats'] = logpath.read_text()


@contextlib.contextmanager
def listener(port=0):
    with socket.socket() as server:
        server.bind(('127.0.0.1', port))
        server.listen()
        server.settimeout(8)
        yield server


def read_headers(connection):
    data = b''
    while b'\r\n\r\n' not in data:
        chunk = connection.recv(4096)
        if not chunk:
            raise RuntimeError('incomplete HTTP headers')
        data += chunk
    return data


def http_exchange(server, tls_server=None, tls_client=None):
    errors = []
    seen = []
    body = b'OWNED-PACKET-LESSON-BODY'

    def serve():
        try:
            raw, _ = server.accept()
            with raw:
                connection = tls_server.wrap_socket(raw, server_side=True) if tls_server else raw
                with connection:
                    seen.append(read_headers(connection))
                    connection.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: ' + str(len(body)).encode() + b'\r\nConnection: close\r\n\r\n' + body)
        except Exception as exc:
            errors.append(repr(exc))

    thread = threading.Thread(target=serve)
    thread.start()
    try:
        with socket.create_connection(server.getsockname(), timeout=8) as raw:
            connection = tls_client.wrap_socket(raw, server_hostname='lesson.test') if tls_client else raw
            with connection:
                connection.sendall(b'GET /owned HTTP/1.1\r\nHost: lesson.test\r\nConnection: close\r\n\r\n')
                response = b''
                while chunk := connection.recv(4096):
                    response += chunk
    finally:
        thread.join(timeout=10)
    if thread.is_alive() or errors:
        raise RuntimeError(str(errors) + ' server did not finish')
    return response.endswith(body), seen


def separate_writes(server):
    errors = []

    def serve():
        try:
            connection, _ = server.accept()
            with connection:
                connection.settimeout(8)
                connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                connection.sendall(b'FIRST-OWNED-CHUNK')
                if connection.recv(1) != b'!':
                    raise RuntimeError('missing application acknowledgement')
                connection.sendall(b'SECOND-OWNED-CHUNK')
        except Exception as exc:
            errors.append(repr(exc))

    thread = threading.Thread(target=serve)
    thread.start()
    with socket.create_connection(server.getsockname(), timeout=8) as client:
        first = b''
        while len(first) < len(b'FIRST-OWNED-CHUNK'):
            chunk = client.recv(len(b'FIRST-OWNED-CHUNK') - len(first))
            if not chunk:
                raise RuntimeError('incomplete first chunk')
            first += chunk
        client.sendall(b'!')
        second = b''
        while chunk := client.recv(4096):
            second += chunk
    thread.join(timeout=10)
    if thread.is_alive() or errors:
        raise RuntimeError(str(errors))
    return first == b'FIRST-OWNED-CHUNK' and second == b'SECOND-OWNED-CHUNK'


def run():
    if platform.system() != 'Linux' or os.environ.get('TECH_OWNED_PACKET_LAB') != '1':
        raise RuntimeError('use the owned disposable Linux runtime')
    if sorted(p.name for p in Path('/sys/class/net').iterdir()) != ['lo']:
        raise RuntimeError('fixture must have only its own loopback interface')
    command('ip', 'link', 'set', 'lo', 'up')
    output = Path('/results')
    with tempfile.TemporaryDirectory(prefix='owned-packets-') as directory:
        temporary = Path(directory)
        plain = temporary / 'plain.pcap'
        short = temporary / 'truncated.pcap'
        omitted = temporary / 'omitted.pcap'
        converted = temporary / 'plain.pcapng'
        encrypted = temporary / 'tls.pcap'
        with listener(8080) as http, listener() as stream, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.bind(('127.0.0.1', 0))
            udp.settimeout(5)
            hp, sp, up = http.getsockname()[1], stream.getsockname()[1], udp.getsockname()[1]
            expression = f'tcp port {hp} or tcp port {sp} or udp port {up}'
            check('capture filter compiles with libpcap', command('tcpdump', '-d', expression).returncode == 0)
            check('display expression is rejected as a capture filter', command('tcpdump', '-d', f'tcp.port == {hp}', ok=False).returncode != 0)
            udp.sendto(b'BEFORE_CAPTURE', udp.getsockname())
            check('application receives a datagram before capture starts', udp.recv(4096) == b'BEFORE_CAPTURE')
            with capture(plain, expression), capture(short, expression, 64):
                received, requests = http_exchange(http)
                check('plain HTTP application completes', received and len(requests) == 1)
                udp.sendto(b'DURING_CAPTURE', udp.getsockname())
                check('application receives datagram during capture', udp.recv(4096) == b'DURING_CAPTURE')
                check('two separated TCP writes reach the application', separate_writes(stream))
            rows = fields(plain, 'http.request', 'http.request.method', 'http.host', 'http.request.uri')
            OBSERVATIONS['http_request_rows'] = rows
            check('HTTP request fields decode', rows == ['GET\tlesson.test\t/owned'])
            payloads = fields(plain, 'udp', 'udp.payload')
            check('capture contains the during-capture datagram', any(bytes.fromhex(row.replace(':', '')) == b'DURING_CAPTURE' for row in payloads))
            check('received earlier datagram is absent from capture', b'BEFORE_CAPTURE' not in plain.read_bytes())
            original_hash = hashlib.sha256(plain.read_bytes()).hexdigest()
            check('display filter selects TCP records', bool(fields(plain, f'tcp.port == {hp}', 'frame.number')))
            check('display filtering does not alter original records', hashlib.sha256(plain.read_bytes()).hexdigest() == original_hash and bool(fields(plain, 'udp', 'frame.number')))
            check('capture expression is rejected as a display filter', command('tshark', '-n', '-r', str(plain), '-Y', f'tcp port {hp}', ok=False).returncode != 0)
            check('full snapshot retains every recorded frame length', not fields(plain, 'frame.cap_len < frame.len', 'frame.number'))
            check('short snapshot records truncation', bool(fields(short, 'frame.cap_len < frame.len', 'frame.number')))
            check('short snapshot loses the body while application succeeds', b'OWNED-PACKET-LESSON-BODY' not in short.read_bytes() and received)
            command('editcap', '-F', 'pcapng', str(plain), str(converted))
            check('pcapng conversion has section header magic', converted.read_bytes()[:4] == bytes.fromhex('0a0d0d0a'))
            check('format conversion preserves record count', len(fields(plain, 'frame', 'frame.number')) == len(fields(converted, 'frame', 'frame.number')))
            segments = fields(plain, f'tcp.srcport == {sp} && tcp.len > 0', 'frame.number', 'tcp.seq', 'tcp.len')
            check('capture includes separately sequenced data segments', len(segments) == 2 and segments[0].split('\t')[1] != segments[1].split('\t')[1])
            first_frame = segments[0].split('\t')[0]
            command('editcap', '-F', 'pcap', str(plain), str(omitted), first_frame)
            check('edited trace omits exactly one record', len(fields(plain, 'frame', 'frame.number')) == len(fields(omitted, 'frame', 'frame.number')) + 1)
            inferred = fields(omitted, 'tcp.analysis.ack_lost_segment || tcp.analysis.lost_segment', 'frame.number')
            check('omitting a captured segment creates unseen-segment analysis', bool(inferred))
            OBSERVATIONS['omission'] = {'removed_original_frame': first_frame, 'original_server_segments': segments, 'edited_analysis_frames': inferred, 'application_received_both': True}
            OBSERVATIONS['ports'] = {'http': hp, 'stream': sp, 'udp': up}
        key = temporary / 'server.key'
        cert = temporary / 'server.pem'
        secrets = temporary / 'traffic-secrets.txt'
        command('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', str(key), '-out', str(cert), '-days', '1', '-subj', '/CN=lesson.test', '-addext', 'subjectAltName=DNS:lesson.test')
        server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_context.load_cert_chain(cert, key)
        client_context = ssl.create_default_context(cafile=str(cert))
        for context in (server_context, client_context):
            context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_3
            context.set_alpn_protocols(['http/1.1'])
        client_context.keylog_filename = str(secrets)
        with listener(8443) as https:
            tp = https.getsockname()[1]
            with capture(encrypted, f'tcp port {tp}'):
                received, requests = http_exchange(https, server_context, client_context)
            check('TLS 1.3 application completes under explicit name and trust', received and len(requests) == 1)
            decode = ('-d', f'tcp.port=={tp},tls')
            check('ClientHello SNI is visible in this non-ECH fixture', fields(encrypted, 'tls.handshake.type == 1', 'tls.handshake.extensions_server_name', extra=decode) == ['lesson.test'])
            check('TLS ciphertext does not contain the HTTP marker', b'OWNED-PACKET-LESSON-BODY' not in encrypted.read_bytes())
            check('HTTP does not decode without traffic secrets', not fields(encrypted, 'http.request', 'http.request.uri', extra=decode))
            check('TLS 1.3 certificate handshake is encrypted without secrets', not fields(encrypted, 'tls.handshake.type == 11', 'frame.number', extra=decode))
            rsa_only = (*decode, '-o', f'tls.keys_list:127.0.0.1,{tp},http,{key}')
            check('RSA server key alone does not decrypt TLS 1.3 HTTP', not fields(encrypted, 'http.request', 'http.request.uri', extra=rsa_only))
            decrypt = (*decode, '-o', f'tls.keylog_file:{secrets}')
            check('temporary traffic secrets enable HTTP request decoding', fields(encrypted, 'http.request', 'http.request.uri', extra=decrypt) == ['/owned'])
            check('traffic secrets enable certificate-handshake decoding', bool(fields(encrypted, 'tls.handshake.type == 11', 'frame.number', extra=decrypt)))
            body_fields = fields(encrypted, 'http.file_data', 'http.file_data', extra=decrypt)
            check('decrypted response contains the application body', any(b'OWNED-PACKET-LESSON-BODY' in bytes.fromhex(row.replace(':', '')) for row in body_fields))
            OBSERVATIONS['ports']['tls'] = tp
        for path in (plain, short, omitted, converted, encrypted):
            (output / path.name).write_bytes(path.read_bytes())
        OBSERVATIONS['capture_summary'] = command('capinfos', '-c', '-E', '-l', str(plain), str(short), str(converted)).stdout
    return {'checks': len(CHECKS), 'passed': CHECKS, 'versions': {tool: command(tool, 'version' if tool == 'openssl' else '--version').stdout.splitlines()[:3] for tool in ('tcpdump', 'tshark', 'editcap', 'openssl')}, 'python': platform.python_version(), 'kernel': platform.release(), 'ssl': ssl.OPENSSL_VERSION, 'observations': OBSERVATIONS, 'scope': 'Owned loopback in fresh network-none Linux container in a separately owned disposable VM. No external interface, host capture, physical wire loss, performance or GUI/radio claim. All five exported capture files contain only synthetic lesson traffic. Private key and traffic secrets destroyed with temporary directory.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
