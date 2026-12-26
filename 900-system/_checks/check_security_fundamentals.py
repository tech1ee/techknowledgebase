#!/usr/bin/env python3
"""Validate the dated English security-fundamentals review evidence bundle."""
from __future__ import annotations
import hashlib, json, re, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def digest(path:str)->str:return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def load(path:str):return json.loads((ROOT/path).read_text(encoding='utf-8'))
article_path='300-systems/security/security-fundamentals.md'; article=(ROOT/article_path).read_text(encoding='utf-8')
assert not re.search(r'[\u0400-\u04ff]',article)
assert article.count('```mermaid')==1
assert 'MFA reduces the risk of compromise by 99.9%' not in article
assert '$9.2 trillion' not in article and '75% of organizations' not in article and '95% of breaches' not in article
assert 'Cyber Kill Chain' in article and 'not a universal chronological script' in article
assert 'SOC 2' in article and 'product security certification' in article
archive='900-system/_audits/source-history/security-fundamentals-2026-11-07-original.md'
assert (ROOT/archive).read_bytes()==subprocess.check_output(['git','show',f'HEAD:{article_path}'],cwd=ROOT)
# The single code example is extracted from the note, then run under the local interpreter.
code=re.findall(r'^```python\s*\n(.*?)^```\s*$',article,re.M|re.S); assert len(code)==1
run=subprocess.run([sys.executable,'-c',code[0]],capture_output=True,text=True,check=True)
expected='Own invoice allowed; cross-tenant invoice denied; capability-only check is unsafe.\n'; assert run.stdout==expected
assert (ROOT/'900-system/_audits/security-fundamentals-example-output-2026-11-07.txt').read_text()==expected
# New primary-source retrievals.
manifest_path='900-system/_audits/security-fundamentals-source-manifest-2026-11-07.json'; manifest=load(manifest_path)
success=[x for x in manifest['sources'] if x.get('status')==200]
assert len(manifest['sources'])==10 and len(success)==8
for x in success:
 ext=x.get('extension','.html'); base=f"900-system/_audits/source-cache-2026-11-07/security-fundamentals"
 assert digest(f"{base}/raw/{x['key']}{ext}")==x['raw_sha256']
 assert digest(f"{base}/text/{x['key']}.txt")==x['text_sha256']
 assert x['url'] in article or x.get('final_url') in article
assert sum(x.get('cited',False) for x in manifest['sources'])==8
attempts=load('900-system/_audits/security-fundamentals-2026-11-07.json')['receipts']
assert len(attempts)==10 and sum(x['HTTP_status']==200 and x['cited'] for x in attempts)==8
assert sum(x['HTTP_status']!=200 and not x['cited'] for x in attempts)==2
# Reused primary-source caches were fetched and checked during the security learning-map review.
reuse=load('900-system/_audits/security-overview-source-manifest-2026-11-07.json')['sources']
reuse_keys=['nist-sp800-12','nist-csf-20-framework','saltzer-schroeder']
for key in reuse_keys:
 x=next(x for x in reuse if x['key']==key); assert x['status']==200 and (x['url'] in article or x['final_url'] in article)
 assert digest(f"900-system/_audits/source-cache-2026-11-07/security-overview/raw/{key}.html" if key!='nist-csf-20-framework' else f"900-system/_audits/source-cache-2026-11-07/security-overview/raw/{key}.pdf")==x['raw_sha256']
# Diagram source equality, locally rendered DOM and retained visual inspection image.
mmd_path='900-system/_audits/diagrams-2026-11-07/security-fundamentals/flow-1.mmd'; mmd=(ROOT/mmd_path).read_text()
assert mmd.strip()==article.split('```mermaid\n',1)[1].split('\n```',1)[0].strip()
dom=(ROOT/'900-system/_audits/diagrams-2026-11-07/security-fundamentals/flow-1-rendered-dom.html').read_text()
assert len(re.findall(r'<svg\b',dom))==1 and 'Syntax error' not in dom
assert (ROOT/'900-system/_audits/diagrams-2026-11-07/security-fundamentals/flow-1.png').stat().st_size>10000
assert digest('900-system/_audits/diagrams-2026-11-07/security-fundamentals/mermaid.min.js')==digest('900-system/_audits/diagrams-2026-11-07/security-overview/mermaid.min.js')
# Selected structure and navigation audits must remain clean.
structure=load('900-system/_audits/security-fundamentals-structure-2026-11-07.json'); nav=load('900-system/_audits/security-fundamentals-navigation-structure-2026-11-07.json')
assert not structure['issues'] and not nav['issues']
# Curated inventory, Home, and cumulative chapter index hashes match the current files.
inv=load('900-system/_audits/english-migration-2026-10-30.json'); row=next(x for x in inv['files'] if x['file']==article_path)
assert row['sha256']==digest(article_path) and row['language_status']=='english-editorially-reviewed' and not row['contains_cyrillic']
assert inv['counts']=={'english-editorially-reviewed':279,'contains-cyrillic-unreviewed':547,'no-cyrillic-unreviewed':25} and len(inv['files'])==851
assert next(x for x in inv['files'] if x['file']=='900-system/Home.md')['sha256']==digest('900-system/Home.md')
ver=load('900-system/_audits/verification-2026-10-30.json'); chapter=next(x for x in ver['chapters'] if x['file']==article_path)
assert chapter['sha256']==digest(article_path) and len(ver['chapters'])==259
assert len(load('900-system/_audits/source-checks-2026-10-30.json')['receipts'])==4932
assert ver['source_registry_sha256']==digest('900-system/_audits/source-checks-2026-10-30.json')
print(json.dumps({'result':'PASS','article_sha256':digest(article_path),'original_matches_git_head':True,'python_example':'PASS','new_source_attempts':10,'successful_cited_sources':8,'failed_uncited_attempts':2,'reused_primary_sources':3,'source_registry_rows':4932,'structural_issues':0,'rendered_svg_count':1,'curated_inventory':inv['counts']},indent=2))
