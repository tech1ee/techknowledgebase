"""Owned TLS/authority/authorization and redirect-policy learning contracts.

All destinations are allocated owned loopback listeners. PKI/key material stays
inside a private temporary directory and is removed. No host policy or trust
store, provider account, DNS, external scan or production credential is used.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.parse import urlsplit
from urllib.error import HTTPError
import argparse
import hashlib
import http.client
import json
import os
import platform
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import time


class PolicyError(ValueError):
    pass


def run(openssl):
    checks, observations = [], {}
    executable = shutil.which(openssl)
    if not executable:
        raise RuntimeError('supply the installed OpenSSL executable')
    child_env = {key: value for key, value in os.environ.items()
                 if key not in ('SSLKEYLOGFILE', 'RANDFILE')}
    def command(*args, binary=False):
        result = subprocess.run([executable, *map(str, args)], env=child_env,
                                capture_output=True, text=not binary, timeout=20)
        if result.returncode:
            raise RuntimeError(str(args[:2]) + ': ' + str(result.stderr)[-2000:])
        return result
    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)
    def until(predicate, description):
        limit = time.monotonic() + 5
        while time.monotonic() < limit:
            if predicate():
                return
            time.sleep(.01)
        raise AssertionError('timed out: ' + description)
    versions = {'openssl_cli': command('version').stdout.strip(),
                'python': platform.python_version(), 'python_ssl': ssl.OPENSSL_VERSION}
    with tempfile.TemporaryDirectory(prefix='tech-netsec-') as directory:
        root = Path(directory)
        def ca(name):
            folder = root / name
            folder.mkdir()
            config = folder / 'ca.cnf'
            config.write_text('[req]\ndistinguished_name=dn\nx509_extensions=ca_extensions\nprompt=no\n[dn]\nCN=Owned ' + name + '\n[ca_extensions]\nbasicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid:always\n')
            command('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-sha256',
                    '-config', config, '-days', '1', '-keyout', folder / 'ca.key', '-out', folder / 'ca.pem')
            return folder
        trusted_ca, other_ca = ca('TrustedLessonCA'), ca('OtherLessonCA')
        def leaf(name, issuer, purpose, dns=None):
            key, csr, cert, ext = [root / (name + suffix) for suffix in ['.key', '.csr', '.pem', '.ext']]
            command('req', '-new', '-newkey', 'rsa:2048', '-nodes', '-sha256',
                    '-subj', '/CN=' + name, '-keyout', key, '-out', csr)
            content = 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=' + purpose + '\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n'
            if dns:
                content += 'subjectAltName=DNS:' + dns + '\n'
            ext.write_text(content)
            command('x509', '-req', '-in', csr, '-CA', issuer / 'ca.pem', '-CAkey', issuer / 'ca.key',
                    '-CAcreateserial', '-days', '1', '-sha256', '-extfile', ext, '-out', cert)
            return cert, key
        server_cert = leaf('ServerLesson', trusted_ca, 'serverAuth', 'lesson.test')
        peer_a = leaf('PeerA', trusted_ca, 'clientAuth')
        peer_b = leaf('PeerB', trusted_ca, 'clientAuth')
        foreign_peer = leaf('OtherIssuerPeer', other_ca, 'clientAuth')
        wrong_purpose = leaf('WrongPurposePeer', trusted_ca, 'serverAuth')
        def fingerprint(cert):
            return hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()
        allowed_fingerprint = fingerprint(peer_a[0])
        def client_context(peer=None, trust=trusted_ca):
            # Direct contexts avoid ambient SSLKEYLOGFILE logging/trust changes.
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.verify_mode = ssl.CERT_REQUIRED
            context.check_hostname = True
            context.verify_flags |= ssl.VERIFY_X509_STRICT
            context.load_verify_locations(trust / 'ca.pem')
            context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_3
            if peer:
                context.load_cert_chain(*peer)
            return context
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(*server_cert)
        context.load_verify_locations(trusted_ca / 'ca.pem')
        context.verify_mode = ssl.CERT_REQUIRED
        context.verify_flags |= ssl.VERIFY_X509_STRICT
        context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_3

        class TLSService(ThreadingHTTPServer):
            daemon_threads = True
            def get_request(self):
                raw, address = super().get_request()
                raw.settimeout(3)
                try:
                    connection = context.wrap_socket(raw, server_side=True)
                except ssl.SSLError as error:
                    with self.lesson_lock:
                        self.tls_rejected.append({'type': type(error).__name__, 'reason': str(error)})
                    raw.close()
                    raise OSError('owned TLS peer rejected') from error
                with self.lesson_lock:
                    self.tls_accepted.append({'fingerprint': hashlib.sha256(connection.getpeercert(binary_form=True)).hexdigest(), 'version': connection.version()})
                return connection, address
            def shutdown_request(self, request):
                try:
                    request.settimeout(.5)
                    raw = request.unwrap()
                    raw.close()
                except (ssl.SSLError, OSError):
                    request.close()
            def handle_error(self, request, client_address):
                import sys
                with self.lesson_lock:
                    self.handler_errors.append(repr(sys.exc_info()[1]))
        class Resource(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def do_GET(self):
                peer = hashlib.sha256(self.connection.getpeercert(binary_form=True)).hexdigest()
                authorities = self.headers.get_all('Host', [])
                expected = 'lesson.test:' + str(self.server.server_port)
                with self.server.lesson_lock:
                    if len(authorities) != 1:
                        status = 400
                    elif authorities[0] != expected:
                        status = 421
                    elif peer not in self.server.allowed:
                        status = 403
                    elif self.path != '/resource':
                        status = 404
                    else:
                        status = 200
                    self.server.events.append({'peer': peer, 'authorities': authorities, 'status': status, 'path': self.path})
                body = ('OWNED-RESOURCE-' + str(status)).encode()
                close = self.headers.get('Connection', '').lower() == 'close' or status == 400
                self.send_response(status)
                self.send_header('Content-Length', str(len(body)))
                self.send_header('Connection', 'close' if close else 'keep-alive')
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = close
            def log_message(self, *args):
                pass
        service = TLSService(('127.0.0.1', 0), Resource)
        service.lesson_lock = threading.Lock()
        service.allowed = {allowed_fingerprint}
        service.events, service.tls_accepted, service.tls_rejected, service.handler_errors = [], [], [], []
        thread = threading.Thread(target=service.serve_forever)
        thread.start()
        def send(connection, hosts=None, keep=False):
            hosts = hosts if hosts is not None else ['lesson.test:' + str(service.server_port)]
            message = 'GET /resource HTTP/1.1\r\n' + ''.join('Host: ' + host + '\r\n' for host in hosts)
            message += 'Connection: ' + ('keep-alive' if keep else 'close') + '\r\n\r\n'
            connection.sendall(message.encode())
            response = http.client.HTTPResponse(connection)
            response.begin()
            body = response.read()
            status = response.status
            response.close()
            return {'status': status, 'body': body.decode(), 'tls': connection.version()}
        def exchange(client, hostname='lesson.test', hosts=None):
            try:
                with socket.create_connection(service.server_address, timeout=3) as raw:
                    with client.wrap_socket(raw, server_hostname=hostname) as connection:
                        return send(connection, hosts)
            except (ssl.SSLError, OSError, http.client.HTTPException) as error:
                return {'error': type(error).__name__, 'reason': str(error)}
        try:
            a = exchange(client_context(peer_a))
            check('authorized peer reaches the owned resource', a.get('status') == 200 and a['body'] == 'OWNED-RESOURCE-200')
            check('controlled mTLS connection negotiates TLS1.3', a.get('tls') == 'TLSv1.3')
            b = exchange(client_context(peer_b))
            check('another CA-valid peer completes TLS but receives HTTP403', b.get('status') == 403 and b.get('tls') == 'TLSv1.3')
            authority = exchange(client_context(peer_a), hosts=['other.test:' + str(service.server_port)])
            check('correct TLS server name does not authorize wrong HTTP authority', authority.get('status') == 421)
            duplicate = exchange(client_context(peer_a), hosts=['lesson.test:' + str(service.server_port)] * 2)
            check('duplicate HTTP1.1 Host fields are refused', duplicate.get('status') == 400)
            failures = {}
            negative_cases = [('missing_client_certificate', client_context(), 'lesson.test'),
                              ('untrusted_client_issuer', client_context(foreign_peer), 'lesson.test'),
                              ('wrong_client_certificate_purpose', client_context(wrong_purpose), 'lesson.test'),
                              ('untrusted_server_root', client_context(peer_a, other_ca), 'lesson.test'),
                              ('wrong_server_hostname', client_context(peer_a), 'wrong.lesson.test')]
            for name, client, hostname in negative_cases:
                with service.lesson_lock:
                    before_events, before_rejections = len(service.events), len(service.tls_rejected)
                failure = exchange(client, hostname)
                until(lambda: len(service.tls_rejected) > before_rejections, name)
                with service.lesson_lock:
                    no_application_request = len(service.events) == before_events
                check(name + ' prevents an application request', 'error' in failure and no_application_request)
                failures[name] = failure
            try:
                client_context((peer_a[0], peer_b[1]))
                mismatch = False
            except ssl.SSLError:
                mismatch = True
            check('mismatched certificate and private key fail before connecting', mismatch)
            with service.lesson_lock:
                before_connections = len(service.tls_accepted)
            with socket.create_connection(service.server_address, timeout=3) as raw:
                with client_context(peer_a).wrap_socket(raw, server_hostname='lesson.test') as connection:
                    before = send(connection, keep=True)
                    with service.lesson_lock:
                        service.allowed.clear()
                    after = send(connection)
            with service.lesson_lock:
                one_connection = len(service.tls_accepted) == before_connections + 1
                service.allowed.add(allowed_fingerprint)
            check('changed authorization affects the next operation on existing TLS', before['status'] == 200 and after['status'] == 403)
            check('authorization change did not require a second TLS handshake', one_connection)
            restored = exchange(client_context(peer_a))
            check('restoring the explicit grant restores resource access', restored.get('status') == 200)
            groups = command('list', '-tls-groups').stdout
            observations['openssl_supported_tls_groups'] = groups.strip()
            if 'X25519MLKEM768' in groups:
                request = 'GET /resource HTTP/1.1\r\nHost: lesson.test:' + str(service.server_port) + '\r\nConnection: close\r\n\r\n'
                args = [executable, 's_client', '-connect', '127.0.0.1:' + str(service.server_port), '-servername', 'lesson.test', '-verify_hostname', 'lesson.test', '-verify_return_error', '-CAfile', str(trusted_ca / 'ca.pem'), '-cert', str(peer_a[0]), '-key', str(peer_a[1]), '-tls1_3', '-groups', 'X25519MLKEM768', '-brief', '-ign_eof']
                hybrid = subprocess.run(args, input=request, env=child_env, capture_output=True, text=True, timeout=10)
                text = hybrid.stdout + hybrid.stderr
                check('hybrid key agreement completes verified mTLS and HTTP', hybrid.returncode == 0 and 'OWNED-RESOURCE-200' in hybrid.stdout)
                check('negotiated hybrid group is visible in client evidence', 'X25519MLKEM768' in text)
                observations['hybrid'] = {'exit': hybrid.returncode, 'stdout': hybrid.stdout, 'stderr': hybrid.stderr, 'scope': 'Fresh TLS1.3 connection constrained to one offered hybrid group. The generated server certificate uses RSA;no post-quantum certificate-authentication or FIPS-module validation claim.'}
            else:
                observations['hybrid'] = {'status': 'installed CLI lacks the group;not executed or counted'}
            with service.lesson_lock:
                check('controlled HTTP handlers have no unexpected exceptions', not service.handler_errors)
                observations['mtls'] = {'authorized': a, 'other_valid_peer': b, 'wrong_authority': authority, 'duplicate_host': duplicate, 'rejected_clients': failures, 'grant_change': [before, after], 'accepted_tls': list(service.tls_accepted), 'tls_rejections': list(service.tls_rejected), 'application_events': list(service.events)}
        finally:
            service.shutdown()
            service.server_close()
            thread.join(timeout=5)
            if thread.is_alive():
                raise RuntimeError('owned TLS listener did not stop')

        class Destination(BaseHTTPRequestHandler):
            def do_GET(self):
                with self.server.lesson_lock:
                    self.server.hits.append(self.path)
                if self.path == '/redirect-other':
                    status, location = 302, self.server.other_url + '/secret'
                elif self.path == '/redirect-same':
                    status, location = 302, '/ok'
                elif self.path == '/redirect-loop':
                    status, location = 302, '/redirect-loop'
                else:
                    status, location = 200, None
                body = b'OWNED-REDIRECT-LESSON'
                self.send_response(status)
                if location:
                    self.send_header('Location', location)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self, *args):
                pass
        destinations, threads = [], []
        try:
            for _ in range(2):
                destination = ThreadingHTTPServer(('127.0.0.1', 0), Destination)
                destination.daemon_threads = True
                destination.lesson_lock = threading.Lock()
                destination.hits = []
                destinations.append(destination)
            first, second = destinations
            first_url = 'http://127.0.0.1:' + str(first.server_port)
            second_url = 'http://127.0.0.1:' + str(second.server_port)
            first.other_url = second_url
            second.other_url = first_url
            for destination in destinations:
                thread = threading.Thread(target=destination.serve_forever)
                thread.start()
                threads.append(thread)
            allowed_origin = ('http', '127.0.0.1', first.server_port)
            def validate(url):
                parsed = urlsplit(url)
                try:
                    origin = parsed.scheme, parsed.hostname, parsed.port
                except ValueError as error:
                    raise PolicyError('invalid origin') from error
                if parsed.username is not None or parsed.password is not None or parsed.fragment or origin != allowed_origin:
                    raise PolicyError('outside the exact owned lesson origin')
            class GuardedRedirect(HTTPRedirectHandler):
                max_redirections = 3
                max_repeats = 2
                def redirect_request(self, request, response, code, message, headers, newurl):
                    validate(newurl)
                    return super().redirect_request(request, response, code, message, headers, newurl)
            naive = build_opener(ProxyHandler({}))
            guarded = build_opener(ProxyHandler({}), GuardedRedirect())
            def fetch(opener, path):
                url = first_url + path
                validate(url)
                with opener.open(url, timeout=3) as response:
                    return response.status, response.read()
            check('guarded client reaches its allowed owned origin', fetch(guarded, '/ok') == (200, b'OWNED-REDIRECT-LESSON'))
            before = len(second.hits)
            result = fetch(naive, '/redirect-other')
            check('initial-only validation follows redirect to another owned origin', result[0] == 200 and len(second.hits) == before + 1)
            before = len(second.hits)
            try:
                fetch(guarded, '/redirect-other')
                refused = False
            except PolicyError:
                refused = True
            check('per-hop validation blocks before contacting forbidden origin', refused and len(second.hits) == before)
            check('per-hop policy permits an allowed same-origin redirect', fetch(guarded, '/redirect-same')[0] == 200)
            for name, url in [('other_port', second_url + '/secret'), ('userinfo', first_url.replace('http://', 'http://lesson:fake@') + '/ok'), ('non_http_scheme', 'file:///owned-lesson-not-read'), ('hostname_alias', first_url.replace('127.0.0.1', 'localhost') + '/ok')]:
                try:
                    validate(url)
                    rejected = False
                except PolicyError:
                    rejected = True
                check('initial policy rejects ' + name + ' before any client I/O', rejected)
            try:
                fetch(guarded, '/redirect-loop')
                bounded = False
            except HTTPError:
                bounded = True
            check('allowed-origin redirect loop is bounded', bounded and len(second.hits) == before)
            observations['redirect_policy'] = {'allowed_origin': allowed_origin, 'other_owned_origin': second_url, 'first_hits': list(first.hits), 'second_hits': list(second.hits), 'scope': 'Exact-origin HTTP loopback demonstration. No DNS/rebinding,proxy,production SSRF mitigation or private-network scan certification. No credential is sent.'}
        finally:
            for destination in destinations:
                destination.shutdown()
                destination.server_close()
            for thread in threads:
                thread.join(timeout=5)
                if thread.is_alive():
                    raise RuntimeError('owned redirect listener did not stop')
    return {'checks': len(checks), 'passed': checks, 'versions': versions, 'observations': observations,
            'scope': 'Owned ephemeral PKI and loopback TLS/HTTP origins. TLS role/trust/name,authority and per-operation authorization gates;local redirect-policy contrasts. Not a production server,PKI revocation system,SPIFFE/service mesh deployment,firewall/DDoS test,external probe or crypto security certification.',
            'cleanup': 'All owned listeners/threads/sockets closed;private CA/leaf keys,certificates,CSRs and serial/config files removed. No global keylog,trust store,firewall,route,VM or existing service changed.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--openssl', default='openssl')
    args = parser.parse_args()
    print(json.dumps(run(args.openssl), indent=2))
