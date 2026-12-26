"""Computed X-Z plane views of T*R and R*T; no GPU rendering or timings."""
from pathlib import Path
import math,json,os,sys,tempfile,xml.etree.ElementTree as ET
from matrix_geometry import apply,multiply,rotation_y,translation

def main():
    out=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'figures'
    out.mkdir(parents=True,exist_ok=True)
    t=translation(2,0,0);r=rotation_y(math.pi/2)
    corners=[(0,0,0,1),(1,0,0,1),(1,0,1,1),(0,0,1,1),(0,0,0,1)]
    panels=[]
    with tempfile.TemporaryDirectory(prefix='tech-matrix-mpl-cache-')as cache:
        os.environ['MPLCONFIGDIR']=cache
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        matplotlib.rcParams.update({'font.size':12,'svg.hashsalt':'tech-matrix-order','axes.spines.top':False,'axes.spines.right':False})
        fig,axes=plt.subplots(1,2,figsize=(11,5),layout='constrained')
        for ax,label,m in zip(axes,['T · R: rotate, then world translation','R · T: translate, then rotate about zero'],[multiply(t,r),multiply(r,t)]):
            points=[apply(m,p)for p in corners];origin=apply(m,(0,0,0,1));basis=apply(m,(1,0,0,1))
            ax.plot([p[0]for p in corners],[p[2]for p in corners],'--',color='#888888',label='original square')
            ax.fill([p[0]for p in points],[p[2]for p in points],alpha=.2,color='#2864a0')
            ax.plot([p[0]for p in points],[p[2]for p in points],color='#2864a0',lw=2,label='transformed square')
            ax.scatter([origin[0]],[origin[2]],color='#be4538',s=55,zorder=5,label='transformed local origin')
            ax.annotate('',xy=(basis[0],basis[2]),xytext=(origin[0],origin[2]),arrowprops={'arrowstyle':'->','color':'#be4538','lw':2})
            ax.text(origin[0]+.12,origin[2]+.12,f'origin → ({origin[0]:.0f}, {origin[2]:.0f})',color='#be4538')
            ax.axhline(0,color='#444444',lw=.7);ax.axvline(0,color='#444444',lw=.7)
            ax.set(xlim=(-.6,3.7),ylim=(-3.6,1.7),xlabel='world x',ylabel='world z',title=label);ax.set_aspect('equal');ax.grid(alpha=.2)
            panels.append({'label':label,'origin':origin,'corners':points})
        axes[0].legend(loc='lower left',fontsize=9)
        fig.suptitle('Same factors, different maps: +90° about Y and translation (2, 0, 0)',fontsize=14)
        fig.savefig(out/'matrix-order.svg',metadata={'Date':None});fig.savefig(out/'matrix-order.png',dpi=160,metadata={'Software':'Tech vault matrix-order example'})
        plt.close(fig)
    ET.parse(out/'matrix-order.svg')
    print(json.dumps({'panels':panels,'scope':'Computed geometry, x-z view; red arrow is transformed local +X. Right-handed +Y rotation. Original and transformed squares lie in y=0. Not pixel/device rendering.'},indent=2))
if __name__=='__main__':main()
