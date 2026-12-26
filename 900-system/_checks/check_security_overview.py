#!/usr/bin/env python3
"""Reproducibly validate the dated English security learning-map evidence bundle."""
from __future__ import annotations
import hashlib, json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def sha(path: str) -> str: return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
def read(path: str) -> str: return (ROOT / path).read_text(encoding='utf-8')
article_path = '300-systems/security/security-overview.md'
article = read(article_path)
archive = '900-system/_audits/source-history/security-overview-2026-11-07-original.md'
git_original = subprocess.check_output(['git', 'show', f'HEAD:{article_path}'], cwd=ROOT)
assert (ROOT / archive).read_bytes() == git_original
assert not re.search(r'[\u0400-\u04ff]', article)
assert 'OWASP Top 10:2025' in article and 'six functions' in article
assert 'Mishandling of Exceptional Conditions' in article
assert 'majority of real-world' not in article and 'top three categories' not in article
assert article.count('```mermaid') == 1
mmd_path = '900-system/_audits/diagrams-2026-11-07/security-overview/flow-1.mmd'
mmd = read(mmd_path)
assert mmd.strip() == article.split('```mermaid\n', 1)[1].split('\n```', 1)[0].strip()
manifest_path = '900-system/_audits/security-overview-source-manifest-2026-11-07.json'
manifest = json.loads(read(manifest_path)); successes = [x for x in manifest['sources'] if x.get('status') == 200]
assert len(manifest['sources']) == 10 and len(successes) == 8
for row in successes:
 raw_ext = '.pdf' if row.get('content_type') == 'application/pdf' else '.html'
 raw=f"900-system/_audits/source-cache-2026-11-07/security-overview/raw/{row['key']}{raw_ext}"
 txt=f"900-system/_audits/source-cache-2026-11-07/security-overview/text/{row['key']}.txt"
 assert sha(raw) == row['raw_sha256'] and sha(txt) == row['text_sha256']
 assert row['url'] in article or row.get('final_url') in article
receipts = json.loads(read('900-system/_audits/security-overview-2026-11-07.json'))['receipts']
assert len(receipts) == 10 and sum(x['cited'] for x in receipts) == 8
registry = json.loads(read('900-system/_audits/source-checks-2026-10-30.json'))
assert len(registry['receipts']) == 4922
assert sum(x['key'].startswith('security-overview-20261107-') for x in registry['receipts']) == 10
structure = json.loads(read('900-system/_audits/security-overview-structure-2026-11-07.json'))
assert structure['issues'] == []
nav = json.loads(read('900-system/_audits/security-overview-navigation-structure-2026-11-07.json'))
assert nav['issues'] == []
visual = '900-system/_audits/diagrams-2026-11-07/security-overview/flow-1.png'
dom = read('900-system/_audits/diagrams-2026-11-07/security-overview/flow-1-rendered-dom.html')
assert len(re.findall(r'<svg\b', dom)) == 1 and 'Syntax error' not in dom
inv = json.loads(read('900-system/_audits/english-migration-2026-10-30.json'))
row = next(x for x in inv['files'] if x['file'] == article_path)
assert row['sha256'] == sha(article_path) and row['language_status'] == 'english-editorially-reviewed' and not row['contains_cyrillic']
assert inv['counts'] == {'english-editorially-reviewed': 278, 'contains-cyrillic-unreviewed': 548, 'no-cyrillic-unreviewed': 25}
home = next(x for x in inv['files'] if x['file'] == '900-system/Home.md')
assert home['sha256'] == sha('900-system/Home.md')
verification = json.loads(read('900-system/_audits/verification-2026-10-30.json'))
ch = next(x for x in verification['chapters'] if x['file'] == article_path)
assert ch['sha256'] == sha(article_path)
assert verification['source_registry_sha256'] == sha('900-system/_audits/source-checks-2026-10-30.json')
print(json.dumps({'result':'PASS','article_sha256':sha(article_path),'archive_matches_git_head':True,'source_attempts':10,'successful_cited_sources':8,'failed_uncited_attempts':2,'registry_rows':len(registry['receipts']),'structure_issues':0,'rendered_svg_count':1,'visually_inspected_png_sha256':sha(visual),'inventory_counts':inv['counts']},indent=2))
