"""Owned loopback HTTP cache/proxy contrasts; not a cloud CDN implementation."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import http.client
import json
import threading
import time

COUNTS = {}
COUNTS_LOCK = threading.Lock()


class Origin(BaseHTTPRequestHandler):
    def do_GET(self):
        with COUNTS_LOCK:
            COUNTS[self.path] = COUNTS.get(self.path, 0) + 1
            revision = COUNTS[self.path]
        status = 503 if self.path == '/failure' else 200
        private = self.path.startswith('/account')
        body = json.dumps({'path': self.path, 'revision': revision,
                           'account': self.headers.get('Authorization', 'anonymous'),
                           'language': self.headers.get('Accept-Language', 'en'),
                           'peer': self.client_address[0],
                           'forwarded_for': self.headers.get('X-Forwarded-For'),
                           'forwarded_proto': self.headers.get('X-Forwarded-Proto')}).encode()
        self.send_response(status)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'private, no-store' if private else 'public, max-age=1')
        self.send_header('Vary', 'Accept-Language')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def proxy_handler(origin_port, unsafe):
    class Proxy(BaseHTTPRequestHandler):
        # Each handler class has its own cache; lock keeps fixture state coherent.
        cache = {}
        lock = threading.Lock()

        def do_GET(self):
            headers = {'Accept-Language': self.headers.get('Accept-Language', 'en'),
                       'Authorization': self.headers.get('Authorization', ''),
                       'X-Forwarded-For': self.client_address[0],
                       'X-Forwarded-Proto': 'http'}
            key = self.path if unsafe else (self.command, self.headers.get('Host'), self.path, headers['Accept-Language'])
            bypass = bool(headers['Authorization']) and not unsafe
            with self.lock:
                entry = self.cache.get(key)
            if entry and not bypass and (unsafe or entry[0] > time.monotonic()):
                _, status, response_headers, body = entry
                result = 'hit'
            else:
                connection = http.client.HTTPConnection('127.0.0.1', origin_port, timeout=2)
                try:
                    connection.request('GET', self.path, headers=headers)
                    response = connection.getresponse()
                    status = response.status
                    response_headers = dict(response.getheaders())
                    body = response.read()
                finally:
                    connection.close()
                result = 'bypass' if bypass else 'miss'
                # Deliberately narrow parser: origin emits one fixed cache contract.
                # Full RFC freshness, validation, Vary:*, s-maxage etc are not implemented.
                control = response_headers.get('Cache-Control', '')
                permitted = unsafe or (not bypass and status == 200 and control == 'public, max-age=1')
                if permitted:
                    with self.lock:
                        self.cache[key] = (time.monotonic() + 1, status, response_headers, body)
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('X-Lesson-Cache', result)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    return Proxy


@contextmanager
def serve(handler):
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        if thread.is_alive():
            raise AssertionError('owned server thread did not terminate')


def get(port, path, headers=None):
    connection = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
    try:
        connection.request('GET', path, headers=headers or {})
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), json.loads(response.read())
    finally:
        connection.close()


def run():
    with COUNTS_LOCK:
        COUNTS.clear()
    passed = []
    def check(name, value):
        if not value:
            raise AssertionError(name)
        passed.append(name)
    with serve(Origin) as origin:
        with serve(proxy_handler(origin, True)) as unsafe, serve(proxy_handler(origin, False)) as safe:
            first = get(unsafe, '/account', {'Authorization': 'fixture-A'})
            second = get(unsafe, '/account', {'Authorization': 'fixture-B'})
            check('unsafe path-only shared cache leaks first account to second caller',
                  first[2]['account'] == second[2]['account'] == 'fixture-A')
            check('unsafe fixture ignores origin private/no-store response', second[1]['X-Lesson-Cache'] == 'hit')
            a = get(safe, '/account', {'Authorization': 'fixture-A'})
            b = get(safe, '/account', {'Authorization': 'fixture-B'})
            check('safe fixture bypasses shared cache for supplied credentials',
                  a[1]['X-Lesson-Cache'] == b[1]['X-Lesson-Cache'] == 'bypass')
            check('credentialed callers receive distinct origin identities', a[2]['account'] != b[2]['account'])
            p = get(safe, '/public')
            q = get(safe, '/public')
            check('cacheable repeated request is served without another origin revision',
                  p[2]['revision'] == q[2]['revision'] and q[1]['X-Lesson-Cache'] == 'hit')
            french = get(safe, '/public', {'Accept-Language': 'fr'})
            check('declared language variant is separated in the safe key',
                  french[2]['language'] == 'fr' and french[1]['X-Lesson-Cache'] == 'miss')
            check('one language variant does not replace another cached variant', get(safe, '/public')[2]['language'] == 'en')
            host = get(safe, '/public', {'Host': 'other.lesson.test'})
            check('safe cache includes caller authority in its declared key', host[1]['X-Lesson-Cache'] == 'miss')
            get(safe, '/query?version=1')
            query = get(safe, '/query?version=2')
            check('query string variants remain separate', query[1]['X-Lesson-Cache'] == 'miss' and query[2]['path'].endswith('=2'))
            time.sleep(1.1)
            refreshed = get(safe, '/public')
            check('expired safe entry fetches a newer origin revision', refreshed[2]['revision'] > q[2]['revision'] and refreshed[1]['X-Lesson-Cache'] == 'miss')
            error1 = get(safe, '/failure')
            error2 = get(safe, '/failure')
            check('safe fixture does not cache failure under its narrow admission rule',
                  error1[0] == error2[0] == 503 and error2[2]['revision'] > error1[2]['revision'])
            direct = get(origin, '/direct', {'X-Forwarded-For': '203.0.113.8', 'X-Forwarded-Proto': 'https'})
            check('caller can forge forwarding headers on direct origin request', direct[2]['forwarded_for'] != direct[2]['peer'] and direct[2]['forwarded_proto'] == 'https')
            forwarded = get(safe, '/proxy-identity', {'X-Forwarded-For': '203.0.113.8', 'X-Forwarded-Proto': 'https'})
            check('owned proxy overwrites untrusted incoming forwarding claims', forwarded[2]['forwarded_for'] == '127.0.0.1' and forwarded[2]['forwarded_proto'] == 'http')
            check('private no-store response is refetched without credentials too',
                  get(safe, '/account-anonymous')[2]['revision'] < get(safe, '/account-anonymous')[2]['revision'])
    return {'checks': len(passed), 'passed': passed, 'origin_counts': dict(COUNTS),
            'scope': 'Actual private loopback HTTP origin and two pedagogical proxies. Unsafe behavior is an intentional counterexample. Safe fixture implements only declared GET/cache-key/fixed max-age1/no-store/auth-bypass/header-overwrite rules,not RFC9111 compliance or any cloud CDN. No TLS,HTTP2/3,origin access control,real identity,cloud edge,LB,provider DNS or performance certification.',
            'cleanup': 'Owned HTTP servers/listeners and request/server threads closed;connections explicitly closed. No global proxy/resolver/trust change.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
