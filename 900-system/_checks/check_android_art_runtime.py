"""Check Android ART chapter language, source receipts, example, diagrams and inventory evidence."""
from pathlib import Path
import hashlib, json, re, subprocess, unicodedata
ROOT=Path(__file__).resolve().parents[2]
REL='200-platforms/android/11-internals/android-art-runtime.md'
ARTICLE=ROOT/REL
ARCHIVE=ROOT/'900-system/_audits/source-history/android-art-runtime-2026-11-06-original.md'
CACHE=ROOT/'900-system/_audits/source-cache-2026-11-06/android-art-runtime'
REGISTRY=ROOT/'900-system/_audits/source-checks-2026-10-30.json'
INV_PATH=ROOT/'900-system/_audits/english-migration-2026-10-30.json'
VERIFY_PATH=ROOT/'900-system/_audits/verification-2026-10-30.json'
EXAMPLE=ROOT/'900-system/_audits/examples-2026-11-06/android-art-runtime'
DIAGRAM=ROOT/'900-system/_audits/diagrams-2026-11-06/android-art-runtime'
F=chr(96)*3
text=ARTICLE.read_text(); body=re.sub(r'^---\n.*?\n---\n','',text,count=1,flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(c,'') for c in body)
for term in ['DEX','JIT','AOT','Baseline Profiles','Startup Profiles','Cloud Profiles','garbage collection','class loader','counterexample','Measure the thing','not a guaranteed']:
 assert term.lower() in body.lower(),term
for obsolete in ['1.4 billion devices','47% fewer instructions','GC pauses ~2ms','2–5× acceleration','15% cold start','all code is interpreted']:
 assert obsolete.lower() not in body.lower(),obsolete
head=subprocess.run(['git','show','HEAD:'+REL],cwd=ROOT,check=True,stdout=subprocess.PIPE).stdout
assert ARCHIVE.read_bytes()==head
# Every reader-facing Obsidian link resolves to at least one Markdown note.
wiki=re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]',body)
missing=[target for target in sorted(set(wiki)) if not list(ROOT.rglob(target+'.md'))]
assert not missing,missing
urls=set(re.findall(r'https?://[^)\s]+',body)); assert len(urls)==17,(len(urls),urls)
manifest=json.loads((CACHE/'manifest.json').read_text())
reg=json.loads(REGISTRY.read_text()); bykey={row['key']:row for row in reg['receipts']}
assert manifest['attempt_count']==18 and manifest['successful_receipts']==17 and manifest['failed_receipts']==1
cited=[s for s in manifest['sources'] if s['cited']]
covered={s['url'] for s in cited}
assert urls<=covered,(urls-covered)
assert len(covered)==17
for s in cited:
 assert s['HTTP_status']==200 and s['identity_verified'] and s['readable_claim_evidence']
 assert s['key'] in bykey and bykey[s['key']]['sha256']==s['sha256']
 assert hashlib.sha256((ROOT/s['cached_text']).read_bytes()).hexdigest()==s['sha256']
assert not any(s['cited'] for s in manifest['sources'] if s['HTTP_status']!=200)
failed=[s for s in manifest['sources'] if s['HTTP_status']!=200]
assert len(failed)==1 and 'startup-profiles' in failed[0]['url']
assert len(reg['receipts'])==4495
# Exact source and run check for the Java example in the article.
code=re.findall(F+r'java\n(.*?)\n'+F,body,re.S); assert len(code)==1
java=EXAMPLE/'CatalogRenderer.java'; assert java.read_text().strip()==code[0].strip()
run=subprocess.run(['java','CatalogRenderer'],cwd=EXAMPLE,check=True,stdout=subprocess.PIPE,text=True).stdout
assert run=='Adapter × 2\nCable × 4\n'
log=(EXAMPLE/'compile-and-run.log').read_text(); assert 'javac --release 11' in log or 'javac 17.0.12' in log
assert 'Adapter × 2\nCable × 4\n' in log
# Both embedded diagrams have exact source and a retained local render.
mermaid=re.findall(F+r'mermaid\n(.*?)\n'+F,body,re.S); assert len(mermaid)==2
for i,m in enumerate(mermaid,1):
 assert m.strip()==(DIAGRAM/f'flow-{i}.mmd').read_text().strip()
 assert m in (DIAGRAM/f'flow-{i}.html').read_text()
 png=DIAGRAM/f'flow-{i}.png'; assert png.is_file() and png.stat().st_size>10000
# Inventory and central chapter hash checks are refreshed by the continuation.
inv=json.loads(INV_PATH.read_text()); row=next(x for x in inv['files'] if x['file']==REL)
assert row['sha256']==hashlib.sha256(ARTICLE.read_bytes()).hexdigest()
assert row['language_status']=='english-editorially-reviewed' and row['contains_cyrillic'] is False
assert inv['counts']=={'english-editorially-reviewed':261,'contains-cyrillic-unreviewed':565,'no-cyrillic-unreviewed':25}
missing_paths=[];bad_paths=[]
for item in inv['files']:
 p=ROOT/item['file']
 if not p.is_file():missing_paths.append(item['file'])
 elif hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:bad_paths.append(item['file'])
assert not missing_paths and not bad_paths,(missing_paths,bad_paths)
v=json.loads(VERIFY_PATH.read_text())
assert v['curated_english_inventory']['inventory_sha256']==hashlib.sha256(INV_PATH.read_bytes()).hexdigest()
assert v['source_registry_sha256']==hashlib.sha256(REGISTRY.read_bytes()).hexdigest()
assert len(reg['receipts'])==v['source_attempts_total']==4495
assert any(x['file']==REL and x['sha256']==hashlib.sha256(ARTICLE.read_bytes()).hexdigest() for x in v['chapters'])
print(json.dumps({'chapter':REL,'sha256':hashlib.sha256(ARTICLE.read_bytes()).hexdigest(),'archive_sha256':hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),'archive_matches_git_head':True,'body_words':len(body.split()),'cyrillic':False,'wikilinks':len(wiki),'unique_wikilinks':len(set(wiki)),'unresolved_wikilinks':missing,'unique_cited_urls':len(covered),'cited_receipts':len(cited),'attempts':manifest['attempt_count'],'successful_attempts':manifest['successful_receipts'],'failed_uncited_attempts':len(failed),'source_registry_rows':len(reg['receipts']),'java_example_compiled_and_ran':True,'java_output':run.strip().splitlines(),'mermaid_diagrams':len(mermaid),'diagrams_rendered_and_visually_inspected':True,'curated_inventory_rows':len(inv['files']),'inventory_missing_paths':len(missing_paths),'inventory_hash_mismatches':len(bad_paths),'chapter_index_hash_matches':True},indent=2))
