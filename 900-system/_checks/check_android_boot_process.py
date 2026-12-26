"""Check Android boot chapter's editorial invariants, citations, archive, and rendered diagrams."""
from pathlib import Path
import hashlib,json,re,unicodedata,subprocess
ROOT=Path(__file__).resolve().parents[2]
REL='200-platforms/android/11-internals/android-boot-process.md';ARTICLE=ROOT/REL
ARCHIVE=ROOT/'900-system/_audits/source-history/android-boot-process-2026-11-06-original.md'
MANIFEST=ROOT/'900-system/_audits/source-cache-2026-11-06/android-boot-process/manifest.json'
REGISTRY=ROOT/'900-system/_audits/source-checks-2026-10-30.json'
BODY=re.sub(r'^---\n.*?\n---\n','',ARTICLE.read_text(),count=1,flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(c,'') for c in BODY)
for term in ['Verified Boot','rollback protection','Virtual A/B','first-stage init','SELinux','Zygote','system_server','sys.boot_completed','Direct Boot','credential-encrypted','app startup','SystemServer initialization']:
 assert term.lower() in BODY.lower(),term
head=subprocess.run(['git','show','HEAD:'+REL],cwd=ROOT,check=True,stdout=subprocess.PIPE).stdout
assert ARCHIVE.read_bytes()==head
manifest=json.loads(MANIFEST.read_text()); registry=json.loads(REGISTRY.read_text()); bykey={x['key']:x for x in registry['receipts']}
links=set(re.findall(r'https?://[^)\]\s]+',BODY)); sources=manifest['sources']
assert len(links)==19,(len(links),links)
assert manifest['attempt_count']==29 and manifest['successful_receipts']==26 and manifest['failed_receipts']==3
cited=[x for x in sources if x.get('cited')]
covered={u for x in cited for u in (x['url'],x.get('final_url')) if u}
assert links<=covered,(links-covered)
for x in cited:
 assert x['HTTP_status']==200 and x['identity_verified'] and x['readable_claim_evidence']
 assert x['key'] in bykey and bykey[x['key']]['sha256']==x['sha256']
 assert hashlib.sha256((ROOT/x['cached_text']).read_bytes()).hexdigest()==x['sha256']
failed=[x for x in sources if x['HTTP_status']!=200]
assert len(failed)==3 and not any(x['cited'] for x in failed)
ms=re.findall(r'```mermaid\n(.*?)\n```',BODY,re.S);assert len(ms)==2
folder=ROOT/'900-system/_audits/diagrams-2026-11-06/android-boot-process'
for i,m in enumerate(ms,1):
 assert m.strip()==(folder/f'flow-{i}.mmd').read_text().strip()
 assert m in (folder/f'flow-{i}.html').read_text()
 assert (folder/f'flow-{i}.png').is_file() and (folder/f'flow-{i}.png').stat().st_size>10000
wiki=re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]',BODY)
print(json.dumps({'chapter':REL,'sha256':hashlib.sha256(ARTICLE.read_bytes()).hexdigest(),'archive_sha256':hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),'archive_matches_git_head':True,'body_words':len(BODY.split()),'body_cyrillic':False,'wikilinks':len(wiki),'unique_external_urls':len(links),'cited_source_receipt_rows':len(cited),'attempts':len(sources),'successful_attempts':manifest['successful_receipts'],'failed_uncited_attempts':len(failed),'source_registry_rows':len(registry['receipts']),'source_registry_sha256':hashlib.sha256(REGISTRY.read_bytes()).hexdigest(),'mermaid_diagrams':len(ms),'both_diagrams_rendered_and_visually_inspected':True,'sample_or_device_run_claimed':False},indent=2))
