"""Census on development terrain and its saved closing calendar. No input to formation."""
from pathlib import Path
from types import SimpleNamespace as NS
import sys, argparse
import numpy as np
from scipy.sparse import csr_matrix
from audit import SEEDS,HOME,YEAR,write,digest,rooted
from gauge import check,load,series,DAY,range_stats
sys.path.insert(0,str(HOME/'g14/coincidence'))
import disk

def verify(err,limit=2.e-5):
    high=float(np.max(abs(err),initial=0.))
    if not np.isfinite(high) or high>limit:raise ArithmeticError(high)
    return high

def first(mask):
    hits=np.flatnonzero(mask)
    return int(hits[0]) if len(hits) else None

def branches(r,order,use,length):
    """Order is upstream first. A masked vertex breaks the reach."""
    n=len(r)
    incoming=np.bincount(r[use],minlength=n)
    start=use&(incoming==0)
    forks=use&(incoming>1)
    leading=np.zeros(n,np.int16)
    repeated=np.zeros(n,bool)
    for i in order[use[order]]:
        if start[i]:leading[i]=1
        elif repeated[i]:leading[i]+=1
        if not leading[i]:raise ValueError('broken donor order')
        j=r[i]
        if use[j] and leading[i]>=leading[j]:
            repeated[j]=leading[j]==leading[i]
            leading[j]=leading[i]
    ends=use&~use[r]
    if start.sum()!=(incoming[forks]-1).sum()+ends.sum():raise ArithmeticError('forest')
    rows={}
    for j in np.unique(leading[use]):
        b=leading==j
        rows[int(j)]=dict(edges=b.sum(),length_km=length[b].sum()/1000.)
    return dict(edges=use.sum(),sources=start.sum(),junctions=forks.sum(),
        reaches=start.sum()+forks.sum(),ends=ends.sum(),length_km=length[use].sum()/1000.,
        fan_in=np.bincount(incoming[forks],minlength=3),by_order=rows,
        first_junction=first(forks)),forks

def ordered_chains(down,allowed,flow):
    # Walk forward from every head including subchains. Never count one
    # isolated lake as a connection. Require releases on the SAME day.
    n=len(down)
    possible=[]
    actual=[]
    where=None
    days=0
    for i in np.flatnonzero(allowed):
        path=[int(i)]
        active=np.ones(len(flow),bool)
        while down[i]>=0 and allowed[down[i]]:
            active &= flow[:,i]>0.
            i=int(down[i])
            if i in path:raise ValueError('cyclic pool path')
            path.append(i)
            if len(path)>len(possible):possible=path.copy()
            if np.any(active) and len(path)>len(actual):
                actual=path.copy()
                where=first(active)
                days=active.sum()
    return dict(potential=possible,same_day=actual,first_day_index=where,days=days)

def indicators(Q,c):
    if len(Q)!=365 or not np.isfinite(Q).all() or np.min(Q,initial=0.)<0.:
        raise ValueError('expected 365 nonnegative daily means')
    return (Q>=c if c else Q>0.).sum(0)

def target_matrix(ix,targets):
    return csr_matrix((np.ones(len(ix)),(ix,np.arange(len(ix)))),shape=(targets,len(ix)))

def pools(a,b,q,store,arr,release,evap,dry):
    n=len(a.cap)
    member=a.members
    rec=b.l_rec
    sea=b.l_ocean.astype(bool)
    cross=np.flatnonzero((member<0)&(member[rec]>=0)&~sea)
    j=a.inverse[cross]
    if np.any(j<0):raise ValueError('missing inlet')
    target=target_matrix(member[rec[cross]],n)
    dry_in=target@(q[:,j].T*DAY)
    # Water generated at pool members joins the reservoir directly.
    miss=verify(np.maximum(0.,dry_in.T-arr))
    admitted=(b.l_mode[cross]!=1)
    inflows=(target@((q[:,j]>=.008)&admitted).T).T
    upstream=target_matrix(a.down[a.down>=0],n)
    via=(upstream@release[:,a.down>=0].T).T
    err=verify(np.maximum(0.,via-arr))
    sillerr=verify(np.maximum(0.,(target_matrix(a.sill,len(rec))[a.obs]@release.T).T-q*DAY))
    initial=load(a.path/'day730.npz',keys=['wet']).wet
    bal=verify(np.diff(np.vstack((initial,store)),axis=0)-arr+evap+release)
    dist=np.zeros(n)
    hops=np.zeros(n,np.int32)
    for k,start in enumerate(a.sill):
        i=start
        while member[i]<0 and not sea[i]:
            r=rec[i]
            dist[k]+=np.linalg.norm(b.xy[r]-b.xy[i])
            i=r
            hops[k]+=1
            if hops[k]>len(rec):raise ValueError('cycle')
        if member[i]!=a.down[k]:raise ArithmeticError('destination')
    # Count distinct daily arrivals at the pool boundary. The archived
    # receiver chooses a single edge, not an observed mouth width.
    def group(mask):
        counts={}
        for key,test in {
           'ever_water':(store>0).any(0),'ever_empty':(store==0).any(0),
           'fills_and_empties':(store==0).any(0)&(store>0).any(0),
           'inlet8':(inflows>0).any(0),'multi8':(inflows>=2).any(0),
           'any_spill':(release>0).any(0),'spill8':(release>=.008*DAY).any(0),
           'passes8':(inflows>0).any(0)&(release>=.008*DAY).any(0),
           'simultaneous8':((inflows>0)&(release>=.008*DAY)).any(0),
           'all_year8':((inflows>0)&(release>=.008*DAY)).all(0),
           'drains_to_pool':a.down>=0,'transfers_to_pool':(a.down>=0)&(release>0).any(0),
           'continuous_spill':(release>0).all(0),'below_sill_at_end':store[-1]<a.cap,
           'empty_start_below_sill_at_end':dry[-1]<a.cap,
        }.items():
            counts[key]=dict(n=(test&mask).sum(),first_pool=first(test&mask))
        shared=mask&(a.down>=0)&mask[a.down]
        return dict(n=mask.sum(),capacity_m3=a.cap[mask].sum(),counts=counts,
           paired_destinations=shared.sum(),active_pairs=(shared&(release>0).any(0)).sum(),
           paired_delivery_m3=release[:,shared].sum(),chain=ordered_chains(a.down,mask,release))
    return dict(all=group(np.ones(n,bool)),hectare=group(a.area>=10000.),
       mapped_inlets=len(j),total_delivery_m3=via.sum(),active_link_length_km=dist[(a.down>=0)&(release>0).any(0)].sum()/1000.,
       inlet_excess_m3=miss,linked_excess_m3=err,sill_excess_m3=sillerr,balance_m3=bal,
       highest_incoming=inflows.max(),maximum_same_day_inputs_pool=int(inflows.max(0).argmax()))

def streams(a,b,supply,q,cut,ordinary):
    r=b.l_rec
    use=ordinary&(supply>=cut)
    table,fork=branches(r,b.l_ord[::-1],use,b.l_len)
    ids=np.flatnonzero(use)
    ix=a.inverse[ids]
    if np.any(ix<0):raise ValueError('missing annual node')
    touch=fork[r[ids]]
    f=np.flatnonzero(fork)
    jn=a.inverse[f]
    who=np.searchsorted(f,r[ids[touch]])
    upstream=target_matrix(who,len(f))
    arms=q[:,ix[touch]]
    arrivals=(upstream@arms.T).T
    table['max_junction_excess_m3']=verify(np.maximum(0.,arrivals-q[:,jn])*DAY)
    simultaneous=((upstream@(arms>=cut).T).T>=2)&(q[:,jn]>=cut)
    days=indicators(q[:,ix],cut)
    zero=(q[:,ix]==0.).any(0)
    table.update(simultaneous_junctions=simultaneous.any(0).sum(),year_round_junctions=simultaneous.all(0).sum(),
        junction_days=simultaneous.sum(),annual_with_zero_day=zero.sum(),all_days=(days==365).sum(),
        annual_never_reaches_cut=(days==0).sum(),annual_some_days=((days>0)&(days<365)).sum(),
        daily_km=range_stats((q[:,ix]>=cut)@b.l_len[ids]/1000.),mouths=b.l_ocean[r[ids]].sum(),
        longest_supplied_junction=int(f[simultaneous.sum(0).argmax()]) if len(f) else None,
        longest_supplied_junction_days=simultaneous.sum(0).max(initial=0))
    return table

def opportunity(a,b,q,ordinary,raw,control):
    active=ordinary[a.obs]
    ids=np.flatnonzero(active)
    days=indicators(q[:,ids],.03)
    dry=indicators(control[:,ids],.03)
    pts=a.obs[ids]
    stats=dict(sample=len(ids),meets_any_day=(days>0).sum(),meets_all_days=(days==365).sum(),
               meets_all_empty_start=(dry==365).sum())
    if not len(pts):return stats
    # Same geometry on both starts. Retain weak sites as the denominator.
    best,faces,_,margin,_=disk.scan(raw,pts)
    if np.min(margin)<60.:raise ArithmeticError('incomplete disk')
    relief=-best[:,10]
    gate=relief>=30.
    stats.update(drop_opportunities=gate.sum(),any_day_and_drop=((days>0)&gate).sum(),
        all_days_and_drop=((days==365)&gate).sum(),empty_all_days_and_drop=((dry==365)&gate).sum())
    for label,eligible,score in [('most_supplied',gate,days),('highest',days==365,relief),
                                ('largest',np.ones(len(days),bool),relief)]:
        if not eligible.any():
            stats[label]=None
            continue
        k=int(np.argmax(np.where(eligible,score,-np.inf)))
        stats[label]=dict(node=pts[k],xy=b.xy[pts[k]],drop_m=relief[k],offset=best[k,11:13],
                          face=faces[k,3],days30=days[k],empty_days30=dry[k],daily_m3s=range_stats(q[:,ids[k]]))
    return stats

def census(w,s,out):
    a=check(w,s,'season')
    if a.first!=730:raise ValueError('incomplete adjustment')
    raw=w/'primary'/str(s)/'stage6.npz'
    keys='l_rec l_ocean l_mode l_ord l_len xy'.split()
    b=load(raw,keys=keys)
    sea=b.l_ocean.astype(bool)
    rec=b.l_rec
    basin=rooted(rec,b.l_ord,sea)
    if len(np.unique(basin[~sea]))!=len(a.outlets):raise ValueError('outlet count')
    supply=load(w/'supply'/f'{s}-new.npz',keys=['Q']).Q/YEAR
    u=np.flatnonzero(~sea)
    d=np.linalg.norm(b.xy[rec[u]]-b.xy[u],axis=1)
    worst=verify(b.l_len[u]-d,1.e-7)
    ordinary=~sea&(a.members<0)&(b.l_mode!=1)
    d=NS()
    for key in ['Q','wet_capacity','arrival','release','evaporation','dry_capacity','dry']:
        setattr(d,key,[])
    for batch in series(a):
        for key,v in vars(d).items():v.append(getattr(batch,key))
    for key,v in vars(d).items():setattr(d,key,np.concatenate(v))
    report=dict(seed=s,bed=a.manifest['start']['input'],ledger=a.manifest['ledger'],
      code=digest(Path(__file__)),disk=digest(Path(disk.__file__)),length_error_m=worst,
      mouths=len(a.outlets),outlet8=(supply[a.outlets]>=.008).sum(),outlet30=(supply[a.outlets]>=.03).sum(),
      year=dict(exposed=ordinary[a.obs].sum(),zero=(ordinary[a.obs]&(d.Q==0.).any(0)).sum(),
            intermittent=(ordinary[a.obs]&(d.Q==0.).any(0)&(d.Q>0.).any(0)).sum()),
      flow={int(c*1000):streams(a,b,supply,d.Q,c,ordinary) for c in (.008,.03,.3)},
      pools=pools(a,b,d.Q,d.wet_capacity,d.arrival,d.release,d.evaporation,d.dry_capacity))
    print(s,report['flow'][8],report['pools']['all'],flush=True)
    report['relief']=opportunity(a,b,d.Q,ordinary,raw,d.dry)
    print(s,report['relief'],flush=True)
    write(out,report)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    census(**vars(p.parse_args()))
