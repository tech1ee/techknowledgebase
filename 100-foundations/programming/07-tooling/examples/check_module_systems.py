#!/usr/bin/env python3
"""Verify executable excerpts, diagrams, language and local links for module systems."""
from pathlib import Path
import re
import json

ROOT = Path(__file__).resolve().parents[4]
ARTICLE = ROOT / "100-foundations/programming/07-tooling/module-systems.md"
LAB = ROOT / "100-foundations/programming/07-tooling/module-systems-lab"
body = ARTICLE.read_text(encoding="utf-8").split("---", 2)[2]
fences = re.findall(r"```([A-Za-z0-9_-]+)\n(.*?)\n```", body, re.S)
by_language = {}
for language, code in fences:
    by_language.setdefault(language, []).append(code.rstrip())
assert (LAB / "gradle-modules/network/build.gradle.kts").read_text(encoding="utf-8").rstrip() in by_language["kotlin"]
assert (LAB / "gradle-modules/network/src/main/kotlin/sample/network/UserClient.kt").read_text(encoding="utf-8").rstrip() in by_language["kotlin"]
assert (LAB / "jpms/src/org.example.core/module-info.java").read_text(encoding="utf-8").rstrip() in by_language["java"]
mermaid = re.findall(r"```mermaid\n(.*?)\n```", body, re.S)
diagram_dir = ROOT / "900-system/_audits/diagrams-2026-11-06/module-systems"
assert len(mermaid) == 3
for i, source in enumerate(mermaid, 1):
    assert source.rstrip() == (diagram_dir / f"module-{i}.mmd").read_text(encoding="utf-8").rstrip()
    assert (diagram_dir / f"module-{i}.png").is_file()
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
external = {target for target in re.findall(r"\[[^\]]+\]\((https?[^)]+)\)", body)}
manifest = json.loads((ROOT / "900-system/_audits/source-cache-2026-11-06/module-systems/manifest.json").read_text(encoding="utf-8"))
attempted = {row["url"] for row in manifest["attempts_list"]}
assert external <= attempted
assert len(external) == 15
assert "Gradle project" in body and "JPMS" in body and "source set" in body
assert "not protection for secrets" in body
prose = re.sub(r"```.*?```", " ", body, flags=re.S)
prose = "\n".join(line for line in prose.splitlines() if not line.lstrip().startswith(("#", "|", "- ", "1. ", "2. ", "3. ", "4. ", "5. ", "6. ", "7. ", ">")))
prose = re.sub(r"\[[^\]]+\]\([^)]+\)", " ", prose)
prose = re.sub(r"\[\[([^\]]+)\]\]", lambda m: m.group(1).split("|")[0].split("#")[0], prose)
print({"kotlin_fences_matching_lab": 2, "java_module_descriptor_matching_lab": 1,
       "wikilinks": len(wikilinks), "relative_links": len(relative), "mermaid": len(mermaid), "external_links_with_receipts": len(external),
       "cyrillic_in_reader_facing_body": False, "rough_reader_prose_words": len(prose.split())})
