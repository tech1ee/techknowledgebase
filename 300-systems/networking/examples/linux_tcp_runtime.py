"""Execute the namespace lesson only in a separately owned disposable Linux VM."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import tempfile
import uuid

def run(context, image, shared_workspace):
    if not context.startswith('colima-tech-transport-'):
        raise ValueError('use an explicitly owned colima-tech-transport-* VM/context')
    shared = Path(shared_workspace).absolute()
    if not shared.is_dir() or not shared.name.startswith('tech-transport-owned-'):
        raise ValueError('use a dedicated tech-transport-owned-* directory mounted into that VM')
    docker = ['docker', '--context', context]
    name = 'tcp-lesson-' + uuid.uuid4().hex[:10]
    with tempfile.TemporaryDirectory(prefix='native-', dir=shared) as temporary:
        source = Path(__file__).parent / 'tcp-lifecycle-lab/linux_tcp_contract.py'
        shutil.copyfile(source, Path(temporary) / source.name)
        args = docker + ['run', '--rm', '--name', name, '--cap-drop', 'ALL', '--network', 'none', '--env', 'TECH_OWNED_TCP_LAB=1', '--mount', 'type=bind,src=' + temporary + ',dst=/lesson,readonly', image]
        try:
            p = subprocess.run(args, text=True, capture_output=True, timeout=180)
            if p.returncode:
                raise RuntimeError(p.stderr[-6000:] + p.stdout[-1000:])
            result = json.loads(p.stdout)
            result['resource_scope'] = 'Fresh --cap-drop ALL container with no external network on separately owned disposable Colima VM. No Docker socket,host network/PID,host proc,credentials or user-home mount.'
            result['container_cleanup'] = '--rm completed;only unique owned name is targeted on failure;temporary mounted script copy removed.'
            return result
        finally:
            subprocess.run(docker + ['rm', '--force', name], capture_output=True, text=True, timeout=30)
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--context', required=True)
    parser.add_argument('--image', required=True)
    parser.add_argument('--shared-workspace', required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.context, args.image, args.shared_workspace), indent=2))
