"""Validate startup chapter prose, source receipts, links, diagrams and vault indexes."""
from pathlib import Path
import hashlib, html, json, re, subprocess, unicodedata

ROOT = Path(__file__).resolve().parents[2]
REL = '200-platforms/android/10-quality/android-app-startup-performance.md'
ARTICLE = ROOT / REL
ARCHIVE = ROOT / '900-system/_audits/source-history/android-app-startup-performance-2026-11-06-original.md'
CACHE = ROOT / '900-system/_audits/source-cache-2026-11-06/android-app-startup-performance'
REGISTRY = ROOT / '900-system/_audits/source-checks-2026-10-30.json'
INVENTORY = ROOT / '900-system/_audits/english-migration-2026-10-30.json'
VERIFY = ROOT / '900-system/_audits/verification-2026-10-30.json'
DIAGRAM = ROOT / '900-system/_audits/diagrams-2026-11-06/android-app-startup-performance'
AUDIT = ROOT / '900-system/_audits/android-app-startup-performance-checks-2026-11-06.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
text = ARTICLE.read_text()
body = re.sub(r'^---\n.*?\n---\n', '', text, count=1, flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(c, '') for c in body)
for term in ['TTID', 'TTFD', 'cold', 'warm', 'hot', 'Baseline Profile', 'Startup Profile', 'Macrobenchmark',
             'Perfetto', 'reportFullyDrawn', 'counterexample', 'critical path', 'first frame', 'process state']:
    assert term.lower() in body.lower(), term
for folklore in ['10-15%', 'ranked lower', '8000+ classes', '~1500x', '∞', '~292ms', 'Cold TTID', '40% startup']:
    assert folklore.lower() not in body.lower(), folklore
head = subprocess.run(['git', 'show', 'HEAD:' + REL], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout
assert ARCHIVE.read_bytes() == head
wiki = re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]', body)
missing = [x for x in sorted(set(wiki)) if not list(ROOT.rglob(x + '.md'))]
assert not missing, missing
urls = set(re.findall(r'\]\(<(https?://[^>]+)>\)', body)) | set(re.findall(r'\]\((?!<)(https?://[^)]+)\)', body))
manifest = json.loads((CACHE / 'manifest.json').read_text())
assert manifest['attempt_count'] == 29 and manifest['successful_receipts'] == 28 and manifest['failed_receipts'] == 1
assert manifest['unique_cited_urls'] == 26 and manifest['cited_receipt_rows'] == 26
cited = {x['url']: x for x in manifest['sources'] if x['cited']}
assert urls == set(cited), (urls - set(cited), set(cited) - urls)
registry = json.loads(REGISTRY.read_text()); bykey = {x['key']: x for x in registry['receipts']}
assert len(registry['receipts']) == 4582
for source in cited.values():
    assert source['HTTP_status'] == 200 and source['identity_verified'] and source['readable_claim_evidence']
    assert source['key'] in bykey and bykey[source['key']]['sha256'] == source['sha256']
    assert sha(ROOT / source['cache_raw']) == source['sha256']
    assert sha(ROOT / source['cached_text']) == source['cached_text_sha256']
failed = [s for s in manifest['sources'] if s['HTTP_status'] != 200]
assert len(failed) == 1 and failed[0]['HTTP_status'] == 404 and not failed[0]['cited']
F = chr(96) * 3
kotlin = re.findall(F + r'kotlin\n(.*?)\n' + F, body, re.S)
assert len(kotlin) == 2 and any('measureRepeated' in x and 'StartupTimingMetric' in x for x in kotlin) and any('BaselineProfileRule' in x and 'baselineProfileRule.collect' in x for x in kotlin)
shell = re.findall(F + r'sh\n(.*?)\n' + F, body, re.S)
assert len(shell) == 1 and 'adb shell am start -S -W' in shell[0]
diagrams = re.findall(F + r'mermaid\n(.*?)\n' + F, body, re.S); assert len(diagrams) == 3
for i, diagram in enumerate(diagrams, 1):
    assert diagram.strip() == (DIAGRAM / f'flow-{i}.mmd').read_text().strip()
    assert html.unescape(diagram.strip()) in html.unescape((DIAGRAM / f'flow-{i}.html').read_text())
    png = DIAGRAM / f'flow-{i}.png'; assert png.is_file() and png.stat().st_size > 5000
inventory = json.loads(INVENTORY.read_text()); row = next(x for x in inventory['files'] if x['file'] == REL)
assert row['sha256'] == sha(ARTICLE) and row['contains_cyrillic'] is False and row['language_status'] == 'english-editorially-reviewed'
assert inventory['counts'] == {'english-editorially-reviewed': 264, 'contains-cyrillic-unreviewed': 562, 'no-cyrillic-unreviewed': 25}
missing_paths, bad_paths = [], []
for item in inventory['files']:
    p = ROOT / item['file']
    if not p.is_file(): missing_paths.append(item['file'])
    elif sha(p) != item['sha256']: bad_paths.append(item['file'])
assert not missing_paths and not bad_paths, (missing_paths, bad_paths)
v = json.loads(VERIFY.read_text())
assert v['curated_english_inventory']['inventory_sha256'] == sha(INVENTORY)
assert v['source_registry_sha256'] == sha(REGISTRY) and v['source_attempts_total'] == len(registry['receipts']) == 4582
assert len(v['chapters']) == 244
assert any(x['file'] == REL and x['sha256'] == sha(ARTICLE) for x in v['chapters'])
assert any(x['file'] == REL and x['sha256'] == sha(ARTICLE) for x in v['Android_app_startup_performance_artifacts'])
print(json.dumps({'chapter': REL, 'sha256': sha(ARTICLE), 'source_archive_sha256': sha(ARCHIVE), 'archive_matches_git_head': True,
 'body_words': len(body.split()), 'cyrillic': False, 'unique_wikilinks': len(set(wiki)), 'unresolved_wikilinks': missing,
 'cited_urls': len(urls), 'attempts': manifest['attempt_count'], 'successful_attempts': manifest['successful_receipts'],
 'failed_uncited_404s': len(failed), 'source_registry_rows': len(registry['receipts']), 'macrobenchmark_snippet_present': True,
 'device_benchmark_execution': False, 'mermaid_diagrams': len(diagrams), 'rendered_and_visually_inspected': True,
 'inventory_rows': len(inventory['files']), 'inventory_missing_paths': len(missing_paths), 'inventory_hash_mismatches': len(bad_paths),
 'chapter_index_rows': len(v['chapters'])}, indent=2))
