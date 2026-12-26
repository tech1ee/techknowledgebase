"""Compile and validate an owned native configuration; never start a VM.

Ad-hoc signs only the temporary executable with Apple's virtualization
entitlement. No keychain identity/certificate or global policy is changed.
"""
from pathlib import Path
import hashlib
import json
import platform
import subprocess
import tempfile


def execute(command):
    return subprocess.run(command, capture_output=True, text=True, timeout=60, check=True)


source = Path(__file__).with_name('virtualization_configuration.swift')
sdk = Path(execute(['xcrun', '--show-sdk-path']).stdout.strip())
header = sdk/'System/Library/Frameworks/Virtualization.framework/Headers/VZVirtualMachineConfiguration.h'
with tempfile.TemporaryDirectory(prefix='tech-vz-config-owned-') as temporary:
    root = Path(temporary)
    binary = root/'configuration-lab'
    kernel = root/'not-a-bootable-kernel'
    kernel.write_bytes(b'configuration-validation-only\n')
    build = execute(['xcrun', 'swiftc', '-parse-as-library', str(source), '-o', str(binary)])
    without_entitlement = json.loads(execute([str(binary), str(kernel), '--without-entitlement']).stdout)
    entitlement = root/'entitlements.plist'
    entitlement.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>com.apple.security.virtualization</key><true/></dict></plist>
''')
    signed = execute(['codesign', '--force', '--sign', '-', '--entitlements', str(entitlement), str(binary)])
    validated = json.loads(execute([str(binary), str(kernel)]).stdout)
    report = {'platform': platform.platform(), 'compiler': execute(['xcrun', 'swiftc', '--version']).stdout,
              'sdk': str(sdk), 'header_sha256': hashlib.sha256(header.read_bytes()).hexdigest(),
              'without_entitlement': without_entitlement, 'entitled': validated, 'build_diagnostics': build.stderr,
              'ad_hoc_sign_diagnostics': signed.stderr,
              'scope': 'Actual local framework validation, no VZVirtualMachine construction/start, guest OS or isolation/performance execution. Only own temporary executable ad-hoc signed; no signing identity/keychain/global security change.'}
report['cleanup'] = 'Owned executable, placeholder kernel, entitlement file and temporary directory removed. No guest, disk, network or VM service created; shared Colima profile untouched.'
print(json.dumps(report, indent=2))
