"""Check the Programming map's language, navigation targets, and topic count."""
from pathlib import Path
import hashlib
import json
import re
import unicodedata
ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / '900-system/_MOCs/programming-moc.md'
text = FILE.read_text()
body = re.sub(r'^---\n.*?\n---\n', '', text, count=1, flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(c, '') for c in body)
sections = re.split(r'^## 0[1-7] — ', body, flags=re.M)[1:]
assert len(sections) == 7, len(sections)
main_links = []
for section in sections:
    before_table = section.split('\n## ', 1)[0].split('\n## Concepts that connect the groups', 1)[0]
    main_links.extend(re.findall(r'^- \[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]', before_table, flags=re.M))
assert len(main_links) == 29, len(main_links)
assert len(set(main_links)) == 29, 'Duplicate topic note in main group lists'
notes = {}
for note in ROOT.rglob('*.md'):
    notes.setdefault(note.stem, []).append(note)
all_links = re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]', body)
for target in all_links:
    matches = notes.get(target, [])
    assert len(matches) == 1, f'Broken or ambiguous Obsidian link: {target}: {matches}'
print(json.dumps({'file':str(FILE.relative_to(ROOT)), 'sha256':hashlib.sha256(FILE.read_bytes()).hexdigest(),
 'reader_facing_cyrillic':False,'group_count':len(sections),'main_topic_count':len(main_links),
 'unique_topic_count':len(set(main_links)),'total_wikilinks':len(all_links),
 'resolved_wikilinks':len(all_links)},indent=2))
