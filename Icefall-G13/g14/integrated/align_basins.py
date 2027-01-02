"""One terminal drainage per attempted island. This observer never writes to the model."""
import argparse,json,hashlib,tempfile,itertools
from pathlib import Path
import numpy as np
from numba import njit
from audit import digest,write
from gauge import load,read
from recount import ids

RES=(32,64,128)
D=Path(__file__).resolve().parent

def state(w,s,h):
    keys='seed xy tri area f_bed l_ocean l_rec l_ord'.split()
    f=w/'primary'/str(s)/'stage6.npz'
    if f.exists():
        assert digest(f)==h
        return load(f,keys=keys)
    import zstandard
    with f.with_suffix('.npz.zst').open('rb') as packed,tempfile.TemporaryFile() as raw:
        zstandard.ZstdDecompressor().copy_stream(packed,raw)
        raw.seek(0)
        assert hashlib.file_digest(raw,'sha256').hexdigest()==h
        raw.seek(0)
        return load(raw,keys=keys)

@njit(cache=True)
def forest(r,order,area,land):
    a=area.copy()
    donor=np.full(len(r),-1,np.int32)
    for k in range(len(order)-1,-1,-1):
        i=order[k]
        j=r[i]
        if not (land[i] and land[j]):continue
        a[j]+=a[i]
        t=donor[j]
        if t<0 or a[i]>a[t] or (a[i]==a[t] and i<t):donor[j]=i
    return a,donor

def basin(b):
    r=b.l_rec
    land=b.l_ocean==0
    rank=np.full(len(r),-1,dtype='i4')
    rank[b.l_ord]=np.arange(len(r))
    assert rank.min()>=0 and r.min()>=0 and r.max()<len(r)
    interior=land&land[r]
    assert np.all(rank[r[interior]]<rank[interior])
    area,donor=forest(r,b.l_ord,b.area,land)
    # Recover each terrestrial outlet independently by pointer doubling.
    last=np.where(interior,r,np.arange(len(r)))
    for _ in range(len(r).bit_length()):
        new=last[last]
        if (last==new).all():break
        last=new
    exits=np.flatnonzero(land&~land[r])
    sizes=np.bincount(last[land],weights=b.area[land],minlength=len(r))
    np.testing.assert_allclose(sizes[exits],area[exits],rtol=1.e-11)
    assert np.isclose(area[exits].sum(),b.area[land].sum(),rtol=1.e-11)
    origin=exits[area[exits].argmax()]
    node=origin
    path=[node]
    while donor[node]>=0:
        node=donor[node]
        path.append(node)
    member=land&(last==origin)
    assert member[path].all()
    return area[origin],member,np.asarray(path)

def rotate(xy,area,mask,origin):
    delta=xy-xy[origin]
    center=np.average(delta[mask],axis=0,weights=area[mask])
    norm=np.linalg.norm(center)
    if norm<1.e-9:return None
    y=center/norm
    return (delta@np.array([[y[1],y[0]],[-y[0],y[1]]]))/np.sqrt(area[mask].sum())

@njit(cache=True)
def fill(points,tri,land,N,h):
    out=np.zeros((2*h,2*h),np.bool_)
    for a,b,c in tri:
        x,y=points[a,0]*N,points[a,1]*N
        x1,y1=points[b,0]*N,points[b,1]*N
        x2,y2=points[c,0]*N,points[c,1]*N
        det=(x1-x)*(y2-y)-(y1-y)*(x2-x)
        if det==0:raise ArithmeticError('flat face')
        for j in range(int(np.floor(min(y,y1,y2))),int(np.ceil(max(y,y1,y2)))):
            for i in range(int(np.floor(min(x,x1,x2))),int(np.ceil(max(x,x1,x2)))):
                p,q=i+.5-x,j+.5-y
                u=(p*(y2-y)-q*(x2-x))/det
                v=(q*(x1-x)-p*(y1-y))/det
                t=1-u-v
                if min(t,u,v)<-1.e-11:continue
                if t*land[a]+u*land[b]+v*land[c]>=.5-1.e-12:
                    if not (-h<=i<h and -h<=j<h):raise ArithmeticError('outside')
                    out[j+h,i+h]=True
    return out

def raster(xy,tri,land,res):
    tri=tri[land[tri].any(axis=1)]
    bound=int(np.ceil(np.max(abs(xy[tri]))*res))+1
    a=fill(xy,tri,land.astype(float),res,bound)
    v=np.argwhere(a)-bound
    return {(int(x),int(y)) for y,x in v}

def profile(xy,z):
    dist=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    assert np.all(np.diff(dist)>0.)
    if dist[-1]<=0 or np.ptp(z)<=0:return None
    q=np.interp(np.linspace(0.,dist[-1],101),dist,(z-z.min())/np.ptp(z))
    return q

def observe(w,s,folder,traces=None):
    f=folder/f'{s}.json'
    if not f.exists():return {'seed':s,'missing':'no packet'},{}
    raw=read(f)
    if 'state' not in raw:return {'seed':s,'missing':'no drainage record'},{}
    ref=raw['state']['basins']['marine_exits']['0.0']
    b=state(w,s,raw['raw'])
    assert int(b.seed)==s==raw['seed']
    size,mask,path=basin(b)
    assert path[0]==ref['largest_node'] and np.isclose(size/1.e6,ref['maximum_km2'],rtol=1.e-11)
    xy=rotate(b.xy,b.area,mask,path[0])
    if traces is not None and xy is not None:traces[s]=xy[path]
    z=b.f_bed[path]
    loc=b.xy[path]
    q=profile(loc,z)
    masks={} if xy is None else {r:raster(xy,b.tri,mask,r) for r in RES}
    report=dict(seed=s,raw=raw['raw'],source=digest(f),outlet=path[0],head=path[-1],area_km2=size/1.e6,
        area_ratio={str(r):len(m)/(r*r) for r,m in masks.items()},nodes=len(path),
        length_m=np.linalg.norm(np.diff(loc,axis=0),axis=1).sum(),min_m=z.min(),max_m=z.max(),
        bed_rises=int(np.count_nonzero(z[1:]<z[:-1])),profile=q)
    print(s,path[0],round(size/1.e6,3),len(path),flush=True)
    return report,masks

def score(a,b):
    if not a or not b:return None
    hits=len(a&b)
    count=len(a|b)
    both=np.array(list(a)+list(b))
    lo=both.min(axis=0)
    shape=both.max(axis=0)+1-lo
    def array(m):
        out=np.zeros(shape,dtype=bool)
        out[tuple((np.array(list(m))-lo).T)]=True
        return out
    x,y=array(a),array(b)
    assert np.count_nonzero(x&y)==hits and np.count_nonzero(x|y)==count
    return hits/count

def pair(p,q):
    a,ma=p
    b,mb=q
    row=dict(a=a['seed'],b=b['seed'],overlap={},mirrored={},rmse=None,detrended=None)
    for r in RES:
        x=ma.get(r,set())
        y=mb.get(r,set())
        row['overlap'][str(r)]=score(x,y)
        row['mirrored'][str(r)]=score(x,{(-i-1,j) for i,j in y})
    if a.get('profile') is not None and b.get('profile') is not None:
        delta=np.asarray(a['profile'])-b['profile']
        row.update(rmse=np.sqrt(np.mean(delta**2)),
                  detrended=np.sqrt(np.mean((delta-np.linspace(delta[0],delta[-1],len(delta)))**2)))
    return row

def run(w,folder,out):
    data=[observe(w,s,folder) for s in ids]
    pairs=[pair(p,q) for p,q in itertools.combinations(data,2)]
    assert len(pairs)==15
    write(out,dict(method=digest(Path(__file__)),basins=[a for a,b in data],pairs=pairs))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('w','folder','out'):p.add_argument(name,type=Path)
    run(**vars(p.parse_args()))
