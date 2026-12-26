#!/usr/bin/env python3
"""Strict excerpt, language, Mermaid and local-link checks for the build chapter."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
ARTICLE = ROOT / "100-foundations/programming/07-tooling/build-systems-theory.md"
LAB = ROOT / "100-foundations/programming/07-tooling/build-systems-lab"
README = LAB / "README.txt"
body = ARTICLE.read_text().split("---", 2)[2]
fences = re.findall(r"```([A-Za-z0-9_-]+)\n(.*?)\n```", body, re.S)
by_language = {}
for language, code in fences:
    by_language.setdefault(language, []).append(code.rstrip())
assert by_language["make"] == [(LAB / "Makefile").read_text().rstrip()]
assert by_language["kotlin"] == [(LAB / "build.gradle.kts").read_text().rstrip()]
readme = README.read_text()
assert "https://docs.gradle.org/9.0.0/userguide/compatibility.html" in readme
assert "https://services.gradle.org/distributions/gradle-9.0.0-bin.zip.sha256" in readme
wrapper = (LAB / "gradle/wrapper/gradle-wrapper.properties").read_text()
checksum = (ROOT / "900-system/_audits/source-cache-2026-11-06/build-systems-theory/gradle-9.0.0-wrapper-sha256.txt").read_text().split()[0]
assert f"distributionSha256Sum={checksum}" in wrapper
assert len(re.findall(r"```mermaid\n", body)) == 2
assert "flowchart LR" in body
mermaid = re.findall(r"```mermaid\n(.*?)\n```", body, re.S)
diagram_dir = ROOT / "900-system/_audits/diagrams-2026-11-06/build-systems-theory"
assert mermaid == [(diagram_dir / "build-1.mmd").read_text().rstrip(),
                   (diagram_dir / "build-2.mmd").read_text().rstrip()]
assert all((diagram_dir / f"build-{index}.png").is_file() for index in (1, 2))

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
print({"make_fences": len(by_language["make"]), "gradle_fences": len(by_language["kotlin"]),
       "wikilinks": len(wikilinks), "relative_links": len(relative), "mermaid": 2,
       "cyrillic_in_reader_facing_body": False})
