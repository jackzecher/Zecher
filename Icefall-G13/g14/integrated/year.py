"""Daily full-island weather, aquifer and reservoir discharge on a frozen final bed."""
from pathlib import Path
import sys,json,time,argparse
from types import SimpleNamespace as NS
import numpy as np
from numba import njit
from audit import HOME,SEEDS,write,digest
import pool
sys.path.insert(0,str(HOME/'g14/transient'))
import implicit,model,weather

@njit(cache=True)
def independently(x1,fixed,g,u,v,decay,ci,cap,basin,n):
    # Recover cross-boundary groundwater from final accepted heads only.
    # The solver assembles fluxes at the preceding projected Newton iterate.
    give=np.zeros(n)
    take=np.zeros(n)
    for k in range(len(u)):
        a,b=u[k],v[k]
        if basin[a]==basin[b]:continue
        dh=cap[a]-cap[b]+x1[a]*ci[a]-x1[b]*ci[b]
        if dh<0.:a,b,dh=b,a,-dh
        if fixed[a]:continue
        mass=g[k]*dh*np.exp(x1[a]*ci[a]/decay[a])/365.
        give[basin[a]]+=mass
        take[basin[b]]+=mass
    return give,take

def groups(m):
    terminal,basin=np.unique(m.mouth,return_inverse=True)
    if not np.all(m.sea[terminal]) or not np.array_equal(m.mouth,m.mouth[m.rec]):
        raise ValueError('inconsistent basin')
    if not np.array_equal(terminal,np.flatnonzero(m.sea)):
        raise ValueError('marine terminals')
    face=m.mouth[m.i]!=m.mouth[m.j]
    return NS(terminal=terminal,basin=basin.astype('i4'),i=m.i[face],j=m.j[face],g=m.g[face])

def independent(m,g,b,before,x,y,grouped,today,d):
    # Audit each compartment at its own first marine receptor.
    snow,ice,plant,gw=before
    n=len(b.terminal)
    def agg(a):return np.bincount(b.basin,weights=a,minlength=n)
    def perpool(a):return np.bincount(b.basin[g.sill],weights=a,minlength=n)
    rain=m.rain[int(today[1])]*today[2]
    liquid=rain+(snow-x.snow)+(ice-x.ice)
    # Reconstruct potential loss from moisture after infiltration, before ET.
    available=m.area*(plant+liquid)-y.quick-y.slow
    capacity=m.area*m.fc
    fraction=np.minimum(1.,np.divide(available,.7*capacity,out=np.zeros_like(capacity),where=capacity>0.))
    et=np.minimum(available,model.WEIGHT[d%365]*m.pet*m.area*fraction)
    et[capacity<=0.]=0.
    if np.min(et)<-1.e-8:raise ArithmeticError('negative ET')
    give,take=independently(x.water,m.fixed,b.g,b.i,b.j,m.decay,m.ci,m.cap,b.basin,n)
    quick=agg(y.quick)
    recharge=agg(y.slow)
    returns=agg(y.returns)
    ds=agg(m.area*((x.snow-snow)+(x.ice-ice)+(x.plant-plant)))
    da=agg(x.water-gw)
    dp=perpool(grouped.change)
    p=agg(rain*m.area)
    out=grouped.q[b.terminal]
    e=agg(et)
    open_water=perpool(grouped.evap)
    ins=np.array([p,recharge+take,quick+returns,p+take])
    outs=np.array([e+quick+recharge,returns+give,out+open_water,e+give+out+open_water])
    stores=np.array([ds,da,dp,ds+da+dp])
    residual=abs(ins-outs-stores)
    scale=np.maximum(np.maximum(ins,outs),abs(stores))
    worst=np.argmax(residual,axis=1)
    ix=np.arange(4)
    excess=(residual>.001*scale).sum(axis=1)
    error=residual[ix,worst]
    if np.max(error)>2.e-5 or not np.isfinite(residual).all():
        raise ArithmeticError(('daily local residual m3',error,b.terminal[worst]))
    return np.stack([error,b.terminal[worst],scale[ix,worst],excess],axis=1)

def stations(m,g,sites):
    # For every sea-terminating arm keep every node on its largest donor path
    # if it is the principal outlet. Include the complete sea margin abridged
    # only to terrestrial mouths. Reference supply is in cubic metres per year.
    outlets=np.flatnonzero(~m.sea&m.sea[m.rec])
    i=int(outlets[np.argmax(m.annual[outlets])])
    best=np.full(len(m.rec),-1,np.int32)
    land=np.flatnonzero(~m.sea)
    for u in land:
        j=m.rec[u]
        if best[j]<0 or m.annual[u]>m.annual[best[j]]:best[j]=u
    main=[]
    while i>=0:
        main.append(i)
        if len(main)>len(land):raise ValueError('cycle')
        i=int(best[i])
    prior=[]
    for k in ('area','stratified','worst','prior'):
        prior.extend(int(z['node']) for z in sites[k] if 'node' in z)
    up=np.flatnonzero((g.members[m.rec]>=0)&(g.members<0))
    whole=np.unique(np.r_[m.obs,outlets,main,prior,g.sill,up]).astype(np.int32)
    return whole, np.asarray(main[::-1],np.int32),outlets

def inputs(root,seed):
    s=str(seed)
    raw=root/'primary'/s/'stage6.npz'
    m=model.terrain(raw,root/'supply'/f'{s}-new.npz',seed)
    g=pool.build(m,raw)
    path=root/'audits'/s
    sites=path/'verified/sites.json' if (path/'verified/sites.json').exists() else path/'sites.json'
    item=json.loads(sites.read_text())
    if item['bed_sha256']!=json.loads(raw.with_suffix('.json').read_text())['bed_sha256']:raise ValueError('wrong sites')
    obs,main,outlets=stations(m,g,item)
    return m,g,obs,main,outlets

def store(path,**items):
    with path.open('xb') as stream:np.savez_compressed(stream,**items)

def day(m,g,x,y,net,b,wet,dry,today,d):
    before=tuple(getattr(x,k).copy() for k in ('snow','ice','plant','water'))
    q,ledger=implicit.step(m,net,x,y,today,d)
    err=model.verify(ledger)
    local=y.quick+y.returns
    a=pool.step(m,g,wet,local,model.WEIGHT[d%365])
    control=pool.step(m,g,dry,local,model.WEIGHT[d%365])
    for arm in (a,control):
        revised=ledger.copy()
        revised[15:18]=arm.change.sum(),arm.evap.sum(),arm.sea
        err=np.maximum(abs(err),abs(model.verify(revised)))
    local_check=independent(m,g,b,before,x,y,a,today,d)
    return q,ledger,a,control,err,local_check

def run(root,seed,label,steps):
    if not 1<=steps<=1095 or not label.isalnum():raise ValueError('clock')
    start=time.monotonic()
    folder=root/label/str(seed)
    folder.mkdir(parents=True,exist_ok=False)
    m,g,obs,main,outlets=inputs(root,seed)
    b=groups(m)
    forcing=weather.weather(5)
    net=implicit.Network(m)
    x=model.start(m)
    y=model.scratch(m)
    wet=g.cap.copy()
    dry=np.zeros_like(wet)
    with (folder/'network.npz').open('xb') as f:
        np.savez_compressed(f,obs=obs,main=main,outlets=outlets,annual=m.annual[obs]/31560000.,
            legacy=m.legacy[obs]/31560000.,mode=m.mode[obs],length=m.length[obs],
            rec=m.rec[obs],forcing=forcing,**{k:getattr(g,k) for k in
                 ('sill','exits','down','members','width','area','cap','level','lowest','old','pet','changed')})
    startdata=dict(seed=seed,input=m.info['input_sha256'],network=digest(folder/'network.npz'),
        days=steps,stations=len(obs),sills=len(g.cap),terminal_count=len(b.terminal),
        old_m3=float(m.volume.sum()),clipped_m3=float(g.cap.sum()),changed=len(g.changed),
        code={Path(p).name:digest(Path(p)) for p in
              (__file__,pool.__file__,implicit.__file__,model.__file__,weather.__file__,implicit.daily.__file__)})
    write(folder/'start.json',startdata)
    print(seed,steps,len(obs),len(g.cap),m.volume.sum(),g.cap.sum(),flush=True)
    samples=[]
    with (folder/'ledger.jsonl').open('x') as log:
        for d in range(steps):
            old,ledger,a,c,error,local=day(m,g,x,y,net,b,wet,dry,forcing[d],d)
            row=dict(day=d,original=ledger.tolist(),clipped=[a.change.sum(),a.evap.sum(),a.sea],
                     dry=[c.change.sum(),c.evap.sum(),c.sea],checks=error.tolist(),basin=local.tolist(),
                     pool=max(a.error,c.error),aquifer=net.stats[-1],mobile=wet.sum(),empty_start=dry.sum())
            print(json.dumps(row,allow_nan=False,separators=(',',':')),file=log,flush=True)
            if d>=730 or steps<=365:
                samples.append((d,a.q[obs]/86400.,old[obs],c.q[obs]/86400.,wet.copy(),dry.copy(),
                                a.inflow,a.out,a.evap,y.quick[obs].copy(),y.returns[obs].copy()))
            if (d+1)%30==0 or d+1==steps:
                print(seed,d+1,round(time.monotonic()-start,2),round(a.sea/86400.,4),float(error.max()),
                      float(local[:,0].max()),flush=True)
            if (d+1)%365==0 or d+1==steps:
                store(folder/f'day{d+1}.npz',**vars(x),wet=wet,dry=dry)
            if samples and ((d+1-730)%73==0 or d+1==steps):
                keys='days Q original dry wet_capacity dry_capacity arrival release evaporation fast returns'.split()
                store(folder/f'series{d+1}.npz',**{k:np.asarray(item) for k,item in zip(keys,zip(*samples))})
                samples=[]
    write(folder/'finished.json',dict(days=steps,ledger=digest(folder/'ledger.jsonl'),
           elapsed_s=time.monotonic()-start,files={p.name:digest(p) for p in sorted(folder.glob('*.npz'))}))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('root',type=Path)
    ap.add_argument('seed',type=int,choices=SEEDS)
    ap.add_argument('label')
    ap.add_argument('--steps',type=int,default=1095)
    run(**vars(ap.parse_args()))
