"""Own-thread policy/clock observations,not Linux scheduler or priority testing."""
import json
from pathlib import Path
import platform
import subprocess
import tempfile


def run():
    source=Path(__file__).with_name('scheduling_observation.c')
    compiler=subprocess.run(['cc','--version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]
    with tempfile.TemporaryDirectory(prefix='tech-scheduling-observe-') as owned:
        target=Path(owned)/'own-thread-observe'
        built=subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pthread',str(source),'-o',str(target)],capture_output=True,text=True,check=True)
        result=subprocess.run([str(target)],capture_output=True,text=True,timeout=5,check=True)
        if result.stderr:raise RuntimeError(result.stderr)
        native=json.loads(result.stdout)
    return {'compiler':compiler,'platform':platform.platform(),'build_diagnostics':built.stderr,'native':native,
            'scope':'Own POSIX scheduling attribute and clock query plus a20msrequested sleep and synthetic compute with cooperative5msthread-CPU/100mswall stop checks. No fixed timing ratio asserted,no LinuxEEVDF/RT/priorityinheritance/quota/fairness/harddeadline test.',
            'cleanup':'Owned CLI exits and temporary compiler output removed. No priority,nice,affinity,RTpolicy,cgroup,VM,sharedservice or other process changed.'}

if __name__=='__main__':print(json.dumps(run(),indent=2))
