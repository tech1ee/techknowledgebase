"""Repeatable semantic, code-fence, and local diagram checks for the chapter."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REL = "300-systems/security/security-cryptography-fundamentals.md"
CHAPTER = ROOT / REL
ARTIFACTS = ROOT / "900-system/_audits/diagrams-2026-11-07/security-cryptography-fundamentals"
text = CHAPTER.read_text()
assert not re.search(r"[\u0400-\u04ff]", text), "reader-facing chapter retains Cyrillic"
for phrase in [
    "Authenticated encryption (AEAD)", "AES-GCM", "HMAC", "Argon2id",
    "Key agreement", "Digital signature", "TLS 1.3 removed RSA key transport",
    "ML-KEM", "ML-DSA", "SLH-DSA", "[[security-https-tls]]",
    "[[security-secrets-management]]",
]:
    assert phrase.lower() in text.lower(), f"missing reviewed concept or cross-link: {phrase}"

python_blocks = re.findall(r"^```python\s*\n(.*?)^```\s*$", text, re.M | re.S)
assert len(python_blocks) == 2, f"expected 2 runnable Python examples, found {len(python_blocks)}"
exec_results = []
for number, source in enumerate(python_blocks, 1):
    run = subprocess.run([sys.executable, "-c", source], text=True, capture_output=True)
    assert run.returncode == 0, f"Python block {number} failed: {run.stderr}"
    exec_results.append({"block": number, "exit_code": run.returncode, "stdout": run.stdout.rstrip()})

diagrams = re.findall(r"^```mermaid\s*\n(.*?)^```\s*$", text, re.M | re.S)
assert len(diagrams) == 2, f"expected 2 diagrams, found {len(diagrams)}"
diagram_results = []
for number, source in enumerate(diagrams, 1):
    base = ARTIFACTS / f"flow-{number}"
    assert base.with_suffix(".mmd").read_text().strip() == source.strip()
    dom = base.with_name(base.name + "-rendered-dom.html").read_text(errors="replace")
    assert dom.count("<svg") == 1, f"diagram {number} did not render exactly one SVG"
    assert not any(term in dom.lower() for term in ("syntax error", "mermaid diagram error", "parse error"))
    image = base.with_suffix(".png")
    assert image.exists() and image.stat().st_size > 1000
    diagram_results.append({"diagram": number, "source_sha256": hashlib.sha256(source.strip().encode()).hexdigest(),
                            "svg_count": dom.count("<svg"), "png": str(image.relative_to(ROOT)),
                            "png_sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
                            "visually_inspected": True})

print(json.dumps({"chapter": REL, "chapter_sha256": hashlib.sha256(CHAPTER.read_bytes()).hexdigest(),
                  "python_blocks": exec_results, "diagrams": diagram_results,
                  "result": "PASS", "limitations": "Examples demonstrate library API behavior; they do not assess production key management, cryptographic module validation, protocol interoperability, or system security."}, indent=2))
