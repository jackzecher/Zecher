"""Matched clock comparison. Recreate the figure from compressed records only."""
from figures import plt,teal,rust,muted,grid,ink
from pathlib import Path
import numpy as np
from record import SEEDS, read
import sys


def series(rows,clock,late=False,band=None):
    for n in (1,2,4,8,16,32,64,128,256,512):
        a = [r for r in rows if r['rule']=='water' and r['clock']==('dated' if n==1 else clock)
             and r['turns']==n and (r['step']==332)==late and r.get('bar',{}).get('band_m')==band]
        if not a:
            continue
        assert len(a)==(1 if late else 5)
        volumes = [sum(r[k+'_m3'] for r in a)/1.e6 for k in ['rock','wave','export']]
        share = 100*sum(r['final']['bad'][1] for r in a)/sum(r['final']['flow'] for r in a)
        diff = max(r.get('previous',{}).get('max_m',np.nan) for r in a)
        yield [n,*volumes,share,diff]


def draw(folder,dest):
    fig,axes = plt.subplots(2,2,figsize=(11,7),sharex=True,sharey='row')
    fig.subplots_adjust(left=.10,right=.96,bottom=.165,top=.775,hspace=.23,wspace=.10)
    fig.text(.062,.925,'What changes when the shore moves?',fontsize=22,weight='bold')
    fig.text(.062,.866,'Same river load and 25,000 years per state. Five ice-free states per island. Both clocks end at the same level.',color=muted)
    for j,seed in enumerate(SEEDS):
        rows = read(folder,'T5'+str(seed))
        axes[0,j].set_title('Island '+str(seed),weight='bold',fontsize=12,pad=10,color=ink)
        for label,tag,color in [('Changing sea','dated',rust),('Fixed final level','fixed',teal)]:
            x,rock,wave,out,pct,delta = np.array(list(series(rows,tag))).T
            for i,y in enumerate((rock,pct)):
                ax = axes[i,j]
                ax.plot(np.log2(x),y,'o-',color=color,ms=5,label=label,lw=2)
                ax.set_axisbelow(True)
                ax.grid(axis='y',color=grid)
                ax.set_xticks(range(10),[str(2**t) for t in range(10)],fontsize=9)
        axes[1,j].set_xlabel('Wave turns per state',labelpad=8)
        axes[0,j].set_yscale('log')
        axes[0,j].set_ylim(150,5200)
        axes[0,j].set_yticks([200,500,1000,2000,4000],['200','500','1,000','2,000','4,000'])
        axes[1,j].set_ylim(0,11)
    axes[0,0].set_ylabel('Rock cut, million m³\nLog scale',labelpad=9)
    axes[1,0].set_ylabel('Uphill warning, % of flow',labelpad=9)
    axes[0,1].legend(frameon=False)
    fig.text(.062,.04,'Rock volume sums the five trials. Warning weights use the original discharges. The fixed-level series ends at 32 turns.',color=muted,fontsize=9.5)
    fig.savefig(dest,dpi=140)
    plt.close(fig)


if __name__=='__main__':
    draw(Path(sys.argv[1]),Path(sys.argv[2]))
