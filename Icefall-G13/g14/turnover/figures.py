"""Data drawings for the T1, T2 and T4 matched experiments."""
from pathlib import Path
import sys
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from record import read

ink = '#132c3a'
muted = '#48606e'
grid = '#d8e3e7'
paper = '#f8faf9'
blue = '#48628d'
rust = '#b6421a'
teal = '#087b74'
sand = '#dc9341'
mpl.rcParams.update({'text.color':ink,'axes.labelcolor':muted,'axes.edgecolor':grid,
                     'xtick.color':muted,'ytick.color':muted,'axes.facecolor':paper,
                     'figure.facecolor':paper,'font.size':10,'font.family':'DejaVu Sans',
                     'axes.spines.top':False,'axes.spines.right':False})


def write(folder):
    out = folder.parent
    fig = plt.figure(figsize=(11.2,7.4))
    fig.text(.066,.94,'Where the downhill route breaks',size=23,weight='bold')
    fig.text(.067,.891,'Each warning is assigned to the last crossing of the 8 cm threshold on the original route, weighted by discharge.',size=10.5,color=muted)
    ax = fig.add_axes([.227,.605,.705,.188])
    for j,(label,color) in enumerate(zip(('Earlier processes','Wave cutting','Deposition','Spreading'),
                                         (blue,sand,rust,teal))):
        x = [.073,.33,.55,.758][j]
        fig.text(x,.828,'■',color=color,size=14)
        fig.text(x+.024,.83,label,size=11)
    labels = []
    for i,name in enumerate(('281115_0','281115_1','321492_0','321492_1')):
        a = read(folder,'t'+name)['rows']
        labels.append(name[:-2]+('   native' if name[-1]=='0' else '   portable'))
        weights = np.sum([np.asarray(r['last_final'][1])[:,1] for r in a],axis=0)
        pct = 100*np.r_[weights[:-3].sum(),weights[-3:]]/weights.sum()
        left = 0
        for j,(p,color) in enumerate(zip(pct,(blue,sand,rust,teal))):
            ax.barh(3-i,p,left=left,height=.79,color=color)
            ax.text(left+p/2,3-i,f'{p:.1f}%',ha='center',va='center',weight='bold',
                    color=ink if j==1 else 'white',size=8.5 if j==0 else 10.5)
            left += p
    ax.set(xlim=(0,100),yticks=[3,2,1,0],yticklabels=labels,xticks=[])
    ax.tick_params(length=0,pad=10,labelsize=11)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.text(.067,.55,'Pooled across 332 dates per history. The same flow may cross several links.',color=muted)
    fig.text(.066,.459,'Refreshing the water map exposed extreme piles',size=18,weight='bold')
    for col,seed in enumerate((281115,321492)):
        ax = fig.add_axes([.10+.48*col,.14,.37,.236])
        ax.set_title(str(seed),loc='left',weight='bold',pad=7,size=12)
        ax.set(xlim=(11,2.7),ylim=(0,12.5),xticks=[11,9,7,5,2.7],yticks=[0,3,6,9,12])
        ax.grid(color=grid,axis='y',lw=.8)
        ax.set_axisbelow(True)
        for k,c in enumerate((teal,rust)):
            rows = read(folder,f'w{seed}_{k}')['rows']
            t = 11.-np.arange(1,333)*.025
            z = np.array([a['max_m']/1000. for a in rows])
            ax.plot(t,z,lw=1.35,c=c,alpha=.94,label=('Native','Portable')[k])
            i = z.argmax()
            ax.scatter(t[i],z[i],s=24,color=c,zorder=3)
            ax.text(t[i]+.14,z[i]+.08,f'{z[i]:.2f}',color=c,size=9,ha='right',weight='bold')
        ax.set_xlabel('Million years before present')
        if col==0:
            ax.set_ylabel('Highest point (km)')
            ax.legend(frameon=False,loc='upper left',ncol=2,fontsize=9)
    fig.text(.065,.031,'T1 and T2   /   120 m nominal mesh   /   Transient peaks are model failures. The histories stop 2.7 million years ago.',color=muted,size=9.5)
    fig.savefig(out/'trace.png',dpi=142)
    plt.close(fig)


if __name__=='__main__':
    write(Path(sys.argv[1]))
