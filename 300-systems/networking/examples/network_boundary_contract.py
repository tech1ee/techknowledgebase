"""Owned loopback TCP/UDP/HTTP/TLS observations; no external service access."""
from pathlib import Path
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import http.client
import json
import socket
import ssl
import struct
import subprocess
import tempfile
import threading
from urllib.parse import urlsplit

def read_exact(connection, count):
    chunks = []
    while count:
        data = connection.recv(count)
        if not data:
            raise EOFError('stream ended before frame completed')
        chunks.append(data)
        count -= len(data)
    return b''.join(chunks)

class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args):
        pass

    def respond(self, status, body=b'', headers=None):
        self.send_response(status)
        self.send_header('Content-Length', str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != 'HEAD':
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_GET(self):
        if self.path == '/missing':
            self.respond(404, b'not found')
        elif self.path == '/empty':
            self.respond(204)
        elif self.path == '/redirect':
            self.respond(302, headers={'Location': '/ok'})
        else:
            self.respond(200, b'{"ok":true}', {'Content-Type': 'application/json'})

    def do_HEAD(self):
        self.respond(200, b'pretend representation')

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', '0')))
        with self.server.effect_lock:
            self.server.effects += 1
        self.server.applied.set()
        if self.path == '/delayed':
            self.server.release.wait(5)
        self.respond(200, b'applied')

@contextmanager
def server(context=None):
    service = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    service.daemon_threads = False
    service.effects = 0
    service.effect_lock = threading.Lock()
    service.applied = threading.Event()
    service.release = threading.Event()
    if context:
        service.socket = context.wrap_socket(service.socket, server_side=True)
    thread = threading.Thread(target=service.serve_forever, daemon=True)
    thread.start()
    try:
        yield service
    finally:
        service.release.set()
        service.shutdown()
        service.server_close()
        thread.join(5)
        assert not thread.is_alive()

def native():
    passed = []

    def check(name, value):
        if not value:
            raise AssertionError(name)
        passed.append(name)
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen()
        listener.settimeout(2)
        with socket.create_connection(listener.getsockname(), timeout=2) as client:
            peer, _ = listener.accept()
            with peer:
                peer.settimeout(2)
                client.sendall(b'ABCDEF')
                check('recv size can split one application send', peer.recv(3) == b'ABC' and read_exact(peer, 3) == b'DEF')
                frames = b''.join((struct.pack('!I', len(x)) + x for x in [b'one', b'two two']))
                client.sendall(frames)
                decoded = [read_exact(peer, struct.unpack('!I', read_exact(peer, 4))[0]) for _ in range(2)]
                check('explicit length framing recovers two messages', decoded == [b'one', b'two two'])
                check('client uses assigned source port', client.getsockname()[1] != 0 and peer.getpeername() == client.getsockname())
                client.sendall(struct.pack('!I', 5) + b'xy')
                client.shutdown(socket.SHUT_WR)
                size = struct.unpack('!I', read_exact(peer, 4))[0]
                try:
                    read_exact(peer, size)
                except EOFError:
                    check('stream EOF refuses incomplete application frame', True)
                else:
                    raise AssertionError('incomplete frame accepted')
                check('TCP recv returns empty bytes after orderly peer write shutdown', peer.recv(1) == b'')
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        receiver.bind(('127.0.0.1', 0))
        receiver.settimeout(2)
        sender.sendto(b'', receiver.getsockname())
        empty, _ = receiver.recvfrom(16)
        sender.sendto(b'next', receiver.getsockname())
        following, _ = receiver.recvfrom(16)
        check('zero-length UDP datagram is not TCP-style EOF', empty == b'' and following == b'next')
        sender.sendto(b'long datagram', receiver.getsockname())
        part, _ = receiver.recvfrom(4)
        check('UDP receive buffer can truncate a datagram', part == b'long')
        sender.sendto(b'after', receiver.getsockname())
        after, _ = receiver.recvfrom(16)
        check('discarded UDP suffix does not become next stream read', after == b'after')
    addresses = socket.getaddrinfo('localhost', 0, type=socket.SOCK_STREAM)
    check('localhost resolver returns endpoint candidates', bool(addresses) and all((x[0] in {socket.AF_INET, socket.AF_INET6} for x in addresses)))
    parsed = urlsplit('https://example.invalid:8443/a%2Fb?x=1#local')
    check('URL parser separates scheme host port path query and fragment', (parsed.scheme, parsed.hostname, parsed.port, parsed.path, parsed.query, parsed.fragment) == ('https', 'example.invalid', 8443, '/a%2Fb', 'x=1', 'local'))
    with server() as service:
        port = service.server_port

        def get(path, method='GET'):
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=2)
            try:
                c.request(method, path)
                r = c.getresponse()
                return (r.status, dict(r.getheaders()), r.read())
            finally:
                c.close()
        status, headers, body = get('/ok')
        check('HTTP response exposes status headers and body', status == 200 and headers['Content-Type'] == 'application/json' and json.loads(body)['ok'])
        raw_request = b'GET /ok HTTP/1.1\r\nHost: lesson.invalid\r\nConnection: close\r\n\r\n'
        with socket.create_connection(('127.0.0.1', port), timeout=2) as raw:
            raw.sendall(raw_request)
            parts = []
            while (data := raw.recv(4096)):
                parts.append(data)
        wire = b''.join(parts)
        head, body = wire.split(b'\r\n\r\n', 1)
        check('complete HTTP1 request uses CRLF header framing', head.startswith(b'HTTP/1.1 200 OK\r\n') and body == b'{"ok":true}')
        check('HTTP 404 is a received protocol response', get('/missing')[0] == 404)
        check('HTTP 204 has no response body', get('/empty')[2] == b'')
        status, headers, body = get('/ok', 'HEAD')
        check('HEAD has representation metadata without response body', status == 200 and int(headers['Content-Length']) > 0 and (body == b''))
        check('http.client does not automatically follow redirect', get('/redirect')[0] == 302)
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=0.1)
        c.request('POST', '/delayed', body=b'fixture')
        assert service.applied.wait(2)
        try:
            c.getresponse()
        except TimeoutError:
            check('client timeout occurs after fixture effect was applied', service.effects == 1)
        else:
            raise AssertionError('expected controlled timeout')
        finally:
            c.close()
            service.release.set()
        status, _, _ = get('/apply', 'POST')
        check('unprotected retry can apply the effect twice', status == 200 and service.effects == 2)
    with tempfile.TemporaryDirectory(prefix='tech-network-tls-') as temporary:
        work = Path(temporary)

        def openssl(*args):
            subprocess.run(['openssl', *args], cwd=work, check=True, capture_output=True, text=True)
        openssl('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1', '-subj', '/CN=Local lesson CA', '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign,cRLSign', '-keyout', 'ca.key', '-out', 'ca.pem')
        openssl('req', '-newkey', 'rsa:2048', '-nodes', '-subj', '/CN=localhost', '-keyout', 'leaf.key', '-out', 'leaf.csr')
        (work / 'extensions').write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost,IP:127.0.0.1\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n')
        openssl('x509', '-req', '-in', 'leaf.csr', '-CA', 'ca.pem', '-CAkey', 'ca.key', '-CAcreateserial', '-days', '1', '-extfile', 'extensions', '-out', 'leaf.pem')
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(work / 'leaf.pem', work / 'leaf.key')
        trusted = ssl.create_default_context(cafile=str(work / 'ca.pem'))
        with server(tls) as service:
            c = http.client.HTTPSConnection('127.0.0.1', service.server_port, timeout=2, context=trusted)
            try:
                c.request('GET', '/ok')
                r = c.getresponse()
                check('HTTPS succeeds with explicit CA and matching IP identity', r.status == 200 and json.loads(r.read())['ok'])
            finally:
                c.close()
            try:
                with socket.create_connection(('127.0.0.1', service.server_port), timeout=2) as raw:
                    with trusted.wrap_socket(raw, server_hostname='wrong.invalid'):
                        pass
            except ssl.SSLCertVerificationError as e:
                check('TLS refuses trusted certificate for wrong service name', e.verify_code == 62)
            else:
                raise AssertionError('hostname mismatch accepted')
            untrusted = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            try:
                with socket.create_connection(('127.0.0.1', service.server_port), timeout=2) as raw:
                    with untrusted.wrap_socket(raw, server_hostname='localhost'):
                        pass
            except ssl.SSLCertVerificationError:
                check('TLS refuses untrusted private CA', True)
            else:
                raise AssertionError('untrusted CA accepted')
    return {'checks': len(passed), 'passed': passed, 'python': __import__('sys').version, 'TLS': ssl.OPENSSL_VERSION, 'certificate_tool': subprocess.check_output(['openssl', 'version'], text=True).strip(), 'scope': 'Actual owned IPv4 loopback sockets,HTTP/1.1 and TLS;localhost resolution only. Deterministic receive caps demonstrate stream/framing,not packet segmentation. UDP truncation observation on this OS,not a loss/order benchmark. Timeout effect is an in-memory counter,not durable external payment. No external DNS/network,cloud,packet capture,HTTP2/3 or browser CORS in this runner.', 'cleanup': 'Listeners/connections/threads closed;temporary private CA,leaf keys and certificates removed.'}
if __name__ == '__main__':
    print(json.dumps(native(), indent=2))
