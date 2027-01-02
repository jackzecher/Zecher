"""Native connectivity, reach shape, impoundment exposure and source coverage."""
import argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from audit import SEEDS,YEAR,digest,write
from gauge import check,series,load,range_stats
from hydrograph import terrain,solve
from tributaries import verify,first

def connected(mask,p,nb,area):
    # Keep all nodes indexed as in the simulation. Masked singletons have
    # zero assigned measure and are not counted.
    g=csr_matrix((np.ones(len(nb),dtype=np.int8),nb,p),shape=(len(mask),)*2)
    sub=g[mask][:,mask]
    n,label=connected_components(sub,directed=False)
    index=np.full(len(mask),-1,np.int32)
    index[mask]=label
    size=np.bincount(label,area[mask],minlength=n)
    if not np.isclose(size.sum(),area[mask].sum(),rtol=1.e-12):raise ArithmeticError('area')
    return index,size

def components(mask,b,include):
    label,size=connected(mask,b.p,b.nb,b.area)
    ok=np.unique(label[mask&include])
    measures=size[ok]
    order=ok[np.argsort(-measures,kind='stable')]
    return dict(all=len(size),exposed=len(ok),total_km2=measures.sum()/1.e6,
        secondary_km2=(measures.sum()-measures.max(initial=0.))/1.e6,
        first=[dict(node=first(label==k),km2=size[k]/1.e6,vertices=(label==k).sum()) for k in order[:5]])

def away(xy,ab,cut):
    if not len(ab):return np.ones(len(xy),bool),np.full(len(xy),np.inf)
    mid=ab.mean(1)
    d=ab[:,1]-ab[:,0]
    v=np.einsum('ij,ij->i',d,d)
    if np.min(v)<=0.:raise ValueError('zero segment')
    tree=cKDTree(mid)
    distance=tree.query(xy,workers=1)[0]
    # Every tested segment lies inside a ball centered on its midpoint.
    radius=.5*np.sqrt(v.max())
    lower=np.maximum(0.,distance-radius)
    outside=distance>cut
    for i in np.flatnonzero(outside&(lower<=cut)):
        j=np.asarray(tree.query_ball_point(xy[i],cut+radius+1.e-8))
        diff=xy[i]-ab[j,0]
        t=np.clip(np.einsum('ij,ij->i',diff,d[j])/v[j],0.,1.)
        outside[i]=np.min(np.linalg.norm(diff-t[:,None]*d[j],axis=1))>cut
    return outside,lower

def remote(b,flow,ordinary,land):
    ids=np.flatnonzero(land&(flow>=.5))
    sub=np.flatnonzero(ordinary)
    src=np.stack([b.xy[ids],b.xy[b.l_rec[ids]]],axis=1)
    outside,lower=away(b.xy[sub],src,1500.)
    use=np.zeros(len(land),bool)
    use[sub]=outside
    answer=components(use,b,ordinary)
    low=np.zeros(len(land))
    low[sub]=lower
    tri=b.tri[use[b.tri].all(1)]
    xy=b.xy[tri]
    d=xy[:,1]-xy[:,0]
    e=xy[:,2]-xy[:,0]
    length=np.linalg.norm(np.roll(xy,1,axis=1)-xy,axis=2).max(1)
    safe=low[tri].max(1)>1500.+length
    twice=abs(d[:,0]*e[:,1]-d[:,1]*e[:,0])
    answer.update(large_links=len(ids),exposed_km2=b.area[sub].sum()/1.e6,certified_interior_km2=twice[safe].sum()*.5e-6)
    return answer

def winding(b,eligible,wet):
    r=b.l_rec
    count=np.bincount(r[eligible],minlength=len(r))
    starts=np.flatnonzero(eligible&(count!=1))
    recorded=np.zeros(len(r),bool)
    spans=[]
    for i in starts:
        origin=i
        length=0.
        bed=0.
        while True:
            if recorded[i]:raise ValueError('edge counted twice')
            recorded[i]=True
            length+=b.l_len[i]
            if b.f_sed[i]<.05:bed+=b.l_len[i]
            i=r[i]
            if not eligible[i] or count[i]!=1:break
        direct=np.linalg.norm(b.xy[origin]-b.xy[i])
        if direct<=0 or direct>length+1.e-7:raise ArithmeticError('chord')
        spans.append((origin,i,length,bed/length,length/direct))
    if not np.array_equal(recorded,eligible):raise ArithmeticError('uncovered link')
    x=np.array(spans,dtype=float).reshape(-1,5)
    verify(x[:,2].sum()-b.l_len[eligible].sum(),1.e-6)
    ids=np.flatnonzero(eligible)
    slope=abs(b.f_bed[r[ids]]-b.f_bed[ids])/b.l_len[ids]
    marsh=(wet[ids]>=.5)&(slope<np.tan(np.deg2rad(8.)))
    result=dict(reaches=len(x),length_km=x[:,2].sum()/1000.,
        marsh_km=b.l_len[ids[marsh]].sum()/1000.,first_marsh=int(ids[marsh][0]) if marsh.any() else None)
    for cut in (150,300):
        result[cut]={}
        for k,mask in [('all',np.ones(len(x),bool)),('thin',x[:,3]>.5),('other',x[:,3]<=.5)]:
            sub=x[(x[:,2]>=cut)&mask]
            record=None
            if len(sub):
                y=sub[sub[:,4].argmax()]
                record=dict(start=int(y[0]),end=int(y[1]),length_m=y[2],ratio=y[4])
            result[cut][k]=dict(n=len(sub),length_km=sub[:,2].sum()/1000.,
                ratio=range_stats(sub[:,4]),highest=record)
    return result

def enclosed(b,wet,members,height,high):
    label,size=connected(~wet,b.p,b.nb,b.area)
    rim=np.zeros(len(size),bool)
    rim[label[b.rim.astype(bool)&~wet]]=True
    candidates=np.flatnonzero(~rim)
    rows=[]
    rejected=0
    for k in candidates:
        ids=np.flatnonzero(label==k)
        border=np.unique(np.concatenate([b.nb[b.p[i]:b.p[i+1]] for i in ids]))
        rimwet=border[wet[border]]
        tags=np.unique(members[rimwet])
        if len(tags)!=1 or tags[0]<0:continue
        t=tags[0]
        # Verify the wet boundary is itself connected **within this pool**.
        # Below spill one pool can split. Test each piece in isolation.
        pool=wet&(members==t)
        seen=set()
        closed=False
        for i in rimwet:
            if int(i) in seen:continue
            todo=[int(i)]
            piece=set(todo)
            while todo:
                p=todo.pop()
                for j in b.nb[b.p[p]:b.p[p+1]]:
                    if pool[j] and int(j) not in piece:
                        piece.add(int(j))
                        todo.append(int(j))
            seen.update(piece)
            if not all(int(v) in piece for v in rimwet):continue
            # The connected dry set's entire graph boundary is in this
            # single wet piece. Isolating it leaves no path to the rim.
            closed=True
            break
        if not closed:
            rejected+=1
            continue
        peak=ids[height[ids].argmax()]
        if height[peak]>high[t] and not b.l_H[peak]>0.:
            rows.append(dict(pool=t,peak=peak,freeboard_m=height[peak]-high[t],
                             control_area_m2=size[k],vertices=len(ids)))
    return dict(candidate_components=len(candidates),disconnected_rejections=rejected,
        enclaves=len(rows),basins=len({int(x['pool']) for x in rows}),largest=sorted(rows,key=lambda v:-v['control_area_m2'])[:10])

def immersion(a,b,raw):
    geom=terrain(raw,a)
    storage=np.vstack([chunk.wet_capacity for chunk in series(a)])
    limits=np.stack((storage.min(0),storage.max(0)))
    stage,err=solve(np.sort(geom.d,axis=1),geom.area,geom.ptr,a.level,a.lowest,a.cap,limits)
    verify(err)
    low,high=stage+np.maximum(0.,limits-a.cap)/a.area
    wet=(a.members>=0)&((b.f_bed+b.l_H)<low[a.members])
    islands=enclosed(b,wet,a.members,b.f_bed+b.l_H,high)
    k=a.members
    bare=(k>=0)&(b.f_sed<.05)&(b.l_H==0.)
    exposed=bare&(b.f_bed>=low[k])&(b.f_bed<high[k])
    tall=exposed&((high-low)[k]>.05)
    return dict(storage_checked=err,rings=islands,range_m=range_stats(high-low),
       any_rock=bare.sum(),varying=exposed.sum(),varying_basins=len(np.unique(k[exposed])),
       varying_over_5cm=tall.sum(),varying_basins_over_5cm=len(np.unique(k[tall])),
       first_exposed=first(exposed),hectare_varying_basins=len(np.unique(k[exposed&(a.area[k]>=10000.)])))

def run(w,s,out):
    a=check(w,s,'season')
    raw=w/'primary'/str(s)/'stage6.npz'
    b=load(raw,keys='p nb area tri xy l_len l_mode l_rec l_ocean f_bed f_sed l_H rim'.split())
    q=load(w/'supply'/f'{s}-new.npz',keys=['Q']).Q/YEAR
    path=w/'audits'/str(s)/'cover.npz'
    cover=load(path,keys=['input_sha256','wet'])
    if str(cover.input_sha256)!=a.manifest['start']['input']:raise ValueError('cover')
    land=b.l_ocean==0
    exposed=land&(b.l_mode!=1)&(a.members<0)
    info=dict(seed=s,terrain=str(cover.input_sha256),code=digest(Path(__file__)),cover=digest(path),
       ledger=a.manifest['ledger'],coast=components(land,b,exposed&(b.f_bed>0)),
       remote=remote(b,q,exposed,land),winding=winding(b,exposed&(q>=.008),cover.wet),pools=immersion(a,b,raw))
    write(out,info)
    print(s,info['coast']['exposed'],info['remote']['total_km2'],info['winding'][150]['all']['n'],
          info['pools']['rings']['enclaves'],info['pools']['varying'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
