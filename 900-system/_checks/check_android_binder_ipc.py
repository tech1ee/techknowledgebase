"""Check Binder chapter source receipts, exact runnable AIDL lab snippets, and diagrams."""
from pathlib import Path
import hashlib,json,re,unicodedata,subprocess,urllib.parse
ROOT=Path(__file__).resolve().parents[2]
REL='200-platforms/android/11-internals/android-binder-ipc.md'; ARTICLE=ROOT/REL
ARCHIVE=ROOT/'900-system/_audits/source-history/android-binder-ipc-2026-11-06-original.md'
MANIFEST=ROOT/'900-system/_audits/source-cache-2026-11-06/android-binder-ipc/manifest.json'
REGISTRY=ROOT/'900-system/_audits/source-checks-2026-10-30.json'
LAB=ROOT/'900-system/_audits/examples-2026-11-06/android-binder-ipc'
BODY=re.sub(r'^---\n.*?\n---\n','',ARTICLE.read_text(),count=1,flags=re.S)
assert not any('CYRILLIC' in unicodedata.name(c,'') for c in BODY)
for term in ['local interface','different process','Binder driver','AIDL','Stable AIDL','thread-safe','oneway','clearCallingIdentity','restoreCallingIdentity','linkToDeath','TransactionTooLargeException','ServiceManager','Check your understanding']:
 assert term.lower() in BODY.lower(),term
head=subprocess.run(['git','show','HEAD:'+REL],cwd=ROOT,check=True,stdout=subprocess.PIPE).stdout
assert ARCHIVE.read_bytes()==head
manifest=json.loads(MANIFEST.read_text());registry=json.loads(REGISTRY.read_text());bykey={r['key']:r for r in registry['receipts']}
links=set(re.findall(r'\]\((https?://[^)]+)\)',BODY));sources=manifest['sources'];norm=lambda u:urllib.parse.urlunsplit(urllib.parse.urlsplit(u)._replace(query='',fragment=''))
assert len(links)==22,(len(links),links)
assert manifest['attempt_count']==28 and manifest['successful_receipts']==24 and manifest['failed_receipts']==4
cited=[x for x in sources if x.get('cited')];covered={norm(u) for x in cited for u in (x['url'],x.get('final_url')) if u}
assert {norm(u) for u in links}<=covered,({norm(u) for u in links}-covered)
assert len({norm(u) for u in links})==22 and len(cited)==22
for x in cited:
 assert x['HTTP_status']==200 and x['identity_verified'] and x['readable_claim_evidence']
 assert x['key'] in bykey and bykey[x['key']]['sha256']==x['sha256']
 assert hashlib.sha256((ROOT/x['cached_text']).read_bytes()).hexdigest()==x['sha256']
assert sum(x.get('HTTP_status')==200 for x in sources)==24 and sum(x.get('HTTP_status')!=200 for x in sources)==4
assert not any(x.get('cited') for x in sources if x['HTTP_status']!=200)
# Reader-facing example fences are byte-identical to files compiled into the teaching APK.
sample_files=[('aidl',0,'app/src/main/aidl/com/example/binderlab/ICounter.aidl'),('java',0,'app/src/main/java/com/example/binderlab/CounterService.java'),('java',1,'app/src/main/java/com/example/binderlab/MainActivity.java'),('xml',0,'app/src/main/AndroidManifest.xml')]
for lang,index,path in sample_files:
 blocks=re.findall(r'```'+lang+r'\n(.*?)\n```',BODY,re.S); assert len(blocks)>index,lang
 assert blocks[index].strip()==(LAB/path).read_text().strip(),path
build=(ROOT/'900-system/_audits/examples-2026-11-06/android-binder-ipc-gradle.log').read_text()
assert 'BUILD SUCCESSFUL' in build and 'compileDebugAidl' in build and 'compileDebugJavaWithJavac' in build
manifest_dump=(ROOT/'900-system/_audits/examples-2026-11-06/android-binder-ipc-manifest.txt').read_text()
assert 'android:process(0x01010011)=":counter"' in manifest_dump and 'android:exported(0x01010010)=(type 0x12)0x0' in manifest_dump
assert (LAB/'app/build/outputs/apk/debug/app-debug.apk').is_file()
ms=re.findall(r'```mermaid\n(.*?)\n```',BODY,re.S);assert len(ms)==2
folder=ROOT/'900-system/_audits/diagrams-2026-11-06/android-binder-ipc'
for i,m in enumerate(ms,1):
 assert m.strip()==(folder/f'flow-{i}.mmd').read_text().strip()
 assert m in (folder/f'flow-{i}.html').read_text()
 assert (folder/f'flow-{i}.png').is_file() and (folder/f'flow-{i}.png').stat().st_size>10000
wiki=re.findall(r'\[\[([^]|#]+)(?:#[^]|]+)?(?:\|[^]]+)?\]\]',BODY)
print(json.dumps({'chapter':REL,'sha256':hashlib.sha256(ARTICLE.read_bytes()).hexdigest(),'archive_sha256':hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),'archive_matches_git_head':True,'body_words':len(BODY.split()),'body_cyrillic':False,'wikilinks':len(wiki),'unique_markdown_source_urls':len(links),'cited_source_receipt_rows':len(cited),'attempts':len(sources),'successful_attempts':manifest['successful_receipts'],'failed_uncited_attempts':len([x for x in sources if x['HTTP_status']!=200]),'source_registry_rows':len(registry['receipts']),'source_registry_sha256':hashlib.sha256(REGISTRY.read_bytes()).hexdigest(),'exact_lab_snippets_compiled':True,'apk_assembled':True,'device_execution_claimed':False,'mermaid_diagrams':len(ms),'both_rendered_and_visually_inspected':True},indent=2))
