"""Compact views of observed water geometry, without changing wet fronts."""
from argparse import ArgumentParser
import os
from pathlib import Path
from build import *
from contact import reaches
from facets import subdivision,split,ZERO,BASIS,orient,dot
from field import recover,terrain,INPUT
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
RED='#ac3a2a'
ORANGE='#ec932c'
GRAY='#607284'
GROUND='#e4e5e0'
LINE='#c4cbd0'
ENTRY='#941c5c'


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


def heading(fig,title,note):
    fig.text(.052,.946,title,size=16,weight='bold',va='top')
    fig.text(.052,.875,note,size=10.3,color=GRAY,va='top')


def series(ax):
    ax.grid(axis='y',lw=.65,color='#e5e8eb')
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9.)


def ramp(evidence):
    fig,(a,b)=plt.subplots(1,2,figsize=(11,4.95))
    fig.subplots_adjust(left=.09,bottom=.235,top=.69,right=.967,wspace=.31)
    heading(fig,'Two separate shores preserve the low lake',
            'A 1 cm lake at the foot of a one-metre ramp. The high edge receives a diminishing supply for 0.05 s.')
    a.set_title('A    Increase in wet area',fontsize=11.7)
    b.set_title('B    Mechanical energy beyond the supply',fontsize=11.7)
    for ax in (a,b):
        series(ax)
        ax.set(xlim=(-.13,3.13),xticks=range(4),xticklabels=['1 mm','1 μm','1 nm','1 pm'])
        ax.set_xlabel('Inlet head above the crest')
    a.set_yscale('log')
    a.set_ylim(1.e-7,3.5)
    a.set_yticks([1.e-7,1.e-5,1.e-3,.1,1.])
    a.set_ylabel('Newly submerged area (m²)')
    b.set_ylim(-.04,.38)
    b.set_yticks([0.,.1,.2,.3])
    b.set_ylabel('Excess per initial water volume (m)')
    for folder,color,label in [(BASE/'evidence',RED,'Shared depth'),(evidence,TEAL,'Moving shores')]:
        data=rows(folder/'shore-first.csv.gz')
        group=[q for q in data if int(q['subdivisions'])==1 and float(q['lake'])==.01
               and float(q['dt'])==.05 and float(q['n'])==.043 and float(q['epsilon'])>0.]
        assert len(group)==4
        group.sort(key=lambda r:-float(r['epsilon']))
        for ax,y in [(a,[float(r['wet'])-float(r['prior_wet']) for r in group]),
                     (b,[float(r['extra'])/float(r['initial']) for r in group])]:
            ax.plot(range(4),y,lw=2.,marker='o',ms=5.,color=color,label=label)
    a.text(.03,.85,'Shared depth',size=9.4,weight='bold',color=RED,transform=a.transAxes)
    a.text(.52,.49,'Moving shores',size=9.4,weight='bold',color=TEAL,transform=a.transAxes)
    b.text(.03,.70,'Shared depth',size=9.4,weight='bold',color=RED,transform=b.transAxes)
    b.text(.03,.17,'Moving shores',size=9.4,weight='bold',color=TEAL,transform=b.transAxes)
    fig.text(.052,.043,'Same two triangles, grant and resistance. Neither calculation transfers water between vertices in this step.',
             size=9.2,color=GRAY)
    save(fig,evidence/'ramp.jpg')


def surface(m,r,j,threshold=0.,pieces=False):
    """Every positive piece is drawn, including disjoint fragments and overlaps."""
    h=r.node[j,:,N.Depth]
    legs=reaches(m,r,j)
    polygons=[]
    values=[]
    area=0.
    for k,tri in enumerate(m.t):
        t=r.tri[j,k]
        if t[T.AreaWet]==0.:
            continue
        f=np.zeros((3,3),REAL)
        for i,p in enumerate(tri):
            for l,q in enumerate(tri):
                if i!=l:
                    f[i,l]=legs[p,q]
        parts=[(BASIS,tuple(h[tri]))] if f.sum()==6. else subdivision(h[tri],f)
        for poly,level in parts:
            if level==ZERO:
                continue
            if threshold:
                poly,_=split(poly,tuple(v-threshold for v in level))
                if len(poly)<3:
                    continue
            portion=sum(orient(poly[0],poly[l],poly[l+1]) for l in range(1,len(poly)-1))
            if portion<=0.:
                continue
            area+=m.area[k]*portion
            polygons.append(np.asarray(poly,float)@m.x[tri,:2])
            mean=t[T.Stored]/t[T.AreaWet]
            if pieces:
                mean=sum(orient(poly[0],poly[l],poly[l+1])*
                         sum(dot(x,level) for x in (poly[0],poly[l],poly[l+1]))
                         for l in range(1,len(poly)-1))/(3.*portion)
            values.append(float(mean))
    if not threshold:
        np.testing.assert_allclose(area,r.tri[j,:,T.AreaWet].sum(),atol=1.e-10,rtol=1.e-11)
    return polygons,np.asarray(values),area


def frame(ax,m):
    ax.add_collection(PolyCollection(m.x[m.t,:2],facecolors=GROUND,edgecolors='none'))
    ax.set_aspect('equal')
    ax.set(xlim=(-76,76),ylim=(-76,76),xticks=[-50,0,50],yticks=[-50,0,50])
    ax.tick_params(labelsize=9)
    ax.spines[['bottom','left']].set_visible(False)
    ax.set_xlabel('Local x (m)',size=9.5)
    ax.set_ylabel('Local y (m)',size=9.5)
    ax.add_collection(LineCollection(m.x[m.conn[:,:2],:2],lw=.28,colors='#8b9298',alpha=.77,zorder=3))
    ax.add_collection(LineCollection(m.aperture,lw=3.8,colors=ENTRY,zorder=6,capstyle='round'))


def load(ref,manifest,key,work,inputs):
    i=next(j for j,d in enumerate(ref['cases']) if d['key']==key)
    return terrain(ref['cases'][i],inputs),recover(manifest['records'][i],work)


def water(ax,m,r,j=3,threshold=0.,pieces=False):
    frame(ax,m)
    polygons,depth,area=surface(m,r,j,threshold,pieces)
    shade=LinearSegmentedColormap.from_list('depth',['#bce4ef','#68bfd0','#297daf','#143563'])
    field=PolyCollection(polygons,array=depth,cmap=shade,norm=LogNorm(.0001,.01 if pieces else 1.,clip=True),
                         edgecolors='none',zorder=2,antialiaseds=False)
    ax.add_collection(field)
    return field,area


def key(fig,position,artist,ticks,labels,caption):
    ax=fig.add_axes(position)
    q=fig.colorbar(artist,cax=ax,orientation='horizontal',ticks=ticks)
    q.ax.set_xticklabels(labels)
    q.ax.tick_params(labelsize=8.4,pad=2.)
    q.ax.minorticks_off()
    q.ax.set_xlabel(caption,size=9.)


def depthkey(fig,position,artist):
    key(fig,position,artist,[.0001,.001,.01,.1,1.],['≤0.1','1','10','100','≥1,000'],
        'Mean depth on the wet part of each triangle (mm)')


def partition(evidence,work,inputs):
    ref=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    m,r=load(ref,manifest,OLD,work,inputs)
    _,sign=recover_old(m)
    edges=m.x[m.conn[sign!=0,:2],:2]
    fixed=next(v for v in rows(evidence/'fixed.csv.gz') if v['key']==OLD and float(v['at'])==120.)
    fig,(a,b)=plt.subplots(1,2,figsize=(10.7,6.25))
    fig.subplots_adjust(left=.065,bottom=.253,top=.766,right=.97,wspace=.18)
    diff=float(fixed['discrepancy'])
    heading(fig,f'The old partition has a {abs(diff):.2f} m³/s imbalance',
            'Pond 193556    /    Day 268    /    60 m window    /    Two subdivisions    /    0.05 s maximum step')
    a.set_title('A    Water at shutoff, 120 s',fontsize=11.3)
    sea,_=water(a,m,r)
    b.set_title('B    Local balances from 30 to 120 s',fontsize=11.3)
    frame(b,m)
    residual=r.tri[3,:,T.VolumeResidual].astype(float)/90.
    peak=np.ceil(abs(residual).max()*2.)/2.
    shade=LinearSegmentedColormap.from_list('residual',['#18477a','#fbfbfc','#ac291d'])
    field=PolyCollection(m.x[m.t,:2],array=residual,cmap=shade,norm=TwoSlopeNorm(0.,-peak,peak),
                         edgecolors='none',zorder=2)
    b.add_collection(field)
    for ax in (a,b):
        ax.add_collection(LineCollection(edges,lw=2.1,colors=ORANGE,capstyle='round',zorder=5))
    depthkey(fig,[a.get_position().x0,.145,a.get_position().width,.017],sea)
    ticks=np.linspace(-peak,peak,5)
    key(fig,[b.get_position().x0,.145,b.get_position().width,.017],field,
        ticks,[f'{x:g}' for x in ticks],'Net trace inflow minus storage rate (m³/s)')
    fig.legend(handles=[Line2D([],[],lw=3,color=ENTRY,label='Inlet'),
                        Line2D([],[],lw=2.5,color=ORANGE,label='Original partition'),
                        Patch(facecolor=GROUND,label='Dry ground in A')],
               ncol=3,loc='lower center',bbox_to_anchor=(.5,.001),fontsize=9.3)
    save(fig,evidence/'partition.jpg')


def sensitivity(evidence,work,inputs):
    ref=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    fig,axes=plt.subplots(1,3,figsize=(12,5.65))
    fig.subplots_adjust(left=.05,bottom=.275,top=.73,right=.972,wspace=.25)
    heading(fig,'Only 160 m² exceed 1 mm on the subdivided grid',
            'Pond 594006    /    Day 268    /    60 m window    /    Shutoff at 120 s    /    0.05 s maximum step')
    for j,ax in enumerate(axes):
        tag='321492-peakCross-r60-day268-d'+('1' if j==0 else '2')+'-50-pond'
        m,r=load(ref,manifest,tag,work,inputs)
        sea,area=water(ax,m,r,threshold=.001 if j==2 else 0.,pieces=True)
        label=['Native triangles','Two subdivisions','Two subdivisions, >1 mm'][j]
        ax.set_title(label+f'\n{area:,.1f} m²',fontsize=10.8)
    key(fig,[.311,.153,.38,.019],sea,[.0001,.001,.01],['≤0.1','1','≥10'],
        'Mean depth of each wet piece (mm)')
    fig.legend(handles=[Line2D([],[],lw=3,color=ENTRY,label='Inlet'),Patch(facecolor=GROUND,label='Outside the depth test')],
               ncol=2,loc='lower center',bbox_to_anchor=(.5,.004),fontsize=9.3)
    save(fig,evidence/'sensitivity.jpg')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--evidence',type=Path,default=OUT)
    cli.add_argument('--work',type=Path,default=WORK)
    cli.add_argument('--inputs',type=Path,default=INPUT)
    cli.add_argument('--controls',action='store_true')
    cfg=cli.parse_args()
    theme()
    ramp(cfg.evidence)
    if not cfg.controls:
        keys={r['key'] for r in read(cfg.evidence/'manifest.json')['records'] if 'snapshot' in r}
        if OLD in keys:
            partition(cfg.evidence,cfg.work,cfg.inputs)
        if all(f'321492-peakCross-r60-day268-d{d}-50-pond' in keys for d in (1,2)):
            sensitivity(cfg.evidence,cfg.work,cfg.inputs)
