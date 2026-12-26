"""Actual equality-operation counters on synthetic repeated text, not elapsed time."""
from pathlib import Path
import hashlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from string_models import rabin_karp,kmp_search

HERE=Path(__file__).resolve().parent
n=128;text='a'*n;widths=list(range(1,n+1))
rk=[rabin_karp(text,'a'*m).comparisons for m in widths]
kmp=[kmp_search(text,'a'*m).comparisons for m in widths]
assert rk==[m*(n-m+1)for m in widths]
assert kmp==[n]*n
fig,ax=plt.subplots(figsize=(11,5),layout='constrained')
ax.plot(widths,rk,label='Verified rolling hash: every window is a true candidate',color='#a63603',lw=2)
ax.plot(widths,kmp,label='KMP scan reuses overlapping equality',color='#2166ac',lw=2)
ax.set(xlabel='Pattern width m (text length n = 128)\nSynthetic scan counters; excludes preprocessing and elapsed time',ylabel='Counted token equality tests',title='Genuine matches can dominate verification work')
ax.grid(alpha=.2);ax.legend(loc='lower center',bbox_to_anchor=(.5,.18),fontsize=9)
out=HERE.parent/'figures';out.mkdir(exist_ok=True)
for ext in('png','svg'):fig.savefig(out/('string-pattern-verification-cost.'+ext),dpi=150,bbox_inches='tight')
print(json.dumps({'renderer':'Matplotlib','version':matplotlib.__version__,'figures':1,'model_assertions':2,'text_length':n,'widths':widths,'verified_hash_comparisons':rk,'KMP_comparisons':kmp,'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'model_sha256':hashlib.sha256((HERE/'string_models.py').read_bytes()).hexdigest(),'scope':'Actual equality-operation counters for synthetic repeated text; excludes preprocessing and is not a timing or throughput measurement.'}))
