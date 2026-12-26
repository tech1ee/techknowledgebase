"""Single-threaded local teaching service, not a production HTTP server."""
import json
import os
from pathlib import Path
import signal
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

START = time.monotonic()
DATA = Path('/data/count')


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, value):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/healthz':
            ready = time.monotonic() - START >= float(os.environ.get('READY_AFTER_SECONDS', '0'))
            healthy = ready and not Path('/tmp/fail-health').exists()
            self.reply(200 if healthy else 503, {'healthy': healthy})
        elif self.path == '/identity':
            self.reply(200, {'uid': os.getuid(), 'pid': os.getpid()})
        elif self.path == '/count':
            self.reply(200, {'count': int(DATA.read_text()) if DATA.exists() else 0})
        else:
            self.reply(404, {'error': 'missing route'})

    def do_POST(self):
        # No request body is accepted; the response closes this toy connection.
        self.close_connection = True
        if self.path != '/increment':
            self.reply(404, {'error': 'missing route'}); return
        value = (int(DATA.read_text()) if DATA.exists() else 0) + 1
        DATA.write_text(str(value))
        self.reply(200, {'count': value})

    def log_message(self, message, *args):
        print(message % args, flush=True)


def terminate(signum, frame):
    print('received SIGTERM', flush=True)
    raise SystemExit(0)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, terminate)
    server = HTTPServer(('0.0.0.0', 8000), Handler)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        print('closed listener', flush=True)
