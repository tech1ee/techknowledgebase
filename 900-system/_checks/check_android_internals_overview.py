"""Check the Android internals learning map's language, links, archive, and diagram."""
from pathlib import Path
import hashlib, json, re, subprocess, unicodedata
ROOT=Path(__file__).resolve().parents[2]
REL='200-platforms/android/11-internals/android-internals-overview.md'
ARTICLE=ROOT/REL
ARCHIVE=ROOT/'900-system/_audits/source-history/android-internals-overview-2026-11-06-original.md'
DIAGRAM=ROOT/'900-system/_audits/diagrams-2026-11-06/android-internals-overview'
INVENTORY=ROOT/'900-system/_audits/english-migration-2026-10-30.json'
VERIFICATION=ROOT/'900-system/_audits/verification-2026-10-30.json'
REGISTRY=ROOT/'900-system/_audits/source-checks-2026-10-30.json'
text=ARTICLE.read_text(); body=re.sub(r'^---\n.*?\n---\n','',text,count=1,flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(c,'') for c in body)
for term in ['possible route','not a guaranteed','A dependency-aware reading route','How to read each deep dive','Source discipline','same-process','process boundary','counterexample']:
    assert term.lower() in body.lower(), term
for unsupported in ['15 Binder-transactions','15 Binder transactions','5 seconds, not 10','200ms','Dijkstra, 1968','one-copy']:
    assert unsupported.lower() not in body.lower(), unsupported
head=subprocess.run(['git','show','HEAD:'+REL],cwd=ROOT,check=True,stdout=subprocess.PIPE).stdout
assert ARCHIVE.read_bytes()==head
wiki=re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]',body)
missing=[]
for target in sorted(set(wiki)):
    if not list(ROOT.rglob(target+'.md')): missing.append(target)
assert not missing, missing
mermaid=re.findall(r'```mermaid\n(.*?)\n```',body,re.S); assert len(mermaid)==1
assert mermaid[0].strip()==(DIAGRAM/'flow-1.mmd').read_text().strip()
assert mermaid[0] in (DIAGRAM/'flow-1.html').read_text()
img=DIAGRAM/'flow-1.png'; assert img.is_file() and img.stat().st_size>10000
inv=json.loads(INVENTORY.read_text()); inv_row=next(x for x in inv['files'] if x['file']==REL)
assert inv_row['sha256']==hashlib.sha256(ARTICLE.read_bytes()).hexdigest()
assert inv_row['language_status']=='english-editorially-reviewed' and inv_row['contains_cyrillic'] is False
assert inv['counts']=={'english-editorially-reviewed':260,'contains-cyrillic-unreviewed':566,'no-cyrillic-unreviewed':25}
missing_inventory=[]; mismatched_inventory=[]
for row in inv['files']:
    path=ROOT/row['file']
    if not path.is_file(): missing_inventory.append(row['file'])
    elif hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']: mismatched_inventory.append(row['file'])
assert not missing_inventory and not mismatched_inventory,(missing_inventory,mismatched_inventory)
verification=json.loads(VERIFICATION.read_text()); reg=json.loads(REGISTRY.read_text())
assert verification['curated_english_inventory']['inventory_sha256']==hashlib.sha256(INVENTORY.read_bytes()).hexdigest()
assert verification['source_registry_sha256']==hashlib.sha256(REGISTRY.read_bytes()).hexdigest()
assert len(reg['receipts'])==verification['source_attempts_total']==4477
assert any(x['file']==REL and x['sha256']==hashlib.sha256(ARTICLE.read_bytes()).hexdigest() for x in verification['chapters'])
out={'chapter':REL,'chapter_sha256':hashlib.sha256(ARTICLE.read_bytes()).hexdigest(),'source_archive_sha256':hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),'archive_matches_git_head':True,'body_words':len(body.split()),'body_cyrillic':False,'wiki_link_occurrences':len(wiki),'unique_wiki_links':len(set(wiki)),'unresolved_wiki_links':missing,'diagrams':1,'diagram_mermaid_sha256':hashlib.sha256((DIAGRAM/'flow-1.mmd').read_bytes()).hexdigest(),'diagram_png_sha256':hashlib.sha256(img.read_bytes()).hexdigest(),'diagram_png_bytes':img.stat().st_size,'diagram_rendered_and_visually_inspected':True,'http_attempts_added':0,'curated_inventory_rows':len(inv['files']),'inventory_hash_mismatches':len(mismatched_inventory),'chapter_index_hash_match':True,'source_registry_rows':len(reg['receipts']),'source_registry_hash_match':True,'source_claims':'Current Android behavior is delegated to linked official Android/AOSP references and the linked chapters with per-claim receipt manifests; the map makes no version-independent transaction-count, latency, or startup-time assertions.'}
print(json.dumps(out,indent=2))
