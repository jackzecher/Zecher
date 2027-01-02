"""Height against width of every islet: twenty real coasts held at 2 m, and ours formed at 2 m with finer rock.  shape.py FOLDER OUT"""
import sys,json,numpy as np
from pathlib import Path
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
E=Path(sys.argv[1]);r=json.load(open(E/'real_islets.json'))['1.846'];O=json.load(open(E/'ours.json'));INK,SOFT,GRID='#22262b','#5d656e','#e4e7ea';BLUE,AQUA='#257de0','#00b894'
q=[(v['m2'],v['height_m']) for o in O.values() if o['spacing_m']==2 and o['rock']=='finer' for v in o['rock_islets'] if 60<=v['x']<1860 and 60<=v['y']<1860];wide=lambda a:2*np.sqrt(np.array(a)/np.pi)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':INK,'axes.labelcolor':SOFT,'xtick.color':SOFT,'ytick.color':SOFT});f,a=plt.subplots(figsize=(9,5.4),dpi=150)
x=np.geomspace(2,30,50);a.plot(x,x,color='#9aa3ab',lw=1.2,ls=(0,(4,3)),zorder=1);a.text(22.5,26.2,'as tall as wide',color=SOFT,fontsize=10,ha='right')
a.scatter(wide([v[3] for v in r]),[v[4] for v in r],s=52,color=BLUE,ec='white',lw=1.2,zorder=3,label='Real');a.scatter(wide([v[0] for v in q]),[v[1] for v in q],s=50,marker='D',color=AQUA,ec='white',lw=1.2,zorder=3,label='Ours')
a.set_xscale('log');a.set_xlim(2,90);a.set_ylim(0,30);a.set_xticks([2,5,10,20,50],['2 m','5 m','10 m','20 m','50 m']);a.minorticks_off();a.set_yticks([0,10,20,30],['0 m','10 m','20 m','30 m']);a.grid(axis='y',color=GRID,lw=.8);a.set_axisbelow(True)
for s in('top','right','left'):a.spines[s].set_visible(False)
a.spines['bottom'].set_color(GRID);a.tick_params(length=0,pad=6);a.set_xlabel('Width of the islet');a.set_title('Real islets are low rocks. Ours are towers.',loc='left',fontsize=13.5,color=INK,pad=30);a.text(0,1.035,'Height above the sea of each islet, points 2 m apart',transform=a.transAxes,color=SOFT,fontsize=10.5)

h=[plt.Line2D([],[],color=BLUE,lw=0,marker='o',ms=8,mec='white'),plt.Line2D([],[],color=AQUA,lw=0,marker='D',ms=7.5,mec='white')];a.legend(h,[f'Real: {len(r)} islets on 52 km of coast, middle height {np.median([v[4] for v in r]):.1f} m',f'Ours: {len(q)} rock islets on 15 km in seven runs, middle height {np.median([v[1] for v in q]):.1f} m'],loc='upper center',bbox_to_anchor=(.5,-.15),ncol=1,frameon=False,fontsize=10.5)
f.savefig(sys.argv[2],bbox_inches='tight',facecolor='white');print('saved')
