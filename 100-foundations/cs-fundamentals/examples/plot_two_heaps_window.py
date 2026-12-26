"""Count physical queue records in two model variants; no timing/byte profiling."""
from pathlib import Path
import hashlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from two_heaps_models import SlidingMedian

width=7
bounded=SlidingMedian(width)
unbounded=SlidingMedian(width,compact=False)
x=[];small=[];large=[];live=[]
for value in range(600):
    bounded.push(value);unbounded.push(value)
    x.append(value+1);small.append(bounded.physical);large.append(unbounded.physical);live.append(len(bounded.live))
assert max(small)<=2*width
assert large[-1]>50*width
plt.rcParams.update({'font.size':11,'svg.hashsalt':'two-heaps-window-state','svg.fonttype':'none'})
fig,axes=plt.subplots(1,2,figsize=(10.5,4.4),layout='constrained')
axes[0].plot(x,large,label='No rebuilding',color='#c13c3c')
axes[0].plot(x,small,label='Bounded rebuilding',color='#2463bf')
axes[0].set_title('Physical retention across the same history')
axes[0].set_ylabel('Queued records')
axes[0].legend(loc='upper left')
axes[1].plot(x[:80],small[:80],label='Physical records',color='#2463bf')
axes[1].plot(x[:80],live[:80],label='Live observations',color='#3b7a47',linestyle=':')
axes[1].axhline(2*width,label='Post-update bound: 2W = 14',color='#7552a3',linestyle='--')
axes[1].set_ylim(0,16);axes[1].set_title('Bounded variant: first 80 observations');axes[1].legend(loc='lower right',fontsize=9)
for ax in axes:
    ax.set_xlabel('Observations processed');ax.grid(alpha=.2)
fig.suptitle('Width seven: logical expiration alone does not bound physical queues',fontsize=13)
folder=Path(__file__).resolve().parent.parent/'figures';folder.mkdir(exist_ok=True)
fig.savefig(folder/'two-heaps-window-state.png',dpi=150)
fig.savefig(folder/'two-heaps-window-state.svg',metadata={'Date':None})
plt.close(fig)
print(json.dumps({'renderer':'Matplotlib','version':matplotlib.__version__,'figures':1,'model_assertions':2,'width':width,'observations':len(x),'last_unbounded_records':large[-1],'max_bounded_post_update_records':max(small),'bounded_rebuilds':bounded.rebuilds,'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'model_sha256':hashlib.sha256((Path(__file__).parent/'two_heaps_models.py').read_bytes()).hexdigest(),'scope':'Actual model queue-entry counts on synthetic monotone input; not allocated bytes, timing or production observations.'}))
