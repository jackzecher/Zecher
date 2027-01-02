"""Pack actual pressure-driven movement and an index of all active components."""
import argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from atlas import Archive
from audit import SEEDS,digest
from gauge import read
from fine_pair import surface
from wedge import corners

def groups(w,s,info,px,tr,xy):
    p=w/'slide'/str(s)/'a/primary.npz'
    control=info['trial']['primary']
    if digest(p)!=control['output']:raise ValueError('activation')
    with np.load(p) as f:a=f['release']
    n=control['n']
    face,b,c,d,group=a[:,:5].astype(int).T
    ids,inverse=np.unique(group,return_inverse=True)
    if len(ids)!=control['account']['groups']:raise ValueError('groups')
    area=a[:,5]
    def total(x):return np.bincount(inverse,weights=x)
    size=total(area)
    def mean(x):return total(x*area)/size
    bary=corners(b,c,d,n).mean(axis=1)
    ctr=np.einsum('ijk,ij->ik',px[tr[face]],bary)
    middle=np.column_stack([mean(z) for z in ctr.T])
    # Prefer a selected cell near the area centroid, even for a curved component.
    distance=np.linalg.norm(ctr-middle[inverse],axis=1)
    ix=np.lexsort((distance,inverse))
    use=ix[np.r_[True,np.diff(inverse[ix])!=0]]
    if not np.array_equal(group[use],ids):raise ArithmeticError('order')
    offset,anchor=cKDTree(xy).query(ctr[use])
    metrics=np.column_stack([size,mean(a[:,7]),mean(a[:,8]),total(a[:,6]),offset])
    if abs(size.sum()-control['account']['volume'])>1.e-6:raise ValueError('depth')
    return ids,metrics,anchor,ctr[use]

def pack(w,s,out):
    h=w/'wood'/str(s)
    root=Path(__file__).resolve().parent/'i4'
    index=read(root/f'{s}-slides.json')
    check=read(root/f'{s}-summits.json')
    m=surface(w,s,'slope1')
    px,tr,z=m.opening
    xy,faces,closed=m.closing
    n=len(px)
    main=w/'maps'/str(s)
    base=read(main/'map.json')
    if (m.meta!=index['mesh'] or m.meta['raw']!=base['id'] or base['id']!=check['terrain'] or
        base['n']!=n or base['faces']!=len(tr)):raise ValueError('parent mismatch')
    rdir=h/'riverSlide1'
    if digest(rdir/'route.npz')!=index['river']['route']:raise ValueError('wrong recalculation')
    book=Archive()
    def add(k,x,dt='f4',delta=False):book.add('sl'+k,x,dt,delta)
    with np.load(h/'slope1/mesh.npz') as d:
        inv=np.empty(len(tr),'i4')
        inv[np.argsort(tr.min(axis=1),kind='stable')]=np.arange(len(tr))
        v,b=d['vertex'],d['bary']
        add('Omit',np.sort(inv[d['retired']]),'i4',True)
        add('Extra',d['added'],'i4')
        add('Parent',v[np.arange(len(v)),b.argmax(axis=1)],'i4')
        initial=np.r_[z,np.einsum('ij,ij->i',z[v],b)]
        delta=np.zeros(len(xy))
        ids=d['ids']
        delta[ids]=d['changes']
        np.testing.assert_array_equal(initial+delta,closed)
        add('Nodes',ids,'i4',True)
        add('Closed',closed[ids])
        add('Delta',delta)
        add('Z',initial[n:])
    for k,vv in zip('XY',(xy[n:]-19200.).T):add(k,vv)
    labels,stats,anchors,centers=groups(w,s,index,px,tr,xy)
    add('Anchor',anchors,'i4')
    add('Stats',stats)
    add('Groups',labels,'i4')
    with np.load(rdir/'route.npz') as r:
        if str(r['mesh'])!=m.meta['mesh']:raise ValueError('mesh id')
        for epoch,before in [('Before','old'),('After','')]:
            add(epoch+'Rec',r[before+'rec']-np.arange(len(xy)),'i4')
            add(epoch+'Flow',r[before+'flow'])
            add(epoch+'Pond',r[before+'depth'])
        gain=r['depth']-r['olddepth']
        alive=np.flatnonzero((gain>.001)&(r['flow']>0.))
        if not len(alive):raise ValueError('no new depth for shortcut')
        target=alive[np.argmax(r['flow'][alive])]
    def special(i):
        dist,which=cKDTree(centers).query(xy[i])
        return dict(event=int(which),vertex=int(i),distance=float(dist))
    account=index['motion']['mobile']['account']
    summits=[]
    for point in check['at_least_140m']:
        if point['drop_m']<150:continue
        i=point['id']
        if point['height_m']!=z[i]:raise ValueError('summit changed')
        summits.append(point)
    if len(summits)!=check['results']['central']['n']:raise ValueError('summit count')
    meta=dict(id=base['id'],seed=s,n=n,faces=len(tr),sha=digest(main/'map.bin'),total=len(xy),
        new_faces=len(faces),mesh=m.meta['mesh'],routes=index['river']['route'],code=digest(Path(__file__)),
        count=len(anchors),first=0,largest=int(np.argmax(stats[:,0])),high=special(delta.argmax()),
        link=special(target),columns=['area','head','forest','surplus','offset'],
        cut=account['net_cut'],retained=account['net_deposition'],exported=account['receipt'],
        flagged=account['loose'],summits=summits)
    out.mkdir(exist_ok=False)
    book.emit(out,meta)
    print(s,meta['count'],meta['largest'],meta['high'],meta['link'],len(summits),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    pack(**vars(p.parse_args()))
