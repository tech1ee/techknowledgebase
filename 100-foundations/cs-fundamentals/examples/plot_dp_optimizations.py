"""Export an analytic envelope and counted search work, never elapsed timing."""
from pathlib import Path
import json,os,tempfile
from dp_optimization_models import partition_squared,adjacent_merge


def render():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    sizes=[8,16,32,64]
    data=[]
    for n in sizes:
        values=list(range(1,n+1))
        p=partition_squared(values,4);q=partition_squared(values,4,fast=False)
        a=adjacent_merge(values);b=adjacent_merge(values,fast=False)
        assert p.cost==q.cost and a.cost==b.cost
        data.append({'n':n,'partition_monotone':p.evaluations,'partition_reference':q.evaluations,'merge_knuth':a.evaluations,'merge_reference':b.evaluations})
    fig,axes=plt.subplots(1,3,figsize=(16,4.7),layout='constrained')
    xs=[i/10 for i in range(501)]
    rates=[(10,50,'A = 50 + 10x'),(5,100,'B = 100 + 5x'),(2,200,'C = 200 + 2x')]
    for slope,intercept,label in rates:axes[0].plot(xs,[slope*x+intercept for x in xs],label=label,alpha=.7)
    axes[0].plot(xs,[min(m*x+b for m,b,_ in rates)for x in xs],color='black',lw=3,label='Minimum envelope')
    axes[0].scatter([10,100/3],[150,800/3],color='black',zorder=5)
    axes[0].annotate('A/B tie: x = 10',(10,150),xytext=(1,350),arrowprops={'arrowstyle':'->'},fontsize=9)
    axes[0].annotate('B/C tie: x = 100/3',(100/3,800/3),xytext=(24,460),arrowprops={'arrowstyle':'->'},fontsize=9)
    axes[0].set(title='Only active intersections change the winner',xlabel='Hypothetical distance x',ylabel='Hypothetical cost units')
    axes[0].legend(fontsize=8,loc='upper left');axes[0].set_ylim(0,600)
    for ax,optimized,reference,title in [(axes[1],'partition_monotone','partition_reference','Four nonempty squared-sum groups'),(axes[2],'merge_knuth','merge_reference','Adjacent binary merging')]:
        ax.plot(sizes,[d[reference]for d in data],'o-',label='Unrestricted reference')
        ax.plot(sizes,[d[optimized]for d in data],'s-',label='Proved search bounds')
        ax.set(title=title,xlabel='n; input weights are 1 through n',ylabel='Actual candidate evaluations',yscale='log')
        ax.set_xticks(sizes);ax.legend(fontsize=8)
    for ax in axes:ax.grid(alpha=.2)
    fig.suptitle('An analytic envelope and counted candidates — not measured runtime',fontsize=13)
    out=Path(__file__).resolve().parents[3]/'900-system/_audits/diagrams-2026-10-30/dpo-envelope-candidates.png'
    fig.savefig(out,dpi=150);plt.close(fig)
    return {'figure':str(out),'Matplotlib':matplotlib.__version__,'models':data,'scope':'Hypothetical affine tariffs and actual candidate counters on declared inputs. No elapsed-time,production-cost or asymptotic measurement claim.'}


if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='tech-dpo-mpl-config-')as folder:
        os.environ['MPLCONFIGDIR']=folder
        print(json.dumps(render(),indent=2))
