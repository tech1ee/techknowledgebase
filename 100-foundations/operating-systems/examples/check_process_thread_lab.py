"""Compile/run only the owned bounded POSIX C fixture;requires a C11 compiler."""
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import tempfile


def run():
    source=Path(__file__).with_name('process_thread_lab.c')
    compiler=subprocess.run(['cc','--version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]
    with tempfile.TemporaryDirectory(prefix='tech-process-thread-') as owned:
        executable=Path(owned)/'process-thread-lab';missing=Path(owned)/'nonexistent-executable'
        built=subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pthread',str(source),'-o',str(executable)],capture_output=True,text=True,check=True)
        child=subprocess.Popen([str(executable),str(missing)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
        try:
            stdout,stderr=child.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            # Only the session/process group we just created;never a shared PID.
            os.killpg(child.pid,signal.SIGKILL);child.communicate(timeout=3)
            raise
        if child.returncode!=0:raise RuntimeError(f'owned C fixture failed:{child.returncode}:{stderr}')
        evidence=json.loads(stdout)
        if stderr:raise RuntimeError(stderr)
    return {'compiler':compiler,'platform':platform.platform(),'build_diagnostics':built.stderr,'native':evidence,
            'cleanup':'All successful-path C children reaped,pthread workers joined,descriptors closed;owned compiled executable and directory removed. No other process/service/VM touched.',
            'scope':'Native POSIX C11/macOS execution,not Linux clone/page-table tracing,hardware COW measurement,Windows execution or a runtime concurrency benchmark.'}

if __name__=='__main__':print(json.dumps(run(),indent=2))
