"""Small cut channels beside the steepness of the ground: real squares and our three valleys, before and after.  chart_rivers.py FOLDER OUT"""
import sys,json,numpy as np
from pathlib import Path
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
E=Path(sys.argv[1]);R=json.load(open(E/'real.json'))['squares'];O=json.load(open(E/'ours.json'))
INK,SOFT,GRID='#22262b','#5d656e','#e4e7ea';BLUE,ORANGE='#257de0','#f47230'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'text.color':INK,'axes.labelcolor':SOFT,'xtick.color':SOFT,'ytick.color':SOFT})
CL=(('0','0 to 6°'),('6','6 to 15°'),('15','15 to 30°'),('30','over 30°'));f,ax=plt.subplots(1,3,figsize=(13,4.7),dpi=150,sharey=True)
SER=((dict(spacing_m=20,rules='old',rock='today',years=22000),ORANGE,'o','Ours today: points 20 m apart, old rules'),(dict(spacing_m=2,rules='wgfsrdlhbkctm',rock='cracks,layers,mass',years=22000),BLUE,'D','Ours: points 2 m apart, new rules'))
for a,(kind,t) in zip(ax,(('steep','Steep valley'),('mountain','Mountain valley'),('lowland','Lowland valley'))):
    real={c:[q['cut_dens_'+c] for q in R if q['kind']==kind and q['cell_m']==1.8 and q.get('cut_dens_'+c) is not None and q.get('land_'+c,0)>=.02] for c,_ in CL}
    here=[c for c in CL if len(real[c[0]])>=3 and any((r['counts'].get('land_'+c[0]) or 0)>=.02 for r in O.values() if r['kind']==kind)]
    for x,(c,_) in enumerate(here):
        k='cut_dens_'+c;v=real[c];lo,hi,m=*np.percentile(v,[10,90]),np.mean(v);a.add_patch(plt.Rectangle((x-.34,lo),.68,hi-lo,color=INK,alpha=.10,lw=0));a.plot([x-.34,x+.34],[m,m],color=INK,lw=2)
        for j,(w,col,mk,_) in enumerate(SER):
            y=[r['counts'][k] for r in O.values() if r['kind']==kind and all(r[p]==q for p,q in w.items()) and r['counts'].get(k) is not None];n=len(y)
            if n:a.scatter(x+(j-.5)*.24+.05*(np.arange(n)-(n-1)/2),y,s=64,marker=mk,color=col,ec='white',lw=1.3,zorder=3,clip_on=False)
    a.set_title(t,loc='left',fontsize=12,color=INK,pad=10);a.set_xticks(range(len(here)),[c[1] for c in here]);a.set_xlim(-.5,len(here)-.5);a.set_ylim(0,10);a.yaxis.grid(True,color=GRID,lw=1);a.set_axisbelow(True)
    for s in('top','right','left'):a.spines[s].set_visible(False)
    a.spines['bottom'].set_color(GRID);a.tick_params(length=0,pad=6);a.set_xlabel('steepness of the ground')
ax[0].set_ylabel('cut channels, km per km²');L=plt.Line2D
h=[L([],[],color=INK,lw=2),plt.Rectangle((0,0),1,1,color=INK,alpha=.10,lw=0)]+[L([],[],color=c,lw=0,marker=m,ms=8,mec='white') for _,c,m,_ in SER]
f.legend(h,['Real ground held at 2 m, average','8 in 10 real squares']+[s[3] for s in SER],loc='lower center',ncol=4,frameon=False,fontsize=10,handletextpad=.6,columnspacing=1.8);f.tight_layout(rect=(0,.08,1,1));f.savefig(sys.argv[2],facecolor='white');print(sys.argv[2])
