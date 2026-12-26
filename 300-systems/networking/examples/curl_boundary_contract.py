"""Actual curl status/body behavior against an owned loopback server."""
import json
import subprocess
from network_boundary_contract import server

def run():
    with server() as service:
        url = 'http://127.0.0.1:' + str(service.server_port)
        command = ['curl', '--noproxy', '*', '--connect-timeout', '2', '--max-time', '5', '--silent', '--show-error', '--fail-with-body']
        success = subprocess.run(command + [url + '/ok'], capture_output=True, text=True, timeout=10)
        assert success.returncode == 0 and json.loads(success.stdout)['ok']
        missing = subprocess.run(command + [url + '/missing'], capture_output=True, text=True, timeout=10)
        assert missing.returncode == 22 and missing.stdout == 'not found'
        return {'checks': 2, 'passed': ['curl receives actual HTTP success', 'fail-with-body returns22 while retaining HTTP404 response body'], 'curl': subprocess.check_output(['curl', '--version'], text=True).splitlines()[0], 'scope': 'Owned private HTTP server;explicit no-proxy override. No external endpoint,DNS,TLS or packet-path diagnosis.', 'cleanup': 'Owned server,connections and request threads closed.'}
if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
