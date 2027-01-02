"""Observe the simulated waterline, every loop and equal-arc profiles."""
import argparse,json
import numpy as np
from scipy.ndimage import label
from numba import njit
from pathlib import Path
from audit import SEEDS,write,digest
from gauge import load,read

def outline(mask,dx):
    index,n=label(mask,np.ones((3,3)))
    if not n:raise ValueError('empty')
    land=index==(np.bincount(index.ravel())[1:].argmax()+1)
    pts=np.argwhere(land)[:,::-1].astype(float)
    c=pts.mean(0)
    x,y=(pts-c).T
    def loss(h,v):
        u=np.rint(h+c[0]).astype(int)
        t=np.rint(v+c[1]).astype(int)
        inside=(u>=0)&(t>=0)&(u<land.shape[1])&(t<len(land))
        return 1.-land[t[inside],u[inside]].sum()/len(u),int((~inside).sum())
    half,out=loss(-x,-y)
    tests=[]
    for theta in range(180):
        a=np.deg2rad(2*theta)
        ct,st=np.cos(a),np.sin(a)
        import_loss,clipped=loss(ct*x+st*y,st*x-ct*y)
        tests.append((import_loss,theta,clipped))
    val,angle,clip=min(tests)
    return dict(spacing_m=dx,area_km2=land.sum()*dx*dx/1.e6,components=n,half_loss=half,
                reflected_loss=val,axis_deg=angle,reflected_outside=clip,half_outside=out,
                border=bool(land[[0,-1]].any() or land[:,[0,-1]].any()))

def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def loops(xy,tr,z,sea,extra):
    # Adjacent triangles can have different winding. Orient every line from
    # a shared edge to another, using a positive vertex as the left test.
    cut=np.flatnonzero(sea[tr].any(1)&(~sea[tr]).any(1))
    t=tr[cut]
    if not len(t):raise ValueError('no shore')
    i,j=t,np.roll(t,-1,axis=1)
    k=sea[i]!=sea[j]
    u,v=np.minimum(i,j)[k],np.maximum(i,j)[k]
    if (z[u]*z[v]>=0).any():raise ValueError(('ambiguous contact',int((z[u]*z[v]>=0).sum())))
    key,ids,counts=np.unique(u.astype(np.int64)*len(z)+v,return_inverse=True,return_counts=True)
    if (counts!=2).any():raise ValueError('missing shared edge')
    low=key//len(z)
    high=key%len(z)
    alpha=z[low]/(z[low]-z[high])
    pts=np.column_stack((xy,z,extra))
    at=pts[low]+alpha[:,None]*(pts[high]-pts[low])
    if np.max(np.abs(at[:,2]))>1.e-8:raise ValueError('waterline')
    a,b=ids.reshape(-1,2).T
    ref=xy[t[np.arange(len(t)),np.argmax(z[t],axis=1)]]
    side=cross(at[b,:2]-at[a,:2],ref-at[a,:2])
    if (side==0.).any():raise ValueError('degenerate')
    i,j=np.where(side>0,a,b),np.where(side>0,b,a)
    if (np.bincount(i)!=1).any() or (np.bincount(j)!=1).any() or len(key)!=len(t):
        raise ValueError('inconsistent orientation')
    # Independent, edge-by-edge linear interpolation inside each triangle.
    delta=(z[u]-z[v])[:,None]
    loc=(xy[v]*z[u,None]-xy[u]*z[v,None])/delta
    error=np.abs(loc-at[ids,:2]).max()
    if error>1.e-8:raise ValueError('trace')
    signed=cross(at[i,:2],at[j,:2]).sum()/2.
    distance=np.linalg.norm(at[i,:2]-at[j,:2],axis=1).sum()
    following=j[i.argsort()]
    faces=cut[i.argsort()]
    seen=np.zeros(len(t),bool)
    polylines=[]
    for p in range(len(t)):
        if seen[p]:continue
        order=[]
        h=p
        while not seen[h]:
            seen[h]=True
            order.append(h)
            h=following[h]
        if h!=p:raise ValueError('broken loop')
        positions=at[order,:2]
        centered=positions-positions.mean(axis=0)
        area=cross(centered,np.roll(centered,-1,axis=0)).sum()/2.
        lengths=np.linalg.norm(np.roll(positions,-1,axis=0)-positions,axis=1)
        if np.any(lengths<=0):raise ValueError('duplicate crossing')
        polylines.append((area,lengths,at[order],faces[order]))
    np.testing.assert_allclose([signed,distance],[sum(v[0] for v in polylines),
         sum(v[1].sum() for v in polylines)],atol=1.e-4,rtol=1.e-10)
    polylines.sort(key=lambda a:-a[0])
    if polylines[0][0]<=0:raise ValueError('no island')
    return polylines,dict(shared=len(key),ambiguous=0,ties=0,max_error_m=error,
          signed_km2=signed/1.e6,total_km=distance/1000,
          loops=[dict(area_km2=a/1.e6,length_km=d.sum()/1.e3,edges=len(d)) for a,d,_,_ in polylines])

def locate(arc,points,s):
    p=np.mod(s,arc[-1])
    i=arc.searchsorted(p,side='right')-1
    f=(p-arc[i])/(arc[i+1]-arc[i])
    return i,points[i]+f[:,None]*(points[(i+1)%len(points)]-points[i])

def bends(arc,points,s,width):
    _,current=locate(arc,points,s)
    _,behind=locate(arc,points,s-width)
    _,ahead=locate(arc,points,s+width)
    a=(current-behind)[:,:2]
    b=(ahead-current)[:,:2]
    return np.rad2deg(np.arctan2(cross(a,b),np.einsum('ij,ij->i',a,b)))

def segments(yes,thin):
    count=len(yes)
    if yes.all():return [(0,count,int(thin.sum()))]
    result=[]
    for i in np.flatnonzero(yes&~np.roll(yes,1)):
        n=0
        bare=0
        while yes[(i+n)%count]:
            bare+=int(thin[(i+n)%count])
            n+=1
        result.append((int(i),n,bare))
    if sum(p[1] for p in result)!=yes.sum():raise ValueError('arc segmentation')
    return result

@njit(cache=True)
def star(n,tr):
    offset=np.zeros(n+1,np.int32)
    for t in range(len(tr)):
        for k in range(3):offset[tr[t,k]+1]+=1
    for i in range(n):offset[i+1]+=offset[i]
    addr=offset[:-1].copy()
    faces=np.empty(3*len(tr),np.int32)
    for t in range(len(tr)):
        for k in range(3):
            i=tr[t,k]
            faces[addr[i]]=t
            addr[i]+=1
    return offset,faces

@njit(cache=True)
def beam(x,y,dx,dy,start,sign,xy,tr,z,ptr,faces,dist,selected):
    # t is distance from the waterline. Inward and outward distances are
    # positive, with sign making height/depth positive on the required side.
    t=0.
    h=0.
    f=start
    prior=-1
    j=0
    peak100=0.
    unbroken=True
    rises=False
    for _ in range(4096):
        if f<0:return -1.,peak100,rises
        t1=1.e30
        a=-1
        b=-1
        end=0.
        for k in range(3):
            u=tr[f,k]
            v=tr[f,(k+1)%3]
            ax=xy[u,0]-x
            ay=xy[u,1]-y
            ex=xy[v,0]-xy[u,0]
            ey=xy[v,1]-xy[u,1]
            det=dx*ey-dy*ex
            if abs(det)<1.e-15:continue
            at=(ax*ey-ay*ex)/det
            if at<=t+1.e-8 or at>=t1:continue
            alpha=(ax*dy-ay*dx)/det
            if alpha< -1.e-10 or alpha>1.+1.e-10:continue
            a=u
            b=v
            t1=at
            end=sign*(z[u]+alpha*(z[v]-z[u]))
        if a<0:return -1.,peak100,rises
        grade=(end-h)/(t1-t)
        if grade<=1.:unbroken=False
        done=min(t1,dist[-1])
        if end<=0.:
            done=min(done,t if h<=0. else t-h/grade)
        if unbroken and h+grade*(done-t)>=30.:rises=True
        if t<100.:peak100=max(peak100,h,h+grade*(min(done,100.)-t))
        while j<len(dist) and dist[j]<=done:
            selected[j]=h+grade*(dist[j]-t)
            j+=1
        if end<=0. and done<dist[-1]:return done,peak100,rises
        if j==len(dist):return 1.e10,peak100,rises
        prior=f
        f=-1
        for c in range(ptr[a],ptr[a+1]):
            w=faces[c]
            if w==prior:continue
            if tr[w,0]==b or tr[w,1]==b or tr[w,2]==b:
                f=w
                break
        h=end
        t=t1
    return -1.,peak100,rises

@njit(cache=True)
def profiles(xy,tr,z,points,directions,start):
    ptr,faces=star(len(xy),tr)
    n=len(points)
    depths=np.full((n,8,4),np.nan)
    hit=np.zeros((n,8))
    peaks=np.zeros(n)
    steep=np.zeros(n,np.bool_)
    dist=np.array([50.,100.,250.,1000.])
    for i in range(n):
        x,y=points[i,0],points[i,1]
        vx,vy=directions[i]
        for k in range(8):
            alpha=np.pi if k==7 else (k-3)*np.pi/8.
            dx=vx*np.cos(alpha)-vy*np.sin(alpha)
            dy=vy*np.cos(alpha)+vx*np.sin(alpha)
            sign=1. if k==7 else -1.
            stop,high,ok=beam(x,y,dx,dy,start[i],sign,xy,tr,z,ptr,faces,dist,depths[i,k])
            hit[i,k]=stop
            if k==7:
                steep[i]=ok
                peaks[i]=high
    return depths,hit,peaks,steep

def inspect(xy,tr,z,sea,stock,expo):
    coast,summary=loops(xy,tr,z,sea,np.column_stack((stock,expo)))
    area,lengths,positions,faces=coast[0]
    arc=np.r_[0.,np.cumsum(lengths)]
    n=int(np.ceil(arc[-1]/20.))
    dx=arc[-1]/n
    s=(np.arange(n)+.5)*dx
    index,pts=locate(arc,positions,s)
    vector=(positions[(index+1)%len(positions),:2]-positions[index,:2])/lengths[index,None]
    normal=np.column_stack((vector[:,1],-vector[:,0]))
    start=faces[index]
    depths,hit,peaks,steep=profiles(xy,tr,z,pts,normal,start)
    if np.any(hit==0.):raise ValueError('incorrect terrain orientation')
    thin=pts[:,3]<.05
    def point(i):
        return dict(station=i,arc_m=s[i],triangle=start[i],xy_m=pts[i,:2],loose_m=pts[i,3],
            exposure=pts[i,4],direction=normal[i],normal_land_m=[None if np.isnan(x) else x for x in depths[i,7]],
            normal_water_m=[None if np.isnan(x) else x for x in depths[i,3]],
            ray_m=[None if a>=1.e10 else a for a in hit[i]])
    def group(mask):
        blocks=segments(mask,thin)
        rec=dict(samples=mask.sum(),km=mask.sum()*dx/1000.,thin_km=(mask&thin).sum()*dx/1000.,
                 segments=len(blocks),thin_segments=sum(2*c>=b for _,b,c in blocks))
        if blocks:
            j,k,bare=max(blocks,key=lambda q:q[1])
            rec.update(largest_m=k*dx,median_exposure=np.median(pts[mask,4]),
                       location=point((j+k//2)%n))
        return rec
    unknown=hit<0.
    good=~unknown.any(axis=1)
    count=(hit[:,:7]<1.e10).sum(axis=1)
    table=dict(n=n,step_m=dx,trace=summary,land_km=arc[-1]/1000.,all_profiles_complete=good.sum(),
         unresolved_by_direction=unknown.sum(axis=0),thin=group(thin),probes={},turns={},
         first_return=np.bincount(count[good],minlength=8))
    for j,k in enumerate([50,100,250]):
        up,down=depths[:,7,j],depths[:,3,j]
        summary={}
        for title,values in [('land',up),('marine',down)]:
            known=np.isfinite(values)
            summary[title]=dict(complete=known.sum(),steep=group(values>=k))
            if known.any():
                summary[title].update(maximum=np.nanmax(values),
                    location=point(np.nanargmax(values)),median=np.nanmedian(values))
        table['probes'][k]=summary
    for k in [100,250,500]:
        angle=bends(arc,positions,s,k)
        table['turns'][k]=dict(convex=group(angle>=60.),concave=group(angle<=-60.),
                recess=group((angle<=-60.)&(count>=4)&good))
        if k==250:
            table.update(straight_open=group((np.abs(angle)<60.)&(count==0)&good&
               (depths[:,7,1]<100.)),enclosed=group(good&(count>=4)),clear=group(good&(count==0)))
    table.update(steep30=group(steep),low20=group((peaks<=20.)&np.isfinite(depths[:,7,1])))
    return table

def run(w,s,out):
    path=w/'primary'/str(s)/'stage6.npz'
    source=w/'audits'/str(s)/'supports.npz'
    a=read(source.with_name('screens.json'))
    if digest(source)!=a['support_sha256'] or digest(path)!=a['file_sha256']:raise ValueError('mismatch')
    with np.load(source) as f:land=~f['sea']
    reduced=land.reshape(192,2,192,2).mean(axis=(1,3))>=.5
    shapes=[outline(land,60.),outline(reduced,120.)]
    b=load(path,keys='xy tri f_bed l_ocean f_sed expo'.split())
    rec=inspect(b.xy,b.tri,b.f_bed,b.l_ocean!=0,b.f_sed,b.expo)
    print(s,rec['n'],rec['land_km'],rec['unresolved_by_direction'],
          rec['steep30']['km'],rec['low20']['km'],len(rec['trace']['loops']),flush=True)
    write(out,dict(seed=s,terrain=a['file_sha256'],support=a['support_sha256'],
         code=digest(Path(__file__)),form=shapes,coast=rec))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
