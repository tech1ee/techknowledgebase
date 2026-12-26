"""Selected evidence checks for the Android performance profiling chapter."""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REL = "200-platforms/android/10-quality/android-performance-profiling.md"
ARTICLE = ROOT / REL
ARCHIVE = ROOT / "900-system/_audits/source-history/android-performance-profiling-2026-11-06-original.md"
CACHE = ROOT / "900-system/_audits/source-cache-2026-11-06/android-performance-profiling"
DIAGRAMS = ROOT / "900-system/_audits/diagrams-2026-11-06/android-performance-profiling"
EXAMPLES = ROOT / "900-system/_audits/examples-2026-11-06/android-performance-profiling"
REGISTRY = ROOT / "900-system/_audits/source-checks-2026-10-30.json"
INVENTORY = ROOT / "900-system/_audits/english-migration-2026-10-30.json"
VERIFY = ROOT / "900-system/_audits/verification-2026-10-30.json"
AUDIT = ROOT / "900-system/_audits/android-performance-profiling-checks-2026-11-06.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


text = ARTICLE.read_text()
body = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
assert not any("CYRILLIC" in unicodedata.name(char, "") for char in body)
for term in [
    "repeatable investigation", "critical path", "TTID", "TTFD", "Perfetto",
    "Network Inspector", "Power Profiler", "StrictMode", "Baseline Profile",
    "counterexample", "retaining paths", "ANR", "heapprofd",
]:
    assert term.lower() in body.lower(), term
for stale in ["sampling overhead ~5%", "10–100x slowdown", "TTID < 500 ms", "TTFD < 1000 ms", "GC pause < 2 ms"]:
    assert stale.lower() not in body.lower(), stale

original = subprocess.run(
    ["git", "show", "HEAD:" + REL], cwd=ROOT, check=True, stdout=subprocess.PIPE
).stdout
assert ARCHIVE.read_bytes() == original

wiki = re.findall(r"\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]", body)
missing_wiki = [name for name in sorted(set(wiki)) if not list(ROOT.rglob(name + ".md"))]
assert not missing_wiki, missing_wiki
urls = set(re.findall(r"\]\(<(https?://[^>]+)>\)", body)) | set(
    re.findall(r"\]\((?!<)(https?://[^)]+)\)", body)
)

manifest_path = CACHE / "manifest.json"
manifest = json.loads(manifest_path.read_text())
assert manifest["attempt_count"] == 24
assert manifest["successful_receipts"] == 23 and manifest["failed_receipts"] == 1
cited = {source["url"]: source for source in manifest["sources"] if source["cited"]}
assert urls == set(cited), (sorted(urls - set(cited)), sorted(set(cited) - urls))
assert len(urls) == manifest["unique_cited_urls"] == manifest["cited_receipt_rows"] == 20
assert sum(source["HTTP_status"] == 200 and not source["cited"] for source in manifest["sources"]) == 3
failed = [source for source in manifest["sources"] if source["HTTP_status"] != 200]
assert len(failed) == 1 and failed[0]["HTTP_status"] == 404 and not failed[0]["cited"]
for source in cited.values():
    assert source["HTTP_status"] == 200 and source["identity_verified"] and source["readable_claim_evidence"]
    assert digest(ROOT / source["cache_raw"]) == source["sha256"]
    assert digest(ROOT / source["cached_text"]) == source["cached_text_sha256"]

registry = json.loads(REGISTRY.read_text())
receipt_by_key = {source["key"]: source for source in registry["receipts"]}
assert len(registry["receipts"]) == 4606
for source in manifest["sources"]:
    receipt = receipt_by_key[source["key"]]
    assert receipt["sha256"] == source["sha256"] and receipt["receipt_batch"] == "android-performance-profiling-2026-11-06.json"

diagrams = re.findall(r"```mermaid\n(.*?)\n```", body, re.S)
assert len(diagrams) == 2
diagram_rows = []
for index, source in enumerate(diagrams, start=1):
    source_path = DIAGRAMS / f"flow-{index}.mmd"
    html_path = DIAGRAMS / f"flow-{index}.html"
    png_path = DIAGRAMS / f"flow-{index}.png"
    assert source.strip() == source_path.read_text().strip()
    assert html.unescape(source.strip()) in html.unescape(html_path.read_text())
    assert png_path.is_file() and png_path.stat().st_size > 5000
    diagram_rows.extend({"file": str(path.relative_to(ROOT)), "sha256": digest(path)} for path in (source_path, html_path, png_path))

java_files = [EXAMPLES / "ProfilingSnippets.java", EXAMPLES / "BuildConfig.java"]
assert all(path.is_file() for path in java_files)
compile_log = EXAMPLES / "compile.log"
android_sdk = Path(os.environ.get("ANDROID_HOME", str(Path.home() / "Library/Android/sdk")))
compile_result = subprocess.run(
    ["javac", "--release", "17", "-Xlint:all", "-cp",
     str(android_sdk / "platforms/android-35/android.jar"), "-d",
     "/tmp/android-profiler-classes", *map(str, java_files)],
    cwd=ROOT, check=False, capture_output=True, text=True,
)
compile_log.write_text(
    "Command: javac --release 17 -Xlint:all -cp Android SDK API 35 android.jar -d /tmp/android-profiler-classes ProfilingSnippets.java BuildConfig.java\n"
    f"exit_code: {compile_result.returncode}\nstdout:\n{compile_result.stdout}\nstderr:\n{compile_result.stderr}"
)
assert compile_result.returncode == 0, compile_result.stderr
assert "```kotlin" in body and "StrictMode.ThreadPolicy.Builder()" in body and "Trace.beginSection(name)" in body

structural = subprocess.run(
    ["python3", str(ROOT / "900-system/_checks/audit_vault.py"), "--files", REL, "--strict"],
    cwd=ROOT, check=True, capture_output=True, text=True,
)
structural_result = json.loads(structural.stdout)
assert structural_result["issue_counts"] == {} and structural_result["issues"] == []

inventory = json.loads(INVENTORY.read_text())
inventory_row = next(row for row in inventory["files"] if row["file"] == REL)
assert inventory_row["sha256"] == digest(ARTICLE)
assert inventory_row["language_status"] == "english-editorially-reviewed" and not inventory_row["contains_cyrillic"]
assert inventory["counts"] == {
    "english-editorially-reviewed": 265,
    "contains-cyrillic-unreviewed": 561,
    "no-cyrillic-unreviewed": 25,
}
missing_inventory, mismatched_inventory = [], []
for row in inventory["files"]:
    path = ROOT / row["file"]
    if not path.is_file():
        missing_inventory.append(row["file"])
    elif digest(path) != row["sha256"]:
        mismatched_inventory.append(row["file"])
assert not missing_inventory and not mismatched_inventory, (missing_inventory, mismatched_inventory)

verification = json.loads(VERIFY.read_text())
assert len(verification["chapters"]) == 245
assert any(row["file"] == REL and row["sha256"] == digest(ARTICLE) for row in verification["chapters"])
chapter_hash_mismatches = [
    row["file"] for row in verification["chapters"]
    if not (ROOT / row["file"]).is_file() or digest(ROOT / row["file"]) != row["sha256"]
]
assert not chapter_hash_mismatches, chapter_hash_mismatches
assert verification["curated_english_inventory"]["inventory_sha256"] == digest(INVENTORY)
assert verification["source_registry_sha256"] == digest(REGISTRY)
assert verification["source_attempts_total"] == len(registry["receipts"]) == 4606
artifact_rows = verification["Android_performance_profiling_artifacts"]
artifact_mismatches = [
    row["file"] for row in artifact_rows
    if not (ROOT / row["file"]).is_file() or digest(ROOT / row["file"]) != row["sha256"]
]
assert not artifact_mismatches, artifact_mismatches

artifacts = [ARTICLE, ARCHIVE, manifest_path, REGISTRY, INVENTORY, compile_log,
             ROOT / "900-system/_checks/check_android_performance_profiling.py"]
artifacts += [DIAGRAMS / f"flow-{i}.{ext}" for i in (1, 2) for ext in ("mmd", "html", "png")]
artifacts += java_files
record = {
    "date": "2026-11-06",
    "chapter": REL,
    "chapter_sha256": digest(ARTICLE),
    "original_source": str(ARCHIVE.relative_to(ROOT)),
    "original_source_sha256": digest(ARCHIVE),
    "original_matches_git_head": True,
    "original_lines": len(original.decode("utf-8").splitlines()),
    "original_whitespace_words": len(original.decode("utf-8").split()),
    "rewritten_body_whitespace_words": len(body.split()),
    "prose_structure": "Natural paragraphs, symptom-led headings, bounded tables, two explanatory diagrams and two API examples; no fixed sentence-count or paragraph-length quota was applied.",
    "source_manifest": str(manifest_path.relative_to(ROOT)),
    "source_manifest_sha256": digest(manifest_path),
    "global_source_registry": str(REGISTRY.relative_to(ROOT)),
    "global_source_registry_sha256": digest(REGISTRY),
    "source_attempts": 24,
    "successful_attempts": 23,
    "failed_attempts": 1,
    "failed_urls_uncited": [failed[0]["url"]],
    "unique_cited_urls": len(urls),
    "cited_receipt_rows": len(urls),
    "cited_cache_hashes_verified": True,
    "successful_uncited_urls": [row["url"] for row in manifest["sources"] if row["HTTP_status"] == 200 and not row["cited"]],
    "example": str(java_files[0].relative_to(ROOT)),
    "example_sha256": digest(java_files[0]),
    "example_compile_log": str(compile_log.relative_to(ROOT)),
    "example_compile_log_sha256": digest(compile_log),
    "example_verification": "Java-equivalent Android Trace and StrictMode API fixture compiled with javac 17 against Android API 35 public SDK stubs. Article Kotlin examples were reviewed against cited APIs but not compiled; no Android runtime/device execution is claimed.",
    "diagrams": [
        {
            "source": str((DIAGRAMS / f"flow-{index}.mmd").relative_to(ROOT)),
            "source_sha256": digest(DIAGRAMS / f"flow-{index}.mmd"),
            "html": str((DIAGRAMS / f"flow-{index}.html").relative_to(ROOT)),
            "html_sha256": digest(DIAGRAMS / f"flow-{index}.html"),
            "png": str((DIAGRAMS / f"flow-{index}.png").relative_to(ROOT)),
            "png_sha256": digest(DIAGRAMS / f"flow-{index}.png"),
        }
        for index in (1, 2)
    ],
    "diagrams_rendered_and_visually_inspected": True,
    "diagram_rendering": "Mermaid 12.2 UMD rendered in isolated local headless Chrome; full-size screenshots were opened and visually inspected.",
    "strict_structural_audit": structural_result,
    "limitations": "No Android emulator/device profiling, Macrobenchmark run, production cohort analysis, or measured optimization claim. Kotlin examples were not compiler-checked; Android Studio and device capabilities vary by release and hardware.",
    "artifacts": [{"file": str(path.relative_to(ROOT)), "sha256": digest(path)} for path in artifacts],
}
AUDIT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")

print(json.dumps({
    "chapter": REL,
    "chapter_sha256": digest(ARTICLE),
    "archive_matches_git_head": True,
    "words": len(body.split()),
    "wikilinks": len(set(wiki)),
    "unresolved_wikilinks": missing_wiki,
    "cited_urls": len(urls),
    "source_attempts": 24,
    "successful_sources": 23,
    "failed_uncited_sources": 1,
    "java_sdk_compile": "passed",
    "diagrams_rendered_and_inspected": len(diagrams),
    "strict_structural_issues": 0,
    "inventory_rows": len(inventory["files"]),
    "inventory_hash_mismatches": len(mismatched_inventory),
    "chapter_records": len(verification["chapters"]),
    "chapter_index_hash_mismatches": len(chapter_hash_mismatches),
    "chapter_artifact_hash_mismatches": len(artifact_mismatches),
}, ensure_ascii=False, indent=2))
