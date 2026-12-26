"""Compare angular parameterization on the same fixed-axis orientation arc."""
from pathlib import Path
import math,json,os,sys,tempfile,xml.etree.ElementTree as ET
from quaternion_geometry import axis_angle,slerp,nlerp,angular_distance

def main():
    out=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'figures';out.mkdir(parents=True,exist_ok=True)
    identity=(1,0,0,0);end=axis_angle((0,0,1),math.radians(120));ts=[i/100 for i in range(101)]
    angles={name:[math.degrees(angular_distance(identity,fn(identity,end,t)))for t in ts]for name,fn in [('slerp',slerp),('nlerp',nlerp)]}
    mids=[(a+b)/2 for a,b in zip(ts,ts[1:])];speeds={name:[(b-a)/.01 for a,b in zip(values,values[1:])]for name,values in angles.items()}
    with tempfile.TemporaryDirectory(prefix='tech-quaternion-mpl-')as cache:
        os.environ['MPLCONFIGDIR']=cache
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        matplotlib.rcParams.update({'font.size':12,'svg.hashsalt':'tech-quaternion-interpolation','axes.spines.top':False,'axes.spines.right':False})
        fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
        for name,color in [('slerp','#2864a0'),('nlerp','#be4538')]:
            axes[0].plot(ts,angles[name],label=name,color=color,lw=2)
            axes[1].plot(mids,speeds[name],label=name,color=color,lw=2)
        axes[0].set(xlabel='linear time parameter t',ylabel='rotation angle (degrees)',title='A. Same axis and endpoints; different timing')
        axes[1].set(xlabel='interval midpoint t',ylabel='degrees per unit t',title='B. Angular speed from 0.01-wide intervals')
        for ax in axes:ax.grid(alpha=.2);ax.legend()
        fig.suptitle('Identity to +120° about Z along a shortest orientation arc',fontsize=14)
        fig.savefig(out/'quaternion-interpolation.svg',metadata={'Date':None});fig.savefig(out/'quaternion-interpolation.png',dpi=160,metadata={'Software':'Tech vault quaternion example'});plt.close(fig)
    ET.parse(out/'quaternion-interpolation.svg')
    print(json.dumps({'t':ts,'angles_degrees':angles,'midpoints':mids,'interval_angular_speeds':speeds,'scope':'Computed fixed-axis interpolation, no GPU/timing benchmark. Speeds are finite interval angle differences per parameter unit; with t linear in time the scale converts to physical angular speed. No near-identical fallback used for these endpoints.'},indent=2))
if __name__=='__main__':main()
