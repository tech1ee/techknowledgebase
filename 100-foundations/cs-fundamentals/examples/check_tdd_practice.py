#!/usr/bin/env python3
"""Check that the TDD chapter's executable snippets match its local lab."""
from __future__ import annotations

import hashlib
import json
import re
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = ROOT / "100-foundations/programming/04-testing/tdd-practice.md"
LAB = ROOT / "100-foundations/programming/04-testing/tdd-practice-lab"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    raw = CHAPTER.read_bytes()
    text = raw.decode("utf-8")
    match = re.match(r"(?s)^---\n(.*?)\n---\n(.*)$", text)
    if not match:
        raise SystemExit("missing YAML frontmatter")
    frontmatter, body = match.groups()
    snippets = re.findall(r"```kotlin\n(.*?)\n```", body, flags=re.S)
    expected_paths = [
        "src/test/kotlin/StackTest.kt",
        "build.gradle.kts",
        "src/main/kotlin/Stack.kt",
        "src/test/kotlin/StackTest.kt",
        "src/main/kotlin/Discount.kt",
        "src/test/kotlin/DiscountPropertiesTest.kt",
    ]
    assert len(snippets) == len(expected_paths) == 6, (
        f"expected 6 Kotlin fences, found {len(snippets)}"
    )
    for index, (snippet, rel) in enumerate(zip(snippets, expected_paths, strict=True)):
        actual = (LAB / rel).read_text().rstrip("\n")
        if index == 0:  # The first fence is an excerpt from the full test module.
            assert textwrap.indent(snippet, "    ") in actual, (
                f"Kotlin fence {index} is not an exact excerpt of {rel}"
            )
        else:
            assert snippet == actual, f"Kotlin fence {index} differs from {rel}"
    assert "import kotlin.test.assertTrue" in snippets[-1]
    assert "assertTrue(discounted in 0L..price)" in snippets[-1]
    assert "assertTrue(" in snippets[-1] and "largerPercentage" in snippets[-1]
    assert "gradle-9.0.0-bin.zip" in (LAB / "gradle/wrapper/gradle-wrapper.properties").read_text()
    assert "JVM from 17 through 24" in (LAB / "README.txt").read_text()
    assert "https://docs.gradle.org/9.0.0/userguide/compatibility.html" in body
    gradle_docs = (ROOT / "900-system/_audits/source-cache-2026-11-06/tdd-practice/gradle-compatibility.html").read_text()
    assert "JVM version between 17 and 24 is required to execute Gradle" in gradle_docs
    wrapper_props = (LAB / "gradle/wrapper/gradle-wrapper.properties").read_text()
    checksum = re.search(r"(?m)^distributionSha256Sum=([a-f0-9]{64})$", wrapper_props)
    assert checksum, "Gradle distribution checksum is not pinned"
    official_checksum = (ROOT / "900-system/_audits/source-cache-2026-11-06/tdd-practice/gradle-9.0.0-bin.zip.sha256").read_text().split()[0]
    assert checksum.group(1) == official_checksum, "wrapper checksum does not match the official distribution digest"

    # Russian remains only as a legacy discoverability alias, never in reader-facing prose.
    assert re.search(r"[\u0400-\u04ff]", frontmatter)
    assert not re.search(r"[\u0400-\u04ff]", body), "Cyrillic remains in chapter body"
    targets = set(re.findall(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]+)?\]\]", text))
    for target in targets:
        matches = list(ROOT.rglob(target + ".md"))
        assert len(matches) == 1, (
            f"wiki target {target!r} resolves to {len(matches)} files"
        )
    assert (LAB / "README.txt").is_file()

    red = ROOT / "900-system/_audits/examples-2026-11-06/tdd-practice-red-stage"
    xml = (red / "TEST-StackTest.xml").read_text()
    assert 'tests="1"' in xml and 'failures="1"' in xml and 'errors="0"' in xml
    assert "Expected value to be true." in xml
    assert "fun isEmpty(): Boolean = false" in (red / "src/main/kotlin/Stack.kt").read_text()

    result = {
        "chapter": str(CHAPTER.relative_to(ROOT)),
        "chapter_sha256": sha256(raw),
        "kotlin_fences": len(snippets),
        "matched_lab_files": expected_paths,
        "body_cyrillic": False,
        "legacy_cyrillic_alias_preserved": True,
        "resolved_wikilinks": len(targets),
        "red_stage": {"tests": 1, "failures": 1, "errors": 0, "assertion": "Expected value to be true."},
        "lab_files_sha256": {rel: sha256((LAB / rel).read_bytes()) for rel in expected_paths},
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
