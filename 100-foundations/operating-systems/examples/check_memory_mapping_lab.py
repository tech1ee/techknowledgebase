"""Compile/run a bounded owned mapping fixture;POSIX/macOS/Linux C11 compiler."""
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import tempfile


def run():
    source=Path(__file__).with_name('memory_mapping_lab.c')
    compiler=subprocess.run(['cc','--version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]
    with tempfile.TemporaryDirectory(prefix='tech-memory-mapping-') as owned:
        executable=Path(owned)/'memory-mapping-lab';backing=Path(owned)/'owned-data.bin'
        built=subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror',str(source),'-o',str(executable)],capture_output=True,text=True,check=True)
        child=subprocess.Popen([str(executable),str(backing)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
        try:stdout,stderr=child.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid,signal.SIGKILL);child.communicate(timeout=3);raise
        if child.returncode!=0 or stderr:raise RuntimeError(f'owned mapping fixture failed:{child.returncode}:{stderr}')
        native=json.loads(stdout)
        if backing.read_bytes()[0]!=ord('A'):raise AssertionError('retained file-interface byte differs')
    return {'compiler':compiler,'platform':platform.platform(),'build_diagnostics':built.stderr,'native':native,
            'runner_check':'Backing file first byte is A after the C process exits;one separate guard,not added to C assertion count.',
            'cleanup':'Owned protection child reaped;all successful-path mappings and descriptors closed;temporary executable/backing directory removed. Child core limit and signal dispositions changed only in owned fault child.',
            'scope':'Native mapping/alias/private-write/protection behavior;self fault-counter deltas observed,not attributed to exact pages. No pressure/OOM/swap experiment,global tuning,physical-frame lookup,TLB/performance trace or crash-durability certification.'}

if __name__=='__main__':print(json.dumps(run(),indent=2))
