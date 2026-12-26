"""Computed projection extent and isolated binary32 scalar-depth storage model."""
from pathlib import Path
import json,math,os,sys,tempfile,xml.etree.ElementTree as ET
from projection_geometry import perspective,orthographic,ndc,storage_error

def main():
    out=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'figures';out.mkdir(parents=True,exist_ok=True)
    p=perspective(math.pi/2,1,.1,None);o=orthographic(-5,5,-5,5,.1,100)
    extent_distances=[1+i*.2 for i in range(96)]
    extents={'perspective':[ndc(p,(1,0,-d))[0]for d in extent_distances],'orthographic':[ndc(o,(1,0,-d))[0]for d in extent_distances]}
    distances=[.1*10**(i/20)for i in range(121)]
    results={name:[storage_error(d,reverse=reverse)for d in distances]for name,reverse in [('standard',False),('reversed',True)]}
    with tempfile.TemporaryDirectory(prefix='tech-projection-mpl-')as cache:
        os.environ['MPLCONFIGDIR']=cache
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        matplotlib.rcParams.update({'font.size':11,'svg.hashsalt':'tech-projection-geometry','axes.spines.top':False,'axes.spines.right':False})
        fig,axes=plt.subplots(1,3,figsize=(15,4.5),layout='constrained')
        for name,color in [('perspective','#2864a0'),('orthographic','#be4538')]:axes[0].plot(extent_distances,extents[name],label=name,color=color,lw=2)
        axes[0].set(xlabel='camera distance',ylabel='NDC x for fixed x = 1',title='A. Apparent extent agrees at distance 5');axes[0].axvline(5,color='#777777',ls=':',lw=1)
        for name,color in [('standard','#2864a0'),('reversed','#be4538')]:
            axes[1].semilogx(distances,[r['depth']for r in results[name]],color=color,label=name,lw=2)
            samples=[(d,r['relative_error'])for d,r in zip(distances,results[name])if 0<r['relative_error']<math.inf]
            axes[2].loglog([a for a,b in samples],[b for a,b in samples],color=color,label=name,lw=1.5)
        axes[1].set(xlabel='camera distance (log scale)',ylabel='ideal zero-to-one depth',title='B. Infinite far, near = 0.1')
        axes[2].set(xlabel='camera distance (log scale)',ylabel='relative reconstructed-distance error',title='C. Only final scalar storage rounded to float32')
        for ax in axes:ax.grid(alpha=.2);ax.legend(fontsize=9)
        fig.savefig(out/'projection-geometry.svg',metadata={'Date':None});fig.savefig(out/'projection-geometry.png',dpi=160,metadata={'Software':'Tech vault projection model'});plt.close(fig)
    ET.parse(out/'projection-geometry.svg')
    print(json.dumps({'extent_distances':extent_distances,'extents':extents,'storage_distances':distances,'storage_results':results,'scope':'One computed three-panel figure. Panel A matching transverse extent at focus distance5. PanelsB/C ideal infinite-far mapping then one scalar binary32roundtrip; no earlier float32pipeline/format/device/timing model. Exact zero errors omitted only from logarithmic error plot; raw results retained.'},indent=2))
if __name__=='__main__':main()
