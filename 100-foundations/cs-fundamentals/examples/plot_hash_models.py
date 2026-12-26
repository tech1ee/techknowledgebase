"""Computed probability and finite-layout counts, not performance measurements."""
from pathlib import Path
import tempfile,os
with tempfile.TemporaryDirectory(prefix='tech-hash-mpl-') as directory:
    os.environ['MPLCONFIGDIR']=directory
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from hash_models import collision_probability,StaticPerfectMap
    figure,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained')
    x=list(range(71));y=[float(collision_probability(365,n))for n in x]
    axes[0].plot(x,y,color='#1d6090',label='Exact independent uniform model')
    axes[0].axhline(.5,color='#777',linestyle='--',label='One-half probability')
    for n,offset in [(19,(-75,-35)),(23,(12,30))]:
        value=y[n];axes[0].scatter([n],[value],color='#ad3d30',zorder=3)
        axes[0].annotate(f'n={n}: {value:.3f}',(n,value),xytext=offset,textcoords='offset points',arrowprops={'arrowstyle':'->','color':'#555'})
    axes[0].set(title='Collisions appear before the array is full',xlabel='Independent draws into 365 buckets',ylabel='Probability of at least one collision',ylim=(0,1))
    axes[0].legend(loc='lower right',fontsize=8)
    table=StaticPerfectMap([(0,None),(4,'b'),(8,'c'),(12,'d')])
    assert table.first==(1,0) and table.secondary_slots()==16
    axes[1].bar([-.18,.82,1.82,2.82],[4,0,0,0],width=.36,label='Member keys',color='#1d6090')
    axes[1].bar([.18,1.18,2.18,3.18],[16,0,0,0],width=.36,label='Secondary slots',color='#d58a36')
    axes[1].set(title='One valid finite two-level layout',xlabel='First-level bucket',ylabel='Count (not bytes)',xticks=range(4),yticks=[0,4,8,12,16],ylim=(0,18))
    axes[1].text(.22,16.3,'16 slots = 4n for n = 4',fontsize=9)
    axes[1].legend(loc='upper right',fontsize=9)
    figure.suptitle('Probability and allocation answer different questions',fontsize=14)
    destination=Path(__file__).resolve().parent.parent/'figures'/'hash-probability-layout'
    figure.savefig(destination.with_suffix('.svg'),metadata={'Date':None})
    figure.savefig(destination.with_suffix('.png'),dpi=160)
    plt.close(figure)
