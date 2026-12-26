#!/usr/bin/env python3
"""Verify the reviewed chapter's code excerpts, local links, and test evidence."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]
ARTICLE = ROOT / "100-foundations/programming/04-testing/testing-fundamentals.md"
LAB = ROOT / "100-foundations/programming/04-testing/testing-fundamentals-lab"
TEXT = ARTICLE.read_text()
BODY = TEXT.split("---", 2)[2]
FENCES = re.findall(r"```(\w*)\n(.*?)\n```", BODY, re.S)
KOTLIN = [code for lang, code in FENCES if lang == "kotlin"]
assert len(KOTLIN) == 5, f"expected five Kotlin snippets, got {len(KOTLIN)}"

def snippet(path: str) -> str:
    expected = (LAB / path).read_text().rstrip()
    matches = [code for code in KOTLIN if code.rstrip() == expected]
    assert len(matches) == 1, f"{path} must appear exactly once as a verbatim article example"
    return expected

snippet("src/main/kotlin/Pricing.kt")
snippet("src/test/kotlin/PricingTest.kt")
snippet("src/test/kotlin/PricingPropertiesTest.kt")
snippet("src/test/kotlin/UserGreetingTest.kt")
# One short divide example intentionally illustrates why execution coverage is not assertion quality.
assert "assertEquals(5, divide(10, 2))" in KOTLIN[0]
assert len(re.findall(r"```mermaid\n(.*?)\n```", BODY, re.S)) == 1
assert not re.search(r"[\u0400-\u04ff]", BODY), "reader-facing body should be English; retain Cyrillic alias only"

# Resolve Obsidian links by exact vault-relative target or unique note stem.
md_files = list(ROOT.rglob("*.md"))
stems: dict[str, list[Path]] = {}
for file in md_files:
    stems.setdefault(file.stem.casefold(), []).append(file)
for target in re.findall(r"\[\[([^\]]+)\]\]", BODY):
    name = target.split("|", 1)[0].split("#", 1)[0]
    exact = ROOT / (name if name.endswith(".md") else name + ".md")
    assert exact.exists() or len(stems.get(Path(name).stem.casefold(), [])) == 1, f"unresolved/ambiguous wikilink: {target}"
# Relative standard Markdown link to the companion README.
for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", BODY):
    if target.startswith(("http://", "https://", "#")):
        continue
    assert (ARTICLE.parent / target).exists(), f"unresolved relative link: {target}"

reports = sorted((ROOT / "900-system/_audits/examples-2026-11-06/testing-fundamentals-lab").glob("TEST-*.xml"))
assert len(reports) == 3, f"expected three test-class reports, got {len(reports)}"
totals = {key: 0 for key in ("tests", "failures", "errors", "skipped")}
for report in reports:
    root = ET.parse(report).getroot()
    for key in totals:
        totals[key] += int(root.attrib.get(key, "0"))
assert totals == {"tests": 8, "failures": 0, "errors": 0, "skipped": 0}, totals
assert sum(int(x) for x in re.findall(r"checkAll\(\s*(\d[\d_]*)", (LAB / "src/test/kotlin/PricingPropertiesTest.kt").read_text())) == 2_000
print({"kotlin_fences": len(KOTLIN), "verbatim_lab_files": 4, "resolved_wikilinks": len(re.findall(r"\[\[([^\]]+)\]\]", BODY)), "resolved_relative_links": len(re.findall(r"\[[^\]]+\]\((?!https?://|#)[^)]+\)", BODY)), "cyrillic_in_body": False, "mermaid": 1, **totals, "generated_property_trials": 2000})
