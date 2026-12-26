"""Export three computed geometry panels; needs Matplotlib, no renderer/GPU.
Usage: python plot_vector_geometry.py [output_directory]
"""
from pathlib import Path
import json,os,sys,tempfile,xml.etree.ElementTree as ET
from vector_geometry import project,dot,length,reflect,cross,sub,triangle_area

def main():
    out=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'figures'
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='tech-vector-mpl-cache-')as cache:
        os.environ['MPLCONFIGDIR']=cache
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyArrowPatch
        matplotlib.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.hashsalt':'tech-vector-geometry'})
        fig,axes=plt.subplots(1,3,figsize=(15,4.5),layout='constrained')
        blue='#2864a0';red='#be4538';green='#348258';gray='#626870'
        def arrow(ax,start,end,color,label=None):
            ax.add_patch(FancyArrowPatch(start,end,arrowstyle='-|>',mutation_scale=15,linewidth=2,color=color,zorder=4))
            if label:ax.annotate(label,end,xytext=(5,5),textcoords='offset points',color=color)
        a=(-2,1,0);u=(1,0,0);p=project(a,u)
        ax=axes[0];ax.set_title('A. Signed projection onto a unit axis',pad=12)
        ax.axhline(0,color=gray,lw=.8);ax.axvline(0,color=gray,lw=.8)
        arrow(ax,(0,0),a[:2],red,'a = (-2, 1)');arrow(ax,(0,0),p[:2],blue,'projection')
        arrow(ax,(0,0),(1,0),gray,'u')
        ax.plot([a[0],p[0]],[a[1],p[1]],ls='--',color=gray)
        ax.text(-2.5,-.65,f'a · u = {dot(a,u):g}; projection length = {length(p):g}')
        ax.set(xlim=(-3,1.8),ylim=(-1,2),xlabel='x',ylabel='y');ax.set_aspect('equal');ax.grid(alpha=.18)
        i=(1,-1,0);n=(0,1,0);r=reflect(i,n)
        ax=axes[1];ax.set_title('B. Reflection with a unit normal',pad=12)
        ax.axhline(0,color=gray,lw=1.5);arrow(ax,(-1,1),(0,0),red)
        ax.text(-1.55,1.5,'incident I = (1, -1)',color=red)
        arrow(ax,(0,0),r[:2],blue);ax.text(.2,1.35,'R = (1, 1)',color=blue)
        arrow(ax,(0,0),n[:2],green);ax.text(-.55,1.15,'unit N',color=green)
        ax.text(-1.5,-.55,'I points toward the surface; R points away.')
        ax.set(xlim=(-1.7,1.7),ylim=(-.8,1.9),xlabel='x',ylabel='y');ax.set_aspect('equal');ax.grid(alpha=.18)
        vertices=[(0,0,0),(2,0,0),(.5,1.5,0)];e1=sub(vertices[1],vertices[0]);e2=sub(vertices[2],vertices[0]);normal=cross(e1,e2)
        ax=axes[2];ax.set_title('C. Ordered edges set normal orientation',pad=12)
        xy=[v[:2]for v in vertices]
        ax.fill([v[0]for v in xy],[v[1]for v in xy],color=blue,alpha=.08)
        for start,end in zip(xy,xy[1:]+xy[:1]):arrow(ax,start,end,blue)
        for label,(x,y),offset in zip(['P0','P1','P2'],xy,[(-.22,-.18),(.06,-.15),(-.15,.12)]):ax.text(x+offset[0],y+offset[1],label)
        ax.text(1.25,1.2,'normal +Z\nout of page',color=green)
        ax.text(-.15,2,f'e1 × e2 = (0, 0, {normal[2]:g})')
        ax.text(-.15,-.55,f'Area = {triangle_area(*vertices):g}; swapping P1/P2 reverses N.')
        ax.set(xlim=(-.5,2.7),ylim=(-.8,2.25),xlabel='x',ylabel='y');ax.set_aspect('equal');ax.grid(alpha=.18)
        fig.suptitle('Vector operations encode different geometric contracts',fontsize=16)
        fig.savefig(out/'vector-geometry.svg',metadata={'Date':None,'Creator':'Technical encyclopedia vector geometry fixture'})
        fig.savefig(out/'vector-geometry.png',dpi=160,metadata={'Software':'Technical encyclopedia vector geometry fixture'})
        plt.close(fig)
        ET.parse(out/'vector-geometry.svg')
        print(json.dumps({'Matplotlib':matplotlib.__version__,'Python':sys.version.split()[0],'panels':3,'projection':{'a':a,'unit_axis':u,'signed_component':dot(a,u),'projection':p,'projection_length':length(p)},'reflection':{'incident':i,'unit_normal':n,'reflected':r},'triangle':{'vertices':vertices,'cross':normal,'area':triangle_area(*vertices)},'scope':'Computed geometric illustration, one SVG/PNG figure pair; no hardware timing, rasterizer culling, renderer or GPU observation. Arrows use declared right-handed XY plane, +Z out of page.','cleanup':'Figure closed and owned Matplotlib cache removed; private plotting environment retained for later graphics chapters.'},indent=2))
if __name__=='__main__':main()
