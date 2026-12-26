"""Owned optimized C and isolated sanitizer counterexamples, no foreign process.

All expected-failure programs are instrumented children. Reports show detected
invalid accesses, not stable outcomes for undefined C behavior or all bugs.
"""
from pathlib import Path
import json
import os
import platform
import subprocess
import tempfile

source = Path(__file__).parent
compiler = subprocess.run(['xcrun', 'clang', '--version'], capture_output=True, text=True, check=True).stdout.splitlines()[0]
with tempfile.TemporaryDirectory(prefix='tech-lifetime-owned-') as temporary:
    root = Path(temporary)
    valid, invalid = root/'valid', root/'invalid'
    common = ['xcrun', 'clang', '-std=c11', '-Wall', '-Wextra']
    good_build = subprocess.run(common + ['-O2', '-Werror', '-pthread', str(source/'object_lifetime_lab.c'), '-o', str(valid)], capture_output=True, text=True, timeout=60, check=True)
    good = json.loads(subprocess.run([str(valid)], capture_output=True, text=True, timeout=10, check=True).stdout)
    bad_build = subprocess.run(common + ['-O1', '-g', '-fsanitize=address', '-fno-omit-frame-pointer', '-fno-optimize-sibling-calls', str(source/'lifetime_counterexamples.c'), '-o', str(invalid)], capture_output=True, text=True, timeout=60, check=True)
    markers = {'heap': 'heap-use-after-free', 'return': 'stack-use-after-return', 'double': 'double-free'}
    reports = {}
    for case, marker in markers.items():
        result = subprocess.run([str(invalid), case], capture_output=True, text=True, timeout=10,
                                env={**os.environ, 'ASAN_OPTIONS': 'detect_stack_use_after_return=1:detect_leaks=0:symbolize=0:abort_on_error=0'})
        if result.returncode == 0 or 'AddressSanitizer' not in result.stderr or marker not in result.stderr:
            raise AssertionError((case, result.returncode, result.stderr))
        reports[case] = {'exit_code': result.returncode, 'expected_marker': marker,
                         'stderr': result.stderr.replace(str(root), '<owned-temporary>'),
                         'scope': 'Expected instrumented invalid-access refusal, not defined-C outcome or complete memory-safety proof.'}
    report = {'platform': platform.platform(), 'compiler': compiler, 'defined_native': good,
              'valid_build_diagnostics': good_build.stderr, 'counterexample_build_diagnostics': bad_build.stderr,
              'sanitizer_counterexamples': reports,
              'scope': 'Defined C value/alias/static/thread/allocated-lifetime cases plus three isolated expected ASan failures. Placement/performance, JVM or Native optimizer behavior not measured.'}
report['cleanup'] = 'Every own child exited; valid worker joined before borrowed objects expired. Temporary executables removed, invalid children disable own core dumps. No service, global limit, VM, foreign process or user file changed.'
print(json.dumps(report, indent=2))
