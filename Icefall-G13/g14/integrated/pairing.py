"""60 m observation with independent labels, topographic passes and dry paths."""
from pathlib import Path
import argparse,json
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra,connected_components
from scipy.spatial import cKDTree
from audit import SEEDS,write,digest
from summits import profile,report
from screens import measure

def mesh(z,mask,dx,eight=True,secure=False):
    i=np.arange(z.size,dtype='i4').reshape(z.shape)
    parts=[]
    for y,x in [(0,1),(1,0)]+([(1,-1),(1,1)] if eight else []):
        a,b=np.nonzero(mask)
        c,d=a+y,b+x
        keep=(c<len(z))&(d>=0)&(d<z.shape[1])
        a,b,c,d=(v[keep] for v in (a,b,c,d))
        keep=mask[c,d]
        if secure and x and y:keep&=(mask[c,b]&mask[a,d])
        u=i[a,b][keep]
        v=i[c,d][keep]
        cost=np.hypot((z.ravel()[u]-z.ravel()[v]),dx*np.hypot(y,x))
        parts.append((u,v,cost))
    u,v,w=map(np.concatenate,zip(*parts))
    g=csr_matrix((w,(u,v)),shape=(z.size,)*2)
    return g.maximum(g.T).tocsr()

def clusters(g,mask):
    sub=g[mask.ravel(),:][:,mask.ravel()]
    _,lbl=connected_components(sub,directed=False)
    sizes=np.bincount(lbl)
    labels=np.full(mask.shape,-1,dtype='i4')
    labels[mask]=lbl
    return labels,sizes

def hills(z,land,dx,eight=True):
    g=mesh(z,land,dx,eight)
    label,size=clusters(g,land)
    if not len(size):return None
    keep=label==np.argmax(size)
    cols,parents,d=profile(z.ravel(),g.indptr,g.indices,keep.ravel())
    ids=np.flatnonzero(d>=140)
    pts=[]
    for i in ids[np.argsort(-z.ravel()[ids],kind='stable')]:
        c=cols[i]
        pts.append(dict(rc=np.unravel_index(i,z.shape),height=z.ravel()[i],drop=d[i],
            key_rc=None if c<0 else np.unravel_index(c,z.shape),
            key_level=None if c<0 else z.ravel()[c]))
    return dict(components=len(size),area_km2=keep.sum()*dx**2/1.e6,
        maximum_m=z[keep].max(),summits=report(z.ravel()[ids],d[ids]),peaks=pts)

def between(z,dx,g,a,b):
    if not (a.any() and b.any()):return None
    x,y=np.argwhere(a),np.argwhere(b)
    sep,v=cKDTree(x).query(y)
    k=sep.argmin()
    item=dict(plan_m=sep[k]*dx,from_rc=x[v[k]],to_rc=y[k],dry_route=None)
    dist,prev,src=dijkstra(g,indices=np.flatnonzero(a),min_only=True,return_predecessors=True)
    idx=np.flatnonzero(b)
    at=idx[np.argmin(dist[idx])]
    if not np.isfinite(dist[at]):return item
    route=[int(at)]
    while route[-1]!=src[at]:
        i=prev[route[-1]]
        if i<0 or len(route)>z.size:raise ValueError('broken path')
        route.append(int(i))
    rc=np.column_stack(np.unravel_index(route[::-1],z.shape))
    dh=np.diff(z[tuple(rc.T)])
    sep=dx*np.linalg.norm(np.diff(rc,axis=0),axis=1)
    length=np.hypot(dh,sep).sum()
    if abs(length-dist[at])>1.e-6 or length<item['plan_m']-1.e-6:raise ArithmeticError('edge integral')
    item.update(dry_route=dict(path_rc=rc,length_m=length,horizontal_m=sep.sum(),
         rise_m=np.maximum(dh,0).sum(),fall_m=-np.minimum(dh,0).sum(),
         max_grade=np.max(abs(dh)/sep,initial=0.),one_step=len(rc)==2))
    return item

def inspect(z,sea,water,dx):
    ref=measure.B.inventory(dict(z=z,sea=sea,water=water,dx=dx))
    dry=~sea&(water<.05)
    gy,gx=np.gradient(z.clip(min=0.),dx)
    angle=np.rad2deg(np.arctan(np.hypot(gx,gy)))
    gentle=dry&(z>=0)&(z<=200)&(angle<8.)
    steep=dry&(angle>50.)
    def select(m,minimum,name):
        graph=mesh(z,m,dx)
        labels,sizes=clusters(graph,m)
        check=ref[name]
        if (check['largest_cells']!=sizes.max(initial=0) or check['components']!=len(sizes)
            or check['cells']!=m.sum()):raise ArithmeticError('patch disagreement')
        valid=np.flatnonzero(sizes>=minimum)
        allowed=np.isin(labels,valid)
        main=(labels==sizes.argmax()) if len(valid) else np.zeros_like(m)
        return allowed,main,dict(eligible=len(valid),second_cells=int(np.sort(sizes)[-2]) if len(sizes)>1 else 0)
    a,first,x=select(gentle,int(np.ceil(1.e6/dx**2)),'gentle')
    b,last,y=select(steep,3,'steep')
    components,_=ndi.label(~sea,np.ones((3,3)))
    common=np.intersect1d(components[a],components[b])
    graph=mesh(z,dry,dx,secure=True)
    return dict(original=ref,gentle=x,steep=y,common_pieces=len(common),
        gentle_share_dry=gentle.sum()/dry.sum() if dry.any() else None,
        clipped=int((~sea&~ndi.binary_erosion(np.ones_like(sea))).sum()),
        any_pair=between(z,dx,graph,a,b),largest_pair=between(z,dx,graph,first,last))

def test():
    z=np.array([[50.,0.,30.],[0.,150.,0.],[0.,0.,350.]])
    mask=z>0
    assert hills(z,mask,60)['components']==1 and hills(z,mask,60,False)['components']==4
    a=z==50
    b=z==350
    assert between(z,60.,mesh(z,mask,60,secure=True),a,b)['dry_route'] is None
    g=mesh(z,np.ones_like(mask),60.,secure=True)
    v=between(z,60.,g,a,b)
    expected=np.hypot(100,60*np.sqrt(2.))+np.hypot(200,60*np.sqrt(2.))
    np.testing.assert_allclose(v['dry_route']['length_m'],expected)
    assert between(z,60.,g,mask&~mask,b) is None
    for n in [277,278]:
        t=np.full((20,20),200.)
        water=np.zeros_like(t)
        water.ravel()[n:]=.05
        q=inspect(t,t<0,water,60)
        assert q['gentle']['eligible']==int(n==278)
        assert q['any_pair'] is None

def run(w,s,out):
    test()
    d=w/'audits'/str(s)
    src=d/'supports.npz'
    r=json.loads((d/'screens.json').read_text())
    if digest(src)!=r['support_sha256']:raise ValueError('support')
    with np.load(src) as f:
        z=f['bed'];sea=f['sea'];water=f['water'];dx=float(f['dx'])
        if z.shape!=(384,384) or dx!=60:raise ValueError('resolution')
    m=inspect(z,sea,water,dx)
    if m['original']!=r['mixed']:raise ValueError('screen')
    a=hills(z,~sea,dx)
    b=hills(z,~sea,dx,False)
    print(s,m['clipped'],m['common_pieces'],m['gentle_share_dry'],a['area_km2'],a['maximum_m'])
    print(a['summits']['central'],b['summits']['central'])
    for k in ['any_pair','largest_pair']:
        q=m[k]
        print(k,None if q is None else [q['plan_m'],q['dry_route'] and q['dry_route']['length_m']])
    write(out,dict(seed=s,support=digest(src),code=digest(Path(__file__)),survey=m,eight=a,four=b))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
