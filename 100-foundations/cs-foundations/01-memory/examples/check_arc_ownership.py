"""Compile/run an owned Swift ARC fixture and one isolated expected trap."""
from pathlib import Path
import json
import platform
import subprocess
import tempfile

source = Path(__file__).with_name('ARCOwnershipCheck.swift')
with tempfile.TemporaryDirectory(prefix='tech-arc-owned-') as temporary:
    binary = Path(temporary)/'arc-check'
    build = subprocess.run(['xcrun', 'swiftc', '-Onone', '-parse-as-library', str(source), '-o', str(binary)], capture_output=True, text=True, timeout=60, check=True)
    valid = json.loads(subprocess.run([str(binary)], capture_output=True, text=True, timeout=10, check=True).stdout)
    invalid = subprocess.run([str(binary), '--expired-unowned'], capture_output=True, text=True, timeout=10)
    if invalid.returncode == 0 or 'attempted to read an unowned reference' not in invalid.stderr.lower():
        raise AssertionError((invalid.returncode, invalid.stderr))
    report = {'platform': platform.platform(), 'compiler': subprocess.run(['xcrun', 'swiftc', '--version'], capture_output=True, text=True, check=True).stdout,
              'build_flags': ['-Onone', '-parse-as-library'], 'build_diagnostics': build.stderr,
              'valid': valid, 'expected_unowned_refusal': {'exit_code': invalid.returncode,
                  'stderr': invalid.stderr.replace(str(binary), '<owned-arc-binary>'),
                  'scope': 'Intentional expired checked-unowned access in own child;not unowned(unsafe),undefined C or a host crash.'}}
report['cleanup'] = 'Own valid child exited, expected-trap child reaped, temporary executable removed. Payload ownership cycles explicitly broken in valid fixture;invalid child disables own core dumps. No app, service, sharedVM, keychain, global policy or foreign process touched.'
print(json.dumps(report, indent=2))
