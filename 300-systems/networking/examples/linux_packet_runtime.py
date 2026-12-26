"""Execute packet analysis only in an explicitly owned disposable Linux VM."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import tempfile
import uuid


def run(context, image, shared_workspace, capture_output):
    if not context.startswith('colima-tech-packet-'):
        raise ValueError('use an explicitly owned colima-tech-packet-* context')
    shared = Path(shared_workspace).absolute()
    if not shared.is_dir() or not shared.name.startswith('tech-packet-owned-'):
        raise ValueError('use its dedicated tech-packet-owned-* mounted workspace')
    destination = Path(capture_output).absolute()
    if destination.exists():
        raise ValueError('capture destination must be new; never replace existing evidence')
    docker = ['docker', '--context', context]
    name = 'packet-lesson-' + uuid.uuid4().hex[:10]
    with tempfile.TemporaryDirectory(prefix='native-', dir=shared) as temporary:
        folder = Path(temporary)
        source = Path(__file__).parent / 'packet-analysis-lab/linux_packet_contract.py'
        shutil.copyfile(source, folder / source.name)
        results = folder / 'results'
        results.mkdir()
        args = docker + ['run', '--rm', '--name', name, '--cap-drop', 'ALL', '--cap-add', 'NET_ADMIN', '--cap-add', 'NET_RAW', '--network', 'none', '--env', 'TECH_OWNED_PACKET_LAB=1', '--mount', 'type=bind,src=' + temporary + ',dst=/lesson,readonly', '--mount', 'type=bind,src=' + str(results) + ',dst=/results', image]
        try:
            process = subprocess.run(args, text=True, capture_output=True, timeout=240)
            if process.returncode:
                raise RuntimeError(process.stderr[-7000:] + process.stdout[-1000:])
            result = json.loads(process.stdout)
            expected = {'plain.pcap', 'truncated.pcap', 'omitted.pcap', 'plain.pcapng', 'tls.pcap'}
            if {p.name for p in results.iterdir()} != expected:
                raise RuntimeError('unexpected exported files')
            destination.mkdir()
            for filename in sorted(expected):
                shutil.copyfile(results / filename, destination / filename)
            result['container_cleanup'] = '--rm completed;unique owned name is also targeted in finally;temporary mounted script/results directory removed'
            result['capture_export'] = str(destination)
            return result
        finally:
            subprocess.run(docker + ['rm', '--force', name], capture_output=True, text=True, timeout=30)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--context', required=True)
    parser.add_argument('--image', required=True)
    parser.add_argument('--shared-workspace', required=True)
    parser.add_argument('--capture-output', required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.context, args.image, args.shared_workspace, args.capture_output), indent=2))
