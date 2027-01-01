"""Loss-controlled graph of simulation state, for an offline source inspector."""
import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'supply'))
from trace import read, target, YR, route
from observer import COVERS

@njit
def drainage(order, rec, area):
    x = area.copy()
    for i in order[::-1]:
        if i != rec[i]:
            x[rec[i]] += x[i]
    return x

def compact(a):
    """First descending groundwater head, then dormant surface and ocean nodes."""
    g = a.graph
    land = a.links.land
    keep = land.copy()
    keep[a.rec[land]] = True
    keep[g.idx] = False
    ids = np.r_[g.idx, np.flatnonzero(keep)]
    n = len(ids)
    inv = np.full(len(land), -1, np.int32)
    inv[ids] = np.arange(n)
    order = inv[a.order]
    order = order[order>=0]
    rec = inv[np.where(land[ids], a.rec[ids], ids)]
    is_land = land[ids]
    rank = np.empty(n,np.int32)
    rank[order] = np.arange(n)
    if np.min(rec)<0 or np.any(rank[rec[is_land]]>=rank[is_land]):
        raise ValueError('damaged routing order')
    np.testing.assert_array_equal(ids[rec[is_land]],a.rec[ids[is_land]])
    terminals = inv[a.basin[ids]]
    np.testing.assert_array_equal(terminals[rec], terminals)
    if np.any(terminals<0):raise ValueError('missing outlet')
    if np.any(a.discharge[inv<0]!=0):raise ValueError('missing flow')
    loc = a.xy[ids]
    # Physical origin is the SW corner of the full 38.4 km grid.
    # No clipping to the figure window. Use the actual raster extent later.
    mode = np.where(~is_land,3,a.last['mode'][ids])
    lake = is_land & (mode!=1) & (a.last['w'][ids]-a.bed[ids]>=.05)
    habitat = np.where(lake,2,np.where(mode==2,0,mode))
    # Reef and coastal comparisons must also stop the legacy routing at
    # its first marine receiver. The archived Q can continue through the sea.
    prior = route(a.rec,a.order,~land,a.fast+a.links.released)
    np.testing.assert_allclose(prior[land],a.last['Q'][land],atol=1.e-5,rtol=1.e-11)
    direct = np.where(is_land,0.,a.links.returned[ids])/YR
    data = dict(
        node=ids, rec=rec, order=order,
        x=loc[:,0], y=loc[:,1], z=a.bed[ids], cell=np.where(is_land,a.area[ids],0.),
        type=habitat, fast=a.fast[ids]/YR, q=a.discharge[ids]/YR,
        old=prior[ids]/YR, direct=direct, water=a.depth[ids],
        ptr=g.p, nb=g.nb, weight=g.weight, returned=g.return_share, src=g.src/YR)
    data = {k:np.asarray(x,dtype='<i4' if k in ('node','order','rec','type','ptr','nb') else '<f4')
            for k,x in data.items()}
    err = np.hypot(data['x']-loc[:,0],data['y']-loc[:,1])
    verr = np.abs(data['z']-a.bed[ids])
    if err.max()>.005 or verr.max()>.0005:raise ValueError('precision')
    if np.any((data['type']==3)!=~is_land):raise ValueError('ocean encoding')
    # Independent annual re-accumulation from local releases through compact graph.
    # This check precedes any sampling for the browser.
    in_ground = data['src'].astype('f8').copy()
    for k in range(len(in_ground)):
        lo,hi = g.p[k:k+2]
        for e in range(lo,hi):
            in_ground[g.nb[e]] += in_ground[k]*data['weight'][e]
    total = data['fast'].astype('f8')
    total[:len(g.idx)] += in_ground*data['returned']
    routed = drainage(order,rec,total)
    errq = abs(routed-a.discharge[ids]/YR)
    limit = g.l1/YR+g.numerical_floor/YR
    if np.any(errq>limit+.001*a.discharge[ids]/YR):
        raise ValueError('annual accumulation')
    out = ~is_land
    if errq[out].sum()>.001*routed[out].sum():raise ValueError('coastal budget')
    if len(ids)!=len(np.unique(ids)):raise ValueError('repeated node')
    stats = dict(count=n, active=len(g.idx), faces=len(g.weight), land=int(is_land.sum()),
                 registration_m=float(err.max()), elevation_m=float(verr.max()),
                 limit_m3s=limit, worst_annual_flow_m3s=float(errq.max()),
                 relative_total_abs_estuary_error=float(errq[out].sum()/routed[out].sum()),
                 bed_max_m=float(a.bed[ids].max()),
                 bounds_m=[loc.min(0).tolist(),loc.max(0).tolist()])
    return data, stats

def queries(a, seed, reference):
    ids = np.flatnonzero(a.links.land)
    rand = np.random.default_rng([seed,14,72])
    audit = []
    for entry in reference['checks']:
        audit.append((entry['i'],'ranked'))
    for i in rand.choice(ids,20,replace=False,p=a.area[ids]/a.area[ids].sum()):
        audit.append((int(i),'area'))
    out = []
    for i,group in audit:
        t = target(a,i)
        out.append(dict(group=group,i=i,x=float(a.xy[i,0]),y=float(a.xy[i,1]),z=float(a.bed[i]),
                        outlet=int(a.basin[i]),q=float(a.discharge[i]/YR),
                        area=float(a.area[t.hits & a.links.land].sum()),
                        fast=float(t.fast.sum()/YR),slow=float(t.slow.sum()/YR),
                        cross=float(t.slow[a.basin!=a.basin[i]].sum()/YR),
                        outside=float(t.slow[~t.hits].sum()/YR),
                        direct=float(t.direct/YR),nodes=int(t.hits.sum())))
    if len(out)<28:raise ValueError('short reference set')
    return out

def write(out,data):
    offset = 0
    desc = {}
    with open(out/'model.gz','wb') as f, gzip.GzipFile(mode='wb',fileobj=f,compresslevel=3,mtime=0,filename='') as gz:
        for name, arr in data.items():
            if arr.ndim!=1 or not np.isfinite(arr).all() or arr.itemsize!=4:raise ValueError(name)
            desc[name] = ['i' if arr.dtype.kind=='i' else 'f',offset,len(arr)]
            gz.write(arr.tobytes())
            offset += arr.nbytes
    return dict(size=offset,fields=desc)

def run(root,work,seed,out):
    out.mkdir(parents=True,exist_ok=True)
    ref=json.loads((work/f'{seed}-origins.json').read_text())
    with np.load(work/f'{seed}-new.npz',allow_pickle=False) as f:
        identity=f['input_sha256'].item()
    a=read(root,work,seed)
    print(seed,'full graph ready',flush=True)
    data,stats=compact(a)
    ids=data['node']
    with np.load(root/str(seed)/'stage6.npz',allow_pickle=False) as f:
        data['sed']=f['f_sed'][ids].astype('<f4')
    with np.load(out/'cover.npz',allow_pickle=False) as f:
        if f['input_sha256'].item()!=identity:raise ValueError('wrong cover')
        for name in COVERS:
            data[name]=f[name][ids].astype('<f4')
    spec=write(out,data)
    spec.update(seed=seed,input_sha256=identity,stats=stats)
    check=queries(a,seed,ref)
    for name,record in [('metadata',spec),('queries',check)]:
        (out/f'{name}.json').write_text(json.dumps(record,indent=1,allow_nan=False)+'\n')
    print(seed,stats,flush=True)

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('root',type=Path)
    arg.add_argument('work',type=Path)
    arg.add_argument('seed',type=int)
    arg.add_argument('out',type=Path)
    run(**vars(arg.parse_args()))
