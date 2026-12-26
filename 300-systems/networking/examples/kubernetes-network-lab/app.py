"""Unauthenticated loopback-cluster fixture; never a production service."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os

READY = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def reply(self, status, value):
        payload = json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == '/readyz':
            self.reply(200 if READY else 503, {'ready': READY})
        else:
            self.reply(200, {'pod': os.environ['POD_NAME'], 'uid': os.environ['POD_UID']})

    def do_POST(self):
        global READY
        self.rfile.read(int(self.headers.get('Content-Length', '0')))
        READY = self.path != '/not-ready'
        self.reply(200, {'ready': READY})

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    with ThreadingHTTPServer(('0.0.0.0', 8000), Handler) as server:
        server.serve_forever()
