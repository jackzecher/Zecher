"""Encode the exact two mesh surveys without a separate raster or texture."""
import json,argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from audit import SEEDS,digest,write
from atlas import Archive
from fine_pair import surface
from lift import METRICS

def pack(w,s,mesh,river,out):
    root=w/'wood'/str(s)
    m=surface(w,s,mesh)
    px,tr,pz=m.opening
    xy,faces,closed=m.closing
    n=len(px)
    f0=w/'maps'/str(s)
    atlas=json.loads((f0/'map.json').read_text())
    if atlas['id']!=m.meta['raw'] or atlas['n']!=n or atlas['faces']!=len(tr):
        raise ValueError('base island')
    rdir=root/river
    route=json.loads((rdir/'after.json').read_text())
    if (route['mesh']!=m.meta['mesh'] or route['route']!=digest(rdir/'route.npz')
        or route['contacts']!=digest(rdir/'contacts.json')):raise ValueError('mismatched routes')
    logs=json.loads((rdir/'contacts.json').read_text())
    book=Archive()
    add=book.add
    inv=np.empty(len(tr),np.int32)
    inv[np.argsort(tr.min(axis=1),kind='stable')]=np.arange(len(tr))
    with np.load(root/mesh/'mesh.npz') as d:
        vertex,bary=d['vertex'],d['bary']
        extra=d['added']
        omit=np.sort(inv[d['retired']])
        delta=np.zeros(len(xy))
        delta[d['ids']]=d['changes']
        initial=np.r_[pz,np.einsum('ij,ij->i',pz[vertex],bary)]
        np.testing.assert_array_equal(initial+delta,closed)
        events=d['events']
        stats=d['stats']
        if len(events)!=len(stats) or not (np.diff(events[:,1])>=0.).all():
            raise ValueError('event alignment')
        u=vertex[np.arange(len(vertex)),bary.argmax(axis=1)]
        add('gParent',u,'i4')
        add('gOmit',omit,'i4',True)
        add('gExtra',extra,'i4')
    for k,y in zip('XY',(xy[n:]-19200.).T):add('g'+k,y,'f4')
    add('gZ',initial[n:],'f4')
    add('gDelta',delta,'f4')
    nodes=np.flatnonzero(delta)
    add('gNodes',nodes,'i4',True)
    add('gClosed',closed[nodes],'f4')
    add('gEvents',events,'f4')
    add('gStats',stats,'f4')
    kdtree=cKDTree(xy)
    dist,anchors=kdtree.query(events[:,4:6])
    moved=stats[:,METRICS.index('lifted')]>0
    # Pick the nearest actual changed node within the excavation footprint
    # if it still exists after deposition. Otherwise use the nearest survey vertex.
    cut=np.flatnonzero(delta<0)
    dist2,near=cKDTree(xy[cut]).query(events[:,4:6])
    valid=moved&(dist2<=stats[:,METRICS.index('radius')])
    anchors[valid]=cut[near[valid]]
    add('gAnchor',anchors,'i4')
    with np.load(rdir/'route.npz') as r:
        if str(r['mesh'])!=route['mesh']:raise ValueError('route source')
        for a,b in [('Before','old'),('After','')]:
            add('g'+a+'Rec',r[b+'rec']-np.arange(len(xy)),'i4')
            add('g'+a+'Flow',r[b+'flow'],'f4')
            add('g'+a+'Pond',r[b+'depth'],'f4')
        contacts=[]
        dz=r['depth']-r['olddepth']
        for item in logs:
            i=item['i']
            if not item['post']['rejoins']:continue
            path=[i]
            while path[-1]!=item['j']:
                path.append(int(r['rec'][path[-1]]))
                if len(path)>len(xy):raise ArithmeticError('cycle')
            j=path[np.argmax(dz[path])]
            if dz[j]>.001 and r['flow'][j]>0.:
                contacts.append((float(r['flow'][j]),int(j),int(i),int(item['j'])))
    low=int(np.argmin(delta))
    high=int(np.argmax(delta))
    near_event=cKDTree(events[:,4:6])
    def select(i):
        d,k=near_event.query(xy[i])
        return dict(vertex=i,event=int(k),distance=float(d))
    link=None
    if contacts:
        rate,i,src,to=max(contacts)
        link=dict(**select(i),source=src,to=to,rate=rate)
    moved_ids=np.flatnonzero(moved)
    if not len(moved_ids):raise ValueError('no displacement')
    # A deterministic, unranked example and the exceptional cases, labeled separately.
    meta=dict(seed=s,id=m.meta['raw'],sha=atlas['compressed_sha256'],n=n,faces=len(tr),
        total=len(xy),new_faces=len(faces),mesh=m.meta['mesh'],routes=route['route'],
        code=digest(Path(__file__)),step=32,count=len(events),moved=len(moved_ids),cuts=int(valid.sum()),
        first=int(moved_ids[0]),largest=int(stats[:,METRICS.index('lifted')].argmax()),
        farthest=int(stats[:,METRICS.index('radius_end')].argmax()),lo=select(low),hi=select(high),
        link=link,columns=METRICS,removed=float(stats[:,METRICS.index('lifted')].sum()),
        exported=float(stats[:,METRICS.index('exported')].sum()))
    out.mkdir(exist_ok=False)
    book.emit(out,meta)
    print(s,meta['first'],meta['cuts'],meta['lo'],meta['link'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('mesh')
    p.add_argument('river')
    p.add_argument('out',type=Path)
    pack(**vars(p.parse_args()))
