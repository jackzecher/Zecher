"""Same-start hydraulic step comparisons selected from the forcing only."""
from pathlib import Path
import numpy as np
import json,time,argparse
from types import SimpleNamespace as NS
import model, weather, run

def windows(series):
    assert len(series)==1825
    p=series[730:,2]
    c=np.flatnonzero(np.diff(np.r_[False,p==0.,False])).reshape(-1,2)
    i,j=c[np.argmax(c[:,1]-c[:,0])]
    d=np.argmax(p)
    w=np.argmax(np.convolve(p,np.ones(7),'valid'))
    groups=[('dry',i-4,j+6),('storm',d-4,d+7),('week',w-4,w+13)]
    if not all(0<=a<b<=len(p) for _,a,b in groups):raise ValueError('window outside period')
    return [(k,int(a)+730,int(b)+730) for k,a,b in groups]

def comparison(a,b,weights):
    # Normalize against the second trajectory. Station sums repeatedly count
    # the same water at successive gates and are not a conservation measure.
    x,y=a[0],b[0]
    diff=abs(x-y)
    total=y.sum(axis=0)
    sums=diff.sum(axis=0)
    pct=lambda v:np.percentile(v,[0,50,90,95,99,100]).tolist()
    if not y.sum()>0:raise ValueError('empty reference')
    e1=a[1][:,17];e2=b[1][:,17]
    visibility={}
    for cut in (.008,.030):
        mask=(x>=cut)!=(y>=cut)
        km=mask@weights*.001
        visibility[str(cut)]=dict(discordant=int(mask.sum()),daily_km=pct(km),
                              unique_km=float(mask.any(axis=0)@weights*.001))
    return dict(n_values=int(y.size),ratio=float(diff.sum()/y.sum()),
          mean_abs_m3s=pct(sums/len(y)),max_abs_m3s=float(diff.max()),
          station_abs_over_sum=pct(sums[total>0]/total[total>0]),empty_RHS=int((total==0).sum()),
          discordant=visibility,sea_export_m3=[float(e1.sum()),float(e2.sum())],
          sea_abs_over_sum=float(abs(e1-e2).sum()/e2.sum()))

def copy(x):
    return NS(**{k:v.copy() for k,v in vars(x).items()})

def evaluate(release,supply,source,out,seed):
    r=source/str(seed)
    out.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((r/'plan.json').read_text())
    if cfg['steps']!=1 or cfg['dry'] or cfg['mobility']!=1. or cfg['instant'] or cfg['reverse']:raise ValueError('non-primary')
    for f,h in cfg['code'].items():
        if model.sha(Path(__file__).parent/f)!=h:raise ValueError(f)
    series=weather.weather(cfg['years'],cfg['weather'])
    m=model.terrain(release/str(seed)/'stage6.npz',supply/f'{seed}-new.npz',seed)
    if cfg['input_sha256']!=m.info['input_sha256']:raise ValueError('restarted a different seed')
    with np.load(r/'sites.npz') as z:
        np.testing.assert_array_equal(z['ids'],m.obs)
        np.testing.assert_array_equal(z['met'],series)
    targets=windows(series)
    weights=m.length[m.obs]*(m.mode[m.obs]==0)
    report=dict(seed=seed,sha=cfg['input_sha256'],gauges=len(m.obs),
                ordinary_km=weights.sum()*.001,windows={})
    work=model.scratch(m)
    def simulate(x,left,right,*,keep=True,**kw):
        Q=[];T=[]
        err=np.zeros(6)
        for d in range(left,right):
            q,t=model.advance(m,x,work,series[d],d,**kw)
            if np.min(q)<0. or not np.isfinite(q).all():raise ValueError('negative')
            err=np.maximum(err,abs(model.verify(t)))
            if keep:
                Q.append(q[m.obs]);T.append(t)
        return np.array(Q),np.array(T),err.tolist()
    x=model.start(m)
    for k,l,h in [('startup',0,30)]+targets:
        if l:
            yr=l//365
            run.restore(r/f'state-{yr-1}.npz',x)
            simulate(x,365*yr,l,keep=False)
        print(seed,k,l,h,flush=True)
        t=time.monotonic()
        base=simulate(copy(x),l,h)
        v=np.stack([np.load(r/f'q-{d//365}.npy',mmap_mode='r')[d%365] for d in range(l,h)])
        np.testing.assert_array_equal(base[0].astype(np.float32),v)
        record=dict(left=l,right=h,precip_mm=float(series[l:h,2].sum()*weather.MM.sum()),restart='float32 equal',
                    ledgers={'base':base[-1]})
        if not l:
            dry=simulate(model.start(m,dry=True),l,h)
            record['initial']=comparison(dry,base,weights)
            record['ledgers']['initial']=dry[-1]
        else:
            last=base
            for n in (2,4):
                fine=simulate(copy(x),l,h,substeps=n)
                record[str(n)]=comparison(last,fine,weights)
                record['ledgers'][str(n)]=fine[-1]
                last=fine
            record['1vs4']=comparison(base,last,weights)
            for variant in ['reverse','instant']:
                now=copy(x)
                chk=simulate(now,l,h,reverse=variant=='reverse',delay=variant!='instant')
                if variant=='instant':np.testing.assert_array_equal(now.pond,x.pond)
                record[variant]=comparison(chk,base,weights)
                record['ledgers'][variant]=chk[-1]
        report['windows'][k]=record
        run.emit(out/f'{seed}.json',report)
        print(seed,k,round(time.monotonic()-t,2),'done',flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('release','supply','source','out'):cli.add_argument(arg,type=Path)
    cli.add_argument('seed',type=int)
    evaluate(**vars(cli.parse_args()))
