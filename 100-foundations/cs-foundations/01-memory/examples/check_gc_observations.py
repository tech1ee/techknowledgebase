"""Bounded owned Java/Python runs, no services or global GC settings."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

source = Path(__file__).parent

def run(command, timeout=15):
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=True)

with tempfile.TemporaryDirectory(prefix='tech-gc-owned-') as temporary:
    output = Path(temporary)
    build = run(['javac', '-Xlint:all', '-d', str(output), str(source/'GCReachabilityCheck.java')], 60)
    flags = ['-Xint', '-Xms16m', '-Xmx32m', '-XX:+UseSerialGC', '-XX:-DisableExplicitGC']
    java = json.loads(run(['java', *flags, '-cp', str(output), 'GCReachabilityCheck']).stdout)
    python = json.loads(run([sys.executable, str(source/'python_gc_observation.py')]).stdout)
    report = {'JVM_version': run(['java', '-version']).stderr,
              'compiler': run(['javac', '-version']).stdout.strip(),
              'JVM_flags': flags, 'JVM': java, 'CPython': python,
              'build_diagnostics': build.stderr,
              'scope': 'Actual explicit SerialGC Java and own conventional CPython observations, not JDK27 execution, KotlinNative CMS, collector benchmarks or guaranteed processing deadlines.'}
report['cleanup'] = 'Both own child runtimes exited and temporary class files removed. JVM flags and CPython GC changes apply only to own processes; Python setting restored before exit. No shared service/VM/global GC setting or foreign heap touched.'
print(json.dumps(report, indent=2))
