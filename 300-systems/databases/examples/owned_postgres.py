"""Private PostgreSQL fixtures. Never accepts an existing data directory or service."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import time


class OwnedPostgres:
    def __init__(self, extra=()):
        self.bins = {n: shutil.which(n) for n in ['initdb', 'pg_ctl', 'psql', *extra]}
        if not all(self.bins.values()): raise RuntimeError('Required PostgreSQL tools missing: ' + str(self.bins))
        self.root = Path(tempfile.mkdtemp(prefix='tech-recovery-', dir='/tmp'))
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
        self.names = set()

    def run(self, argv, **kwargs):
        return subprocess.run(argv, env=self.env, text=True, capture_output=True, timeout=40, **kwargs)

    def data(self, name): return self.root / name
    def socket(self, name): return self.root / (name + '-sock')

    def init(self, name, config=''):
        r = self.run([self.bins['initdb'], '-D', str(self.data(name)), '-A', 'trust', '--no-locale'])
        assert r.returncode == 0, r.stderr
        with (self.data(name) / 'postgresql.conf').open('a') as f: f.write('\n' + config + '\n')

    def start(self, name, options='', expect_error=False, allow_failure=False):
        self.names.add(name); self.socket(name).mkdir(mode=0o700, exist_ok=True)
        r = self.run([self.bins['pg_ctl'], '-D', str(self.data(name)), '-w', 'start',
                      '-l', str(self.root / (name + '.log')), '-o',
                      f"-k {self.socket(name)} -h '' -p 5432 {options}"])
        if expect_error: assert r.returncode != 0, 'unexpected startup success'
        elif not allow_failure: assert r.returncode == 0, r.stderr + r.stdout + (self.root / (name + '.log')).read_text()
        return r

    def stop(self, name):
        r = self.run([self.bins['pg_ctl'], '-D', str(self.data(name)), '-w', '-m', 'fast', 'stop'])
        assert r.returncode == 0, r.stderr

    def sql_args(self, name, database='postgres'):
        return [self.bins['psql'], '-XqAt', '-h', str(self.socket(name)), '-p', '5432', '-d', database,
                '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=verbose']

    def sql(self, statement, name='source', *, database='postgres', error=False):
        r = self.run(self.sql_args(name, database), input=statement)
        if error:
            assert r.returncode != 0, r.stdout
            return r.stderr
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def connection(self, name='source'):
        return ['-h', str(self.socket(name)), '-p', '5432']

    def until(self, predicate, description, seconds=15):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if predicate(): return
            time.sleep(.05)
        raise AssertionError('Timed out: ' + description)

    def __enter__(self): return self

    def __exit__(self, *_):
        failures = []
        for name in sorted(self.names, reverse=True):
            if self.run([self.bins['pg_ctl'], '-D', str(self.data(name)), 'status']).returncode == 0:
                try: self.stop(name)
                except Exception as e: failures.append(str(e))
        if failures: raise RuntimeError(f'Owned server cleanup failed; files retained at {self.root}: {failures}')
        shutil.rmtree(self.root)
