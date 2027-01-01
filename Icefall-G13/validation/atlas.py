"""Trace the highest annual-discharge land-to-sea outlet, using saved receivers only.
Usage: python validation/atlas.py release/281115/stage6.npz
"""
from pathlib import Path
import argparse, csv, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib as mpl
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
from matplotlib import patheffects as pe
from matplotlib.ticker import MaxNLocator
from measure import Field,_accumulate,OUT,YEAR,save

INK='#132f37';GRAY='#47626a';LABEL='#396269';PAPER='#f8f7f2'
BLUE='#087599';AQUA='#34c9d2';LAKE='#249cb0';ORANGE='#d65925';CORAL='#ff7e45'
def normalize(t):return np.clip(t,0.,1.)
def gradient(v,knots,col):
    rgb=np.array([mpl.colors.to_rgb(c) for c in col])
    return np.stack([np.interp(v,knots,h).astype(np.float32) for h in rgb.T],axis=2)
def relief(z,sea,lake):
    gy,gx=np.gradient(z.astype(np.float32),20.)
    daylight=(.63+.63*gx+.45*gy)/np.sqrt(1+gx*gx+gy*gy)
    base=gradient(z,[0,70,350,850,1400,1900],['#c4d0a7','#b3c49e','#a7b997','#b8b5a4','#d1c8b9','#f5f2ec'])
    light=.62+.66*daylight
    base*=light[:,:,None]
    wet=gradient(z,[-650,-120,-20,0],['#0c3044','#18465a','#286277','#3f8390'])
    base[sea]=wet[sea]
    base[lake]=mpl.colors.to_rgb(LAKE)
    return normalize(base)

def route(a):
    xy=a['xy'];r=a['l_rec'];o=a['l_ord']
    sea=a['l_ocean']==1;Q=a['l_Q']/YEAR;bed=a['f_bed']
    area,qcheck,labels=_accumulate(o,r,a['area'],a['l_run'],sea)
    coast=np.flatnonzero(~sea&sea[r])
    if not len(coast):raise ValueError('No nonmarine outlet identified')
    target=int(coast[np.lexsort((coast,-area[coast],-Q[coast]))[0]])
    wet=np.flatnonzero(labels==target)
    donor=np.full(len(xy),-1,dtype=np.int32)
    sorted_ids=wet[np.lexsort((-wet,area[wet],Q[wet],r[wet]))]
    last=np.r_[np.diff(r[sorted_ids])!=0,True]
    donor[r[sorted_ids[last]]]=sorted_ids[last]
    stem=[target]
    while donor[stem[-1]]>=0:stem.append(int(donor[stem[-1]]))
    ids=np.array(stem[::-1],int)
    assert (r[ids[:-1]]==ids[1:]).all()
    track=xy[ids]
    dist=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(track,axis=0),axis=1))]
    lake=(a['l_mode']==2)&~sea
    surf=np.where(lake,a['l_w'],bed)
    result=dict(seed=int(a['seed']),time=float(a['t']),outlet=target,n_nodes=len(ids),
       mouth_xy=track[-1].tolist(),head_xy=track[0].tolist(),
       catchment_area_km2=float(area[target]/1e6),mean_annual_m3s=float(Q[target]),drainage_path_km=dist[-1]/1000,
       bed_at_head_m=float(bed[ids[0]]),bed_at_last_node_m=float(bed[target]),
       water_supply_at_outlet_m3s=float(qcheck[target]/YEAR),
       observed_pond_nodes_on_track=int(lake[ids].sum()),
       peak_surface_rise_m=float(np.diff(a['l_w'][ids]).max(initial=0)),
       peak_bed_rise_outside_ponds_m=float(np.diff(surf[ids]).max(initial=0)),
       description='Highest mean annual discharge nonmarine outlet. At each confluence follow the largest upstream donor by Q, then area, then lowest index. The uppermost path can carry too little to form a visible stream.')
    return labels==target,ids,dist,area,result

def linework(ax,xy,r,Q,land,main,ids,detail=False):
    cutoff=.02 if detail else .045
    on=(Q>=cutoff)&land
    for chosen,colour,base in [(~main,'#075875',.53),(main,'#045a7c',.71)]:
        nodes=np.flatnonzero(on&chosen)
        lines=np.stack((xy[nodes],xy[r[nodes]]),axis=1)
        widths=base*(.75+1.65*np.sqrt(Q[nodes]))*(1.35 if detail else 1.)
        ax.add_collection(LineCollection(lines,colors=colour,linewidths=widths,capstyle='round',zorder=4))
    path=xy[ids]
    w=2.25 if detail else 2.85
    ax.plot(*path.T,color=ORANGE,linewidth=w,solid_capstyle='round',zorder=6,
        path_effects=[pe.Stroke(linewidth=w+2.0,foreground=PAPER),pe.Normal()])
    for i,txt in [(0,'A'),(-1,'B')]:
        x,y=path[i]
        ax.text(x,y,txt,fontsize=11,weight='bold',color='white',ha='center',va='center',zorder=9,clip_on=True,
            bbox=dict(boxstyle='circle,pad=.33',facecolor=INK,edgecolor=PAPER,linewidth=1.2))

def bar(ax,x,y,width,label):
    effects=[pe.Stroke(linewidth=4.3,foreground=INK),pe.Normal()]
    ax.plot([x,x,x+width,x+width],[y+.045*width,y,y,y+.045*width],color='white',lw=1.9,zorder=8,path_effects=effects)
    ax.text(x+.5*width,y+.055*width,label,ha='center',va='bottom',color='white',fontsize=9,zorder=8,weight='bold',
         path_effects=[pe.Stroke(linewidth=2.2,foreground=INK),pe.Normal()])

def render(path,out,dpi=135):
    with np.load(path,allow_pickle=False) as a:
        field_keys=['seed','t','xy','area','f_bed','l_ocean','l_mode','l_rec','l_ord','l_Q','l_w','l_run','f_sed','f_overbank','f_floodfreq']
        state={k:a[k] for k in field_keys if k in a}
        main,ids,metres,areas,res=route(state)
        f=Field(state['xy'],a['tri'])
    out.mkdir(exist_ok=True,parents=True)
    seed=res['seed']
    save(out/f'{seed}-river.json',res)
    oc=state['l_ocean']==1
    q=state['l_Q']/YEAR
    bed=state['f_bed'];w=state['l_w']
    lake=(state['l_mode']==2)&~oc
    stem=np.where(lake,w,bed)[ids]
    xy=state['xy']/1000.
    rec=state['l_rec']
    with (out/f'{seed}-river.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['node','receiver','x_m','y_m','along_route_m','bed_m','pond_surface_m','mean_Q_m3s','local_source_m3yr','upstream_km2','loose_cover_m','cumulative_overbank_m'])
        for i,step in zip(ids,metres):
            writer.writerow([i,rec[i],*state['xy'][i],step,bed[i],w[i] if lake[i] else '',q[i],state['area'][i]*state['l_run'][i],
                areas[i]/1e6,state['f_sed'][i],state['f_overbank'][i] if 'f_overbank' in state else ''])
    dis=metres/1000
    extent=(6.4,32.,6.4,32.)
    belongs=f(main)>.5
    sea=f(oc)>.5
    ponds=(f(lake)>.5)&~sea
    elev=f(bed)
    rgb=relief(elev,sea,ponds)
    full=rgb.copy()
    full[belongs]=.85*full[belongs]+.15*np.array([.8,.98,.84])
    full[~belongs&~sea]*=.885
    fig=plt.figure(figsize=(18,13.45),dpi=dpi,facecolor=PAPER)
    def axes(x,y,w,h):return fig.add_axes([x/18,y/13.45,w/18,h/13.45])
    def note(x,y,t,s=10,c=INK,b=False,serif=False,align='left',**kw):
        fig.text(x/18,y/13.45,t,fontsize=s,color=c,weight='bold' if b else 'normal',
            ha=align,va='center',fontfamily='DejaVu Serif' if serif else 'DejaVu Sans',**kw)
    def rule(x1,x2,y,c='#c4cecb',lw=.85):
        fig.add_artist(plt.Line2D([x1/18,x2/18],[y/13.45]*2,transform=fig.transFigure,color=c,lw=lw))
    note(.53,13.03,f'ICEFALL   /   BASIN ATLAS                                      ISLAND {seed}',10,LABEL,True)
    note(.5,12.46,'One catchment, from divide to sea',26,INK,False,True)
    for x,caption,value in [(11.05,'BASIN AREA',f"{res['catchment_area_km2']:.2f} km²"),
                            (13.48,'FLOW PATH',f"{dis[-1]:.2f} km"),
                            (15.7,'MEAN OUTFLOW',f"{q[ids[-1]]:.2f} m³/s")]:
        note(x,12.92,caption,8.4,GRAY,True)
        note(x,12.5,value,15,INK,True)
    rule(.5,17.48,12.01)
    note(.52,11.72,'01    Drainage of the island',13,INK,True)
    note(10.6,11.72,'02    Along the main drainage path',13,INK,True)
    ax=axes(.5,1.72,9.72,9.72)
    ax.set_axis_off()
    ax.imshow(full,extent=extent,interpolation='bilinear')
    grid=np.arange(1280)*.02+6.41
    for colour,width in [(INK,2.0),('#fff5ba',1.08)]:
        ax.contour(grid,grid[::-1],belongs.astype(float),levels=[.5],colors=[colour],linewidths=width,zorder=3)
    linework(ax,xy,rec,q,~oc,main,ids)
    # A 4 km square centered 1 km of flow distance upstream from the outlet.
    target=max(0.,dis[-1]-1)
    cx,cy=np.clip([np.interp(target,dis,xy[ids,i]) for i in (0,1)],8.4,30.)
    box=(cx-2,cx+2,cy-2,cy+2)
    ax.add_patch(Rectangle((cx-2,cy-2),4,4,facecolor='none',ec=PAPER,lw=1.25,
        ls=(0,(4,3)),zorder=5,path_effects=[pe.Stroke(linewidth=2.2,foreground=INK),pe.Normal()]))
    ax.set(xlim=extent[:2],ylim=extent[2:])
    ax.annotate('N',xy=(.94,.959),xytext=(.94,.895),xycoords='axes fraction',color=PAPER,ha='center',
        arrowprops=dict(arrowstyle='-|>',color=PAPER,lw=1.5),fontsize=10,weight='bold',path_effects=[pe.Stroke(linewidth=1.6,foreground=INK),pe.Normal()])
    bar(ax,7.48,7.45,5,'5 km')
    note(.53,1.41,'━',20,ORANGE,True)
    note(.91,1.41,'Traced path',9.9)
    note(2.65,1.41,'━',20,BLUE,True)
    note(3.04,1.41,'Other routes ≥0.045 m³/s',9.9)
    note(6.0,1.41,'━',20,'#b59a3d',True)
    note(6.39,1.41,'Selected basin',9.9)
    note(8.38,1.41,'┄',17,INK)
    note(8.75,1.41,'Inset',9.9)
    note(10.62,11.28,'Channel bed and pond level  /  m above sea',10,GRAY)
    note(10.62,8.94,'Annual mean discharge  /  m³/s',10,GRAY)
    for first in [True,False]:
        ax=axes(11.35,9.45 if first else 7.42,5.99,1.56 if first else 1.26)
        ax.set_facecolor(PAPER)
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.yaxis.set_major_locator(MaxNLocator(4,steps=[1,2,2.5,5,10]))
        ax.xaxis.set_major_locator(MaxNLocator(6))
        ax.tick_params(axis='both',length=0,labelsize=9,colors=GRAY,pad=6)
        ax.tick_params(axis='x',labelbottom=not first)
        ax.set_xlim(0,max(.01,dis[-1]))
        ax.grid(axis='y',color='#ccd6d4',linewidth=.65)
        ax.grid(axis='x',color='#dde2e0',linewidth=.5)
        if first:
            lo=min(0,float(min(bed[ids])))
            ax.fill_between(dis,lo,bed[ids],color='#dce2d5')
            ax.plot(dis,bed[ids],color=ORANGE,lw=1.8)
            if lake[ids].any():
                ax.fill_between(dis,bed[ids],stem,color='#8cbfdb')
                ax.plot(dis,np.where(lake[ids],stem,np.nan),color=BLUE,lw=2.)
            ax.set_ylim(lo,max(1,float(stem.max()*1.09)))
        else:
            ax.fill_between(dis,0,q[ids],color='#b6d8db')
            ax.plot(dis,q[ids],color=BLUE,lw=1.9)
            ax.set_ylim(0,max(.01,float(q[ids].max()*1.12)))
    note(14.35,6.83,'Distance downstream from A toward B  /  km',9,GRAY,align='center')
    rule(10.62,17.48,6.48)
    note(10.62,6.13,'03    Lower valley and river mouth',13,INK,True)
    inset=axes(10.6,1.73,4.07,4.07);inset.set_axis_off()
    fill=rgb.copy()
    if 'f_overbank' in state:
        over=f(state['f_overbank'])
        mask=(over>=.01)&~sea&~ponds
        tint=gradient(np.log10(np.maximum(over,.01)),[-2,-1,0,1],['#f9e88b','#e8b451','#b77732','#753d30'])
        fill[mask]=.18*fill[mask]+.82*tint[mask]
    inset.imshow(fill,extent=extent,interpolation='nearest')
    linework(inset,xy,rec,q,~oc,main,ids,True)
    inset.set(xlim=box[:2],ylim=box[2:])
    bar(inset,cx-1.75,cy-1.76,1,'1 km')
    note(14.95,5.49,'Sediment carried',11,INK,True)
    note(14.95,5.24,'over the banks',11,INK,True)
    note(14.95,4.88,'Cumulative depth',9.2,GRAY)
    if 'f_overbank' in state:
        for i,(col,name) in enumerate([('#f9e88b','1 cm'),('#e8b451','10 cm'),('#b77732','1 m'),('#753d30','10 m or more')]):
            y=4.51-i*.335
            fig.add_artist(Rectangle((14.95/18,(y-.09)/13.45),.29/18,.18/13.45,transform=fig.transFigure,facecolor=col))
            note(15.42,y,name,9.8)
    else:note(14.95,4.51,'No recorded history',9.7)
    note(14.95,2.87,'Totals include material later',9.2,GRAY)
    note(14.95,2.62,'eroded or buried. Pale ground',9.2,GRAY)
    note(14.95,2.37,'can still flood. Inset routes',9.2,GRAY)
    note(14.95,2.12,'start at 0.02 m³/s.',9.2,GRAY)
    rule(.5,17.48,1.05)
    note(.52,.75,'B is the outlet with the greatest annual discharge. At each junction the trace follows the larger upstream supply back to A, including terrain too dry for a visible stream.',9,GRAY)
    note(.52,.44,'North is up. Basin boundaries follow mesh membership sampled at 20 m. The charts use native nodes and independent vertical scales. Lines indicate routes, without scaled channel widths.',9,GRAY)
    if res['time']!=0:note(17.45,13.23,'GEOMETRY TEST ONLY',9,ORANGE,True,align='right')
    fig.savefig(out/f'{seed}-basin.png',dpi=dpi,facecolor=PAPER)
    plt.close(fig)
    print(json.dumps(res,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('state',type=Path)
    p.add_argument('--out',type=Path,default=OUT)
    p.add_argument('--dpi',type=int,default=135)
    args=p.parse_args()
    render(args.state,args.out,args.dpi)
