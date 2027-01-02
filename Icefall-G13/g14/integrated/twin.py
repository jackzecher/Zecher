"""Reconstruct all dry-start releases and independently trace their downstream effects."""
import argparse
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from audit import SEEDS,digest,write
from hydrograph import Archive,encode,decode,terrain,levels
from gauge import check,series,read,DAY
from year import model,implicit

def paths(a,raw):
    # Each spill must reach exactly the next pool, otherwise the ocean.
    # Accumulate all contributions to every station that sees the release.
    with np.load(raw) as r:
        rec=r['l_rec']
        sea=r['l_ocean']>0
        rank=np.empty_like(rec)
        rank[r['l_ord'][::-1]]=np.arange(len(rec))
    rows=[]
    cols=[]
    for k,i in enumerate(a.sill):
        while a.members[i]<0:
            if a.inverse[i]>=0:rows.append(a.inverse[i]);cols.append(k)
            if sea[i]:break
            j=rec[i]
            if rank[j]<=rank[i]:raise ValueError('cycle')
            i=j
        if a.members[i]!=a.down[k]:raise ValueError('inconsistent spill graph')
    return np.argsort(rank[a.sill],kind='stable'),csr_matrix(
        (np.ones(len(rows)),(rows,cols)),shape=(len(a.obs),len(a.cap)))

def run(w,s,out):
    a=check(w,s,'season')
    raw=w/'primary'/str(s)/'stage6.npz'
    if len(a.logs)!=1095 or a.first!=730:raise ValueError('requires entire calendar')
    order,linked=paths(a,raw)
    land=~a.sea&~a.wet&(a.mode!=1)
    n=365
    g=len(a.cap)
    t=terrain(raw,a)
    differences={}
    def verify(key,v,tol=2.e-5):
        y=np.max(np.abs(v),initial=0.)
        if not np.isfinite(y) or y>tol:raise ArithmeticError((key,y))
        differences[key]=max(y,differences.get(key,0.))
    store=np.zeros((n,g))
    release=np.zeros((n,g))
    opposite=np.zeros((n,g))
    volume=np.zeros((n,g))
    flows=np.zeros((n,len(a.obs)),np.int32)
    maximum=np.zeros(len(a.obs))
    wrong=np.zeros((len(a.obs),4),np.int32)
    annual={}
    for d in [365,730,1095]:
        with np.load(a.path/f'day{d}.npz') as f:
            annual[d]=(f['wet'],f['dry'])
    initial=annual[730][1]
    loss=np.outer(model.WEIGHT,a.pet*a.area)
    for x in series(a):
        ix=x.days-a.first
        prior=np.vstack([initial,x.dry_capacity[:-1]])
        arrival=x.arrival.copy()
        for j,k in enumerate(a.down):
            if k>=0:arrival[:,k]-=x.release[:,j]
        verify('negative_arrival_m3',np.minimum(0.,arrival))
        arrival=np.maximum(0.,arrival)
        released=np.zeros_like(arrival)
        evaporation=np.empty_like(released)
        for j in order:
            available=arrival[:,j]+prior[:,j]
            evaporation[:,j]=np.minimum(available,loss[ix,j])
            v=available-evaporation[:,j]
            released[:,j]=[implicit.daily.spill(q,a.area[j],a.width[j],DAY) for q in v-a.cap[j]]
            if a.down[j]>=0:arrival[:,a.down[j]]+=released[:,j]
            verify('release_at_pool_m3',v-released[:,j]-x.dry_capacity[:,j])
        initial=x.dry_capacity[-1]
        sea=np.array([a.logs[i]['dry'] for i in x.days])
        verify('logged_evaporation_m3',evaporation.sum(1)-sea[:,1])
        verify('logged_storage_m3',np.sum(x.dry_capacity-prior,axis=1)-sea[:,0])
        verify('logged_sea_m3',(released-x.release)[:,a.down<0].sum(1)-
            (sea[:,2]-np.array([a.logs[i]['clipped'][2] for i in x.days])))
        verify('routed_to_gauges_m3',(linked@(released-x.release).T).T-(x.dry-x.Q)*DAY)
        maximum=np.maximum(maximum,abs(x.dry-x.Q).max(0))
        for j,v in enumerate((0.,.008,.03,.3)):
            wrong[:,j]+=np.sum((x.Q>=v)!=(x.dry>=v) if v else (x.Q>0.)!=(x.dry>0.),axis=0)
        dry=encode(x.dry)
        wet=encode(x.Q)
        est=decode(dry)
        for v in (0.,.008,.03,.3):
            np.testing.assert_array_equal(est>=v if v else est>0.,x.dry>=v if v else x.dry>0.)
        mask=x.dry>=.008
        verify('packing_relative',est[mask]/x.dry[mask]-1.,.0003)
        flows[ix]=dry.astype('i4')-wet
        release[ix]=released/DAY
        opposite[ix]=x.release/DAY
        store[ix]=x.dry_capacity
        volume[ix]=x.wet_capacity
    np.testing.assert_array_equal(initial,annual[1095][1])
    level,stage=levels(a,t,store)
    shift=np.flatnonzero(flows.ravel())
    island_flow=np.array([r['dry'][2] for r in a.logs[730:]])/DAY
    def pool(k):
        return dict(id=k,spill_vertex=a.sill[k],capacity_m3=a.cap[k],depth_m=a.level[k]-a.lowest[k],
            annual_end_m3=[dict(day=i,full=p[k],empty=q[k]) for i,(p,q) in annual.items()],
            full_spilling_days=np.count_nonzero(opposite[:,k]),empty_spilling_days=np.count_nonzero(release[:,k]),
            maximum_volume_gap_m3=abs(store[:,k]-volume[:,k]).max(),
            maximum_release_gap_m3s=abs(release[:,k]-opposite[:,k]).max())
    peak=int(np.argmax(np.where(land,maximum,-1.)))
    report=dict(seed=s,id=a.manifest['start']['input'],network=a.manifest['start']['network'],
        ledger=a.manifest['ledger'],code=digest(Path(__file__)),checks=differences,stage=stage,
        largest=pool(np.argmax(a.cap)),deepest=pool(np.argmax(a.level-a.lowest)),
        capacity_m3=a.cap.sum(),total_gap_end_m3=[abs(p-q).sum() for p,q in annual.values()],
        main_outlet=a.main[-1],outlet_max_gap_m3s=maximum[a.inverse[a.main[-1]]],
        stations=len(a.obs),channels=np.sum(land),changed_codes=len(shift),channel_gaps_over_1Ls=(maximum[land]>.001).sum(),
        largest_channel=a.obs[peak],max_gap_m3s=maximum[peak],thresholds_Ls=[0,8,30,300],
        changed_sites=(wrong[land]>0).sum(0),changed_station_days=wrong[land].sum(0))
    out.mkdir(exist_ok=False,parents=True)
    write(out/'compare.json',report)
    p=Archive()
    if len(shift):
        p.add('dIndex',shift,'i4',True)
        p.add('dShift',flows.ravel()[shift],'i4')
    p.add('dStock',store,'f4')
    p.add('dRelease',release,'f4')
    p.add('dSea',island_flow,'f4')
    p.add('dLevel',level,'f4')
    p.emit(out,dict(id=report['id'],seed=s,source=report['ledger'],network=report['network'],
        count=n,pools=g,stations=len(a.obs),changed=len(shift),peak=report['largest_channel'],
        worst=report['max_gap_m3s'],sites=report['changed_sites']))
    print(s,'dry check',report['largest'],report['changed_sites'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
