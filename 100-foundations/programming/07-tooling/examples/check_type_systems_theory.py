"""Structural and citation checks for the type-systems orientation chapter."""
from pathlib import Path
import hashlib
import json
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[4]
ARTICLE = ROOT / "100-foundations/programming/07-tooling/type-systems-theory.md"
MANIFEST = ROOT / "900-system/_audits/source-cache-2026-11-06/type-systems-theory/manifest.json"
BODY = ARTICLE.read_text()
body = re.sub(r"^---\n.*?\n---\n", "", BODY, count=1, flags=re.S)
assert not any("CYRILLIC" in unicodedata.name(ch, "") for ch in body), "Reader-facing body still contains Cyrillic"

fences = re.findall(r"```([^\n]*)\n(.*?)\n```", body, re.S)
examples = [code for lang, code in fences if lang != "mermaid"]
assert len(examples) == 2, f"Expected two compact code examples, got {len(examples)}"
assert examples[0].strip() == (ROOT / "100-foundations/cs-foundations/04-type-systems/examples/type-rejections/domain_id.kt").read_text().strip()
assert 'assert add("a", "b") == "ab"' in examples[1]
runtime_source = (ROOT / "100-foundations/cs-foundations/04-type-systems/examples/type_runtime.py").read_text()
assert "def add(left: int, right: int) -> int:" in runtime_source
assert 'add("a", "b")' in runtime_source and 'add("5", 3)' in runtime_source

# Every relative Markdown target must resolve from the article's stable path.
relative = re.findall(r"\[[^\]]+\]\((?!https?://)([^)#]+)(?:#[^)]*)?\)", body)
resolved = []
for target in relative:
    path = (ARTICLE.parent / target).resolve()
    assert path.is_file(), f"Broken local link: {target} -> {path}"
    resolved.append(target)
assert len(resolved) == 4, resolved

# Resolve every Obsidian note name to one stable Markdown path.
wiki = re.findall(r"\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]", body)
all_notes = {}
for note in ROOT.rglob("*.md"):
    all_notes.setdefault(note.stem, []).append(note)
for target in wiki:
    matches = all_notes.get(target, [])
    assert len(matches) == 1, f"Obsidian link is missing or ambiguous: {target} -> {matches}"

# Every linked external URL must have a successful locally retrieved source receipt.
manifest = json.loads(MANIFEST.read_text())
receipts = {r["url"].split("#", 1)[0] for r in manifest["attempts"] if r.get("http_status") == 200}
urls = re.findall(r"\[[^\]]+\]\((https?://[^)]+)\)", body)
missing = sorted({u.split("#", 1)[0] for u in urls} - receipts)
assert not missing, f"External links without a successful receipt: {missing}"
assert len(urls) >= 10
assert body.count("```mermaid") == 1
print(json.dumps({
    "chapter": str(ARTICLE.relative_to(ROOT)),
    "sha256": hashlib.sha256(ARTICLE.read_bytes()).hexdigest(),
    "reader_facing_cyrillic": False,
    "code_fences": len(fences),
    "executable_example_fences": len(examples),
    "relative_markdown_links": len(resolved),
    "resolved_wikilinks": len(wiki),
    "external_links": len(urls),
    "unique_external_urls": len(set(urls)),
    "all_external_links_have_http_200_receipts": True,
    "wikilinks": len(re.findall(r"\[\[[^]]+\]\]", body)),
    "mermaid_diagrams": body.count("```mermaid"),
    "rough_prose_words": len(re.findall(r"\b[\w’'-]+\b", re.sub(r"```.*?```", "", body, flags=re.S))),
}, indent=2))
