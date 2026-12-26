#!/usr/bin/env python3
"""Structural, local-link, and verbatim-example checks for the FP chapter."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]
ARTICLE = ROOT / "100-foundations/programming/06-paradigms/functional-programming.md"
LAB = ROOT / "100-foundations/programming/06-paradigms/functional-programming-lab"
body = ARTICLE.read_text().split("---", 2)[2]
fences = re.findall(r"```([A-Za-z0-9_-]+)\n(.*?)\n```", body, re.S)
kotlin = [code.rstrip() for language, code in fences if language == "kotlin"]
expected_files = [
    "PureTransforms.kt",
    "Maybe.kt",
    "FunctionComposition.kt",
    "SequencePipeline.kt",
    "CollectionPipeline.kt",
    "Registration.kt",
    "ScopeFunctions.kt",
    "InlineFunctions.kt",
]
assert len(kotlin) == len(expected_files), (len(kotlin), len(expected_files))
for code, filename in zip(kotlin, expected_files, strict=True):
    expected = (LAB / "src/main/kotlin/functional" / filename).read_text().rstrip()
    assert code == expected, f"article code differs from lab file {filename}"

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
assert not re.search(r"[\u0400-\u04ff]", body), "reader-facing body should be English; Russian title is retained in aliases"
mermaid = re.findall(r"```mermaid\n(.*?)\n```", body, re.S)
assert len(mermaid) == 1, f"expected one Mermaid diagram, got {len(mermaid)}"
assert "flowchart LR" in mermaid[0]

reports = sorted((ROOT / "900-system/_audits/examples-2026-11-06/functional-programming-lab").glob("TEST-*.xml"))
if reports:
    totals = {key: 0 for key in ("tests", "failures", "errors", "skipped")}
    for report in reports:
        suite = ET.parse(report).getroot()
        for key in totals:
            totals[key] += int(suite.attrib.get(key, "0"))
    assert totals == {"tests": 16, "failures": 0, "errors": 0, "skipped": 0}, totals
print({"kotlin_fences": len(kotlin), "verbatim_lab_files": len(expected_files),
       "resolved_wikilinks": len(wikilinks), "resolved_relative_links": len(relative),
       "cyrillic_in_body": False, "mermaid": len(mermaid), **(totals if reports else {})})
