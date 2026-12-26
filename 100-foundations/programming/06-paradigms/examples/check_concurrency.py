#!/usr/bin/env python3
"""Structural and verbatim-example checks for concurrency fundamentals."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]
ARTICLE = ROOT / "100-foundations/programming/06-paradigms/concurrency-fundamentals.md"
LAB = ROOT / "100-foundations/programming/06-paradigms/concurrency-lab"
body = ARTICLE.read_text().split("---", 2)[2]
fences = re.findall(r"~~~([A-Za-z0-9_-]+)\n(.*?)\n~~~", body, re.S)
kotlin = [code.rstrip() for language, code in fences if language == "kotlin"]
assert len(kotlin) == 4, f"expected four Kotlin fences, got {len(kotlin)}"
for code in kotlin:
    match = re.match(r"// (src/(?:main|test)/kotlin/[^\n]+)\n", code)
    assert match, f"Kotlin block lacks a lab path: {code[:80]!r}"
    expected = (LAB / match.group(1)).read_text().rstrip()
    assert code == expected, f"article code differs from lab file {match.group(1)}"

md_files = list(ROOT.rglob("*.md"))
stems: dict[str, list[Path]] = {}
for file in md_files:
    stems.setdefault(file.stem.casefold(), []).append(file)
wikilinks = re.findall(r"\[\[([^\]]+)\]\]", body)
for target in wikilinks:
    name = target.split("|", 1)[0].split("#", 1)[0]
    exact = ROOT / (name if name.endswith(".md") else name + ".md")
    assert exact.exists() or len(stems.get(Path(name).stem.casefold(), [])) == 1, f"unresolved/ambiguous wikilink: {target}"
relative = []
for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", body):
    if target.startswith(("http://", "https://", "#")):
        continue
    assert (ARTICLE.parent / target).exists(), f"unresolved relative link: {target}"
    relative.append(target)
assert not re.search(r"[\u0400-\u04ff]", body), "reader-facing body should be English; Russian title is kept in aliases"
assert len(re.findall(r"~~~mermaid\n(.*?)\n~~~", body, re.S)) == 1

reports = sorted((ROOT / "900-system/_audits/examples-2026-11-06/concurrency-lab").glob("TEST-*.xml"))
assert len(reports) == 2, f"expected two test-class reports, got {len(reports)}"
totals = {key: 0 for key in ("tests", "failures", "errors", "skipped")}
for report in reports:
    suite = ET.parse(report).getroot()
    for key in totals:
        totals[key] += int(suite.attrib.get(key, "0"))
assert totals == {"tests": 5, "failures": 0, "errors": 0, "skipped": 0}, totals
print({"kotlin_fences": 4, "verbatim_lab_files": 4, "resolved_wikilinks": len(wikilinks),
       "resolved_relative_links": len(relative), "cyrillic_in_body": False, "mermaid": 1, **totals})
