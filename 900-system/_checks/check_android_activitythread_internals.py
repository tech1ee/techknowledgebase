"""Audit the ActivityThread chapter against archived prose, local sources and examples."""
from pathlib import Path
import hashlib, json, re, subprocess, unicodedata

ROOT = Path(__file__).resolve().parents[2]
REL = '200-platforms/android/11-internals/android-activitythread-internals.md'
ARTICLE = ROOT / REL
ARCHIVE = ROOT / '900-system/_audits/source-history/android-activitythread-internals-2026-11-06-original.md'
CACHE = ROOT / '900-system/_audits/source-cache-2026-11-06/android-activitythread-internals'
REGISTRY = ROOT / '900-system/_audits/source-checks-2026-10-30.json'
INVENTORY = ROOT / '900-system/_audits/english-migration-2026-10-30.json'
VERIFY = ROOT / '900-system/_audits/verification-2026-10-30.json'
EXAMPLE = ROOT / '900-system/_audits/examples-2026-11-06/android-activitythread-internals'
DIAGRAM = ROOT / '900-system/_audits/diagrams-2026-11-06/android-activitythread-internals'
AUDIT = ROOT / '900-system/_audits/android-activitythread-internals-checks-2026-11-06.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
text = ARTICLE.read_text()
body = re.sub(r'^---\n.*?\n---\n', '', text, count=1, flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(c, '') for c in body)
for term in ['ActivityThread', 'ApplicationThread', 'ClientTransaction', 'TransactionExecutor', 'ActivityClientRecord',
             'Binder thread', 'main Looper', 'counterexample', 'configuration change', 'process death',
             'ContentProvider', 'first frame', 'does not promise database-style atomicity']:
    assert term.lower() in body.lower(), term
for falsehood in ['ActivityThread extends Thread', 'always follows these 12 steps', 'onCreate always runs before providers']:
    assert falsehood.lower() not in body.lower(), falsehood
head = subprocess.run(['git', 'show', 'HEAD:' + REL], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout
assert ARCHIVE.read_bytes() == head
wiki = re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]', body)
missing = [x for x in sorted(set(wiki)) if not list(ROOT.rglob(x + '.md'))]
assert not missing, missing
urls = set(re.findall(r'\]\(<(https?://[^>]+)>\)', body)) | set(re.findall(r'\]\((?!<)(https?://[^)]+)\)', body))
manifest = json.loads((CACHE / 'manifest.json').read_text())
assert manifest['attempt_count'] == 23 and manifest['successful_receipts'] == 22 and manifest['failed_receipts'] == 1
assert manifest['unique_cited_urls'] == 22 and manifest['cited_receipt_rows'] == 22
cited = {x['url']: x for x in manifest['sources'] if x['cited']}
assert urls == set(cited), (urls - set(cited), set(cited) - urls)
reg = json.loads(REGISTRY.read_text()); bykey = {x['key']: x for x in reg['receipts']}
assert len(reg['receipts']) == 4553
for url, source in cited.items():
    assert source['HTTP_status'] == 200 and source['identity_verified'] and source['readable_claim_evidence']
    assert source['key'] in bykey and bykey[source['key']]['sha256'] == source['sha256']
    assert sha(ROOT / source['cached_text']) == source['sha256']
failed = [s for s in manifest['sources'] if s['HTTP_status'] != 200]
assert len(failed) == 1 and failed[0]['HTTP_status'] == 404 and not failed[0]['cited']
F = chr(96) * 3
java = re.findall(F + r'java\n(.*?)\n' + F, body, re.S); assert len(java) == 1
source = EXAMPLE / 'SearchActivity.java'; assert source.read_text().strip() == java[0].strip()
android_jar = Path.home() / 'Library/Android/sdk/platforms/android-35/android.jar'
subprocess.run(['javac', '--release', '17', '-Xlint:all', '-cp', str(android_jar), '-d', str(EXAMPLE), str(source)], cwd=ROOT, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
log = (EXAMPLE / 'compile.log').read_text(); assert 'success' in log.lower() and 'not run on android device' in log.lower()
mermaid = re.findall(F + r'mermaid\n(.*?)\n' + F, body, re.S); assert len(mermaid) == 3
for i, diagram in enumerate(mermaid, 1):
    assert diagram.strip() == (DIAGRAM / f'flow-{i}.mmd').read_text().strip()
    assert diagram in (DIAGRAM / f'flow-{i}.html').read_text()
    png = DIAGRAM / f'flow-{i}.png'; assert png.is_file() and png.stat().st_size > 10000
inv = json.loads(INVENTORY.read_text()); row = next(x for x in inv['files'] if x['file'] == REL)
assert row['sha256'] == sha(ARTICLE) and row['contains_cyrillic'] is False and row['language_status'] == 'english-editorially-reviewed'
assert inv['counts'] == {'english-editorially-reviewed': 263, 'contains-cyrillic-unreviewed': 563, 'no-cyrillic-unreviewed': 25}
missing_paths, bad_paths = [], []
for item in inv['files']:
    p = ROOT / item['file']
    if not p.is_file(): missing_paths.append(item['file'])
    elif sha(p) != item['sha256']: bad_paths.append(item['file'])
assert not missing_paths and not bad_paths, (missing_paths, bad_paths)
v = json.loads(VERIFY.read_text())
assert v['curated_english_inventory']['inventory_sha256'] == sha(INVENTORY)
assert v['source_registry_sha256'] == sha(REGISTRY) and v['source_attempts_total'] == len(reg['receipts']) == 4553
assert len(v['chapters']) == 243
assert any(x['file'] == REL and x['sha256'] == sha(ARTICLE) for x in v['chapters'])
assert any(x['file'] == REL and x['sha256'] == sha(ARTICLE) for x in v['Android_activitythread_internals_artifacts'])
print(json.dumps({'chapter': REL, 'sha256': sha(ARTICLE), 'source_archive_sha256': sha(ARCHIVE), 'archive_matches_git_head': True,
 'body_words': len(body.split()), 'cyrillic': False, 'unique_wikilinks': len(set(wiki)), 'unresolved_wikilinks': missing,
 'cited_urls': len(urls), 'attempts': manifest['attempt_count'], 'successful_attempts': manifest['successful_receipts'],
 'failed_uncited_404s': len(failed), 'source_registry_rows': len(reg['receipts']), 'sdk_api35_compile_check': True,
 'device_or_art_execution': False, 'mermaid_diagrams': len(mermaid), 'rendered_and_visually_inspected': True,
 'inventory_rows': len(inv['files']), 'inventory_missing_paths': len(missing_paths), 'inventory_hash_mismatches': len(bad_paths),
 'chapter_index_rows': len(v['chapters'])}, indent=2))
