"""A declared half-open schedule and its allocated/live state; not a clock benchmark."""
from pathlib import Path
import hashlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from interval_models import allocate_rooms,sweep_trace,minMeetingRooms

rows=[[0,10],[1,2],[11,12]]
count,ids=allocate_rooms(rows)
peak,trace=sweep_trace(rows)
assert (count,ids)==(2,[0,1,1])
assert peak==2 and trace[-1][2]==0
states={time:active for time,_,active in trace}
times=sorted(states)
occupancy=[states[t] for t in times]
allocated=[minMeetingRooms([row for row in rows if row[0]<=t])for t in times]
plt.rcParams.update({'font.size':11,'svg.hashsalt':'interval-room-timeline','svg.fonttype':'none'})
fig,axes=plt.subplots(2,1,figsize=(10,5.6),sharex=True,layout='constrained')
colors=['#2463bf','#c56b20']
for identity,((start,end),room)in enumerate(zip(rows,ids)):
    axes[0].plot([start,end],[room,room],color=colors[room],linewidth=10,solid_capstyle='butt')
    axes[0].plot(start,room,'o',color=colors[room],markersize=7)
    axes[0].plot(end,room,'o',color=colors[room],markerfacecolor='white',markersize=7)
    axes[0].annotate(f'Booking {identity}: [{start},{end})',((start+end)/2,room),xytext=(0,14),textcoords='offset points',ha='center',fontsize=10)
axes[0].set_yticks([0,1],['Room 0','Room 1']);axes[0].set_ylim(-.35,1.65)
axes[0].set_title('Half-open bookings assigned to two reusable rooms')
axes[1].step(times,occupancy,where='post',label='Currently active',color='#2463bf',linewidth=2)
axes[1].step(times,allocated,where='post',label='Rooms allocated so far',color='#9b4778',linestyle='--',linewidth=2)
axes[1].set_ylim(-.15,2.6);axes[1].set_yticks([0,1,2]);axes[1].set_ylabel('Count');axes[1].set_xlabel('Coordinate (declared time units)');axes[1].legend(loc='lower left')
axes[1].set_title('The final allocation is two even when the last busy period uses one')
for ax in axes:ax.set_xlim(-.5,12.6);ax.grid(axis='x',alpha=.25)
folder=Path(__file__).resolve().parent.parent/'figures';folder.mkdir(exist_ok=True)
fig.savefig(folder/'interval-room-timeline.png',dpi=150)
fig.savefig(folder/'interval-room-timeline.svg',metadata={'Date':None});plt.close(fig)
print(json.dumps({'renderer':'Matplotlib','version':matplotlib.__version__,'figures':1,'model_assertions':2,'bookings':rows,'room_count':count,'room_ids':ids,'times':times,'active_counts':occupancy,'allocated_counts':allocated,'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'model_sha256':hashlib.sha256((Path(__file__).parent/'interval_models.py').read_bytes()).hexdigest(),'scope':'Coordinate and algorithm-state model; not real calendar/SQL execution, throughput or physical-memory measurement.'}))
