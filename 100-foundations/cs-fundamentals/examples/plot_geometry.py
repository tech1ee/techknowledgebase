"""Reproduce four coordinate-level examples with the local plotting runtime."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle as PatchCircle
from math import sqrt

out=Path(__file__).resolve().parents[3]/'900-system/_audits/diagrams-2026-10-30/ge-coordinate-contracts.png'
fig,axes=plt.subplots(2,2,figsize=(12,10),layout='constrained')
for ax in axes.flat:
    ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_xlabel('x');ax.set_ylabel('y')
a=axes[0,0];a.set_title('Exact segment intersection')
a.plot([0,3],[0,3],label='(0,0) to (3,3)');a.plot([0,3],[2,0],label='(0,2) to (3,0)')
a.scatter([1.2],[1.2],color='black',zorder=4);a.annotate('(6/5, 6/5)',(1.2,1.2),xytext=(1.55,.7),arrowprops={'arrowstyle':'->'});a.legend(loc='upper left',fontsize=9)
a=axes[0,1];a.set_title('Diameter and width of a rectangle')
a.plot([0,4,4,0,0],[0,0,2,2,0],color='#2457a6');a.plot([0,4],[0,2],'--',color='#ae382e')
a.annotate('diameter² = 20',(2,1),xytext=(1.7,.35),arrowprops={'arrowstyle':'->'})
a.annotate('',(.4,0),(.4,2),arrowprops={'arrowstyle':'<->','color':'#2e7b43'})
a.text(.55,1.5,'width = 2');a.set_xlim(-.4,4.4);a.set_ylim(-.4,2.6)
a=axes[1,0];a.set_title('A feasible strip has no finite extreme vertices')
a.axvspan(0,1,color='#c6dcf5',alpha=.7);a.axvline(0,color='#2457a6');a.axvline(1,color='#2457a6')
a.annotate('',(.5,2.6),(.5,-2.6),arrowprops={'arrowstyle':'<->','lw':2})
a.text(1.15,1.3,'0 ≤ x ≤ 1\nunbounded in y');a.set_xlim(-1,3);a.set_ylim(-3,3)
a=axes[1,1];a.set_title('Three boundary points support the minimum circle')
a.add_patch(PatchCircle((2,5/6),13/6,fill=False,color='#2457a6',lw=2))
a.plot([0,4,2,0],[0,0,3,0],color='#777',alpha=.5)
a.scatter([0,4,2],[0,0,3],color='#ae382e',zorder=4)
a.scatter([2],[5/6],color='black');a.annotate('center = (2, 5/6)\nradius² = 169/36',(2,5/6),xytext=(1.1,-.5),arrowprops={'arrowstyle':'->'})
a.set_xlim(-.7,4.9);a.set_ylim(-1.6,3.7)
fig.suptitle('Geometric answers preserve more than a Boolean',fontsize=17)
fig.savefig(out,dpi=150);plt.close(fig)
print(out)
