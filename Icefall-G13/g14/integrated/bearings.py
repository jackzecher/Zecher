"""Matched longitudinal and transverse gradients on measured I4 surfaces."""
import argparse
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,distance_transform_edt
from audit import SEEDS,digest,write
from fine_native import sample
from fine_pair import surface
from wedge import inputs

BANDS=('0-8','8-20','20-35','35-50','50-70','70-90')
COVER=('wet_or_ice','forest','thin','other')
S=600

def crop(a,m):
    return a[m:-m,m:-m]

def field(z,m):
    if not np.isfinite(z).all():raise ValueError('missing elevation')
    low=gaussian_filter(z,40.)
    mid=gaussian_filter(z,10.)
    def gradients(a):
        y,x=np.gradient(a)
        return crop(x,m),crop(y,m)
    gx,gy=gradients(low)
    bx,by=gradients(mid-low)
    norm=np.hypot(gx,gy)
    den=np.where(norm>1.e-12,norm,1.)
    return bx,by,gx/den,gy/den,norm>1.e-12

def project(f,g):
    bx,by=f[:2]
    x,y=g[2:4]
    vals=np.stack((by*x-bx*y,bx*x+by*y),axis=-1)
    err=np.abs((vals**2).sum(axis=-1)-(bx**2+by**2))
    if err[g[4]].max(initial=0.)>1.e-9:raise ArithmeticError('projection')
    return np.abs(vals)

def mask(z,m):
    y,x=np.gradient(gaussian_filter(z,5.))
    a=np.rad2deg(np.arctan(np.hypot(crop(x,m),crop(y,m))))
    high=crop(z,m)>=800.
    eligible=z>=2.
    keep=crop(eligible,m) if eligible.all() else crop(distance_transform_edt(eligible)>100.,m)
    k=np.searchsorted([8.,20.,35.,50.,70.],a,side='right')
    return k+len(BANDS)*high,keep

def summary(q):
    return dict(n=len(q),rms=np.sqrt(np.mean(q*q,axis=0)),median=np.median(q,axis=0)) if len(q) else dict(n=0)

def selftest():
    y,x=np.mgrid[-200:201,-200:201]
    a=140.+.45*x
    base=field(a,161)
    assert project(base,base).max()<1.e-10
    wave=a+np.cos(2.*np.pi*x/64.)
    u=field(wave,161)
    h=project(u,base)
    assert h[:,:,0].max()<1.e-11 and h[:,:,1].max()>.001
    t=field(a+np.cos(2.*np.pi*y/64.),161)
    v=project(t,base)
    np.testing.assert_allclose(v[:,:,0],h[:,:,1].T,atol=1.e-11)
    assert v[:,:,1].max()<1.e-11
    rot=field(np.rot90(wave),161)
    np.testing.assert_allclose(project(rot,rot),np.rot90(project(u,u)),atol=1.e-11)
    z=np.full_like(a,10.)
    z[200,200]=0.
    keep=mask(z,50)[1]
    assert not keep[150,250] and keep[150,251]
    assert not field(0.*a,161)[4].any()

def survey(w,s,which,out):
    selftest()
    b,source=inputs(w,s)
    variants={}
    checksums={}
    for v in which:
        obj=surface(w,s,v)
        if obj.meta['raw']!=source['terrain']:raise ValueError('archive')
        variants[v]=obj.closing
        checksums[v]=obj.meta['mesh']
    with np.load(w/'primary'/str(s)/'stage6.npz') as data:
        allowed=(data['l_ocean']==0)&(b.z>5.)
        weights=np.where(allowed,data['area'],0.)
    order=np.random.default_rng(7).choice(len(weights),40,replace=False,p=weights/weights.sum())
    names=['opening','extended']
    for v in which:names.extend((v,v+'_own_axis'))
    sites=[]
    blocks=[[] for _ in range(2*len(BANDS))]
    lo,hi=b.xy.min(axis=0)+461.,b.xy.max(axis=0)-461.
    for k,id_ in enumerate(order):
        center=np.clip(b.xy[id_],lo,hi)
        def at(surface,m):return sample(*surface,*center,S+2*m,1.)
        expanded,ids=at((b.xy,b.tri,b.z),161)
        ids=crop(ids,161)
        z=crop(expanded,41)
        mid=crop(z,120)
        initial=field(z,120)
        ext=field(expanded,161)
        labels,valid=mask(z,120)
        records=[project(initial,initial),project(ext,ext)]
        keep=valid&initial[4]&ext[4]
        forest=at((b.xy,b.tri,b.forest),1)[0][1:-1,1:-1]
        stock=at((b.xy,b.tri,b.stock),1)[0][1:-1,1:-1]
        wet=np.any(b.wet[b.tri[ids]],axis=2)
        typ=np.where(wet,0,np.where(forest>=.5,1,np.where(stock<.05,2,3))).astype('u1')
        disturbed={}
        for v in which:
            post,_=at(variants[v],120)
            after=field(post,120)
            keep&=after[4]
            records.extend([project(after,initial),project(after,after)])
            disturbed[v]=abs(crop(post,120)-mid)>=.001
        if any(x.shape!=(S,S,2) for x in records):raise ArithmeticError('survey shape')
        site=dict(id=int(id_),center_m=center,clipped=bool((center!=b.xy[id_]).any()),
            keep=int(keep.sum()),flat=int((valid&~keep).sum()),
            changed={v:int((d&keep).sum()) for v,d in disturbed.items()})
        site['counts']=np.bincount(labels[keep],minlength=len(blocks))
        sites.append(site)
        for index in np.flatnonzero(site['counts']):
            q=keep&(labels==index)
            blocks[index].append((typ[q],np.stack([f[q] for f in records],axis=1)))
        if k%5==4:print(s,k+1,site['keep'],flush=True)
    res={}
    for n,parts in enumerate(blocks):
        label=('low_' if n<len(BANDS) else 'high_')+BANDS[n%len(BANDS)]
        if not parts:
            res[label]=dict(n=0)
            continue
        kind=np.concatenate([p[0] for p in parts])
        pair=np.concatenate([p[1] for p in parts])
        blocks[n]=[]
        r=summary(pair)
        r.update(squares=len(parts),by_cover={key:summary(pair[kind==i]) for i,key in enumerate(COVER)})
        if sum(v['n'] for v in r['by_cover'].values())!=r['n']:raise ValueError('partition')
        print(label,len(parts),len(pair),r['median'].round(6).tolist(),flush=True)
        res[label]=r
    if sum(q['n'] for q in res.values())!=sum(q['keep'] for q in sites):raise ArithmeticError('closure')
    write(out,dict(seed=s,source=source,code=digest(Path(__file__)),variants=checksums,
        axes=['across','along'],cases=names,sites=sites,results=res))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    p.add_argument('which',nargs='+')
    survey(**vars(p.parse_args()))
