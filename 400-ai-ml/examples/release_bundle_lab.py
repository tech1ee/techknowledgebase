"""Bind evaluation evidence to exact local artifacts. No deployment is performed."""
import hashlib
import json
from pathlib import Path
import tempfile


def fingerprint(manifest):
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_bundle(root, manifest):
    root = Path(root).resolve()
    entries = manifest.get('artifacts')
    if not isinstance(entries, list) or not entries:
        raise ValueError('nonempty artifact manifest required')
    seen = set()
    for item in entries:
        path = (root / item['path']).resolve()
        if not path.is_relative_to(root) or path in seen or not path.is_file():
            raise ValueError('artifact missing, duplicated, or outside bundle')
        seen.add(path)
        if file_hash(path) != item['sha256']:
            raise ValueError('artifact content changed')


def release_gate(root, manifest, evaluation):
    verify_bundle(root, manifest)
    if evaluation.get('manifest_sha256') != fingerprint(manifest):
        raise ValueError('evaluation belongs to a different release')
    if evaluation.get('checks_passed') is not True:
        raise ValueError('required checks did not pass')
    violations = evaluation.get('mandatory_violations')
    if type(violations) is not int or violations != 0:
        raise ValueError('mandatory violation count missing or nonzero')
    # A real policy also evaluates task-specific quality and uncertainty.
    return 'eligible_for_review'


def fixture(root):
    root = Path(root)
    (root / 'prompt.txt').write_text('Use the applicable policy and identify missing facts.\n')
    (root / 'policy.json').write_text('{"revision": 8, "opened_days": 7}\n')
    manifest = {'release': 'fixture-v1', 'model': 'fixture-model', 'artifacts': [
        {'path': name, 'sha256': file_hash(root / name)} for name in ('prompt.txt', 'policy.json')
    ]}
    evaluation = {'manifest_sha256': fingerprint(manifest), 'checks_passed': True, 'mandatory_violations': 0}
    return manifest, evaluation


def main():
    with tempfile.TemporaryDirectory() as directory:
        manifest, evaluation = fixture(directory)
        print('unchanged bundle:', release_gate(directory, manifest, evaluation))
        (Path(directory) / 'prompt.txt').write_text('A different prompt.\n')
        try:
            release_gate(directory, manifest, evaluation)
        except ValueError as error:
            print('changed bundle:', error)


if __name__ == '__main__':
    main()
