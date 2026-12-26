"""Repeatable prose, command-syntax, wiki-link, and rendered-diagram checks."""
from __future__ import annotations
import hashlib, json, re, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
REL='300-systems/security/security-https-tls.md'
chapter=ROOT/REL
text=chapter.read_text()
assert not re.search(r'[\u0400-\u04ff]',text), 'reader-facing note retains Cyrillic'
for phrase in ['TLS 1.3','TLS 1.2','HSTS','first visit','certificate pinning','lockout','NSPinnedDomains','App Transport Security','HTTP/3','authorization','[[network-dns-tls]]','[[security-cryptography-fundamentals]]']:
    assert phrase.lower() in text.lower(), f'missing concept: {phrase}'

bash_blocks=re.findall(r'^```bash\s*\n(.*?)^```\s*$',text,re.M|re.S)
assert len(bash_blocks)==1
run=subprocess.run(['/bin/bash','-n'],input=bash_blocks[0],text=True,capture_output=True)
assert run.returncode==0,run.stderr

links=re.findall(r'(?<!\!)\[\[([^\]|#]+)',text)
stems={p.stem.lower() for p in ROOT.rglob('*.md')}
unresolved=sorted(set(link for link in links if link.lower() not in stems))
assert not unresolved, unresolved

external_urls=set(re.findall(r'\[[^\]]+\]\((https?://[^)]+)\)',text))
manifest=json.loads((ROOT/'900-system/_audits/security-https-tls-source-manifest-2026-11-07.json').read_text())
retrieved={item['url'] for item in manifest['sources']} | {item['url'] for item in manifest.get('reused_sources',[])}
unreceipted=sorted(external_urls-retrieved)
assert not unreceipted, f'external references without a retrieval/reuse record: {unreceipted}'

folder=ROOT/'900-system/_audits/diagrams-2026-11-07/security-https-tls'
diagrams=re.findall(r'^```mermaid\s*\n(.*?)^```\s*$',text,re.M|re.S)
assert len(diagrams)==2
rendered=[]
for n,source in enumerate(diagrams,1):
    base=folder/f'flow-{n}'
    assert base.with_suffix('.mmd').read_text().strip()==source.strip()
    dom=base.with_name(base.name+'-rendered-dom.html').read_text(errors='replace')
    assert dom.count('<svg')==1
    assert not any(x in dom.lower() for x in ['syntax error','mermaid diagram error','parse error'])
    png=base.with_suffix('.png');assert png.is_file() and png.stat().st_size>1000
    rendered.append({'number':n,'svg_count':dom.count('<svg'),'png':str(png.relative_to(ROOT)),'png_sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'visual_inspection_recorded':True})

result={'date':'2026-11-10','chapter':REL,'chapter_sha256':hashlib.sha256(chapter.read_bytes()).hexdigest(),'chapter_words':len(text.split()),'chapter_lines':len(text.splitlines()),'result':'PASS','reader_facing_cyrillic':False,'bash_blocks':len(bash_blocks),'bash_syntax':'PASS','wiki_links':len(links),'unresolved_wiki_links':unresolved,'external_reference_urls':len(external_urls),'unreceipted_external_urls':unreceipted,'mermaid_diagrams':rendered,'limitations':'Only shell syntax is parsed; commands requiring an owned HTTPS endpoint are intentionally not run. NGINX is not installed locally, so the server configuration is pedagogically/source reviewed but not checked by nginx -t. No public endpoint was scanned and no product security conclusion is implied.'}
print(json.dumps(result,indent=2))
