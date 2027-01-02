"""One common Poisson exposure draw per island, independent of surface resolution."""
from pathlib import Path
import argparse,json
import numpy as np
from audit import SEEDS,digest,write

def sample(s,xy,tri,fraction,hazard,bearings,density=.015):
    if s not in SEEDS:raise ValueError('development seed')
    if density<0. or np.any((fraction<0)|(fraction>1)) or (hazard<0.).any():
        raise ValueError('canopy exposure')
    if not np.isfinite(hazard).all():raise ValueError('wind')
    a=xy[tri[:,1]]-xy[tri[:,0]]
    b=xy[tri[:,2]]-xy[tri[:,0]]
    area=.5*(a[:,0]*b[:,1]-a[:,1]*b[:,0])
    if (area<=0.).any():raise ValueError('triangulation')
    weight=np.bincount(tri.ravel(),np.repeat(area/3.,3),minlength=len(xy))
    rate=hazard.sum(axis=0)
    intensity=-np.expm1(-rate)*fraction*density
    mean=float(weight@intensity)
    rng=np.random.default_rng(np.random.SeedSequence([20270102,int(s),11]))
    n=rng.poisson(mean)
    # Factor the linear intensity into basis functions, with exact area weights.
    if n==0:return np.empty((0,10)),mean
    ids=rng.choice(len(xy),n,p=weight*intensity/mean)
    where=np.argsort(tri.ravel(),kind='stable')
    start=np.r_[0,np.bincount(tri.ravel(),minlength=len(xy)).cumsum()]
    face=np.empty(n,np.int32)
    corner=np.empty(n,np.int32)
    for j,i in enumerate(ids):
        candidates=where[start[i]:start[i+1]]
        p=area[candidates//3]
        k=rng.choice(candidates,p=p/p.sum())
        face[j]=k//3
        corner[j]=k%3
    # Exponential draws shared across time, size and other controls only
    # through a common event record. Every variate itself is independent.
    mass=rng.exponential(size=(n,3))
    mass[np.arange(n),corner]+=rng.exponential(size=n)
    pos=np.einsum('ij,ijk->ik',mass/mass.sum(axis=1,keepdims=True),xy[tri[face]])
    angle=np.asarray([rng.choice(bearings,p=hazard[:,i]/rate[i]) for i in ids])
    order=rng.uniform(size=n)
    draw=rng.normal(3.,1.3,size=n)
    fate=rng.uniform(size=n)
    event=np.c_[np.arange(n),order,face,ids,pos,angle,draw,fate,rate[ids]]
    return event[order.argsort(kind='stable')],mean

def run(root,s):
    m=root/'wood'/str(s)
    source=root/'primary'/str(s)/'stage6.npz'
    cover=root/'audits'/str(s)/'cover.npz'
    code=json.loads((m/'wind.json').read_text())
    if code['input']!=digest(source) or code['cover']!=digest(cover) or code['wind']!=digest(m/'wind.npz'):
        raise ValueError('stale weather')
    with np.load(source) as a,np.load(cover) as f,np.load(m/'wind.npz') as y:
        xy=a['xy']
        tri=a['tri']
        canopy=f['forest'].astype(float)
        fields=y['risk']
        angles=y['theta']
        deaths,mean=sample(s,xy,tri,canopy,fields,angles)
        none,off=sample(s,xy,tri,canopy,np.zeros_like(fields),angles)
        if len(none) or off!=0.:raise ArithmeticError('wind shutoff')
        check,expected=sample(s,xy,tri,canopy,fields,angles)
        np.testing.assert_array_equal(deaths,check)
        if expected!=mean:raise ArithmeticError('draw')
    with (m/'trees.npy').open('xb') as f:np.save(f,deaths)
    eligible=(deaths[:,8]<.23)
    result=dict(seed=s,raw=code['input'],cover=code['cover'],risk=code['wind'],
        source=digest(Path(__file__)),sha256=digest(m/'trees.npy'),mean=mean,
        meaning=['event','year_fraction','face','source_basis','x','y','bearing_deg','potential_m3','fate','annual_hazard'],
        mortality=len(deaths),uproot=int(eligible.sum()),nonpositive=int((eligible&(deaths[:,7]<=0)).sum()),
        requested_m3=float(np.maximum(deaths[eligible,7],0.).sum()),shutoff=len(none))
    write(m/'trees.json',result)
    print(s,mean,len(deaths),result['uproot'],result['requested_m3'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    run(**vars(p.parse_args()))
