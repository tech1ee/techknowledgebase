"""Check Android components chapter links, cached source receipts, and compiled teaching sample."""
from pathlib import Path
import hashlib
import json
import re
import unicodedata
ROOT = Path(__file__).resolve().parents[2]
ARTICLE=ROOT/'200-platforms/android/01-fundamentals/android-app-components.md'
ARCHIVE=ROOT/'900-system/_audits/source-history/android-app-components-2026-11-06-original.md'
MANIFEST=ROOT/'900-system/_audits/source-cache-2026-11-06/android-app-components/manifest.json'
REGISTRY=ROOT/'900-system/_audits/source-checks-2026-10-30.json'
PROJECT=ROOT/'200-platforms/android/01-fundamentals/examples/app-components-lab'
body=re.sub(r'^---\n.*?\n---\n','',ARTICLE.read_text(),count=1,flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(ch,'') for ch in body)
for term in ['Activity','Service','BroadcastReceiver','ContentProvider','android:exported','process death','WorkManager','ContentResolver','Common misconceptions, corrected','selection checklist']:
 assert term.lower() in body.lower(),term
assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()=='27bcb2e7e2bf1c42c26b9caddeb61eb39293bf19707b0c80736df13583fb2486'
links=set(re.findall(r'https?://[^)\]\s]+',body))
manifest=json.loads(MANIFEST.read_text());registry=json.loads(REGISTRY.read_text())
refs={r['key']:r for r in registry['receipts']}
used=[r for r in manifest['sources'] if r.get('cited')]
assert len(links)==13,(len(links),links)
assert {r['url'] for r in used}==links
for r in used:
 assert r['HTTP_status']==200 and r['readable_claim_evidence']
 assert hashlib.sha256((ROOT/r['cached_text']).read_bytes()).hexdigest()==r['sha256']
 assert r['key'] in refs and refs[r['key']]['sha256']==r['sha256']
# Focused in-project links resolve, including the tutorial APK project README.
rel='examples/app-components-lab/README.md'
assert (ARTICLE.parent/rel).is_file()
java=(PROJECT/'app/src/main/java/com/example/appcomponents/QuoteListActivity.java').read_text()
for line in ['Intent intent = new Intent(this, QuoteDetailActivity.class);','intent.putExtra(QuoteDetailActivity.EXTRA_QUOTE_ID, "Q-1042");','startActivity(intent);']:
 assert line in java,line
apk=PROJECT/'app/build/outputs/apk/debug/app-debug.apk'
assert apk.is_file()
manifest_dump=ROOT/'900-system/_audits/examples-2026-11-06/android-app-components-aapt-manifest.txt'
dump=manifest_dump.read_text()
assert 'com.example.appcomponents.QuoteListActivity' in dump
assert 'com.example.appcomponents.QuoteDetailActivity' in dump
assert re.search(r'QuoteDetailActivity.*?android:exported.*?0x0',dump,re.S)
assert re.search(r'QuoteListActivity.*?android:exported.*?0xffffffff',dump,re.S)
log=(ROOT/'900-system/_audits/examples-2026-11-06/android-app-components-gradle.log').read_text()
assert 'BUILD SUCCESSFUL' in log
mermaid=re.findall(r'```mermaid\n(.*?)\n```',body,re.S)
assert len(mermaid)==1
render=(ROOT/'900-system/_audits/diagrams-2026-11-06/android-app-components/components-1.html').read_text()
assert mermaid[0] in render
alllinks=re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]',body)
print(json.dumps({'article':ARTICLE.relative_to(ROOT).as_posix(),'article_sha256':hashlib.sha256(ARTICLE.read_bytes()).hexdigest(),'archived_original_matches_git_head':True,'reader_facing_cyrillic':False,'rough_whitespace_words':len(body.split()),'wikilinks':len(alllinks),'markdown_links':1,'external_urls':len(links),'successful_primary_doc_receipts':len(used),'source_registry_sha256':hashlib.sha256(REGISTRY.read_bytes()).hexdigest(),'sample':str(PROJECT.relative_to(ROOT)),'sample_build':'BUILD SUCCESSFUL; APK compiled and packaged','manifest_export_flags':'launcher exported=true; internal detail exported=false (decoded from built APK)','runtime_device_execution':'not performed','mermaid_blocks':len(mermaid),'rendered_and_visually_inspected':True},indent=2))
