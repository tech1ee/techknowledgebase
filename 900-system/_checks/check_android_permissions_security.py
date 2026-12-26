#!/usr/bin/env python3
"""Reproducible structural, source-receipt, and example checks for the chapter."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAPTER = Path("200-platforms/android/10-quality/android-permissions-security.md")
ARCHIVE = Path("900-system/_audits/source-history/android-permissions-security-2026-11-06-original.md")
MANIFEST = Path("900-system/_audits/source-cache-2026-11-06/android-permissions-security/manifest.json")
REGISTRY = Path("900-system/_audits/source-checks-2026-10-30.json")
INVENTORY = Path("900-system/_audits/english-migration-2026-10-30.json")
EXAMPLE = Path("900-system/_audits/examples-2026-11-06/android-permissions-security/KeystoreGcmExample.java")
SDK = Path(os.environ.get("ANDROID_HOME", str(Path.home() / "Library/Android/sdk"))) / "platforms/android-35/android.jar"


def sha(path: Path) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main() -> None:
    text = (ROOT / CHAPTER).read_text(encoding="utf-8")
    body = text.split("---", 2)[-1]
    assert not re.search(r"[\u0400-\u04ff]", body), "reader-facing chapter still contains Cyrillic"
    assert len(text.split()) >= 4_500, "rewrite lost substantial explanatory depth"
    for phrase in (
        "Permission groups are not an app contract",
        "A false rationale result can mean",
        "no subsequent release is planned",
        "Hardware backing is not guaranteed",
        "Background location approval moved to a Settings flow",
        "Bound values are safe from being parsed as SQL syntax",
        "A successful callback tells the app",
    ):
        assert phrase in text, f"missing reviewed distinction: {phrase}"

    original = subprocess.check_output(["git", "show", f"HEAD:{CHAPTER.as_posix()}"], cwd=ROOT)
    assert (ROOT / ARCHIVE).read_bytes() == original, "source-history archive differs from Git HEAD"

    manifest = json.loads((ROOT / MANIFEST).read_text())
    urls = set(re.findall(r"https?://[^)\]]+", text))
    assert manifest["attempt_count"] == manifest["successful_receipts"] == 30
    assert manifest["failed_receipts"] == 0
    assert manifest["unique_cited_urls"] == len(urls) == 28
    assert manifest["cited_receipt_rows"] == 28
    cited = {source["url"] for source in manifest["sources"] if source["cited"]}
    assert cited == urls, f"citation/receipt mismatch: article-only={urls-cited}; receipt-only={cited-urls}"
    for source in manifest["sources"]:
        assert source["HTTP_status"] == 200 and source["readable_claim_evidence"]
        assert sha(Path(source["cache_raw"])) == source["sha256"], source["key"]
        assert sha(Path(source["cached_text"])) == source["cached_text_sha256"], source["key"]

    registry = json.loads((ROOT / REGISTRY).read_text())
    registry_rows = [row for row in registry["receipts"] if row.get("receipt_batch") == "android-permissions-security-2026-11-06.json"]
    assert len(registry_rows) == 30
    assert {row["key"] for row in registry_rows} == {row["key"] for row in manifest["sources"]}

    inventory = json.loads((ROOT / INVENTORY).read_text())
    inv_row = next(row for row in inventory["files"] if row["file"] == CHAPTER.as_posix())
    assert inv_row["sha256"] == sha(CHAPTER)
    assert inv_row["language_status"] == "english-editorially-reviewed" and not inv_row["contains_cyrillic"]
    assert inventory["counts"] == {
        "english-editorially-reviewed": 266,
        "contains-cyrillic-unreviewed": 560,
        "no-cyrillic-unreviewed": 25,
    }
    assert len(inventory["files"]) == 851
    for row in inventory["files"]:
        assert (ROOT / row["file"]).is_file(), f"missing inventory path: {row['file']}"
        assert sha(Path(row["file"])) == row["sha256"], f"stale inventory hash: {row['file']}"

    verification_path = Path("900-system/_audits/verification-2026-10-30.json")
    verification = json.loads((ROOT / verification_path).read_text())
    assert len(verification["chapters"]) == 246
    chapter_entry = next(row for row in verification["chapters"] if row["file"] == CHAPTER.as_posix())
    assert chapter_entry["sha256"] == sha(CHAPTER)
    for row in verification["chapters"]:
        assert sha(Path(row["file"])) == row["sha256"], f"stale chapter hash: {row['file']}"
    assert verification["curated_english_inventory"]["inventory_sha256"] == sha(INVENTORY)
    assert verification["source_registry_sha256"] == sha(REGISTRY)
    for row in verification["Android_permissions_security_artifacts"]:
        assert sha(Path(row["file"])) == row["sha256"], f"stale chapter evidence hash: {row['file']}"

    fences = re.findall(r"```mermaid\n(.*?)\n```", text, re.S)
    assert len(fences) == 2
    diagram_root = Path("900-system/_audits/diagrams-2026-11-06/android-permissions-security")
    for index, fence in enumerate(fences, 1):
        name = f"flow-{index}"
        assert (ROOT / diagram_root / f"{name}.mmd").read_text() == fence + "\n"
        assert b"\x89PNG\r\n\x1a\n" == (ROOT / diagram_root / f"{name}.png").read_bytes()[:8]
        assert "mermaid@12.2.0" not in (ROOT / diagram_root / f"{name}.html").read_text()

    expected_java = re.search(r"```java\n(.*?)\n```", text, re.S).group(1) + "\n"
    assert (ROOT / EXAMPLE).read_text() == expected_java
    assert SDK.is_file(), f"Android SDK API 35 stubs not found: {SDK}"
    result = subprocess.run(
        ["javac", "--release", "17", "-Xlint:all", "-Werror", "-cp", str(SDK), "-d", "/tmp/android-permissions-security-classes", str(ROOT / EXAMPLE)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr

    structural = subprocess.run(
        ["python3", "900-system/_checks/audit_vault.py", "--files", CHAPTER.as_posix(), "--strict"],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert structural.returncode == 0, structural.stdout + structural.stderr
    report = json.loads(structural.stdout)
    assert report["issue_counts"] == {}
    print(json.dumps({
        "chapter_sha256": sha(CHAPTER),
        "original_sha256": sha(ARCHIVE),
        "word_count": len(text.split()),
        "cyrillic": False,
        "source_attempts": 30,
        "cited_unique_urls": len(urls),
        "uncited_successful_receipts": manifest["successful_uncited_urls"],
        "diagrams": 2,
        "java_api_fixture": "compiled with javac 17 against Android API 35 public stubs; no runtime/device execution",
        "structural_issue_counts": report["issue_counts"],
        "inventory_hashes_verified": len(inventory["files"]),
        "chapter_index_hashes_verified": len(verification["chapters"]),
        "chapter_evidence_hashes_verified": len(verification["Android_permissions_security_artifacts"]),
    }, indent=2))


if __name__ == "__main__":
    main()
