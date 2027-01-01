"""Native pond cases and an independent spatial and temporal view of a wet cut."""
from pathlib import Path
import argparse
import csv
import gzip
import os
import numpy as np
from model import REAL,S,C,F,layout
from patches import DEFAULT,HERE,mesh
from report import read
from pond_geometry import files
from figures import (BG,INK,MUTED,DOWN,UP,WATER,FEED,OUT,substrate,
                     marks,save,bands)
from pathways import NEAR,AWAY,EXIT,marked


def table(path):
    with (gzip.open if path.suffix=='.gz' else open)(path,'rt') as f:
        return list(csv.DictReader(f))


def states(f,m):
    def changes(arr):
        return 3.*arr[:,S.B0:].astype(REAL).reshape(-1,2,3).sum(1)/m.area[:,None]
    bed=m.x[m.t,2].astype(REAL)+changes(f['state_3'])
    depth=f['column_3'][:,C.Depth].astype(REAL)
    field=np.asarray(depth[:,None]+(bed.min(1)[:,None]-bed),float)
    return bed,depth,field,np.asarray(changes(f['state_4'])*1.e3,float)


def plate(work,evidence,data,cases):
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Rectangle
    fig=plt.figure(figsize=(11.8,10.1),facecolor=BG)
    fig.text(.035,.953,'Three reservoir outlets on the original slopes',size=18.8,weight='bold',color=INK)
    fig.text(.036,.92,'S1 day 268     /     60 m radius     /     Two subdivisions per edge     /     0.05 s steps',
             size=10.8,color=MUTED)
    for x,txt in zip((.318,.58,.842),('Initial relief','Water at shutoff, 120 s','Bed change at 180 s')):
        fig.text(x,.864,txt,size=11.6,color=INK,weight='bold',ha='center')
    for y,r in zip((.65,.39,.13),cases,strict=True):
        item=data[r['seed'],r['label'],60]
        m=layout(mesh(work,r['seed'],item,2,True))
        with np.load(work/(r['key']+'.npz')) as f:
            z,depth,field,bed=states(f,m)
            out=sum(f[f'face_{j}'][m.boundary,F.SendV] for j in range(5))
        donor=r['aperture']
        fig.text(.035,y+.13,str(r['seed']),size=11.7,color=INK,weight='bold')
        fig.text(.035,y+.101,'Outlet '+str(donor),size=9.5,color=MUTED)
        fig.text(.035,y+.051,f"{r['rate']:.3g} m³/s",size=11.,color=INK,weight='bold')
        fig.text(.035,y+.026,'offered',size=9.3,color=MUTED)
        last=r['observations'][-1]
        fraction=last['total_in']/r['funded']
        fig.text(.035,y-.011,f'{100*fraction:.1f}% admitted',size=9.6,color=INK)
        for j,x in enumerate((.318,.58,.842)):
            ax=fig.add_axes((x-.12,y-.035,.24,.226))
            edge=substrate(ax,m,r,j==0)
            if j==0:
                text=f"0 to {m.x[:,2].max():.2f} m"
                ax.plot([-65,-45],[-65,-65],color=INK,lw=1.6)
                ax.text(-55,-60,'20 m',fontsize=7,color=INK,ha='center')
            if j==1:
                bands(ax,m.x[m.t,:2],field,[0.,.01,.03,.1,.3,1.],WATER)
                good=out>0.
                ax.add_collection(LineCollection(edge[good],colors=OUT,
                                  linewidths=9.*np.sqrt(out[good]/out.sum())))
                text=f"{r['observations'][3]['wet_area']:,.2f} m² wet"
            if j==2:
                bands(ax,m.x[m.t,:2],-bed,[0.,.01,.1,1.,10.],DOWN)
                bands(ax,m.x[m.t,:2],bed,[0.,.01,.1,1.,10.],UP)
                s=last['morphology']
                text=f"−{s['incision']:.3g} / +{s['aggradation']:.3g} m³"
            marks(ax,m,edge)
            fig.text(x,y-.047,text,ha='center',size=9.4,color=INK)
    fig.text(.035,.05,'Orange inlet   ·   Dashed original route   ·   Blue rim shows cumulative discharge',
             fontsize=8.4,color=MUTED)
    fig.text(.035,.027,'Relief relative to each patch minimum   ·   Original donor at centre',
             fontsize=8.5,color=MUTED)
    for left,palette,txt in [(.542,WATER,'Depth bins start at 0, 1, 3, 10, 30, 100 cm'),
                             (.775,DOWN[::-1]+UP,'Cut / fill at 0, 0.01, 0.1, 1, 10 mm')]:
        for j,color in enumerate(palette):
            w=.186/len(palette)
            fig.patches.append(Rectangle((left+j*w,.047),w,.014,transform=fig.transFigure,
                                         facecolor=color,edgecolor='none'))
        fig.text(left+.093,.027,txt,fontsize=7.6,color=MUTED,ha='center')
    save(fig,evidence/'pond-terrain.jpg')
    plt.close(fig)


def anatomy(work,evidence,data,case):
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection,PolyCollection
    from matplotlib.patches import Rectangle
    fig=plt.figure(figsize=(12.,7.7),facecolor=BG)
    fig.text(.04,.93,'A wet connection can carry very little',weight='bold',size=20,color=INK)
    fig.text(.041,.887,'321492     /     Low grade     /     Outlet 193556     /     S1 day 268     /     60 m radius     /     0.05 s steps',
             size=10.8,color=MUTED)
    item=data[case['seed'],case['label'],60]
    m=layout(mesh(work,case['seed'],item,2,True))
    key=case['key']
    summary=next(r for r in table(evidence/'pond.csv') if r['key']==key)
    with np.load(work/(key+'.npz')) as f:
        bed,depth,field,_=states(f,m)
        linked,other,pct=marked(m,bed,depth,f['state_3'][:,S.V],summary)
    ax=fig.add_axes([.021,.219,.445,.575])
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_xlim(-76,76)
    ax.set_ylim(-76,76)
    xy=m.x[m.t,:2]
    ext=m.x[m.conn[m.boundary,2:],:2]
    ax.add_collection(PolyCollection(xy,facecolors='#E8E8E1',edgecolors=MUTED,
                                    linewidths=.22,antialiased=True))
    bands(ax,xy[linked],field[linked],[0.],[NEAR])
    bands(ax,xy[other],field[other],[0.],[AWAY])
    ax.add_collection(LineCollection(ext,colors=INK,linewidths=.9))
    ax.add_collection(LineCollection(ext[m.aperture_mask],colors='#8A517C',linewidths=3.5))
    ax.scatter(*m.lead[0],edgecolors='white',color='#8A517C',s=36,zorder=6)
    records=[r for r in table(evidence/'pond-witness.csv.gz') if r['key']==key]
    line=m.x[m.conn[[int(r['edge']) for r in records],2:],:2]
    active=np.array([float(r['width'])>0. for r in records])
    if active.sum()!=1:
        raise ArithmeticError('active section count')
    ax.add_collection(LineCollection(line[~active],colors='#BC543D',linewidths=1.8))
    ax.add_collection(LineCollection(line[active],colors='#E1A000',linewidths=3.5))
    # Ring the actual wetted end of this edge. Its diameter is symbolic.
    r=next(r for r in records if float(r['width'])>0.)
    edge=line[active][0]
    levels=[max(float(r['up_'+k]),float(r['down_'+k])) for k in ('start','end')]
    point=edge[np.argmin(levels)]
    ax.scatter(*point,s=115,facecolors='none',edgecolors='#F0B91B',lw=2.,zorder=7)
    ax.plot([-64,-44],[-62,-62],color=INK,lw=1.8)
    ax.text(-54,-58,'20 m',fontsize=8,ha='center',color=INK)
    fig.text(.042,.815,'Wet footprint and cut at 120 s',size=12,weight='bold',color=INK)
    legend=[(NEAR,'Inlet-connected water'),(AWAY,'Other water'),
            ('#BC543D','Dry cut edges'),('#E1A000','One partly wet edge')]
    for j,(color,name) in enumerate(legend):
        x=.042+j%2*.205
        y=.185-(j//2)*.035
        fig.patches.append(Rectangle((x,y),.014,.013,facecolor=color,edgecolor='none',
                                     transform=fig.transFigure))
        fig.text(x+.02,y,name,color=INK,fontsize=9)
    series={}
    for mode in ('trace','events'):
        file=next(t for t in read(evidence/('pond-'+mode+'.json'))['cases'] if t['key']==key)['table']
        series[mode]=table(evidence/file)
    t=np.arange(1,121)
    def column(group,name):
        return np.array([float(r[name]) for r in series[group]])
    actual=column('trace','fixed_net')
    cap=column('trace','fixed_bound')
    dry=column('events','dry_water')-column('events','back_dry_water')
    wet=actual-dry
    fig.text(.503,.815,'Water crossing this fixed cut',size=12,weight='bold',color=INK)
    def chart(y,h,ylim):
        a=fig.add_axes([.55,y,.398,h],facecolor=BG)
        a.spines[['top','right']].set_visible(False)
        a.spines[['left','bottom']].set_color('#B7BFC0')
        a.set_ylim(0.,ylim)
        a.set_xlim(0.,120.)
        a.set_xticks([0,30,60,90,120])
        a.grid(axis='y',color='#D2DCD9',lw=.7,zorder=0)
        a.tick_params(labelsize=8.8,colors=MUTED)
        a.set_ylabel('m³/s',fontsize=9,color=MUTED)
        return a
    high=chart(.5,.252,21.)
    high.fill_between(t,dry,0.,facecolor='#E7A795',alpha=.82,label='Dry receiving edges')
    high.plot(t,actual,lw=1.9,color=INK,label='Net transfer')
    high.legend(loc='upper left',frameon=False,fontsize=8.6)
    fig.text(.503,.43,'The remaining flow and its steady limit',size=11.2,weight='bold',color=INK)
    low=chart(.189,.198,.6)
    low.plot(t,cap,lw=2.1,color=AWAY,label='Optimistic bound')
    low.plot(t,wet,lw=1.8,color=NEAR,label='Net remainder')
    low.legend(loc='upper left',frameon=False,fontsize=8.6)
    low.set_xlabel('Elapsed seconds',size=9,color=MUTED)
    fig.text(.042,.077,'Purple inlet   ·   The ring marks 8.36 cm of wet contact on an 8.18 m edge. The full gold edge is shown for visibility.',
             size=9.3,color=INK)
    fig.text(.042,.045,'The shaded transfers leave the receiving surface below both edge corners. Each point uses one second of flux or the state at its end.',
             size=9.3,color=MUTED)
    save(fig,evidence/'pond-cut.jpg')
    plt.close(fig)


def main(work,evidence):
    os.environ['MPLCONFIGDIR']=str((work/'mpl').resolve())
    import matplotlib
    matplotlib.use('Agg')
    matplotlib.rcParams['font.family']='DejaVu Sans'
    data,all_cases=files(work,evidence)
    cases=sorted([c for c in all_cases if c['day']==268 and c['radius']==60 and c['dt']==.05 and
                  not (c['seed']==281115 and c['label']=='lowSlope')],key=lambda c:c['aperture'])
    plate(work,evidence,data,cases)
    anatomy(work,evidence,data,cases[1])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'pond')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    a=p.parse_args()
    main(a.work,a.evidence)
