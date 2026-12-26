"""Computed clipping and interpolation plots; one SVG/PNG pair, no GPU."""
from pathlib import Path
import os,json,sys,tempfile,xml.etree.ElementTree as ET
from homogeneous_geometry import clip_polygon,cartesian,perspective_scalar

def main():
    out=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'figures';out.mkdir(parents=True,exist_ok=True)
    triangle=[(-2,-.5,0,1),(0,2,0,1),(2,-.5,0,1)];clipped=clip_polygon(triangle)
    xs=[i/100 for i in range(101)];ys=[perspective_scalar((1-t,t),(1,4),(0,1))for t in xs]
    with tempfile.TemporaryDirectory(prefix='tech-homogeneous-mpl-')as cache:
        os.environ['MPLCONFIGDIR']=cache
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle
        matplotlib.rcParams.update({'font.size':12,'svg.hashsalt':'tech-homogeneous-geometry','axes.spines.top':False,'axes.spines.right':False})
        fig,axes=plt.subplots(1,2,figsize=(12,5.3),layout='constrained');ax=axes[0]
        tri=triangle+[triangle[0]];poly=clipped+[clipped[0]]
        ax.plot([v[0]for v in tri],[v[1]for v in tri],'--',color='#888888',label='original triangle; vertices outside')
        ax.add_patch(Rectangle((-1,-1),2,2,fill=False,lw=1.5,color='#444444',label='selected clip square'))
        ax.fill([v[0]for v in poly],[v[1]for v in poly],color='#2864a0',alpha=.25)
        ax.plot([v[0]for v in poly],[v[1]for v in poly],color='#2864a0',lw=2,label='retained polygon')
        ax.scatter([v[0]for v in triangle],[v[1]for v in triangle],color='#888888',s=35)
        ax.set(xlim=(-2.3,2.3),ylim=(-1.4,2.4),xlabel='x / w',ylabel='y / w',title='A. All vertices outside does not mean invisible');ax.set_aspect('equal');ax.grid(alpha=.2);ax.legend(loc='upper left',bbox_to_anchor=(0,-.16),fontsize=8)
        ax=axes[1];ax.plot(xs,xs,'--',color='#888888',label='screen-linear attribute');ax.plot(xs,ys,color='#2864a0',lw=2,label='perspective-correct attribute')
        ax.scatter([.5],[.2],color='#be4538',zorder=4);ax.annotate('screen midpoint: 0.2, not 0.5',(.5,.2),xytext=(.08,.55),arrowprops={'arrowstyle':'->','color':'#be4538'},color='#be4538')
        ax.set(xlim=(0,1),ylim=(0,1),xlabel='screen edge parameter',ylabel='interpolated scalar',title='B. Clip W = (1, 4), attribute = (0, 1)');ax.grid(alpha=.2);ax.legend(loc='upper left',fontsize=9)
        fig.savefig(out/'homogeneous-geometry.svg',metadata={'Date':None});fig.savefig(out/'homogeneous-geometry.png',dpi=160,metadata={'Software':'Tech vault homogeneous example'});plt.close(fig)
    ET.parse(out/'homogeneous-geometry.svg')
    print(json.dumps({'triangle':triangle,'clipped':clipped,'interpolation':{'screen_parameter':xs,'perspective_attribute':ys,'midpoint':perspective_scalar((.5,.5),(1,4),(0,1))},'scope':'One computed two-panel figure. Panel A has all input w=1,z=0; clip-plane geometry differs from perspective interpolation in panel B. No raster coverage/device/timing claim.'},indent=2))
if __name__=='__main__':main()
