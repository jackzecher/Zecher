"""Diagnose the annual water required to sustain the one-way lake boundaries."""
from pathlib import Path
import json, argparse, sys
from types import SimpleNamespace as NS
import numpy as np
from numba import njit
from audit import HOME,SEEDS,YEAR,write,digest
from pool import partitions
sys.path.insert(0,str(HOME/'g14/supply'))
import route
import aquifer as aq

@njit(cache=True)
def tally(p,nb,face,cap,decay,source,fixed,h,blocked):
    # Once per undirected aquifer edge. Fixed nodes can have signed balances.
    r=source.copy()
    gain=0.
    loss=0.
    for i in range(len(h)):
        for e in range(p[i],p[i+1]):
            j=nb[e]
            if j<=i:continue
            a,b=(i,j) if h[i]>h[j] else (j,i)
            if blocked[a]:continue
            q=face[e]*(h[a]-h[b])*np.exp((h[a]-cap[a])/decay[a])
            r[a]-=q
            r[b]+=q
            if fixed[a]==2 and fixed[b]!=2:loss+=q
            if fixed[b]==2 and fixed[a]!=2:gain+=q
    return r,gain,loss

def solve(net,face,old,leak):
    fixed=net.drain
    blocked=np.where(fixed==1,1,0).astype('u1') if leak else fixed
    free=np.flatnonzero(fixed==0)
    seq=free[np.argsort(-net.bed[free],kind='stable')]
    h=net.bed-old
    rel=np.exp(-old/net.decay)
    active=np.ones(len(h),bool)
    if np.any(old[fixed>0]!=0.):raise ValueError('changed fixed heads')
    steps,changes=aq._sweep(net.p,net.nb,face,net.bed,net.decay,net.source,blocked,
        seq,h,rel,active,30000,1.e-10)
    if steps>=30000:raise ArithmeticError('iteration limit')
    actual,receive,donate=tally(net.p,net.nb,face,net.bed,net.decay,net.source,fixed,h,blocked)
    returns=np.where((fixed>0)|((h==net.bed)&(actual>=0)),actual,0.)
    err=np.abs(actual-returns)
    norm=max(1.,net.source.sum())
    local=np.max(err/np.maximum(1.,net.source))
    absolute=err.sum()/norm
    closure=abs(net.source.sum()-returns.sum())/norm
    lakes=fixed==2
    ledger=returns[lakes].sum()
    np.testing.assert_allclose(ledger,receive-donate+net.source[lakes].sum(),atol=1.e-5,rtol=1.e-11)
    if (not np.isfinite(h+actual).all() or (h>net.bed).any() or (h<0.).any()
        or (h[fixed>0]!=net.bed[fixed>0]).any() or local>1.e-5 or absolute>1.e-8 or closure>1.e-8
        or np.any(returns[~lakes]<0.)):
        raise ArithmeticError(('groundwater',local,absolute,closure))
    info=dict(steps=steps,changes=changes,worst=local,absolute=absolute,closure=closure,
        total_m3yr=net.source.sum(),land_m3yr=returns[fixed==0].sum(),ocean_m3yr=returns[fixed==1].sum(),
        lake_source_m3yr=net.source[lakes].sum(),lake_in_m3yr=receive,lake_out_m3yr=donate,
        lake_return_m3yr=ledger)
    return NS(h=h,r=returns,info=info)

@njit(cache=True)
def surface(local,order,rec,sea,members,sill):
    # Gather the net contribution of every wet member before routing a sill.
    n=len(sill)
    ptr=np.zeros(len(local)+1,np.int32)
    ids=np.argsort(sill)
    for i in sill:ptr[i+1]+=1
    ptr=np.cumsum(ptr)
    a=np.zeros(n)
    q=local.copy()
    for i in order:
        k=members[i]
        if k>=0:
            a[k]+=q[i]
            q[i]=0.
        else:
            for x in range(ptr[i],ptr[i+1]):q[i]+=max(0.,a[ids[x]])
            if not sea[i]:q[rec[i]]+=q[i]
    return q,a

def measure(x,g,local):
    q,a=surface(local,x.order,x.rec,x.sea,g.members,g.sill)
    direct=np.bincount(g.part+1,weights=local,minlength=len(a)+1)
    spill=np.bincount(g.down+1,weights=np.maximum(a,0.),minlength=len(a)+1)
    expected=direct+spill
    np.testing.assert_allclose(a,expected[1:],atol=2.e-5,rtol=1.e-11)
    need=np.maximum(-a,0.)
    total=q[x.sea].sum()
    np.testing.assert_allclose([total,total],[expected[0],local.sum()+need.sum()],atol=2.e-5,rtol=1.e-11)
    if not np.isfinite(q).all() or np.any(q<0):raise ArithmeticError('signed channel')
    missed=a<0.
    info=dict(failed=missed.sum(),missing_m3yr=need.sum(),failed_cap_m3=g.cap[missed].sum(),
         failed_share=g.cap[missed].sum()/g.cap.sum(),marine_m3yr=total,main_m3s=q[g.main[-1]]/YEAR)
    return NS(info=info,q=q,net=a,need=need,direct=direct[1:],up=spill[1:])

def inputs(w,s):
    folder=w/'season'/str(s)
    raw=w/'primary'/str(s)/'stage6.npz'
    old=w/'supply'/f'{s}-new.npz'
    start=json.loads((folder/'start.json').read_text())
    if digest(folder/'network.npz')!=start['network'] or start['input']!=digest(raw):
        raise ValueError('water year inputs')
    with np.load(folder/'network.npz') as a:
        pools=NS(**{k:a[k] for k in 'members sill level lowest cap down main'.split()})
    obj=route.snapshot(w/'primary',s)
    with np.load(raw) as f:
        obj.f['gw']=f['f_gw']
        obj.mesh.fw=f['fw']
        for k in ('Qfast','rec','ord','len'):obj.last[k]=f['l_'+k]
        x=NS(mode=f['l_mode'],rec=f['l_rec'],order=f['l_ord'][::-1].copy(),sea=f['l_ocean']>0)
        np.testing.assert_array_equal(pools.members>=0,~x.sea&(f['l_w']>f['f_bed']+f['l_H']))
    net,_=aq.network(obj)
    terms,_=route.replay(obj,net.source)
    net.source=terms['slow']
    net.drain=np.where(x.sea,1,np.where(x.mode==2,2,0)).astype('u1')
    net.bed=np.where(x.sea,0.,np.where(x.mode==2,obj.last['w'],obj.f['bed']))
    if ((net.drain==2)&(pools.members<0)).any():raise ValueError('unmapped lake')
    with np.load(old) as a:
        if str(a['input_sha256'])!=start['input']:raise ValueError('unmatched annual input')
        x.fast,x.returns,x.depth,x.q=[a[k] for k in ('fast','returns','depth','Q')]
        np.testing.assert_array_equal(x.fast,terms['fast'])
    pools.part=partitions(x.order,x.rec,pools.members)
    np.testing.assert_array_equal(pools.down,pools.part[pools.sill])
    return x,pools,net,dict(seed=s,input=start['input'],network=start['network'],supply=digest(old),
        code=digest(Path(__file__)),solver=digest(Path(aq.__file__)))

def run(w,s,out):
    x,g,net,result=inputs(w,s)
    face=aq._faces(net.p,net.nb,net.geometry,net.saturated)
    if not aq._check_pairs(net.p,net.nb,net.geometry,face):raise ValueError('asymmetry')
    original=solve(net,face,x.depth,False)
    delta=abs(original.h-(net.bed-x.depth))
    np.testing.assert_allclose(original.h,net.bed-x.depth,atol=1.e-8,rtol=1.e-12)
    np.testing.assert_allclose(original.r,x.returns,atol=1.e-5,rtol=1.e-11)
    old=measure(x,g,x.fast+original.r)
    dry=g.members<0
    np.testing.assert_allclose(old.q[dry],x.q[dry],atol=2.e-5,rtol=1.e-11)
    if old.need.sum()>0:raise ArithmeticError('negative baseline')
    print(s,'matched',original.info,flush=True)
    full=solve(net,face,x.depth,True)
    new=measure(x,g,x.fast+full.r)
    # Independent integrated check using the gross precipitation less all prior losses.
    budget=x.fast.sum()+net.source.sum()
    if abs(new.q[x.sea].sum()-new.need.sum()-budget)>1.e-8*budget:
        raise ArithmeticError('unexplained source')
    flowing=dry&~x.sea&(x.mode==0)&(x.q>=.03*YEAR)
    changed=abs(new.q-x.q)>.1*x.q
    wet=(g.members>=0)
    pool=np.bincount(g.members[wet],weights=full.r[wet],minlength=len(g.cap))
    result.update(pools=len(g.cap),capacity_m3=g.cap.sum(),shallow=(wet&(x.mode!=2)).sum(),
        max_control_head_m=delta.max(),control=original.info,control_flow=old.info,
        fixed=full.info,flow=new.info,channels=flowing.sum(),changed=(changed&flowing).sum(),
        largest=int(g.cap.argmax()),deepest=int((g.level-g.lowest).argmax()),
        net_m3yr=new.net,control_m3yr=old.net,pool_groundwater_m3yr=pool,
        direct_m3yr=new.direct,upstream_m3yr=new.up)
    out.parent.mkdir(exist_ok=True,parents=True)
    write(out,result)
    print(s,new.info,'channels',result['changed'],result['channels'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
