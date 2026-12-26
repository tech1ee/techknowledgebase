"""Actual comparison counts in the teaching model; not elapsed time."""
from pathlib import Path
import os,tempfile
with tempfile.TemporaryDirectory(prefix='tech-heaps-mpl-')as directory:
 os.environ['MPLCONFIGDIR']=directory
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from heap_models import MinHeap,height_budget
 sizes=list(range(1,1025));build=[];insert=[]
 for n in sizes:
  a=MinHeap(range(n,0,-1));build.append(a.comparisons)
  b=MinHeap()
  for value in range(n,0,-1):b.push(value)
  insert.append(b.comparisons)
  assert build[-1]<=2*height_budget(n)
 fig,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained')
 axes[0].plot(sizes,build,label='Bottom-up build',color='#1b6c91')
 axes[0].plot(sizes,insert,label='Repeated descending insertion',color='#ad5836')
 axes[0].plot(sizes,[2*height_budget(n)for n in sizes],linestyle='--',color='#555',label='Build bound: 2 Σ floor(n / 2^j)')
 axes[0].set(xlabel='Number of integer keys',ylabel='Key comparisons',title='Different construction algorithms')
 axes[0].legend(loc='upper left',fontsize=8)
 heights=[0,1,2,3];counts=[8,4,2,1];work=[a*b for a,b in zip(heights,counts)]
 axes[1].bar([h-.18 for h in heights],counts,width=.36,color='#1b6c91',label='Nodes at this height')
 axes[1].bar([h+.18 for h in heights],work,width=.36,color='#ad5836',label='Height × node count')
 axes[1].set(xlabel='Edge height above a leaf',ylabel='Count / downward-level budget',title='Complete tree with 15 nodes',xticks=heights,ylim=(0,10))
 axes[1].text(.05,.94,'Total downward-level budget = 11',transform=axes[1].transAxes,fontsize=10,va='top')
 axes[1].legend(loc='upper right',bbox_to_anchor=(1,.84),fontsize=8)
 fig.suptitle('Why bottom-up heap construction is linear',fontsize=14)
 destination=Path(__file__).resolve().parent.parent/'figures'/'heap-construction-work'
 fig.savefig(destination.with_suffix('.svg'),metadata={'Date':None});fig.savefig(destination.with_suffix('.png'),dpi=160);plt.close(fig)
