"""Local unauthenticated probe fixture; never expose as a production service."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json
import os
import socket
import signal

READY = True
LIVE = True


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, value):
        body = json.dumps(value).encode()
        self.send_response(code);self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)

    def do_GET(self):
        if self.path == '/readyz':self.reply(200 if READY else 503, {'ready':READY})
        elif self.path == '/livez':self.reply(200 if LIVE else 503, {'live':LIVE})
        elif self.path == '/identity':
            self.reply(200,{'pod':socket.gethostname(),'uid':os.getuid(),'version':os.environ.get('VERSION'),'env':os.environ.get('MESSAGE'),'file':Path('/config/message').read_text().strip()})
        else:self.reply(404,{'error':'missing route'})

    def do_POST(self):
        global READY,LIVE
        self.close_connection=True
        if self.path=='/control/not-ready':READY=False
        elif self.path=='/control/ready':READY=True
        elif self.path=='/control/not-live':LIVE=False
        else:self.reply(404,{'error':'missing route'});return
        self.reply(200,{'ready':READY,'live':LIVE})

    def log_message(self, message, *args):print(message % args,flush=True)


def terminate(signum, frame):
    print('handled SIGTERM',flush=True)
    raise SystemExit(0)


if __name__=='__main__':
    signal.signal(signal.SIGTERM,terminate)
    server=HTTPServer(('0.0.0.0',8000),Handler)
    try:server.serve_forever()
    finally:server.server_close()
