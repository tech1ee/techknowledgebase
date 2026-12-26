"""Owned local compiler acceptance/rejection and runtime borrowing observations.

No dependency download, cargo build script, unsafe Rust, service, foreign
process or compiler configuration mutation. Uses explicit installed toolchain.
"""
from pathlib import Path
import json
import platform
import subprocess
import tempfile

source = Path(__file__).parent
rustc = subprocess.run(['rustup', 'which', '--toolchain', 'stable-aarch64-apple-darwin', 'rustc'], capture_output=True, text=True, timeout=15, check=True).stdout.strip()

def call(command, timeout=60):
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout)

with tempfile.TemporaryDirectory(prefix='tech-ownership-owned-') as temporary:
    output = Path(temporary)
    binary = output/'rust-check'
    build = call([rustc, '--edition=2024', '-D', 'warnings', str(source/'ownership_accept.rs'), '-o', str(binary)])
    build.check_returncode()
    valid = call([str(binary)], 10); valid.check_returncode()
    accepted = json.loads(valid.stdout)
    conflict = call([str(binary), '--refcell-conflict'], 10)
    if conflict.returncode == 0 or 'already borrowed' not in conflict.stderr:
        raise AssertionError(('expected RefCell borrowing panic', conflict.returncode, conflict.stderr))
    expected = {'moved': ('E0382', 'moved'), 'alias': ('E0499', 'mutable'), 'escape': ('E0515', 'local'),
                'rc_send': ('E0277', 'Rc'), 'arc_refcell': ('E0277', 'RefCell'), 'thread_borrow': ('E0597', 'owner')}
    rejected = {}
    for name, (code, marker) in expected.items():
        result = call([rustc, '--edition=2024', '--error-format=json', '--emit=metadata', str(source/'ownership-rejections'/(name+'.rs')), '--out-dir', str(output)])
        diagnostics = [json.loads(line) for line in result.stderr.splitlines() if line.startswith('{')]
        errors = [item for item in diagnostics if item.get('level') == 'error' and item.get('code') and item['code']['code'] == code]
        if result.returncode == 0 or not errors or not any(marker.lower() in item.get('rendered', '').lower() for item in errors):
            raise AssertionError((name, result.returncode, result.stderr))
        rejected[name] = {'expected_code': code, 'exit_code': result.returncode, 'diagnostics': errors}
    swift_binary = output/'swift-check'
    swift_build = call(['xcrun', 'swiftc', '-swift-version', '6', '-Onone', '-parse-as-library', str(source/'NoncopyableOwnership.swift'), '-o', str(swift_binary)])
    swift_build.check_returncode()
    swift_run = call([str(swift_binary)], 10); swift_run.check_returncode()
    swift_reject = call(['xcrun', 'swiftc', '-swift-version', '6', '-Onone', '-parse-as-library', str(source/'ownership-rejections/consumed.swift'), '-o', str(output/'not-produced')])
    if swift_reject.returncode == 0 or 'used after consume' not in swift_reject.stderr.lower():
        raise AssertionError(('Swift consumed-value rejection', swift_reject.returncode, swift_reject.stderr))
    isolation = call(['xcrun', 'swiftc', '-swift-version', '6', '-Onone', '-parse-as-library', str(source/'ownership-rejections/actor_isolation.swift'), '-o', str(output/'not-produced-isolation')])
    if isolation.returncode == 0 or 'actor-isolated property' not in isolation.stderr.lower() or 'mutated' not in isolation.stderr.lower():
        raise AssertionError(('Swift actor-isolation rejection', isolation.returncode, isolation.stderr))
    report = {'platform': platform.platform(), 'rustc': call([rustc, '--version']).stdout.strip(),
              'Rust_edition': '2024', 'Rust_build_diagnostics': build.stderr, 'Rust_accepted': accepted,
              'Rust_expected_rejections': rejected,
              'RefCell_expected_panic': {'exit_code': conflict.returncode, 'stderr': conflict.stderr},
              'swiftc': call(['xcrun', 'swiftc', '--version']).stdout, 'Swift_build_diagnostics': swift_build.stderr,
              'Swift_accepted': json.loads(swift_run.stdout),
              'Swift_expected_rejection': {'exit_code': swift_reject.returncode, 'stderr': swift_reject.stderr},
              'Swift_actor_isolation_rejection': {'exit_code': isolation.returncode, 'stderr': isolation.stderr},
              'Swift_language_mode': '6',
              'scope': 'Local concrete borrow/move/Send/Sync/lifetime contracts plus dynamic RefCell and Swift noncopyable consuming behavior; not a language implementation proof, unsafe/FFI safety audit, race detector, leak/deadlock freedom or performance benchmark.'}
report['cleanup'] = 'All own compiler/runtime children exited; scoped and Arc workers joined, temporary binaries/metadata removed. One tiny deliberately forgotten in-process allocation persists until owned Rust child exit; no forgotten external resource. No cargo downloads, package install, shared service/VM or global settings changed.'
print(json.dumps(report, indent=2))
