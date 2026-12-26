"""Declared Euclidean example; no observed retrieval or runtime measurements.
Run with a local Matplotlib environment; selection itself uses exact integers.
"""
from pathlib import Path
import hashlib,json,math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from top_k_models import closest_indices
points = [(1, 3), (-2, 2), (5, -1)]
selected = closest_indices(points, 2)
assert selected == [1, 0]
assert [x*x+y*y for x,y in points] == [10, 8, 26]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'svg.fonttype':'none','svg.hashsalt':'top-k-closest-points'})
fig, ax = plt.subplots(figsize=(8, 5))
ax.add_patch(Circle((0,0), math.sqrt(10), fill=False, color='#3b82f6', linestyle='--', label='Second-nearest boundary'))
for i, (x,y) in enumerate(points):
    ax.scatter([x],[y], s=90, color='#2563eb' if i in selected else '#64748b', zorder=3)
    ax.annotate(f'index {i}: ({x},{y})\nd² = {x*x+y*y}', (x,y), xytext=(8,8), ha='left', textcoords='offset points')
ax.scatter([0],[0],marker='x',s=70,color='#b91c1c',zorder=4,label='Origin')
ax.set(xlim=(-4,8.5),ylim=(-4,4.4),aspect='equal',xlabel='x coordinate',ylabel='y coordinate',title='Keep two points: squared distances 8 and 10 precede 26')
ax.axhline(0,color='#ddd',linewidth=.8);ax.axvline(0,color='#ddd',linewidth=.8)
ax.legend(loc='lower right',frameon=False)
fig.tight_layout()
out=Path(__file__).resolve().parent.parent/'figures';out.mkdir(exist_ok=True)
for ext in ('png','svg'):fig.savefig(out/('top-k-closest-points.'+ext),dpi=160,metadata={'Date':None}if ext=='svg'else{})
plt.close(fig)
print(json.dumps({'renderer':'Matplotlib','version':matplotlib.__version__,'model_assertions':2,'figures':1,'selected_indices':selected,'squared_distances':[10,8,26],'observed_data_or_timing':False,'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}))
