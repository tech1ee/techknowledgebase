"""Actual heavy-path and centroid balance certificates on a fixed illustrative tree."""
from pathlib import Path
import hashlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from advanced_walkthrough_models import HeavyLight,CentroidIndex

edges=[(0,1),(0,2),(0,3),(1,4),(1,5),(4,7),(3,6)]
h=HeavyLight([1]*8,edges);c=CentroidIndex(8,edges)
assert h.heavy[4]==7 and h.heavy[3]==6
assert all(2*p<=s for p,s in zip(c.largest_part,c.component_size))
xy={0:(0,3),1:(-1,2),2:(0,2),3:(1,2),4:(-1.5,1),5:(-.5,1),6:(1,1),7:(-1.5,0)}
fig,(left,right)=plt.subplots(1,2,figsize=(12,5),layout='constrained')
for u,v in edges:
 heavy=h.heavy[u]==v
 left.plot([xy[u][0],xy[v][0]],[xy[u][1],xy[v][1]],color='#2166ac'if heavy else'#999999',lw=3 if heavy else 1.4,ls='-'if heavy else'--',zorder=1)
for v,(x,y)in xy.items():
 left.scatter([x],[y],s=480,c='#e6f0fa',edgecolors='#2166ac',zorder=2)
 left.text(x,y,str(v),ha='center',va='center',zorder=3)
 left.annotate('pos '+str(h.position[v]),(x,y),xytext=(0,17),textcoords='offset points',ha='center',fontsize=9)
left.plot([],[],color='#2166ac',lw=3,label='Heavy edge')
left.plot([],[],color='#999999',ls='--',label='Light edge')
left.legend(loc='lower right',fontsize=9)
left.set_title('Heavy edges continue through every only child');left.set_xlim(-2,1.7);left.set_ylim(-.35,3.6);left.axis('off')
right.bar(range(8),c.largest_part,color='#756bb1',label='Largest remaining component')
right.plot(range(8),[s/2 for s in c.component_size],'o--',color='#d95f0e',label='Half of current component size')
right.set(title='Every centroid satisfies the balance certificate',xlabel='Centroid vertex ID',ylabel='Vertices',xticks=range(8));right.legend(loc='upper right',fontsize=8);right.grid(axis='y',alpha=.2)
out=Path(__file__).resolve().parent.parent/'figures'
for ext in('png','svg'):fig.savefig(out/('advanced-walkthrough-tree-invariants.'+ext),dpi=150)
print(json.dumps({'renderer':'Matplotlib','version':matplotlib.__version__,'figures':1,'model_assertions':2,'edges':edges,'heavy':h.heavy,'positions':h.position,'centroid_component_sizes':c.component_size,'largest_remaining_parts':c.largest_part,'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'model_sha256':hashlib.sha256((Path(__file__).parent/'advanced_walkthrough_models.py').read_bytes()).hexdigest(),'scope':'Synthetic-tree index state, not timing, allocated bytes or production performance.'}))
