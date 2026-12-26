"""A local networking fixture; it is not an authenticated production service."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        payload = json.dumps({'identity': os.environ.get('LESSON_ID', 'fixture'),
                              'local_address': self.connection.getsockname()[0]}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    with ThreadingHTTPServer((os.environ.get('BIND_ADDRESS', '0.0.0.0'), 8080), Handler) as server:
        server.serve_forever()
