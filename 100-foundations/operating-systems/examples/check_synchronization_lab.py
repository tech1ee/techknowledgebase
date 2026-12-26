"""Compile/run owned pthread queue/publication fixtures;optional ThreadSanitizer."""
import argparse
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import tempfile


def execute(command):
    child=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
    try:output,errors=child.communicate(timeout=12)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid,signal.SIGKILL);child.communicate(timeout=3);raise
    if child.returncode!=0 or errors:raise RuntimeError(f'owned fixture failed:{child.returncode}:{errors}')
    return json.loads(output)


def run(tsan=False):
    source=Path(__file__).with_name('synchronization_queue_lab.c')
    compiler=subprocess.run(['cc','--version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]
    with tempfile.TemporaryDirectory(prefix='tech-sync-pthread-') as owned:
        target=Path(owned)/'queue-publication';base=['cc','-std=c11','-Wall','-Wextra','-Werror','-pthread',str(source)]
        built=subprocess.run([*base,'-O2','-o',str(target)],capture_output=True,text=True,check=True)
        result={'compiler':compiler,'platform':platform.platform(),'build_diagnostics':built.stderr,'native':execute([str(target)])}
        if tsan:
            instrumented=Path(owned)/'queue-publication-tsan'
            built=subprocess.run([*base,'-O1','-g','-fsanitize=thread','-fno-omit-frame-pointer','-o',str(instrumented)],capture_output=True,text=True,check=True)
            result['ThreadSanitizer']={'build_diagnostics':built.stderr,'execution':execute([str(instrumented)]),'scope':'Instrumented repeat of same cases;no extra case count or proof of all schedules/deadlock freedom.'}
    result['cleanup']='All successful-path workers joined before queue destruction;owned compiled binaries/output removed. Timeout targets only newly created process group. No service/VM/global setting/foreign process touched.'
    result['scope']='Controlled native pthread queue/predicate/close/drain/FIFO/publication cases. Cooperative close;queue workers explicitly disable forced cancellation. No timedwait/cancellation/robustmutex/PI/semaphore or full C11 model execution proof.'
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--tsan',action='store_true');args=parser.parse_args();print(json.dumps(run(args.tsan),indent=2))
