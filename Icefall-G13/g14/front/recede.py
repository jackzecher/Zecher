"""Independent compact pulse with advancing and receding parts of one shore."""
from argparse import ArgumentParser
from math import sqrt,pi
from pathlib import Path
import hashlib
import resource
from build import *
from contact import reaches
from facets import BASIS,ZERO,subdivision,split,orient,dot
from measure import audit
from field import pack,TYPES

H=.1
L=2.
U=np.array([1.,.5])
SPEED=np.linalg.norm(U)
AXIS=U/SPEED
K=2.*G*H/L**2
W=pi*H*L**2/2.
INITIAL=W*(U@U)/(2.*G)+pi*H**2*L**2/6.
TIMES=(0.,.5,1.)


def exact(x,t):
    r=x-U*t
    dilate=1.+K*t*t
    h=H/dilate*np.maximum(0.,1.-(r*r).sum(1)/(L**2*dilate))
    u=U+(K*t/dilate)*r
    return h,h[:,None]*u


def radius(t,d):
    return L*sqrt((1.+K*t*t)*(1.-d*(1.+K*t*t)/H))


def volume(poly,level):
    area=depth=0.
    for l in range(1,len(poly)-1):
        p,q,r=poly[0],poly[l],poly[l+1]
        piece=orient(p,q,r)
        area+=piece
        depth+=piece*(dot(p,level)+dot(q,level)+dot(r,level))/3.
    return area,depth


def shoreline(m,r,j,d,plot=False):
    t=r.times[j]
    h=r.node[j,:,N.Depth]
    leg=reaches(m,r,j)
    xy=m.x[:,:2]-4.
    u=xy@AXIS
    R=radius(t,d)
    left=SPEED*t-R
    right=SPEED*t+R
    low,high=np.inf,-np.inf
    covered=amount=behind=wake=0.
    polygons=[]
    values=[]
    for k,tri in enumerate(m.t):
        if r.tri[j,k,T.AreaWet]==0.:
            continue
        f=np.zeros((3,3),REAL)
        for a,i in enumerate(tri):
            for b,l in enumerate(tri):
                if a!=b:
                    f[a,b]=leg[i,l]
        regions=[(BASIS,tuple(h[tri]))] if f.sum()==6. else subdivision(h[tri],f)
        for p,level in regions:
            if level==ZERO or max(dot(x,level) for x in p)<=d:
                continue
            if d:
                p,_=split(p,tuple(z-d for z in level))
                if len(p)<3:
                    continue
            area,water=volume(p,level)
            if area<=0.:
                continue
            covered+=m.area[k]*area
            amount+=m.area[k]*water
            proj=[dot(x,u[tri]) for x in p]
            low=min(low,min(proj))
            high=max(high,max(proj))
            if min(proj)<left:
                part,_=split(p,left-u[tri])
                if len(part)>=3:
                    a,v=volume(part,level)
                    behind+=m.area[k]*a
                    wake+=m.area[k]*v
            if plot:
                polygons.append(np.array(p,float)@xy[tri])
                values.append(float(water/area))
    row=dict(threshold=d,area=covered,wet_volume=amount,tail=low,nose=high,
             truth=pi*R*R,left=left,right=right,wake_area=behind,wake_water=wake)
    if d==0.:
        np.testing.assert_allclose([covered,amount],r.book[j,[B.FinalWet,B.FinalV]],atol=1.e-10)
    return row,polygons,values


def sample(m,r,dx,dt,floor):
    xy=m.x[:,:2]-4.
    boundary=np.unique(m.conn[m.boundary,:2])
    rows=[]
    views=[]
    for j,t in enumerate(r.times):
        h,flux=exact(xy,t)
        a=r.node[j]
        q=a[:,N.Depth,None]*a[:,N.Ux:N.Uy+1]
        b=r.budgets[j]
        ledger=audit(r,j,floor)
        absolute=m.surface@abs(a[:,N.Depth]-h)
        rate=m.surface@np.hypot(*(q-flux).T)
        p=a[:,N.Px:N.Py+1].sum(0)
        row=dict(status='integrated',dx=dx,dt=dt,at=t,steps=b['Steps'],transfer=b['Transfers'],
                 volume=b['FinalV'],work=b['FinalP']+b['FinalK'],energy_change=b['EnergyDefect'],
                 positive=b['PositiveDefect'],px=p[0],py=p[1],boundary=(a[boundary,N.Depth]>0.).sum(),
                 l_depth=absolute/W,l_discharge=rate/(W*sqrt(G*H)),**ledger)
        rows.append(row)
        for threshold,prefix in [(0.,''),(.001,'mm_')]:
            draw=dx==.125 and dt==.05 and t in (0.,1.)
            coast,polygons,values=shoreline(m,r,j,threshold,draw)
            row.update({prefix+k:v for k,v in coast.items() if k!='threshold'})
            if draw:
                views.append((t,threshold,polygons,values))
    return rows,views


def render(evidence,views):
    from figures import plt,theme,heading,save,Line2D,PolyCollection,LinearSegmentedColormap,LogNorm,INK,RED,GRAY
    from matplotlib.patches import Circle
    theme()
    fig,axes=plt.subplots(1,3,figsize=(11.8,5.15))
    fig.subplots_adjust(left=.06,bottom=.235,top=.69,right=.975,wspace=.24)
    heading(fig,'A circular pulse tests both advance and retreat',
            'Flat bed    /    No friction or source    /    0.125 m grid    /    0.05 s maximum step    /    Depth in each wet piece')
    shade=LinearSegmentedColormap.from_list('pulse',['#b8e1ee','#62bbcc','#246aaa','#183c68'])
    for ax,(t,d,p,values) in zip(axes,[views[0],views[2],views[3]],strict=True):
        x,y=t*U
        R=radius(t,d)
        ax.set_aspect('equal')
        ax.set(xlim=(-4,4),ylim=(-4,4),xticks=[-4,-2,0,2,4],yticks=[-4,-2,0,2,4])
        ax.set_facecolor('#f5f5f3')
        ax.tick_params(labelsize=8.5)
        ax.set_xlabel('x (m)',size=9.4)
        ax.set_ylabel('y (m)',size=9.4)
        ax.set_title(('Initial' if not t else 'After 1 s')+('   /   >1 mm' if d else '   /   >0'),fontsize=10.9)
        artist=PolyCollection(p,array=np.array(values),edgecolors='none',antialiaseds=False,
                              cmap=shade,norm=LogNorm(.0001,.1,clip=True))
        ax.add_collection(artist)
        ax.add_patch(Circle((x,y),R,fill=False,edgecolor=RED,lw=1.8))
        centre=t*U-R*AXIS
        perpendicular=np.array([-AXIS[1],AXIS[0]])
        place=np.vstack((centre-3.*perpendicular,centre+3.*perpendicular))
        ax.plot(*place.T,ls='--',color=INK,lw=1.)
    cax=fig.add_axes((.105,.081,.29,.017))
    cbar=fig.colorbar(artist,cax=cax,orientation='horizontal',ticks=[.0001,.001,.01,.1])
    cbar.ax.set_xticklabels(['≤0.1','1','10','100 mm'])
    cbar.ax.minorticks_off()
    cbar.ax.tick_params(labelsize=8.7)
    fig.legend(handles=[Line2D([],[],color=RED,lw=1.9,label='Exact contour'),
                        Line2D([],[],color=INK,ls='--',lw=1.,label='Exact trailing line')],
               ncol=2,loc='center',bbox_to_anchor=(.716,.081),fontsize=9.3)
    save(fig,evidence/'recession.jpg')


def run(evidence,work):
    app=Front(work)
    info=read(evidence/'controls.json')
    assert info['build']==app.build
    records=[]
    frames=[]
    hashes={}
    for dx in (.5,.25,.125):
        m=grid(round(8./dx),round(8./dx),8.,8.)
        h,_=exact(m.x[:,:2]-4.,0.)
        start=initial(m,h,(h>0.)*U[0],(h>0.)*U[1])
        for dt in (.05,.025):
            try:
                r=app.run(m,TIMES,start,dt=dt,fraction=8.*dt,n=0.)
            except ArithmeticError as error:
                records.append(dict(status='unresolved',reason=str(error),dx=dx,dt=dt))
                continue
            digest=hashlib.sha256()
            for key in TYPES:
                digest.update(pack(getattr(r,key)))
            hashes[f'{dx}-{dt}']=digest.hexdigest()
            series,views=sample(m,r,dx,dt,info['floor'])
            records.extend(series)
            frames.extend(views)
            row=series[-1]
            print(dx,dt,row['l_depth'],row['tail'],row['mm_tail'],row['wake_water'],
                  'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
    dest=evidence/'recession.csv.gz'
    table(dest,records)
    emit(evidence/'recession.json',dict(build=app.build,hashes=hashes,volume=W,energy=INITIAL,
         table=signature(dest),sources={k:signature(HERE/k) for k in ['RECESSION.md','recede.py']}))
    if frames:
        render(evidence,frames)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--evidence',type=Path,default=OUT)
    cli.add_argument('--work',type=Path,default=WORK)
    options=cli.parse_args()
    run(options.evidence,options.work)
