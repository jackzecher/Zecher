"""Audit daily storage, river supply and drainage at the sea using only saved states."""
from pathlib import Path
from types import SimpleNamespace as NS
import argparse, json
import numpy as np
from audit import SEEDS, digest, write, YEAR

DAY=86400.
LIMITS=[0.,.008,.03,.3]

def read(path):
    return json.loads(path.read_text())

def load(path,**options):
    with np.load(path,allow_pickle=False) as data:
        return NS(**{k:data[k] for k in (options.get('keys') or data.files)})

def check(w,s,label):
    if s not in SEEDS or not label.isalnum():raise ValueError('development cases')
    path=w/label/str(s)
    start=read(path/'start.json')
    end=read(path/'finished.json')
    raw=w/'primary'/str(s)/'stage6.npz'
    if start['seed']!=s or start['input']!=digest(raw):raise ValueError('wrong terrain')
    if start['network']!=end['files']['network.npz']:raise ValueError('wrong stations')
    if digest(path/'ledger.jsonl')!=end['ledger']:raise ValueError('ledger changed')
    if any(digest(path/k)!=v for k,v in end['files'].items()):raise ValueError('altered input')
    n=start['days']
    if n!=end['days'] or (n>365 and n!=1095):raise ValueError('incomplete year')
    logs=[json.loads(l) for l in (path/'ledger.jsonl').read_text().splitlines()]
    if [r['day'] for r in logs]!=list(range(n)):raise ValueError('broken calendar')
    a=load(path/'network.npz')
    sel=a.obs
    if (np.diff(sel)<=0).any() or (sel<0).any():raise ValueError('station identities')
    # Verify identity from a second source. Do not rely solely on the hash in the header.
    with np.load(raw) as f,np.load(w/'supply'/f'{s}-new.npz') as g:
        if str(g['input_sha256'])!=start['input']:raise ValueError('wrong aquifer')
        sea=f['l_ocean'].astype(bool)
        r=f['l_rec']
        for u,v in ((a.rec,r[sel]),(a.annual,g['Q'][sel]/YEAR),(a.legacy,f['l_Q'][sel]/YEAR),
                    (a.mode,f['l_mode'][sel]),(a.outlets,np.flatnonzero(~sea&sea[r])),
                    (r[a.main[:-1]],a.main[1:])):
            np.testing.assert_array_equal(u,v)
        h=f['f_bed']+f['l_H']
        np.testing.assert_array_equal(h[a.sill],a.level)
        np.testing.assert_array_equal(~sea&(f['l_w']>h),a.members>=0)
        annual=g['Q']/YEAR
        shown=(~sea)&(annual>=.008)&(f['l_mode']!=1)
        heads=np.flatnonzero(shown&(np.bincount(r[shown],minlength=len(r))==0))
        high=int(heads[annual[heads].argmax()])
        donors=np.flatnonzero((r==high)&~sea)
        expected=np.flatnonzero((~sea)&((annual>=.004)|(f['l_Q']/YEAR>=.004)))
        pts=f['xy'][[high,a.main[-1]]]
        heights=h[sel]
        steps=h[r[sel]]-heights
    inverse=np.full(len(r),-1,np.int32)
    inverse[sel]=np.arange(len(sel))
    mandatory=np.r_[expected,a.sill,a.main,a.outlets,heads,donors]
    if np.any(inverse[mandatory]<0):raise ValueError('archive missing a frozen gauge')
    if a.main[-1]!=a.outlets[annual[a.outlets].argmax()]:raise ValueError('main outlet')
    a.heads,a.high,a.donors,a.points,a.steps,a.sea=heads,high,donors,pts,steps,sea[sel]
    a.inverse=inverse
    a.wet=a.members[sel]>=0
    a.path=path
    a.logs=logs
    a.manifest=dict(start=start,files=end['files'],ledger=end['ledger'])
    a.chunks=sorted([int(k[6:-4]) for k in end['files'] if k.startswith('series')])
    a.first=max(0,n-365)
    if a.chunks!=([n] if n<73 else list(range(a.first+73,n,73))+[n]):
        raise ValueError('missing daily chunk')
    return a

def series(a):
    before=a.first
    for stop in a.chunks:
        x=load(a.path/f'series{stop}.npz')
        np.testing.assert_array_equal(x.days,np.arange(before,stop))
        for k,t in vars(x).items():
            if not np.isfinite(t).all() or (t<0).any():raise ValueError(k)
            if k=='days':continue
            if t.shape!=(stop-before,len(a.obs if k in ('Q','original','dry','fast','returns') else a.cap)):
                raise ValueError(k+' wrong extent')
        yield x
        before=stop

def audit_logs(logs):
    count=len(logs)
    old=np.array([r['original'] for r in logs])
    clipped=np.array([r['clipped'] for r in logs])
    local=np.array([r['basin'] for r in logs])
    if not np.isfinite(local).all() or np.any(local[:,:,0]>2.e-5):raise ArithmeticError('basin audit')
    b=old.copy()
    b[:,15:18]=clipped
    e=b[:,0]-b[:,[1,2,3,4,11,15,16,17]].sum(axis=1)
    if not np.isfinite(e).all() or abs(e).max()>2.e-5:raise ArithmeticError('island audit')
    worst=local[local[:,:,0].argmax(0),np.arange(4)]
    return dict(days=count,maximum_day_island_m3=abs(e).max(),signed_sum_m3=e.sum(),
      max_pool_m3=max(r['pool'] for r in logs),max_internal_checks_m3=np.max([r['checks'] for r in logs],axis=0),
      basin_order=['surface column','aquifer','routing and pools','combined'],
      max_basin_m3=worst[:,0],basin_id=worst[:,1],associated_throughput_m3=worst[:,2],
      basin_days_above_0p001_without_floor=local[:,:,3].sum(axis=0).astype(int),
      snow_cover_m2_days=b[:,10].sum(),
      water_m3=dict(zip('precipitation soil_evap snow_change ice_change soil_change quick recharge snow_in snow_melt ice_melt aquifer_change returns lateral cross_divide pond_change pond_evap sea direct'.split(),np.delete(b.sum(axis=0),10))))

def range_stats(q):
    if len(q)==0:return None
    return dict(minimum=q.min(),p05=np.quantile(q,.05),median=np.median(q),
                mean=q.mean(),p95=np.quantile(q,.95),maximum=q.max())

def freq(q):
    return np.stack([(q>0 if k==0 else q>=k).sum(axis=0) for k in LIMITS],axis=-1)

def summarize(a):
    totals=audit_logs(a.logs)
    days=audit_logs(a.logs[a.first:])
    n=days['days']
    near=(~a.sea)&~a.wet&(a.mode!=1)
    original=(a.annual>=.008)&(a.mode!=1)&(~a.sea)
    high=a.inverse[a.high]
    mouth=a.inverse[a.main[-1]]
    ids=np.array([high,mouth])
    donor=a.inverse[a.donors]
    prior=load(a.path/f'day{a.first}.npz',keys=['wet']).wet if a.first else a.cap.copy()
    coverage=np.zeros((len(a.obs),len(LIMITS)),int)
    track=[]
    change=[]
    releases=[]
    excess=[]
    storage=[]
    maxerr={}
    def err(name,delta,tol=2.e-5):
        e=np.max(np.abs(delta),initial=0.)
        if not np.isfinite(e) or e>tol:raise ArithmeticError((name,e))
        maxerr[name]=max(maxerr.get(name,0.),e)
    for x in series(a):
        ix=x.days
        out=np.array([a.logs[i]['clipped'][2] for i in ix])
        direct=np.array([a.logs[i]['original'][18] for i in ix])
        outlet=x.Q[:,a.inverse[a.outlets]].sum(axis=1)
        # A sill can be a sea vertex. Its entire release bypasses terrestrial mouths.
        open_sill=np.isin(a.sill,a.rec[a.inverse[a.outlets]])
        sea_spill=x.release[:,open_sill].sum(axis=1)
        err('all_mouths_m3',out-direct-outlet*DAY-sea_spill)
        err('submerged_channel_m3',x.Q[:,a.wet]*DAY,0.)
        cap=x.wet_capacity
        err('pool_m3',np.diff(np.vstack((prior,cap)),axis=0)-x.arrival+x.release+x.evaporation)
        err('stock_total_m3',cap.sum(axis=1)-np.array([a.logs[i]['mobile'] for i in ix]))
        free=np.maximum(0.,(cap-a.cap)/a.area)
        # Forward check the implicit rating using archived end volumes, with a
        # separate tolerance for cancellation in (stock minus full volume).
        err('rating_m3s',x.release/DAY-1.6*a.width*free**1.5,1.e-7)
        if (x.dry_capacity-cap>2.e-5).any():raise ArithmeticError('reversed fill sensitivity')
        prior=cap[-1].copy()
        coverage+=freq(x.Q)
        at=x.Q[:,ids]
        local=(x.fast[:,high]+x.returns[:,high])/DAY
        uphill=x.Q[:,donor].sum(axis=1)
        added=x.release[:,a.sill==a.high].sum(axis=1)/DAY
        if not a.wet[high]:err('first_supply_m3',DAY*(at[:,0]-local-uphill-added))
        track.append(np.c_[ix,at,local,uphill,added,out/DAY,x.dry[:,mouth],x.original[:,mouth],direct/DAY])
        change.append(np.c_[ix,abs(x.dry-x.Q).max(axis=1),abs(cap-x.dry_capacity).sum(axis=1),
                           np.max(abs(x.original-x.Q),axis=1)])
        releases.append(x.release/DAY)
        excess.append(free)
        storage.append(cap)
    final=load(a.path/f"day{len(a.logs)}.npz",keys=['wet'])
    np.testing.assert_array_equal(prior,final.wet)
    track=np.vstack(track)
    change=np.vstack(change)
    releases=np.vstack(releases)
    excess=np.vstack(excess)
    storage=np.vstack(storage)
    def info(mask):
        f=coverage[mask]
        return dict(n=int(mask.sum()),days=f.sum(axis=0),zero=(f==0).sum(axis=0),
                    all_days=(f==n).sum(axis=0),median_days=np.median(f,axis=0) if len(f) else None)
    def site(i,k,xy):
        q=track[:,k]
        return dict(node=a.obs[i],xy=xy,annual_m3s=a.annual[i],is_pool=a.wet[i],
                 daily_m3s=range_stats(q),days=freq(q),min_day=track[q.argmin(),0],max_day=track[q.argmax(),0])
    head=np.isin(a.obs,a.heads)
    main=np.isin(a.obs,a.main)
    active=original&near
    bad=active&(a.steps>.08)
    months=a.forcing[track[:,0].astype(int),0].astype(int)
    blocks=np.split(track,np.flatnonzero(np.diff(months))+1)
    month=[dict(number=int(a.forcing[int(x[0,0]),0]),first=int(x[0,0]),last=int(x[-1,0]),
                outlet_mean_m3s=x[:,2].mean(),outlet_days=freq(x[:,2]),sea_mean_m3s=x[:,6].mean()) for x in blocks]
    return dict(**a.manifest,whole=totals,sample=days,checks=maxerr,limits_m3s=LIMITS,
        archive_days=[int(track[0,0]),int(track[-1,0])],gauge_count=len(a.obs),
        first=site(high,1,a.points[0]),first_donors=a.donors,first_local_m3s=range_stats(track[:,3]),
        first_incoming_m3s=range_stats(track[:,4]),first_spill_m3s=range_stats(track[:,5]),
        outlet=site(mouth,2,a.points[1]),sea_m3s=range_stats(track[:,6]),direct_m3s=range_stats(track[:,9]),
        outlet_empty_initial_m3s=range_stats(track[:,7]),outlet_inherited_m3s=range_stats(track[:,8]),
        max_abs_change_m3s=dict(initial_fill=change[:,1].max(),inherited=change[:,3].max()),
        max_initial_stock_difference_m3=change[:,2].max(),months=month,
        exposed_gauges=info(near),all_first=len(a.heads),first_in_pool=int((a.wet&head).sum()),
        exposed_first=info(near&head),annual_visible_in_pool=int((original&a.wet).sum()),
        exposed_annual_visible=info(active),annual_rises_over_8cm=info(bad),exposed_main=info(main&near),
        pool_members_on_main=int((main&a.wet).sum()),main_nodes=len(a.main),
        pools=dict(empty_days=int((storage==0.).sum()),ever_empty=int((storage.min(axis=0)==0.).sum()),
                   never_full=int((storage.max(axis=0)<a.cap).sum()),depth_above_sill_m=range_stats(excess.ravel()),
                   release_days=freq(releases).sum(axis=0),always_overflowing=int((releases.min(axis=0)>0.).sum()),
                   peak_store_m3=storage.sum(axis=1).max(),minimum_store_m3=storage.sum(axis=1).min()))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('label')
    p.add_argument('output',type=Path)
    c=p.parse_args()
    packet=summarize(check(c.work,c.seed,c.label))
    write(c.output,packet)
    print(c.seed,packet['outlet'],packet['checks'],flush=True)
