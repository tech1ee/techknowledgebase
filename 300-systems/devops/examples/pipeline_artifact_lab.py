"""Artifact/evidence binding model. Evidence must arrive through a trusted channel."""
from dataclasses import dataclass
import hashlib
import io
import json
import zipfile


@dataclass(frozen=True)
class Evidence:
    source: str
    builder: str
    run: str
    digest: str
    passed: frozenset[str]


def digest(artifact: bytes) -> str:
    return hashlib.sha256(artifact).hexdigest()


def build(source: str, message: str) -> bytes:
    """Deterministic zipapp for these explicit inputs; no external dependencies."""
    payload = json.dumps({'source': source, 'message': message}, sort_keys=True)
    program = ('print(' + repr(payload) + ')\n').encode()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_STORED) as archive:
        info = zipfile.ZipInfo('__main__.py', date_time=(2020, 1, 1, 0, 0, 0))
        info.external_attr = 0o644 << 16
        archive.writestr(info, program)
    return stream.getvalue()


def gate(artifact: bytes, evidence: Evidence, *, source: str, builder: str,
         run: str, required: frozenset[str]) -> bytes:
    """Check exact binding under caller-established evidence authenticity.

    This function does not verify a signature, workflow identity, permissions,
    source checkout, dependency graph, or whether a claimed test really ran.
    """
    if not source or not builder or not run or not required:
        raise ValueError('nonempty expected identities and required checks needed')
    if (evidence.source, evidence.builder, evidence.run) != (source, builder, run):
        raise ValueError('evidence identity mismatch')
    if evidence.digest != digest(artifact):
        raise ValueError('artifact digest mismatch')
    if not required <= evidence.passed:
        raise ValueError('required successful checks missing')
    return artifact
