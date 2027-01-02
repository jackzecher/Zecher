"""Measured terrain, moving fronts and net change. No interpolation across bed steps."""
from pathlib import Path
import argparse
import io
import json
import os
import numpy as np
from patches import DEFAULT,HERE,VALLEY,SEEDS,mesh
from field import inputs
from model import F,C,S

INK='#15323D'
MUTED='#51666C'
BG='#FBFAF6'
AXIS='#3E3633'
FEED='#E48524'
OUT='#106697'
ROCK=['#F4F1E7','#E1E4D4','#C8D2BC','#AFBDAA','#94A89F','#758E8C','#57747C']
WATER=['#9AE2E6','#54C4D7','#189DC8','#1474AC','#175281','#19325F']
UP=['#C4E7D7','#7CC9B1','#3CA88E','#107B71','#004F49']
DOWN=['#F6D7C4','#F8B48D','#F48857','#CE5034','#8D2D27']
NAMES={'peakCross':'Steepest bank','peakProduct':'Peak Q × slope',
       'peakQ':'Highest Q','draw1':'First draw','lowSlope':'Low grade'}


def load(case):
    return json.loads(case.read_text())


def clip(vertices,cut,above):
    out=[]
    for a,b in zip(vertices,vertices[1:]+vertices[:1]):
        x=(a[2]>=cut) if above else (a[2]<cut)
        y=(b[2]>=cut) if above else (b[2]<cut)
        if x:
            out.append(a)
        if x!=y:
            q=a+(b-a)*((cut-a[2])/(b[2]-a[2]))
            q[2]=cut
            out.append(q)
    return out


def bands(ax,verts,values,breaks,colors):
    from matplotlib.collections import PolyCollection
    parts=[]
    fills=[]
    for tri,z in zip(verts,values):
        if not z.max()>0.:
            continue
        start=list(np.c_[tri,z])
        for j,lo in enumerate(breaks):
            if z.max()<=lo:
                break
            poly=clip(start,lo,True)
            if j+1<len(breaks):
                poly=clip(poly,breaks[j+1],False)
            if len(poly)>2:
                parts.append(np.asarray(poly)[:,:2])
                fills.append(colors[j])
    if parts:
        ax.add_collection(PolyCollection(parts,facecolors=fills,edgecolors='none',antialiased=False))


def substrate(ax,m,r,terrain):
    from matplotlib.collections import LineCollection
    x,y,z=m.x[:,:3].T
    high=z.max()
    if terrain:
        values=z[m.t]
        bands(ax,m.x[m.t,:2],values,np.arange(7)*high/7.,ROCK)
    else:
        from matplotlib.collections import PolyCollection
        ax.add_collection(PolyCollection(m.x[m.t,:2],facecolors='#E8E8E1',
                          edgecolors='none',antialiased=False))
    ax.tricontour(x,y,m.t,z,levels=np.linspace(0.,high,11)[1:-1],
                  colors=INK,linewidths=.4,alpha=.43 if terrain else .16)
    edge=m.x[m.conn[m.boundary,2:],:2]
    ax.add_collection(LineCollection(edge,colors=INK,linewidths=.75))
    ax.set_aspect('equal')
    ax.set_xlim(-77,77)
    ax.set_ylim(-77,77)
    ax.axis('off')
    return edge


def marks(ax,m,edge):
    from matplotlib.collections import LineCollection
    line=np.vstack([m.lead,m.old])
    for color,w in [('#FFFFFF',1.9),(AXIS,.95)]:
        ax.plot(line[:,0],line[:,1],color=color,linewidth=w,dashes=(3.,2.))
    ax.add_collection(LineCollection(edge[m.aperture_mask],colors=FEED,linewidths=2.5))
    if len(m.lead):
        ax.scatter(*m.lead[0],s=22,edgecolors='white',lw=1.,color=FEED,zorder=5)
    ax.scatter(0,0,s=18,edgecolors='white',lw=.9,color=AXIS,zorder=5)


def map_case(fig,y,work,data,seed,label):
    from matplotlib.collections import LineCollection
    key=f'{seed}-{label}-day268-d2-50-primary'
    record=load(work/(key+'.json'))
    item=data[seed,label,60]
    m=mesh(work,seed,item,2)
    vertices=m.x[m.t,:2]
    valid=record['status']=='integrated'
    if valid:
        with np.load(work/(key+'.npz')) as inp:
            height=inp['column_3'][:,C.Height]
            now=inp['state_3']
            final=inp['state_4']
            exported=sum(inp[f'face_{j}'][m.boundary,F.SendV] for j in range(5))
        def changes(arr):
            return arr[:,S.B0:].reshape(-1,2,3).sum(1)*3./m.area[:,None]
        change=changes(final)*1000.
        depth=height[:,None]-m.x[m.t,2]-changes(now)
        morphology=record['observations'][-1]['morphology']
        water=record['observations'][-1]
    fig.text(.032,y+.135,NAMES[label],size=11,color=INK,weight='bold',ha='left')
    if valid:
        fig.text(.032,y+.102,f"{record['rate']:.3g} m³/s",size=10,color=MUTED)
        fig.text(.032,y+.072,'offered',size=9,color=MUTED)
        fig.text(.032,y+.027,f"{100.*water['total_in']/record['funded']:.1f}%",size=13,weight='bold',color=INK)
        fig.text(.032,y-.003,'admitted',size=9,color=MUTED)
    else:
        fig.text(.032,y+.095,'Case incomplete' if item['registered'] else 'No gauged inlet',size=9,color=MUTED)
    x0=(.19,.455,.72)
    for j,left in enumerate(x0):
        ax=fig.add_axes([left,y-.038,.245,.235])
        ext=substrate(ax,m,record,j==0)
        if j==0:
            caption=f"0 to {m.x[:,2].max():.1f} m"
            ax.plot([-67,-47],[-65,-65],color=INK,lw=1.6)
            ax.text(-57,-60,'20 m',fontsize=7,color=INK,ha='center')
        elif not valid:
            caption='No completed trajectory'
        elif j==1:
            bands(ax,vertices,depth,[0.,.01,.03,.1,.3,1.],WATER)
            if exported.sum()>0.:
                ax.add_collection(LineCollection(ext[exported>0.],colors=OUT,
                    linewidths=9.*np.sqrt(exported[exported>0.]/exported.sum())))
            caption=f"{record['observations'][3]['wet_area']:.2f} m² wet"
        else:
            bands(ax,vertices,-change,[0.,.01,.1,1.,10.],DOWN)
            bands(ax,vertices,change,[0.,.01,.1,1.,10.],UP)
            caption=f"−{morphology['incision']:.3g} / +{morphology['aggradation']:.3g} m³"
        marks(ax,m,ext)
        fig.text(left+.1225,y-.048,caption,size=9.2,ha='center',color=INK)


def save(fig,path):
    for dpi in (125,110,95):
        for quality in (93,87,81,75):
            stream=io.BytesIO()
            fig.savefig(stream,dpi=dpi,format='jpeg',facecolor=BG,
                        pil_kwargs=dict(quality=quality,optimize=True,subsampling=0))
            if stream.tell()<=147_000:
                path.write_bytes(stream.getvalue())
                return
    raise ArithmeticError('large plate')


def plate(work,evidence,data,seed):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig=plt.figure(figsize=(11.8,10.2),facecolor=BG)
    fig.text(.033,.955,f'Water and sediment on the original slopes',size=19,weight='bold',color=INK)
    fig.text(.034,.92,f'{seed}     /     S1 day 268     /     60 m patch     /     120 s supply and 60 s recovery',
             fontsize=11,color=MUTED)
    for x,t in zip((.3125,.5775,.8425),('Initial elevation','Water depth at 120 s','Bed change at 180 s')):
        fig.text(x,.866,t,size=11.3,weight='bold',color=INK,ha='center')
    for y,label in zip((.653,.39,.127),('peakCross','peakProduct','peakQ')):
        map_case(fig,y,work,data,seed,label)
    fig.text(.034,.046,'Orange inlet   ·   Dashed original route   ·   Blue rim shows cumulative discharge',
             fontsize=8.6,color=MUTED)
    fig.text(.034,.023,'Elevation relative to each patch minimum   ·   Original donor at centre',
             fontsize=8.5,color=MUTED)
    for left,palette,txt in [(.542,WATER,'Depth bins start at 0, 1, 3, 10, 30, 100 cm'),
                             (.775,DOWN[::-1]+UP,'Cut / fill at 0, 0.01, 0.1, 1, 10 mm')]:
        for j,color in enumerate(palette):
            w=.186/len(palette)
            fig.patches.append(Rectangle((left+j*w,.043),w,.014,transform=fig.transFigure,
                                         facecolor=color,edgecolor='none'))
        fig.text(left+.093,.023,txt,fontsize=7.6,color=MUTED,ha='center')
    save(fig,evidence/f'{seed}-terrain.jpg')
    plt.close(fig)


def release(work,evidence):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import PercentFormatter
    fig,axes=plt.subplots(2,2,figsize=(11.,7.4),facecolor=BG)
    fig.subplots_adjust(top=.805,bottom=.16,left=.08,right=.96,hspace=.49,wspace=.22)
    fig.text(.053,.933,'How fast does the same initial water leave?',size=19,
             weight='bold',color=INK)
    fig.text(.053,.888,'Cumulative discharge through the full perimeter, divided by original water volume',
             size=11,color=MUTED)
    colors={1:'#BA501F',2:'#BF8628',4:'#248972',8:'#2952A4'}
    cases=[(281115,'draw1'),(321492,'draw1'),(321492,'peakQ'),(321492,'lowSlope')]
    for ax,(seed,label) in zip(axes.ravel(),cases):
        ax.set_facecolor(BG)
        old=load(VALLEY/'evidence'/f'{seed}-release.json')
        rows=[r for r in old['records'] if r['label']==label and r['dt']==.25]
        for ref in rows:
            d=ref['division']
            key=f'{seed}-{label}-pool-d{d}-25-mobile'
            run=load(work/(key+'.json'))
            z=ref['observations']
            ax.scatter([o['at'] for o in z],[o['exported'][0] for o in z],
                       s=28,edgecolor=colors[d],facecolor=BG,lw=1.2,zorder=5)
            if run['status']=='integrated':
                with np.load(work/(key+'.npz')) as f:
                    q=f['series'][:,0].cumsum()/run['funded']
                x=np.arange(1,len(q)+1)*run['dt']
                ax.plot(x,q,lw=2.,color=colors[d])
        ax.set_xscale('log')
        ax.set_xticks([1,3,10,30,120,360],['1','3','10','30','120','360'])
        ax.set_xlim(.9,400)
        ax.set_ylim(-.035,1.04)
        ax.set_yticks([0,.25,.5,.75,1])
        ax.yaxis.set_major_formatter(PercentFormatter(1.,decimals=0))
        for s in ax.spines.values():
            s.set_visible(False)
        ax.grid(axis='y',color='#D5DBD8',lw=.7)
        ax.minorticks_off()
        ax.tick_params(length=0,labelsize=9.2,colors=MUTED)
        ax.set_title(f'{seed}   /   {NAMES[label]}',loc='left',fontsize=11.6,color=INK,
                     pad=9.,weight='bold')
    lines=[Line2D([0],[0],color=c,lw=2.5,label=f'{k} per edge') for k,c in colors.items()]
    lines.append(Line2D([0],[0],linestyle='none',marker='o',markeredgecolor=INK,
                  markerfacecolor=BG,label='Earlier storage model'))
    fig.legend(handles=lines,loc='lower center',ncol=5,frameon=False,bbox_to_anchor=(.5,.006),
               fontsize=9.2,labelcolor=INK)
    fig.text(.5,.081,'Seconds since release on a logarithmic scale',ha='center',size=10,color=MUTED)
    save(fig,evidence/'travel.jpg')
    plt.close(fig)



def sections(work,evidence,data):
    """Exact transverse pieces at the middle station of each steep control."""
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from survey import Section
    fig=plt.figure(figsize=(11.6,8.6),facecolor=BG)
    fig.text(.045,.935,'At the original banks',fontsize=20,weight='bold',color=INK)
    fig.text(.046,.895,'Upper traces show the uncut bed relative to the original water datum. '
             'Lower traces show the measured change in millimetres.',fontsize=10.1,color=MUTED)
    knots=load(evidence/'bank-knots.json')
    for a,seed in enumerate(SEEDS):
        for b,label in enumerate(('peakCross','peakProduct')):
            key=f'{seed}-{label}-day268-d2-50-primary'
            row=load(work/(key+'.json'))
            item=data[seed,label,60]
            m=mesh(work,seed,item,2)
            knot=knots[str(seed)][label]
            w=knot['radii'][1]
            H=knot['levels'][1]-m.origin[2]
            position=np.array([.108+.49*b,.652-.397*a])
            ax=fig.add_axes([*position,.348,.156])
            sub=fig.add_axes([position[0],position[1]-.125,.348,.109],sharex=ax)
            ax.set_title(f'{seed}    /    {NAMES[label]}',loc='left',size=11.5,color=INK,
                         weight='bold',pad=10.)
            line=m.old[1]
            n=np.array([-line[1],line[0]])/np.linalg.norm(line)
            start=.5*line
            sec=Section(m,start-w*n,start+w*n)
            tris=m.x[m.t[sec.k]]
            dx=np.stack([sec.u,sec.v],1)
            xy=np.einsum('ijk,ikl->ijl',dx,tris[:,:,:2])
            X=(xy-start)@n
            Z=np.einsum('ijk,ik->ij',dx,tris[:,:,2])-H
            ax.add_collection(LineCollection(np.stack([X,Z],2),color=INK,lw=2.1))
            ax.set_xlim(-1.03*w,1.03*w)
            peak=max(abs(Z).max(),.01)
            ax.set_ylim(-peak*1.12,peak*1.12)
            ax.set_ylabel('Bed (m)',fontsize=9,color=MUTED)
            ax.tick_params(labelbottom=False)
            sub.set_ylabel('Change (mm)',fontsize=9,color=MUTED)
            sub.set_xticks([-w,0,w],[f'−{w:.2f} m','Axis',f'+{w:.2f} m'])
            if row['status']=='integrated':
                with np.load(work/(key+'.npz')) as f:
                    total=f['state_4'][:,S.B0:].reshape(-1,2,3).sum(1)
                dz=3000.*total/m.area[:,None]
                change=np.einsum('ijk,ik->ij',dx,dz[sec.k])
                scale=abs(change).max()
                if scale>0.:
                    sub.add_collection(LineCollection(np.stack([X,change],2),color='#A64826',lw=2.2))
                    sub.set_ylim(-1.2*scale,1.2*scale)
                else:
                    sub.set_yticks([0])
                    sub.text(.5,.72,'No change',ha='center',transform=sub.transAxes,
                             fontsize=9,color=MUTED)
            else:
                sub.text(.5,.72,'No completed trajectory',ha='center',
                         transform=sub.transAxes,fontsize=9,color=MUTED)
            for chart in (ax,sub):
                chart.axhline(0.,lw=1.,color=OUT if chart is ax else MUTED,dashes=(4,3),zorder=0)
                chart.axvline(0.,lw=.8,color='#B8C3BC',zorder=0)
                chart.set_facecolor(BG)
                chart.tick_params(length=0,labelsize=8.6,colors=MUTED,pad=4.)
                for sp in chart.spines.values():
                    sp.set_visible(False)
    fig.text(.046,.041,'Middle station     /     Both banks at their original half-widths     /     S1 day 268     /     180 s     /     Vertical scales vary',
             fontsize=9.5,color=MUTED)
    save(fig,evidence/'sections.jpg')
    plt.close(fig)
def main(work,evidence):
    os.environ['MPLCONFIGDIR']=str((work/'mpl').resolve())
    import matplotlib
    matplotlib.use('Agg')
    matplotlib.rcParams['font.family']='DejaVu Sans'
    data=inputs(work)
    for seed in SEEDS:
        plate(work,evidence,data,seed)
    release(work,evidence)
    sections(work,evidence,data)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=p.parse_args()
    main(args.work,args.evidence)
