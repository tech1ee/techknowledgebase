"""Owned loopback CLI observations. No public scanning or host network changes."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import socket
import socketserver
import ssl
import struct
import subprocess
import tempfile
import threading

class HTTPHandler(BaseHTTPRequestHandler):

    def log_message(self, *args):
        pass

    def do_GET(self):
        with self.server.lock:
            self.server.requests += 1
        if self.server.proxy:
            status, body = (502, b'owned proxy failure')
        elif self.path == '/redirect':
            self.send_response(302)
            self.send_header('Location', '/ok')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        elif self.path == '/truncated':
            self.send_response(200)
            self.send_header('Content-Length', '20')
            self.end_headers()
            self.wfile.write(b'short')
            return
        elif self.path == '/slow-body':
            self.send_response(200)
            self.send_header('Content-Length', '10')
            self.end_headers()
            self.wfile.write(b'abc')
            self.wfile.flush()
            self.server.release.wait(2)
            try:
                self.wfile.write(b'defghij')
            except (BrokenPipeError, ConnectionResetError):
                pass
            return
        else:
            status = 403 if self.path == '/forbidden' else 200
            body = json.dumps({'path': self.path, 'host': self.headers.get('Host'), 'sni': getattr(self.connection, 'lesson_sni', None)}).encode()
        self.send_response(status)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

@contextmanager
def http_server(context=None, proxy=False):
    server = ThreadingHTTPServer(('127.0.0.1', 0), HTTPHandler)
    server.daemon_threads = False
    server.lock = threading.Lock()
    server.requests = 0
    server.release = threading.Event()
    server.proxy = proxy
    if context:
        server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        yield server
    finally:
        server.release.set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        if thread.is_alive():
            raise AssertionError('HTTP server thread remains')

def read_exact(connection, count):
    result = b''
    while len(result) < count:
        chunk = connection.recv(count - len(result))
        if not chunk:
            raise EOFError('incomplete DNS TCP fixture frame')
        result += chunk
    return result

def dns_answer(data):
    ident, flags, count, *_ = struct.unpack('!6H', data[:12])
    if count != 1:
        raise ValueError('fixture expects one question')
    pos, labels = (12, [])
    while data[pos]:
        size = data[pos]
        labels.append(data[pos + 1:pos + 1 + size].decode('ascii'))
        pos += size + 1
    pos += 1
    kind, klass = struct.unpack('!HH', data[pos:pos + 4])
    end = pos + 4
    name = '.'.join(labels)
    if not name.endswith('.lesson.test'):
        raise ValueError('outside owned fixture zone')
    if name.startswith('drop.'):
        return None
    rcode = 3 if name.startswith('missing.') else 2 if name.startswith('broken.') else 0
    answer = b''
    if rcode == 0 and (not name.startswith('empty.')) and (kind == 1) and (klass == 1):
        answer = b'\xc0\x0c' + struct.pack('!HHIH', 1, 1, 30, 4) + socket.inet_aton('192.0.2.8')
    response_flags = 32768 | flags & 256 | (1024 if rcode != 2 else 0) | rcode
    return struct.pack('!6H', ident, response_flags, 1, bool(answer), 0, 0) + data[12:end] + answer

class UDPDNS(socketserver.BaseRequestHandler):

    def handle(self):
        data, sock = self.request
        answer = dns_answer(data)
        if answer:
            sock.sendto(answer, self.client_address)

class TCPDNS(socketserver.BaseRequestHandler):

    def handle(self):
        self.request.settimeout(2)
        size = struct.unpack('!H', read_exact(self.request, 2))[0]
        answer = dns_answer(read_exact(self.request, size))
        if answer:
            self.request.sendall(struct.pack('!H', len(answer)) + answer)

@contextmanager
def dns_server():
    tcp = socketserver.ThreadingTCPServer(('127.0.0.1', 0), TCPDNS)
    udp = socketserver.ThreadingUDPServer(tcp.server_address, UDPDNS)
    threads = [threading.Thread(target=s.serve_forever) for s in [tcp, udp]]
    for thread in threads:
        thread.start()
    try:
        yield tcp.server_address[1]
    finally:
        for s in [tcp, udp]:
            s.shutdown()
            s.server_close()
        for t in threads:
            t.join(timeout=3)
        if any((t.is_alive() for t in threads)):
            raise AssertionError('DNS thread remains')

def run():
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith('_proxy') and k not in {'CURL_CA_BUNDLE', 'SSL_CERT_FILE', 'SSL_CERT_DIR'}}
    env['OPENSSL_CONF'] = '/dev/null'
    env['LC_ALL'] = 'C'
    passed, observed = ([], {})

    def command(args, input=None, custom_env=None):
        return subprocess.run(args, input=input, env=custom_env or env, text=True, capture_output=True, timeout=12)

    def check(name, value):
        if not value:
            raise AssertionError(name)
        passed.append(name)
    versions = {}
    for name, args in {'curl': ['curl', '--version'], 'openssl': ['openssl', 'version'], 'dig': ['dig', '-v']}.items():
        result = command(args)
        if result.returncode:
            raise RuntimeError(result.stderr)
        versions[name] = (result.stdout + result.stderr).splitlines()[0]
    with tempfile.TemporaryDirectory(prefix='tech-diagnostic-owned-') as temporary:
        folder = Path(temporary)

        def openssl(*args):
            p = command(['openssl', *args])
            if p.returncode:
                raise RuntimeError(p.stderr)
            return p
        openssl('req', '-x509', '-newkey', 'rsa:2048', '-noenc', '-keyout', str(folder / 'ca.key'), '-out', str(folder / 'ca.pem'), '-days', '1', '-subj', '/CN=Owned Diagnostic CA', '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign,cRLSign')
        openssl('req', '-new', '-newkey', 'rsa:2048', '-noenc', '-keyout', str(folder / 'leaf.key'), '-out', str(folder / 'leaf.csr'), '-subj', '/CN=lesson.test')
        (folder / 'leaf.ext').write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:lesson.test\n')
        openssl('x509', '-req', '-in', str(folder / 'leaf.csr'), '-CA', str(folder / 'ca.pem'), '-CAkey', str(folder / 'ca.key'), '-CAcreateserial', '-out', str(folder / 'leaf.pem'), '-days', '1', '-extfile', str(folder / 'leaf.ext'))
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(str(folder / 'leaf.pem'), str(folder / 'leaf.key'))
        context.set_servername_callback(lambda connection, name, _: setattr(connection, 'lesson_sni', name))
        request_number = 0

        def curl(url, *flags, proxy=False, extra_env=None):
            nonlocal request_number
            request_number += 1
            body = folder / ('body-' + str(request_number))
            args = ['curl', '--disable', '--silent', '--show-error', '--http1.1', '--max-time', '3']
            if not proxy:
                args += ['--noproxy', '*']
            args += ['--output', str(body), '--write-out', '%{json}', *flags, url]
            p = command(args, custom_env=dict(env, **extra_env or {}))
            return (p.returncode, json.loads(p.stdout), body.read_bytes() if body.exists() else b'', p.stderr)
        with http_server() as plain, http_server(context) as secure, http_server(proxy=True) as proxy, dns_server() as dns_port:
            port = plain.server_port
            tls_port = secure.server_port
            direct = f'http://127.0.0.1:{port}'
            good = curl(direct + '/ok')
            check('curl transport success includes complete HTTP200 response', good[0] == 0 and good[1]['http_code'] == 200)
            refused = curl(direct + '/forbidden')
            check('ordinary curl returns zero for an HTTP403 response', refused[0] == 0 and refused[1]['http_code'] == 403)
            failed = curl(direct + '/forbidden', '--fail-with-body')
            check('fail-with-body converts HTTP403 to exit22 while retaining diagnostic body', failed[0] == 22 and failed[2] and (failed[1]['http_code'] == 403))
            redirect = curl(direct + '/redirect')
            check('curl does not follow redirect without location option', redirect[1]['http_code'] == 302 and redirect[1]['num_redirects'] == 0)
            followed = curl(direct + '/redirect', '--location')
            check('location follows owned relative redirect and reports count', followed[0] == 0 and followed[1]['http_code'] == 200 and (followed[1]['num_redirects'] == 1))
            incomplete = curl(direct + '/truncated')
            check('HTTP200 can accompany curl18 for an incomplete declared body', incomplete[0] == 18 and incomplete[1]['http_code'] == 200 and (incomplete[2] == b'short'))
            slow = curl(direct + '/slow-body', '--max-time', '.15')
            check('HTTP200 can accompany curl28 when body completion exceeds deadline', slow[0] == 28 and slow[1]['http_code'] == 200 and (slow[2] == b'abc'))
            plain.release.set()
            with socket.socket() as reserved:
                reserved.bind(('127.0.0.1', 0))
                closed = reserved.getsockname()[1]
                absent = curl(f'http://127.0.0.1:{closed}/ok')
                check('TCP connection failure has no HTTP response code', absent[0] in (7, 28) and absent[1]['http_code'] == 0)
            mapped = ['--resolve', f'lesson.test:{tls_port}:127.0.0.1', '--cacert', str(folder / 'ca.pem')]
            tls_url = f'https://lesson.test:{tls_port}/ok'
            secured = curl(tls_url, *mapped)
            payload = json.loads(secured[2])
            check('resolve override preserves URL identity for Host and SNI', secured[0] == 0 and payload['host'] == f'lesson.test:{tls_port}' and (payload['sni'] == 'lesson.test'))
            trust_error = curl(tls_url, '--resolve', f'lesson.test:{tls_port}:127.0.0.1')
            check('missing private CA produces certificate-class curl60', trust_error[0] == 60)
            name_error = curl(f'https://127.0.0.1:{tls_port}/ok', '--cacert', str(folder / 'ca.pem'), '-H', f'Host: lesson.test:{tls_port}')
            check('Host header alone does not repair IP-URL certificate identity', name_error[0] == 60)
            keys = ['time_namelookup', 'time_connect', 'time_appconnect', 'time_pretransfer', 'time_starttransfer', 'time_total']
            times = [secured[1][k] for k in keys]
            observed['curl_cumulative_tls_timings'] = dict(zip(keys, times))
            check('fresh direct TLS curl timing fields are cumulative and ordered here', times == sorted(times) and times[-1] > 0)
            proxy_url = f'http://127.0.0.1:{proxy.server_port}'
            target = f'http://lesson.test:{port}/ok'
            proxied = curl(target, '--resolve', f'lesson.test:{port}:127.0.0.1', proxy=True, extra_env={'http_proxy': proxy_url})
            check('configured local proxy can return502 while origin remains healthy', proxied[1]['http_code'] == 502 and proxied[2] == b'owned proxy failure')
            bypass = curl(target, '--resolve', f'lesson.test:{port}:127.0.0.1', extra_env={'http_proxy': proxy_url})
            check('explicit no-proxy comparison reaches the same origin URL directly', bypass[0] == 0 and bypass[1]['http_code'] == 200)
            before = plain.requests
            scanned = command(['nc', '-z', '-w', '1', '127.0.0.1', str(port)])
            check('netcat TCP connect success does not execute an HTTP request', scanned.returncode == 0 and plain.requests == before)
            listener = command(['lsof', '-nP', '-a', '-p', str(os.getpid()), '-iTCP:' + str(port), '-sTCP:LISTEN'])
            check('lsof identifies only the owned process listener under explicit filters', listener.returncode == 0 and str(os.getpid()) in listener.stdout and (str(port) in listener.stdout))
            common = ['openssl', 's_client', '-connect', f'127.0.0.1:{tls_port}', '-servername', 'lesson.test', '-CAfile', str(folder / 'ca.pem'), '-brief']
            before = secure.requests
            strict = command(common + ['-verify_hostname', 'lesson.test', '-verify_return_error'], input='')
            check('strict s_client verifies private trust and explicit DNS service name', strict.returncode == 0 and 'Verification: OK' in strict.stderr)
            check('TLS-only s_client success executes no HTTP application request', secure.requests == before)
            bad = command(common + ['-verify_hostname', 'wrong.lesson.test', '-verify_return_error'], input='')
            check('verify-return-error makes hostname mismatch a nonzero CLI outcome', bad.returncode != 0 and 'hostname mismatch' in bad.stderr)
            diagnostic = command(common + ['-verify_hostname', 'wrong.lesson.test'], input='')
            check('diagnostic s_client can exit zero while printing verification error', diagnostic.returncode == 0 and 'hostname mismatch' in diagnostic.stderr)

            def dig(name, kind='A', options=()):
                args = ['dig', '@127.0.0.1', '-p', str(dns_port), name + '.lesson.test', kind, '+norecurse', '+time=1', '+tries=1']
                return command(args + list(options))
            answer = dig('good')
            check('dig reports a positive A answer from the owned DNS endpoint', answer.returncode == 0 and 'status: NOERROR' in answer.stdout and ('192.0.2.8' in answer.stdout))
            missing = dig('missing')
            check('dig command success can report NXDOMAIN rather than a usable address', missing.returncode == 0 and 'status: NXDOMAIN' in missing.stdout)
            empty = dig('empty', 'AAAA')
            check('dig distinguishes NODATA header from NXDOMAIN when full output retained', empty.returncode == 0 and 'status: NOERROR' in empty.stdout and ('ANSWER: 0' in empty.stdout))
            broken = dig('broken')
            check('dig command success can report SERVFAIL', broken.returncode == 0 and 'status: SERVFAIL' in broken.stdout)
            short_missing, short_empty = (dig('missing', options=('+short',)), dig('empty', 'AAAA', ('+short',)))
            check('short DNS output hides the difference between these empty negative results', short_missing.stdout == short_empty.stdout == '')
            tcp = dig('good', options=('+tcp',))
            check('explicit dig TCP query reaches the separately framed owned DNS listener', tcp.returncode == 0 and '192.0.2.8' in tcp.stdout)
            timeout = dig('drop')
            check('missing DNS reply differs from a parsed negative DNS response', timeout.returncode != 0 and 'no servers could be reached' in timeout.stdout + timeout.stderr)
            observed['exit_codes'] = {'HTTP403_default': refused[0], 'HTTP403_fail': failed[0], 'partial_HTTP200': incomplete[0], 'timeout_HTTP200': slow[0], 'connect': absent[0], 'untrusted': trust_error[0], 'wrong_name': name_error[0], 'dig_NXDOMAIN': missing.returncode, 'dig_SERVFAIL': broken.returncode, 'dig_timeout': timeout.returncode}
    return {'checks': len(passed), 'passed': passed, 'versions': versions, 'observations': observed, 'scope': 'Actual installed curl8/OpenSSL4/dig/netcat/lsof against owned loopback HTTP/TLS/proxy/DNS fixtures. Synthetic DNS answers,no Internet recursion/root chain or production resolver. No ping/traceroute/MTR,nmap scan,packet capture,firewall mutation,public target,TLS bypass,private inventory,cloud/provider or performance certification.', 'cleanup': 'Owned server/listener/request threads closed;delayed body released;connections and temporary CA/key/body files removed. Child-only proxy/CA/config environment;host resolver/trust/proxy/firewall unchanged.'}
if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
