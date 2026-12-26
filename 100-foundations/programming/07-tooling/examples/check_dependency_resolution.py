#!/usr/bin/env python3
"""Check the dependency-resolution article's excerpts, diagrams and local links."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
ARTICLE = ROOT / "100-foundations/programming/07-tooling/dependency-resolution.md"
LAB = ROOT / "100-foundations/programming/07-tooling/dependency-resolution-lab"
body = ARTICLE.read_text(encoding="utf-8").split("---", 2)[2]
fences = re.findall(r"```([A-Za-z0-9_-]+)\n(.*?)\n```", body, re.S)
by_language = {}
for language, code in fences:
    by_language.setdefault(language, []).append(code.rstrip())
assert by_language["gradle-kotlin"] == [(LAB / "build.gradle.kts").read_text(encoding="utf-8").rstrip()]
assert len(re.findall(r"```mermaid\n", body)) == 2
mermaid = re.findall(r"```mermaid\n(.*?)\n```", body, re.S)
diagram_dir = ROOT / "900-system/_audits/diagrams-2026-11-06/dependency-resolution"
assert mermaid == [(diagram_dir / f"dep-{index}.mmd").read_text(encoding="utf-8").rstrip() for index in (1, 2)]
assert all((diagram_dir / f"dep-{index}.png").is_file() for index in (1, 2))
md_files = list(ROOT.rglob("*.md"))
stems = {}
for file in md_files:
    stems.setdefault(file.stem.casefold(), []).append(file)
wikilinks = re.findall(r"\[\[([^\]]+)\]\]", body)
for target in wikilinks:
    name = target.split("|", 1)[0].split("#", 1)[0]
    exact = ROOT / (name if name.endswith(".md") else name + ".md")
    assert exact.exists() or len(stems.get(Path(name).stem.casefold(), [])) == 1, target
relative = []
for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", body):
    if target.startswith(("http://", "https://", "#")):
        continue
    assert (ARTICLE.parent / target).exists(), target
    relative.append(target)
assert not re.search(r"[\u0400-\u04ff]", body)
assert "dependencyInsight" in body and "write-locks" in body
print({"gradle_kotlin_excerpt": 1, "wikilinks": len(wikilinks), "relative_links": len(relative),
       "mermaid": len(mermaid), "cyrillic_in_reader_facing_body": False})
