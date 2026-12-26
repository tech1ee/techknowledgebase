"""Check Android architecture chapter text, linked receipts, archive, and rendered diagram."""
from pathlib import Path
import hashlib, json, re, unicodedata
ROOT=Path(__file__).resolve().parents[2]
ARTICLE=ROOT/'200-platforms/android/01-fundamentals/android-architecture.md'
ARCHIVE=ROOT/'900-system/_audits/source-history/android-architecture-2026-11-06-original.md'
MANIFEST=ROOT/'900-system/_audits/source-cache-2026-11-06/android-architecture/manifest.json'
REGISTRY=ROOT/'900-system/_audits/source-checks-2026-10-30.json'
BODY=re.sub(r'^---\n.*?\n---\n','',ARTICLE.read_text(),count=1,flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(ch,'') for ch in BODY)
for term in ['Camera system service','Hardware Abstraction Layer','AIDL starting with Android 11','copy-on-write','Binder is IPC','lmkd','SELinux','process death','dumpsys meminfo']:
 assert term.lower() in BODY.lower(),term
assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()=='07f7cff8ea56f413b3e7e9308b5b8164c3fa375f0b8dfc3006e79c671715aab2'
links=set(re.findall(r'https?://[^)\]\s]+',BODY))
manifest=json.loads(MANIFEST.read_text()); registry=json.loads(REGISTRY.read_text()); refs={x['key']:x for x in registry['receipts']}
used=[x for x in manifest['sources'] if x.get('cited')]
assert len(links)==14,(len(links),links)
assert {x['url'] for x in used}==links
assert len(manifest['sources'])==17 and manifest['successful_receipts']==15 and manifest['failed_receipts']==2
for r in used:
 assert r['HTTP_status']==200 and r['readable_claim_evidence'] and r['identity_verified']
 assert hashlib.sha256((ROOT/r['cached_text']).read_bytes()).hexdigest()==r['sha256']
 assert r['key'] in refs and refs[r['key']]['sha256']==r['sha256']
mermaid=re.findall(r'```mermaid\n(.*?)\n```',BODY,re.S)
assert len(mermaid)==1
folder=ROOT/'900-system/_audits/diagrams-2026-11-06/android-architecture'
assert mermaid[0].strip()==(folder/'layers-1.mmd').read_text().strip()
assert (folder/'layers-1.png').is_file() and (folder/'layers-1.png').stat().st_size>10000
html=(folder/'layers-1.html').read_text(); assert mermaid[0] in html and 'mermaid.min.js' in html
wiki=re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]',BODY)
print(json.dumps({'article':ARTICLE.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(ARTICLE.read_bytes()).hexdigest(),'original_sha256':hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),'body_cyrillic':False,'rough_words':len(BODY.split()),'wikilinks':len(wiki),'unique_external_urls':len(links),'cited_http_200_receipts':len(used),'source_attempts':len(manifest['sources']),'source_registry_sha256':hashlib.sha256(REGISTRY.read_bytes()).hexdigest(),'mermaid_blocks':1,'mermaid_rendered_and_inspected':True,'visual_png_bytes':(folder/'layers-1.png').stat().st_size,'sample_execution':'none; no application sample or device execution claimed'},indent=2))
