"""Compact illustrations from the controls and the fixed 193556 partition."""
import os
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from field import terrain,recover
from model import N,T,E,WORK,HERE,INPUT,EVIDENCE,read,rows
from witness import OLD,recover_old

os.environ.setdefault('MPLCONFIGDIR',str(WORK/'mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection,LineCollection
from matplotlib.colors import LinearSegmentedColormap,LogNorm,TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

INK='#20354a'
BLUE='#145c95'
TEAL='#13776e'
RED='#b33f2d'
ORANGE='#ef9b35'
GRAY='#687b8b'
GROUND='#e4e5e0'
LINE='#c4cbd0'


def theme():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titleweight':'bold',
                         'axes.titlelocation':'left','axes.titlepad':10,'axes.labelcolor':INK,
                         'axes.edgecolor':LINE,'text.color':INK,'xtick.color':INK,'ytick.color':INK,
                         'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
                         'xtick.major.size':3.,'ytick.major.size':3.})


def save(fig,path):
    for dpi in [145,130,120,110,100]:
        for q in [92,87,82]:
            fig.savefig(path,dpi=dpi,facecolor='white',pil_kwargs={'quality':q,'optimize':True})
            if path.stat().st_size<148000:
                plt.close(fig)
                return
    raise ValueError('JPEG limit')


def title(fig,heading,note):
    fig.text(.055,.948,heading,size=16,weight='bold',va='top')
    fig.text(.055,.870,note,size=10.3,color=GRAY,va='top')


def shore(evidence):
    one=rows(evidence/'shore-static.csv')
    trial=next(x for x in one if x['h']=='0.1' and x['epsilon']=='1e-12')
    data=rows(evidence/'shore-first.csv.gz')
    fig,(a,b)=plt.subplots(1,2,figsize=(11,4.75))
    fig.subplots_adjust(left=.086,bottom=.21,top=.68,right=.97,wspace=.30)
    title(fig,'A tiny arrival can redistribute a whole lake',
          'A 1 m rise across a 1 m slope. The low vertices retain all their water during the first step.')
    a.set_title('A   Depth along a triangle edge',fontsize=12)
    a.set_xlabel('Distance from low corner (m)')
    a.set_ylabel('Water depth (cm)')
    x=np.linspace(0.,1.,201)
    prior=np.maximum(.1-x,0.)*100.
    after=(float(trial['low'])*(1.-x)+float(trial['epsilon'])*x)*100.
    a.fill_between(x,prior,color='#cae4ef')
    a.plot(x,prior,lw=2.6,color=BLUE,label='10 cm lake')
    a.plot(x,after,lw=2.6,color=RED,label='After wetting the high corner')
    a.set(xlim=(0.,1.),ylim=(0.,10.5))
    a.grid(axis='y',lw=.5,color='#e7eaed')
    a.set_axisbelow(True)
    a.legend(loc='upper right',fontsize=9.5)
    a.annotate('New low depth 1.45 cm',xy=(0.,1.45),xytext=(.21,3.5),
               arrowprops={'arrowstyle':'->','color':RED},color=RED,size=9.5)
    b.set_title('B   Excess energy on a square ramp',fontsize=12)
    b.set_xlabel('Water delivered at the high edge (m³)')
    b.set_ylabel('Excess energy / initial water (m)')
    for i,(level,color) in enumerate([(.01,BLUE),(.1,TEAL),(.5,RED)]):
        q=[d for d in data if int(d['subdivisions'])==1 and float(d['lake'])==level
           and float(d['dt'])==.05 and float(d['n'])==.043 and float(d['epsilon'])>0.]
        x=[float(d['supplied']) for d in q]
        y=[float(d['extra'])/float(d['initial']) for d in q]
        b.plot(x,y,ls='-',marker='o',ms=4.8,lw=1.8,color=color)
        b.text(6.e-18,y[-1]+.014,f'{level*100:.0f} cm lake',size=9.5,color=color,weight='bold')
    b.set_xscale('log')
    b.set_xticks([1.e-19,1.e-15,1.e-11,1.e-7])
    b.set_ylim(0.,.37)
    b.grid(axis='y',lw=.5,color='#e7eaed')
    b.set_axisbelow(True)
    fig.text(.055,.041,'A uses the isolated triangular control. B uses two triangles, a 0.05 s step and Manning n = 0.043.',
             size=9.1,color=GRAY)
    save(fig,evidence/'shore.jpg')


def wet(m,r,j):
    # Draw the actual submerged polygon. Color it by volume per unit wet area.
    z=m.x[:,2].astype(np.longdouble)
    h=r.node[j,:,N.Depth]
    polygons=[]
    values=[]
    for k,tri in enumerate(m.t):
        if r.tri[j,k,T.AreaWet]<=0.:
            continue
        vertices=[]
        for i,p in zip(tri,np.roll(tri,-1)):
            if h[i]>0.:
                vertices.append(m.x[i,:2])
            if (h[i]>0.)!=(h[p]>0.):
                a,b=(i,p) if h[i]>0. else (p,i)
                rise=z[b]-z[a]
                f=float(h[a]/rise) if rise>h[a] else 1.
                vertices.append((1.-f)*m.x[a,:2]+f*m.x[b,:2])
        polygons.append(vertices)
        values.append(float(r.tri[j,k,T.Stored]/r.tri[j,k,T.AreaWet]))
    return polygons,np.asarray(values)


def frame(ax,m):
    ax.add_collection(PolyCollection(m.x[m.t,:2],facecolors=GROUND,edgecolors='none'))
    ax.set_aspect('equal')
    ax.set(xlim=(-76,76),ylim=(-76,76),xticks=[-50,0,50],yticks=[-50,0,50])
    ax.tick_params(labelsize=9)
    ax.spines[['bottom','left']].set_visible(False)
    ax.set_xlabel('Local x (m)',size=9.5)
    ax.set_ylabel('Local y (m)',size=9.5)
    ax.add_collection(LineCollection(m.x[m.conn[:,:2],:2],lw=.28,colors='#8b9298',alpha=.77,zorder=3))
    ax.add_collection(LineCollection(m.aperture,lw=3.8,colors='#941c5c',zorder=6,capstyle='round'))


def load(ref,manifest,key,work,inputs):
    i=next(j for j,d in enumerate(ref['cases']) if d['key']==key)
    return terrain(ref['cases'][i],inputs),recover(manifest['records'][i],work)


def water(ax,m,r):
    frame(ax,m)
    polygons,depth=wet(m,r,3)
    shade=LinearSegmentedColormap.from_list('depth',['#bce4ef','#68bfd0','#297daf','#143563'])
    field=PolyCollection(polygons,array=depth,cmap=shade,norm=LogNorm(.0001,1.,clip=True),
                         edgecolors='none',zorder=2)
    ax.add_collection(field)
    return field


def section(evidence,work,inputs):
    ref=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    m,r=load(ref,manifest,OLD,work,inputs)
    _,sign=recover_old(m)
    edges=m.x[m.conn[sign!=0,:2],:2]
    fig,(a,b)=plt.subplots(1,2,figsize=(10.5,6.2))
    fig.subplots_adjust(left=.065,bottom=.245,top=.766,right=.97,wspace=.18)
    fig.text(.052,.945,'A wet path still misses 3.51 m³/s at the old cut',size=16,weight='bold',va='top')
    fig.text(.052,.886,'Pond 193556    /    Day 268    /    60 m window    /    Two subdivisions    /    0.05 s maximum step',
             size=9.8,color=GRAY,va='top')
    a.set_title('A   Depth over wet ground at 120 s',fontsize=11.3)
    sea=water(a,m,r)
    b.set_title('B   Flux balance from 30 to 120 s',fontsize=11.3)
    frame(b,m)
    residual=r.tri[3,:,T.VolumeResidual].astype(float)/90.
    shade=LinearSegmentedColormap.from_list('residual',['#18477a','#fbfbfc','#ac291d'])
    field=PolyCollection(m.x[m.t,:2],array=residual,cmap=shade,norm=TwoSlopeNorm(0.,-1.5,1.5),
                         edgecolors='none',zorder=2)
    b.add_collection(field)
    for ax in (a,b):
        ax.add_collection(LineCollection(edges,lw=2.1,colors=ORANGE,capstyle='round',zorder=5))
    for ax,artist,ticks,labels,caption in [
            (a,sea,[.0001,.001,.01,.1,1.],['≤0.1','1','10','100','≥1,000'],'Mean depth per wet polygon (mm)'),
            (b,field,[-1.5,-.75,0.,.75,1.5],['−1.50','−0.75','0','0.75','1.50'],
             'Net trace inflow minus storage rate (m³/s)')]:
        x=ax.get_position().x0
        width=ax.get_position().width
        cax=fig.add_axes((x,.135,width,.017))
        q=fig.colorbar(artist,cax=cax,orientation='horizontal',ticks=ticks)
        q.ax.set_xticklabels(labels)
        q.ax.tick_params(labelsize=8.4,pad=2.)
        q.ax.minorticks_off()
        q.ax.set_xlabel(caption,size=9.)
    fig.legend(handles=[Line2D([],[],lw=3,color='#941c5c',label='Inlet'),
                        Line2D([],[],lw=2.5,color=ORANGE,label='Original partition'),
                        Patch(facecolor=GROUND,label='Dry ground in A')],
               ncol=3,loc='lower center',bbox_to_anchor=(.5,.001),fontsize=9.3)
    save(fig,evidence/'partition.jpg')


def compare(evidence,work,inputs):
    ref=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    q=rows(evidence/'aggregates.csv.gz')
    fig,axes=plt.subplots(1,3,figsize=(12,5.65))
    fig.subplots_adjust(left=.05,bottom=.275,top=.73,right=.972,wspace=.25)
    fig.text(.05,.947,'Why a wet footprint can be misleading',size=16,weight='bold',va='top')
    fig.text(.05,.878,'Pond 594006    /    Day 268    /    60 m window    /    At 120 s    /    0.05 s maximum step',
             size=10,color=GRAY,va='top')
    for j,ax in enumerate(axes):
        key='321492-peakCross-r60-day268-d'+('1' if j==0 else '2')+'-50-pond'
        m,r=load(ref,manifest,key,work,inputs)
        d=next(t for t in q if t['key']==key and t['at']=='120.0')
        if j!=2:
            sea=water(ax,m,r)
            coverage=float(d['wet'])
        else:
            from scales import true_area
            share=np.array(true_area(m,r,3)[:,0]/m.area,float)
            frame(ax,m)
            shade=LinearSegmentedColormap.from_list('percent',[GROUND,'#ffbd52','#af2924'])
            field=PolyCollection(m.x[m.t,:2],array=share,cmap=shade,
                                 edgecolors='none',zorder=2)
            field.set_clim(0.,1.)
            ax.add_collection(field)
            coverage=float(d['area_mm'])
        ax.set_title(['A   Original triangles','B   Two subdivisions','C   Fraction deeper than 1 mm'][j],fontsize=11)
        ax.text(.0,-.28,f'{coverage:,.1f} m²'+(' above 1 mm' if j==2 else ' with positive depth'),
                transform=ax.transAxes,fontsize=9.2,weight='bold')
    for artist,x,width,ticks,labels,caption in [
            (sea,.12,.42,[.0001,.001,.01,.1,1.],['≤0.1','1','10','100','≥1,000'],'Mean depth per wet polygon (mm)'),
            (field,.718,.232,[0.,.25,.5,.75,1.],['0','25','50','75','100'],'Share of each triangle (%)')]:
        cax=fig.add_axes((x,.10,width,.019))
        q=fig.colorbar(artist,cax=cax,orientation='horizontal',ticks=ticks)
        q.ax.set_xticklabels(labels)
        q.ax.tick_params(labelsize=8.8,pad=2.)
        q.ax.minorticks_off()
        q.ax.set_xlabel(caption,size=9.)
    fig.text(.05,.793,'The purple legs supply 0.698 m³ in each trial. Both leave the remote perimeter shallower than 1 mm.',
             color=INK,size=10.3)
    save(fig,evidence/'film.jpg')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=INPUT)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    theme()
    shore(opts.evidence)
    section(opts.evidence,opts.work,opts.inputs)
    compare(opts.evidence,opts.work,opts.inputs)
