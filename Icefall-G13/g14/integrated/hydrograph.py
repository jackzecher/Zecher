"""Read a checked series and add physical levels and daily gauge values to the atlas."""
import argparse,hashlib,json
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from numba import njit
from audit import SEEDS,write,digest
from gauge import check,series,read,summarize,DAY
from atlas import Archive
from pool import geometry
from census import polygon

def encode(q):
    """Four bins with exact class boundaries and a dedicated zero."""
    if not np.isfinite(q).all() or np.min(q)<0 or np.max(q)>=4096:raise ValueError('gauge range')
    z=np.zeros(q.shape,np.uint16)
    for j,(a,b) in enumerate([(0.,.008),(.008,.03),(.03,.3),(.3,4096.)]):
        k=(q>=a)&(q<b)&(q>0.)
        v=q[k]
        t=(v-a)/(b-a) if j<3 else np.log(v/a)/np.log(b/a)
        start=max(1,j*16384)
        stop=(j+1)*16384
        z[k]=np.minimum(start+np.floor(t*(stop-start)),stop-1).astype(np.uint16)
    return z

def decode(z):
    q=np.zeros(z.shape,np.float64)
    for j,(a,b) in enumerate([(0.,.008),(.008,.03),(.03,.3),(.3,4096.)]):
        lo=max(1,j*16384)
        hi=(j+1)*16384
        mask=(z>=lo)&(z<hi)
        t=(z[mask].astype(float)-lo+.5)/(hi-lo)
        q[mask]=a+(b-a)*t if j<3 else a*np.exp(t*np.log(b/a))
    return q

@njit(cache=True)
def volume(depth,area,first,end,drop):
    total=0.
    for i in range(first,end):
        x=depth[i,0]-drop
        y=depth[i,1]-drop
        z=depth[i,2]-drop
        if z<=0.:continue
        if x>=0.:v=x+y+z
        elif y<=0.:v=z*z*z/((z-y)*(z-x))
        else:
            f=y/(y-x)
            v=f*(y+z)+(1.-f)*z*z/(z-x)
        total+=area[i]*v/3.
    return total

@njit(cache=True)
def solve(depth,area,ptr,level,bottom,cap,stock):
    # Common heads inside each surveyed component. Draw no flood extent
    # outside that component, where the rating has only vertical sidewalls.
    heights=np.empty_like(stock)
    worst=0.
    for j in range(stock.shape[1]):
        for i in range(stock.shape[0]):
            v=stock[i,j]
            if v>=cap[j]:heights[i,j]=level[j]
            elif v<=0.:heights[i,j]=bottom[j]
            else:
                lo=0.
                hi=level[j]-bottom[j]
                for _ in range(55):
                    d=(lo+hi)*.5
                    if volume(depth,area,ptr[j],ptr[j+1],d)>v:lo=d
                    else:hi=d
                heights[i,j]=level[j]-(lo+hi)*.5
            calc=volume(depth,area,ptr[j],ptr[j+1],level[j]-heights[i,j])
            worst=max(worst,abs(calc-min(v,cap[j])))
    return heights,worst

def terrain(raw,a):
    with np.load(raw) as f:
        h=f['f_bed']+f['l_H']
        tri=f['tri']
        xy=f['xy']
        ice=f['l_H']
    use=(a.members[tri]>=0).any(axis=1)
    faces=tri[use]
    label=a.members[faces].max(axis=1)
    order=np.argsort(label,kind='stable')
    faces=faces[order]
    label=label[order]
    if ((a.members[faces]>=0)&(a.members[faces]!=label[:,None])).any():
        raise ValueError('crossed components')
    depth=a.level[label,None]-h[faces]
    if not np.array_equal(depth>0,a.members[faces]>=0):raise ValueError('hydraulic surface')
    pt=xy[faces]
    u=pt[:,1]-pt[:,0]
    v=pt[:,2]-pt[:,0]
    area=(u[:,0]*v[:,1]-u[:,1]*v[:,0])*.5
    if np.min(area)<=0:raise ValueError('orientation')
    wet,cap=geometry(depth,area)
    np.testing.assert_allclose(np.bincount(label,wet),a.area,rtol=3.e-12,atol=1.e-8)
    np.testing.assert_allclose(np.bincount(label,cap),a.cap,rtol=3.e-12,atol=1.e-8)
    start=np.r_[0,np.bincount(label,minlength=len(a.cap)).cumsum()]
    return NS(d=depth,area=area,ptr=start,pt=pt,group=label,ice=ice,faces=faces)

def levels(a,t,stock):
    if (stock<0.).any() or not np.isfinite(stock).all():raise ValueError('invalid pool volume')
    z,err=solve(np.sort(t.d,axis=1),t.area,t.ptr,a.level,a.lowest,a.cap,stock)
    if err>2.e-5:raise ArithmeticError(('stage volume',err))
    # Test the inferred heads on a separate triangle-clipping implementation.
    delta=0.
    days=np.unique([0,len(stock)//2,len(stock)-1])
    for k in days:
        dh=z[k]-a.level
        v=np.zeros(len(a.level))
        for j,xy,d in zip(t.group,t.pt,t.d):
            v[j]+=polygon(xy,d+dh[j])[1]
        delta=max(delta,float(np.max(abs(v-np.minimum(a.cap,stock[k])))))
    if delta>2.e-5:raise ArithmeticError(('clipping',delta))
    packed=z.astype('<f4')
    quantization=float(abs(z-packed).max())
    if quantization>1.e-4:raise ArithmeticError(('level resolution',quantization))
    return packed,dict(inverse_m3=err,polygon_m3=delta,reported_days=days.tolist(),
        float32_m=quantization,faces=len(t.faces),maximum_surcharge_m=float(np.maximum(0.,(stock-a.cap)/a.area).max()))

def build(work,seed,label,out):
    a=check(work,seed,label)
    report=summarize(a)
    mat=read(work/'maps'/str(seed)/'map.json')
    if mat['id']!=a.manifest['start']['input'] or mat['n']!=len(a.members):
        raise ValueError('different island')
    raw=work/'primary'/str(seed)/'stage6.npz'
    n=len(a.logs)-a.first
    ns=len(a.obs)
    count=len(a.cap)
    flow=np.zeros((n,ns),np.uint16)
    stock=np.zeros((n,count))
    release=np.zeros((n,count))
    maxabs=0.
    maxrel=0.
    for x in series(a):
        k=x.days-a.first
        q=encode(x.Q)
        est=decode(q)
        for v in [0.,.008,.03,.3]:
            np.testing.assert_array_equal(x.Q>=v if v else x.Q>0.,est>=v if v else est>0.)
        maxabs=max(maxabs,float(np.max(abs(est-x.Q))))
        e=x.Q>=.008
        maxrel=max(maxrel,float(np.max(abs(est[e]/x.Q[e]-1.),initial=0.)))
        if maxrel>.0003:raise ArithmeticError('discharge quantization')
        flow[k]=q
        stock[k]=x.wet_capacity
        release[k]=x.release/DAY
    t=terrain(raw,a)
    z,stage=levels(a,t,stock)
    p=Archive()
    add=p.add
    add('wGauge',a.obs,'i4',True)
    add('wQ',flow,'u2')
    add('wMember',a.members+1,'u2')
    add('wSill',a.sill,'i4')
    add('wSpill',a.level,'f4')
    add('wLevel',z,'f4')
    add('wRelease',release,'f4')
    add('wStock',stock,'f4')
    add('wCap',a.cap,'f4')
    add('wArea',a.area,'f4')
    add('wIce',t.ice,'f4')
    add('wSea',np.array([r['clipped'][2]/DAY for r in a.logs[a.first:]]),'f4')
    add('wRain',np.array([r['original'][0]/(1.e3*mat['land_km2']) for r in a.logs[a.first:]]),'f4')
    meta=dict(id=mat['id'],seed=seed,first=a.first,count=n,stations=ns,pools=count,
              year=1+a.first//365,month=a.forcing[a.first:len(a.logs),0].astype(int),
              stage=stage,peak_error_m3s=maxabs,peak_relative_over_8Ls=maxrel,
              top=a.high,main=a.main[-1],source=a.manifest['ledger'],network=a.manifest['start']['network'])
    if meta['main']!=mat['outlet']:raise ValueError('different outlet')
    print('levels',stage,'gauge',maxrel,maxabs,flush=True)
    out.mkdir(exist_ok=False,parents=True)
    p.emit(out,meta)
    write(out/'audit.json',report)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('label')
    p.add_argument('out',type=Path)
    build(**vars(p.parse_args()))
