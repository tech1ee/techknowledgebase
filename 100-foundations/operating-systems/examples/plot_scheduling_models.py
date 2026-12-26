"""Render a proportional timeline from the declared models;requires Matplotlib.

Outputs a PNG+SVG next to the chapter's figures unless --output is supplied.
No OS scheduler trace or benchmark is used.
"""
import argparse
import json
import os
from pathlib import Path
import tempfile
from scheduling_models import Job,simulate


def render(output):
    with tempfile.TemporaryDirectory(prefix='tech-scheduling-mpl-') as cache:
        # Isolate generated font/style cache from any existing user's resources.
        os.environ['MPLCONFIGDIR']=cache
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.patches import Patch
        plt.rcParams.update({'font.size':11,'svg.fonttype':'none'})
        jobs=[Job('A',0,24),Job('B',0,3),Job('C',0,3)]
        cases=[('FCFS',simulate(jobs,'FCFS')),('SJF',simulate(jobs,'SJF')),('RR, quantum 4',simulate(jobs,'RR',quantum=4))]
        colors={'A':'#245b86','B':'#197367','C':'#e7bd50'}
        fig,axis=plt.subplots(figsize=(12.0,4.7),layout='constrained')
        for row,(name,result)in zip((2,1,0),cases):
            assert sum(end-start for _,start,end in result['segments'])==30
            assert result['segments'][0][1]==0 and result['segments'][-1][2]==30
            for job,start,end in result['segments']:
                axis.barh(row,end-start,left=start,height=.5,color=colors[job],edgecolor='white',linewidth=1.4,zorder=3)
                axis.text((start+end)/2,row,job,ha='center',va='center',color='#172c3a'if job=='C'else'white',weight='bold',zorder=4)
        axis.set_yticks((2,1,0),[f'{name}\nmean wait {r["mean_waiting"]:.2f}'for name,r in cases])
        axis.set_xlim(0,30);axis.set_xticks(range(0,31,5));axis.set_ylim(-.65,2.7)
        axis.grid(axis='x',alpha=.25,zorder=0);axis.set_axisbelow(True)
        axis.set_xlabel('Modeled time units — these are not measurements')
        axis.set_title('Same 30 CPU units, different waiting and first-dispatch times\nAll jobs arrive at 0; bursts A=24, B=3, C=3; one CPU; zero scheduling overhead',loc='left',pad=18)
        axis.legend(handles=[Patch(color=colors[x],label=f'Job {x}')for x in ('A','B','C')],loc='lower right',ncol=3,frameon=False)
        for side in ('top','right','left'):axis.spines[side].set_visible(False)
        axis.tick_params(axis='y',length=0)
        output=Path(output);output.mkdir(parents=True,exist_ok=True)
        paths=[output/'scheduling-model-comparison.png',output/'scheduling-model-comparison.svg']
        fig.savefig(paths[0],dpi=170);fig.savefig(paths[1],metadata={'Date':None});plt.close(fig)
        result={'matplotlib':matplotlib.__version__,'cases':{name:r for name,r in cases},'files':[str(p)for p in paths],
                'checks':'Each timeline totals30CPUunits and spans0..30;bar positions come directly from checked model segments. Consecutive A slices are dispatch intervals,not proven context switches.',
                'scope':'Declared single-CPU/known-burst/zero-overhead model;no Linux trace,policy measurement or performance claim.'}
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default=str(Path(__file__).resolve().parents[1]/'figures'))
    args=parser.parse_args();print(json.dumps(render(args.output),indent=2))
