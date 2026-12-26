"""Own loopback target -> blackbox exporter -> Prometheus observation contract.

Use explicit verified tool paths. All listeners/storage/processes belong to this
invocation. No host exporter, public target, Alertmanager or external account.
Requires PyYAML to inspect the declared rule fixture's expected outcomes.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from string import Template
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener
import argparse
import json
import shutil
import socket
import signal
import platform
import subprocess
import tempfile
import threading
import time
import yaml

SOURCE = Path(__file__).with_name('network-observability-lab')
HTTP = build_opener(ProxyHandler({}))


def request(url):
    try:
        with HTTP.open(url, timeout=3) as response:
            return response.status, response.read()
    except HTTPError as error:
        with error:
            return error.code, error.read()


def json_request(url):
    status, body = request(url)
    if status != 200:
        raise RuntimeError('owned endpoint status ' + str(status))
    return json.loads(body)


def available_port():
    # A later bind collision is a startup failure; never kill the occupant.
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


def until(function, description, seconds=15):
    deadline = time.monotonic() + seconds
    latest = None
    while time.monotonic() < deadline:
        try:
            latest = function()
            if latest:
                return latest
        except (OSError, URLError, ValueError):
            pass
        time.sleep(.1)
    raise AssertionError('timed out waiting for ' + description + '; last=' + repr(latest))


class OwnedProcess:
    def __init__(self, args, directory, logname):
        self.path = directory / logname
        self.log = self.path.open('wb')
        self.process = subprocess.Popen(args, cwd=directory, stdout=self.log, stderr=subprocess.STDOUT)
        self.paused = False

    def pause(self):
        self.process.send_signal(signal.SIGSTOP)
        self.paused = True

    def resume(self):
        if self.paused and self.process.poll() is None:
            self.process.send_signal(signal.SIGCONT)
        self.paused = False

    def owns_listener(self, address):
        if self.process.poll() is not None:
            raise RuntimeError('owned listener failed: ' + self.path.read_text()[-2000:])
        port = address.rsplit(':', 1)[1]
        result = subprocess.run(['lsof', '-nP', '-a', '-p', str(self.process.pid), '-iTCP:' + port, '-sTCP:LISTEN', '-Fn'], text=True, capture_output=True, timeout=5)
        return result.returncode == 0 and ('n' + address) in result.stdout.splitlines()

    def stop(self):
        self.resume()
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=8)
        self.log.close()


class Target(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def do_GET(self):
        with self.server.lesson_lock:
            status = self.server.lesson_status
            self.server.lesson_requests.append({'path': self.path, 'status': status})
        body = b'OWNED-OBSERVATION-LESSON\n'
        self.send_response(status)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def run(prometheus, promtool, blackbox):
    if not hasattr(signal, 'SIGSTOP') or shutil.which('lsof') is None:
        raise RuntimeError('use POSIX with lsof for owned listener verification')
    tools = {name: str(Path(path).resolve()) for name, path in [('prometheus', prometheus), ('promtool', promtool), ('blackbox', blackbox)]}
    if not all(Path(path).is_file() for path in tools.values()):
        raise ValueError('supply explicit verified binary paths')
    checks = []
    observations = {}
    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)
    versions = {}
    for name, path in tools.items():
        result = subprocess.run([path, '--version'], text=True, capture_output=True, timeout=15)
        result.check_returncode()
        versions[name] = (result.stdout + result.stderr).strip()
    processes = []
    with tempfile.TemporaryDirectory(prefix='tech-netobs-run-') as directory:
        root = Path(directory)
        for filename in ['blackbox.yml', 'recording.rules.yml', 'rules.tests.yml']:
            shutil.copyfile(SOURCE / filename, root / filename)
        fixture = yaml.safe_load((root / 'rules.tests.yml').read_text())
        rule_cases = sum(len(test.get('promql_expr_test', [])) + len(test.get('alert_rule_test', [])) for test in fixture['tests'])
        validation = {}
        for name, args in [('rules', ['check', 'rules', 'recording.rules.yml']), ('query_and_alert_cases', ['test', 'rules', 'rules.tests.yml'])]:
            result = subprocess.run([tools['promtool'], *args], cwd=root, text=True, capture_output=True, timeout=30)
            validation[name] = {'exit': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}
            if result.returncode:
                raise RuntimeError(result.stdout + result.stderr)
        target = ThreadingHTTPServer(('127.0.0.1', 0), Target)
        target.daemon_threads = True
        target.lesson_lock = threading.Lock()
        target.lesson_status = 503
        target.lesson_requests = []
        target_thread = threading.Thread(target=target.serve_forever)
        target_thread.start()
        try:
            exporter_address = '127.0.0.1:' + str(available_port())
            prometheus_address = '127.0.0.1:' + str(available_port())
            target_url = 'http://127.0.0.1:' + str(target.server_port) + '/health'
            rendered = Template((SOURCE / 'prometheus.yml.tmpl').read_text()).substitute(
                RULES_FILE_JSON=json.dumps(str(root / 'recording.rules.yml')),
                TARGET_URL_JSON=json.dumps(target_url), BLACKBOX_ADDRESS_JSON=json.dumps(exporter_address))
            (root / 'prometheus.yml').write_text(rendered)
            result = subprocess.run([tools['promtool'], 'check', 'config', 'prometheus.yml'], cwd=root, text=True, capture_output=True, timeout=30)
            validation['configuration'] = {'exit': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}
            if result.returncode:
                raise RuntimeError(result.stdout + result.stderr)
            def start_exporter(logname):
                process = OwnedProcess([tools['blackbox'], '--config.file=' + str(root / 'blackbox.yml'), '--web.listen-address=' + exporter_address], root, logname)
                processes.append(process)
                until(lambda: process.owns_listener(exporter_address) and request('http://' + exporter_address + '/metrics')[0] == 200, 'owned exporter readiness')
                return process
            exporter = start_exporter('exporter-first.log')
            prom = OwnedProcess([tools['prometheus'], '--config.file=' + str(root / 'prometheus.yml'), '--storage.tsdb.path=' + str(root / 'data'), '--storage.tsdb.retention.time=1h', '--web.listen-address=' + prometheus_address, '--log.level=warn'], root, 'prometheus.log')
            processes.append(prom)
            until(lambda: prom.owns_listener(prometheus_address) and request('http://' + prometheus_address + '/-/ready')[0] == 200, 'owned Prometheus readiness')
            def query(expression):
                if prom.process.poll() is not None:
                    raise RuntimeError('owned Prometheus stopped')
                data = json_request('http://' + prometheus_address + '/api/v1/query?' + urlencode({'query': expression}))
                if data['status'] != 'success':
                    raise RuntimeError(str(data))
                return data['data']['result']
            def snapshot():
                expressions = {
                    'probe_scrape_up': 'up{job="owned-probe"}',
                    'exporter_self_scrape_up': 'up{job="owned-exporter"}',
                    'probe_success': 'probe_success{job="owned-probe"}',
                    'probe_http_status': 'probe_http_status_code{job="owned-probe"}'}
                row = {}
                timestamps = {}
                for name, expression in expressions.items():
                    samples = query(expression)
                    if len(samples) > 1:
                        raise ValueError('expected one controlled series')
                    row[name] = float(samples[0]['value'][1]) if samples else None
                    timestamps[name] = samples[0]['value'][0] if samples else None
                row['query_evaluation_timestamps'] = timestamps
                return row
            check('owned target itself returns HTTP503', request(target_url)[0] == 503)
            first = until(lambda: (row if (row := snapshot())['probe_scrape_up'] == 1 and row['probe_success'] == 0 and row['probe_http_status'] == 503 and row['exporter_self_scrape_up'] == 1 else None), 'failed target with healthy telemetry')
            observations['target_unhealthy'] = first
            check('exporter self-scrape succeeds while target fails', first['exporter_self_scrape_up'] == 1)
            check('probe scrape up is one despite target failure', first['probe_scrape_up'] == 1)
            check('probe success separately reports target failure', first['probe_success'] == 0)
            check('probe HTTP metric identifies the target503', first['probe_http_status'] == 503)
            with target.lesson_lock:
                target.lesson_status = 200
            check('owned target now directly returns HTTP200', request(target_url)[0] == 200)
            healthy = until(lambda: (row if (row := snapshot())['probe_scrape_up'] == 1 and row['probe_success'] == 1 and row['probe_http_status'] == 200 else None), 'healthy target observation')
            observations['target_healthy'] = healthy
            check('target recovery is visible as probe success', healthy['probe_success'] == 1 and healthy['probe_http_status'] == 200)
            # Pause preserves this owned listening port throughout the outage.
            exporter.pause()
            unavailable = until(lambda: (row if (row := snapshot())['probe_scrape_up'] == 0 and row['probe_success'] is None else None), 'unavailable probe scrape and stale prior probe series')
            observations['exporter_unavailable'] = unavailable
            check('paused exporter causes probe scrape up zero', unavailable['probe_scrape_up'] == 0)
            check('missing probe-success is absent rather than a measured zero', unavailable['probe_success'] is None)
            check('target remains healthy while monitoring path is unavailable', request(target_url)[0] == 200)
            exporter.resume()
            restored = until(lambda: (row if (row := snapshot())['probe_scrape_up'] == 1 and row['probe_success'] == 1 else None), 'restored monitoring path')
            observations['exporter_restored'] = restored
            check('exporter resume restores independent healthy probe evidence', restored['probe_scrape_up'] == 1 and restored['probe_success'] == 1)
            observations['prometheus_build'] = json_request('http://' + prometheus_address + '/api/v1/status/buildinfo')['data']
            observations['config'] = rendered
            observations['query_time_scope'] = 'Each instant query records its evaluation timestamp;these are not raw scrape timestamps. Queries are sequential,not an atomic snapshot. Use timestamp(metric) when asking about sample age.'
        finally:
            for process in reversed(processes):
                process.stop()
            target.shutdown()
            target.server_close()
            target_thread.join(timeout=5)
            if target_thread.is_alive():
                raise RuntimeError('owned target thread did not stop')
        with target.lesson_lock:
            observations['owned_target_requests'] = list(target.lesson_requests)
        record = {'live_checks': len(checks), 'live_passed': checks,
                  'promtool_expected_outcomes': rule_cases, 'validations': validation,
                  'versions': versions, 'python': platform.python_version(), 'PyYAML': yaml.__version__, 'observations': observations,
                  'scope': 'Real owned loopback target,blackbox exporter and Prometheus scrape/query pipeline. Synthetic virtual-time PromQL/alert fixtures test declared expected outcomes separately. No host node exporter,private network inventory,external target,Alertmanager,Grafana/Collector/backend delivery,notification or production SLO/performance claim.',
                  'cleanup': 'Owned listener PIDs verified with lsof;exporter paused/resumed while retaining its port. Only owned child processes resumed/terminated/waited;target server/thread closed;private TSDB/config/log directory removed by context manager. No foreign process stopped or config changed.'}
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--prometheus', required=True)
    parser.add_argument('--promtool', required=True)
    parser.add_argument('--blackbox', required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.prometheus, args.promtool, args.blackbox), indent=2))
