"""Shore features against the distance between points: real coasts held at each spacing, and ours formed at each.  chart.py FOLDER OUT"""
import sys,json,numpy as np
from pathlib import Path
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
E=Path(sys.argv[1]);C=json.load(open(E/'real.json'))['coasts'];O=json.load(open(E/'ours.json'));CELL={20:18.46,10:9.23,5:4.615,2:1.846};P=(20,10,5,2)
INK,SOFT,GRID='#22262b','#5d656e','#e4e7ea';BLUE,ORANGE,AQUA='#257de0','#f47230','#00b894'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'text.color':INK,'axes.labelcolor':SOFT,'xtick.color':SOFT,'ytick.color':SOFT})
f,ax=plt.subplots(1,4,figsize=(15,4.5),dpi=150);X=range(4)
pick=lambda m,rock:[o for o in O.values() if o['spacing_m']==m and o['rock']==rock and o['rules']=='adapted' and o['step']==1 and (o['fix']=='none' or rock=='finer')]
for a,(k,t,u,rockonly) in zip(ax,(('islets','Islets','per km of shore; ours: rock only',1),('gullies_10','Gullies through the 10 m contour','per km of shore',0),('rough2_30','Fine roughness of steep slopes','metres, 2 m scale',0),('inlets_20m','Narrow inlets','per km of shore; ours: nearly all loose ground',0))):
    v=[[r[k] for r in C if abs(r['cell']-CELL[m])<.01 and r[k] is not None] for m in P];a.fill_between(X,[np.percentile(x,10) for x in v],[np.percentile(x,90) for x in v],color=BLUE,alpha=.14,lw=0);a.plot(X,[np.mean(x) for x in v],color=BLUE,lw=2,marker='o',ms=6,mec='white',mew=1.5)
    for rock,col,mk,dx in(('today',ORANGE,'o',-.09),('finer',AQUA,'D',.11)):
        for x,m in zip(X,P):
            y=[o['split']['settled'][k][0] if rockonly else o['shore'][k] for o in pick(m,rock)];n=len(y)
            if n:a.scatter(x+dx+.06*(np.arange(n)-(n-1)/2),y,s=58 if mk=='o' else 52,marker=mk,color=col,ec='white',lw=1.3,zorder=3,clip_on=False)
    a.set_title(t,loc='left',fontsize=12,color=INK,pad=24);a.text(0,1.04,u,transform=a.transAxes,color=SOFT,fontsize=9.5);a.set_xticks(list(X),[f'{m} m' for m in P]);a.set_xlim(-.4,3.4);a.set_ylim(0,None);a.grid(axis='y',color=GRID,lw=.8);a.set_axisbelow(True)
    for s in('top','right','left'):a.spines[s].set_visible(False)
    a.spines['bottom'].set_color(GRID);a.tick_params(length=0,pad=6)
L=plt.Line2D;h=[L([],[],color=BLUE,lw=2,marker='o',ms=6,mec='white'),plt.Rectangle((0,0),1,1,color=BLUE,alpha=.14,lw=0),L([],[],color=ORANGE,lw=0,marker='o',ms=8,mec='white'),L([],[],color=AQUA,lw=0,marker='D',ms=7.5,mec='white')]
f.legend(h,['Real coasts held at that spacing, average of 20','8 in 10 of them','Ours, rock as it is today (one mark per run)','Ours, finer cracks and layers'],loc='lower center',ncol=4,frameon=False,fontsize=10.5);f.text(.5,.115,'Distance between points',ha='center',color=SOFT);plt.subplots_adjust(left=.035,right=.99,top=.82,bottom=.245,wspace=.17);plt.savefig(sys.argv[2])
