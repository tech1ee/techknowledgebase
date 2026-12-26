"""Check the Programming Foundations guide's structure, links, and evidence."""
from pathlib import Path
import hashlib
import json
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
ARTICLE = ROOT / '100-foundations/programming/programming-overview.md'
ARCHIVE = ROOT / '900-system/_audits/source-history/programming-overview-2026-11-06-original.md'
MANIFEST = ROOT / '900-system/_audits/source-cache-2026-11-06/programming-overview/manifest.json'
REGISTRY = ROOT / '900-system/_audits/source-checks-2026-10-30.json'
raw = ARTICLE.read_text()
body = re.sub(r'^---\n.*?\n---\n', '', raw, count=1, flags=re.S)
assert re.search(r'^# Programming foundations:', body, re.M)
assert not any('CYRILLIC' in unicodedata.name(c, '') for c in body)
for phrase in ('shipping quote', 'counterexample', 'route through the notes', 'Further reading'):
    assert phrase.casefold() in body.casefold(), phrase
headings = re.findall(r'^## (.+)$', body, re.M)
assert 5 <= len(headings) <= 9, headings
assert '```' not in body, 'This guide should not add unneeded code fences.'

# Obsidian links resolve by stable filename, explicit title, or preserved alias.
notes = {}
for note in ROOT.rglob('*.md'):
    text = note.read_text(errors='replace')
    stem = note.stem
    notes.setdefault(stem, set()).add(note.relative_to(ROOT).as_posix())
    fm = re.match(r'^---\n(.*?)\n---', text, re.S)
    if fm:
        for key in ('title', 'aliases'):
            m = re.search(rf'^{key}:\s*(.*)$', fm.group(1), re.M)
            if m and m.group(1).strip().startswith('"'):
                value = m.group(1).strip().strip('"')
                notes.setdefault(value, set()).add(note.relative_to(ROOT).as_posix())
            if key == 'aliases':
                block = re.search(r'^aliases:\s*\n((?:\s+-.*\n)+)', fm.group(1), re.M)
                if block:
                    for alias in re.findall(r'^\s+-\s+["\']?(.*?)["\']?\s*$', block.group(1), re.M):
                        notes.setdefault(alias, set()).add(note.relative_to(ROOT).as_posix())
links = re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]', body)
for link in links:
    assert len(notes.get(link, ())) == 1, f'Broken/ambiguous wiki link {link}: {notes.get(link)}'

manifest = json.loads(MANIFEST.read_text())
registry = json.loads(REGISTRY.read_text())
receipts = {r['key']:r for r in registry['receipts']}
linked_urls = set(re.findall(r'https?://[^)\]\s]+', body))
assert len(linked_urls) == 2, linked_urls
used = [r for r in manifest['sources'] if r.get('cited') and r.get('identity_verified')]
assert {r['url'] for r in used} == linked_urls
for receipt in used:
    assert receipt['HTTP_status'] == 200
    assert hashlib.sha256((ROOT / receipt['cached_text']).read_bytes()).hexdigest() == receipt['sha256']
    assert receipt['key'] in receipts
    assert receipts[receipt['key']]['sha256'] == receipt['sha256']

assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == '369bb37112d59e3aff0ac617b413fc3b9b2e426808402dd3c8ddc47e1b6ddcb4'
preexisting = ROOT / '900-system/_audits/source-history/programming-overview-preexisting-6559ed58.md'
assert hashlib.sha256(preexisting.read_bytes()).hexdigest() == '6559ed580d93c9effa5658cfcf6c3b47b3f8e3258ffbef15184c92a10a2d5976'
result = {
    'article': ARTICLE.relative_to(ROOT).as_posix(),
    'sha256': hashlib.sha256(ARTICLE.read_bytes()).hexdigest(),
    'archived_original_sha256': hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
    'reader_facing_cyrillic': False,
    'section_count': len(headings),
    'section_titles': headings,
    'wikilinks': len(links),
    'resolved_wikilinks': len(links),
    'external_urls': len(linked_urls),
    'successful_source_receipts': len(used),
    'git_head_archive_matches': True,
    'preexisting_worktree_version_preserved': True,
    'source_registry_sha256': hashlib.sha256(REGISTRY.read_bytes()).hexdigest(),
    'rough_whitespace_words': len(body.split()),
    'code_fences': 0,
    'visuals': 'Not added: the overview uses a prose scenario and links to focused visual/technical chapters where a diagram is useful.'
}
print(json.dumps(result, indent=2))
