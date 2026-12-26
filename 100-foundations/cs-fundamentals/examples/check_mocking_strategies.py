#!/usr/bin/env python3
"""Check that the published Kotlin labs match their article excerpts."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARTICLE = ROOT / "100-foundations/programming/04-testing/mocking-strategies.md"
LAB = ROOT / "100-foundations/programming/04-testing/mocking-strategies-lab"
STD_SOURCE = LAB / "src/test/kotlin/MockingStrategiesExamples.kt"
MOCKK_SOURCE = LAB / "src/test/kotlin/MockKStrategiesExamples.kt"

text = ARTICLE.read_text(encoding="utf-8")
blocks = re.findall(r"^```kotlin\n(.*?)^```\s*$", text, re.MULTILINE | re.DOTALL)
assert len(blocks) == 3, f"expected three Kotlin fences (stdlib, Gradle, MockK), found {len(blocks)}"
assert blocks[0].rstrip() + "\n" == STD_SOURCE.read_text(encoding="utf-8"), "standard-library module differs from the published excerpt"
assert blocks[2].rstrip() + "\n" == MOCKK_SOURCE.read_text(encoding="utf-8"), "MockK module differs from the published excerpt"
assert 'io.mockk:mockk:1.14.11' in blocks[1]
assert 'kotlinx-coroutines-test:1.11.0' in blocks[1]

body = text.split("---", 2)[2]
cyrillic = [(i + 1, line) for i, line in enumerate(body.splitlines()) if re.search(r"[\u0400-\u04ff]", line)]
assert not cyrillic, f"unexpected Cyrillic outside preserved frontmatter alias: {cyrillic[:3]}"
for phrase in ("Test doubles", "state/result-oriented", "interaction-oriented", "production-specific guarantee", "virtual time", "generic return types"):
    assert phrase.casefold() in text.casefold(), f"missing reviewed concept: {phrase}"
for obsolete in ("80% of problems", "5+ mocks", "80% проблем"):
    assert obsolete.casefold() not in text.casefold(), f"unsupported heuristic remains: {obsolete}"
assert text.count("```mermaid") == 1
# The chapter links by canonical local stem; no hidden frontmatter alias is needed.
local_stems = {path.stem for path in ROOT.rglob("*.md") if ".git" not in path.parts}
links = re.findall(r"\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]", text)
missing = sorted({link for link in links if link not in local_stems})
assert not missing, f"unresolved local wiki links: {missing}"
print("Mocking Strategies article checks passed: 3 code excerpts, 2 exact Kotlin modules, exact Gradle setup, English body, local links, and concept/qualification checks")
