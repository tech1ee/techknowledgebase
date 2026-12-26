#!/usr/bin/env python3
"""Check the error-handling chapter's exact runnable excerpts and local links."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]
ARTICLE = ROOT / "100-foundations/programming/05-error-handling/error-handling.md"
LAB = ROOT / "100-foundations/programming/05-error-handling/error-handling-lab"
BODY = ARTICLE.read_text().split("---", 2)[2]
FENCES = re.findall(r"~~~(\w*)\n(.*?)\n~~~", BODY, re.S)
KOTLIN = [code for lang, code in FENCES if lang == "kotlin"]
assert len(KOTLIN) == 5, f"expected five Kotlin fences, got {len(KOTLIN)}"

for rel in [
    "src/main/kotlin/IoBoundary.kt",
    "src/main/kotlin/Outcome.kt",
    "src/main/kotlin/Registration.kt",
    "src/test/kotlin/RegistrationTest.kt",
    "src/test/kotlin/IoBoundaryTest.kt",
]:
    expected = (LAB / rel).read_text().rstrip()
    matches = [code.rstrip() for code in KOTLIN if code.rstrip() == expected]
    assert len(matches) == 1, f"{rel} is not present exactly once verbatim in the chapter"

md_files = list(ROOT.rglob("*.md"))
stems: dict[str, list[Path]] = {}
for file in md_files:
    stems.setdefault(file.stem.casefold(), []).append(file)
wikilinks = re.findall(r"\[\[([^\]]+)\]\]", BODY)
for target in wikilinks:
    name = target.split("|", 1)[0].split("#", 1)[0]
    exact = ROOT / (name if name.endswith(".md") else name + ".md")
    assert exact.exists() or len(stems.get(Path(name).stem.casefold(), [])) == 1, f"unresolved/ambiguous wikilink: {target}"

relative_links = []
for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", BODY):
    if target.startswith(("http://", "https://", "#")):
        continue
    assert (ARTICLE.parent / target).exists(), f"unresolved relative link: {target}"
    relative_links.append(target)

assert not re.search(r"[\u0400-\u04ff]", BODY), "reader-facing body should be English; retain source title as alias"
assert len(re.findall(r"~~~mermaid\n(.*?)\n~~~", BODY, re.S)) == 1

reports = sorted((ROOT / "900-system/_audits/examples-2026-11-06/error-handling-lab").glob("TEST-*.xml"))
assert len(reports) == 2, f"expected two test-class reports, got {len(reports)}"
totals = {key: 0 for key in ("tests", "failures", "errors", "skipped")}
for report in reports:
    suite = ET.parse(report).getroot()
    for key in totals:
        totals[key] += int(suite.attrib.get(key, "0"))
assert totals == {"tests": 7, "failures": 0, "errors": 0, "skipped": 0}, totals

print({
    "kotlin_fences": len(KOTLIN),
    "verbatim_lab_files": 5,
    "resolved_wikilinks": len(wikilinks),
    "resolved_relative_links": len(relative_links),
    "cyrillic_in_body": False,
    "mermaid": 1,
    **totals,
})
