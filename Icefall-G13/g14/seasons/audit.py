"""Independent sums, continuous low-flow durations and year-by-year drift."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
from model import KEYS,sha
from weather import weather

def span(mask):
    out=np.diff(np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2),axis=1)
    return int(np.max(out,initial=0))

def distribution(q):
    avg7=np.convolve(q,np.ones(7)/7.,mode='valid')
    return dict(mean=float(q.mean()),min=float(q.min()),q95=float(np.percentile(q,5)),median=float(np.median(q)),
                q05=float(np.percentile(q,95)),max=float(q.max()),min_7day=float(avg7.min()),
                days_below_8L=int((q<.008).sum()),days_below_30L=int((q<.03).sum()),
                longest_below_8L=span(q<.008),longest_below_30L=span(q<.03),days=len(q))

def state(path,a,cap):
    with np.load(path) as f:
        s,b,x,w,l=(f[k] for k in ['snow','ice','plant','water','pond'])
        if min(x.min(),l.min(),s.min(),b.min())<0 or w.max()>0 or (x-cap).max()>1.e-10:raise ArithmeticError('invalid storage')
        return dict(snow=s@a,ice=b@a,root=x@a,ground=w.sum(),pond=l.sum())

def check(raw,root,seed,count,draw):
    d=root/str(seed)
    pair=raw/str(seed)/'stage6.npz'
    plan=json.loads((d/'plan.json').read_text())
    if plan['seed']!=seed or sha(pair)!=plan['input_sha256'] or plan['ledger_names']!=KEYS:
        raise ValueError('unmatched state')
    with np.load(pair) as f:
        sea=f['l_ocean'].astype(bool)
        mode=f['l_mode']; area=f['area']*(~sea)
        length=f['l_len'];frozen=f['l_Q']
        ice=np.where(mode==1,f['l_H']*.9,0.)
        cap=(.015+.15*np.minimum(1.,f['f_sed']))*((mode==0)&(~sea))
    with np.load(d/'sites.npz') as f:
        ids=f['ids'];met=f['met'];direction=f['rec']
        if len(ids)!=len(np.unique(ids)):raise ValueError('duplicate gauge')
    if draw=='base':
        np.testing.assert_array_equal(weather(plan['years'],plan['weather']),met)
    index={int(i):j for j,i in enumerate(ids)}
    if not set(plan['mouths']).issubset(index):raise ValueError('omitted mouth')
    start=plan['first'];start_col=index[start]
    incoming=[index[i] for i in plan['upstream']]
    annual={};fl=[];rates=[];heads=[];rivers=[]
    before=None
    for k in range(count):
        path=d/f'year-{k}.npz'
        qpath=d/f'q-{k}.npy'
        statepath=d/f'state-{k}.npz'
        end=state(statepath,area,cap)
        Q=np.load(qpath,mmap_mode='r')
        if Q.shape!=(365,len(ids)) or not np.isfinite(Q).all() or Q.min()<0:raise ArithmeticError('invalid gauge readings')
        with np.load(path) as f:
            a=f['budgets']
            if not np.isfinite(a).all() or a.shape!=(365,len(KEYS)):raise ArithmeticError('invalid day')
            sums=dict(zip(KEYS,a.sum(axis=0)))
            before_end=before
            before=end
            # Changes cross-checked from serialized endpoints, independent of the
            # cumulative per-day bookkeeping. Absolute GW storage has no datum.
            if before_end is not None:
                changes=np.array([end[x]-before_end[x]-sums[y] for x,y in
                    [('snow','snow_change'),('ice','ice_change'),('root','root_change'),('ground','gw_change'),('pond','pond_change')]])
                discrepancy=float(abs(changes).max())
                if discrepancy>.01:raise ArithmeticError('independent endpoint discrepancy '+str(changes))
            else:
                discrepancy=None
                if abs(end['ice']-area@ice-sums['ice_change'])>.01:raise ArithmeticError('ice stock')
            total=sums['precip']-sums['et']-sums['pond_et']-sums['ocean']
            residual=total-sum(sums[x] for x in ('snow_change','ice_change','root_change','gw_change','pond_change'))
            if abs(residual)>.01:raise ArithmeticError('annual closure')
            src=f['source'];moving=f['stats']
            np.testing.assert_allclose(src[:,0],Q[:,start_col],rtol=1.e-6,atol=1.e-12)
            np.testing.assert_allclose(src[:,2],Q[:,incoming].astype(float).sum(axis=1),rtol=1.e-6,atol=1.e-12)
            # Each ordinary station's sum is accumulated separately in 64-bit.
            rr=(mode[ids]==0)
            np.testing.assert_allclose(f['qsum'][ids[rr]],Q.sum(axis=0,dtype=float)[rr],rtol=1.e-6,atol=1.e-10)
            if np.ptp(moving[:,1]+moving[:,3])>1.e-5:raise ArithmeticError('changed annual length')
            annual[k]=dict(flux_m3=sums,state_m3=end,residual_m3=residual,endpoint_discrepancy_m3=discrepancy,
                           worst_daily_m3=float(abs(f['errors']).max()),first=distribution(src[:,0]),
                           km_visible_days=np.percentile(moving[:,0]*.001,[0,5,50,95,100]).tolist(),
                           snow_cover_end_qtr_km2=(np.sum(area*(f['quarters'][:,0]>=.01),axis=1)*1.e-6).tolist(),
                           gauge_hash=sha(qpath),state_hash=sha(statepath),budget_hash=sha(path))
            if k>=2:
                fl.append(Q)
                rates.append(f['sea'])
                heads.append(src)
                rivers.append(moving)
    res=dict(seed=seed,draw=draw,station=start,annual_flow_Ls=plan['first_prev_annual']*1000.,
             initial_ice_water_m3=area@ice,years=annual)
    if fl:
        src=np.concatenate(heads)
        hyd=np.concatenate(rivers)
        def at(i):return np.concatenate([q[:,index[i]].astype(float) for q in fl])
        outlet=[dict(node=i,annual_flow_m3s=frozen[i]/31560000.,**distribution(at(i))) for i in plan['mouths']]
        # Dry day subgraph. Routes below 1e-12 are recorded as nearly zero.
        res['record']=dict(days=len(hyd),first=distribution(src[:,0]),
              share_through_former_ice=float(src[:,1].sum()/src[:,0].sum()) if src[:,0].sum()>0 else None,
              wet_km=np.percentile(hyd[:,0]*.001,[0,5,50,95,100]).tolist(),
              below_8_km=np.percentile(hyd[:,3]*.001,[0,5,50,95,100]).tolist(),
              dry_km=np.percentile(hyd[:,4]*.001,[0,5,50,95,100]).tolist(),
              ocean=distribution(np.concatenate(rates)),mouths=outlet)
    return res

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path);p.add_argument('root',type=Path)
    p.add_argument('seed',type=int);p.add_argument('--count',type=int,default=5)
    p.add_argument('--draw',default='base',choices=('base','memory'))
    a=p.parse_args()
    print(json.dumps(check(a.release,a.root,a.seed,a.count,a.draw),allow_nan=False,indent=1))
