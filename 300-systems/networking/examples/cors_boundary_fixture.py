"""Two private loopback origins for actual browser CORS observations."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from contextlib import contextmanager

@contextmanager
def origins():
    state = {'simple_effects': 0, 'json_effects': 0, 'preflights': 0}
    lock = threading.Lock()

    class API(BaseHTTPRequestHandler):

        def log_message(self, *args):
            pass

        def reply(self, status, body=b'', allow=False):
            self.send_response(status)
            self.send_header('Content-Length', str(len(body)))
            if allow:
                self.send_header('Access-Control-Allow-Origin', page_origin)
                self.send_header('Vary', 'Origin')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == '/state':
                with lock:
                    body = json.dumps(state).encode()
                self.reply(200, body)
            else:
                self.reply(200, b'{"allowed":true}', allow=self.path == '/allowed')

        def do_OPTIONS(self):
            with lock:
                state['preflights'] += 1
            self.reply(204)

        def do_POST(self):
            self.rfile.read(int(self.headers.get('Content-Length', '0')))
            with lock:
                state['json_effects' if self.path == '/json' else 'simple_effects'] += 1
            self.reply(200, b'applied')
    api = ThreadingHTTPServer(('127.0.0.1', 0), API)
    api.daemon_threads = False
    api_origin = 'http://127.0.0.1:' + str(api.server_port)

    class Page(BaseHTTPRequestHandler):

        def log_message(self, *args):
            pass

        def do_GET(self):
            content = ('<!doctype html><meta charset="utf-8"><title>CORS boundary lesson</title><h1>Private CORS boundary fixture</h1><p>Only fake in-memory counters are changed.</p><script>window.apiOrigin=' + json.dumps(api_origin) + '</script>').encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
    page = ThreadingHTTPServer(('127.0.0.1', 0), Page)
    page.daemon_threads = False
    page_origin = 'http://127.0.0.1:' + str(page.server_port)
    threads = [threading.Thread(target=s.serve_forever, daemon=True) for s in [api, page]]
    for thread in threads:
        thread.start()
    try:
        yield {'page_origin': page_origin, 'api_origin': api_origin, 'state': state, 'lock': lock}
    finally:
        for s in [api, page]:
            s.shutdown()
            s.server_close()
        for thread in threads:
            thread.join(5)
            assert not thread.is_alive()
if __name__ == '__main__':
    with origins() as x:
        print(json.dumps({k: v for k, v in x.items() if k.endswith('origin')}), flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
