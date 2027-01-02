"""Paired S2 versus S1 under the frozen weather sequence. No site edits."""
import argparse,time,json
from pathlib import Path
import numpy as np
import implicit
import model,weather,refine,run

def setup(release,supply,source,seed):
    r=source/str(seed)
    cfg=json.loads((r/'plan.json').read_text())
    if cfg['steps']!=1 or cfg['dry'] or cfg['mobility']!=1. or cfg['instant'] or cfg['reverse']:raise ValueError('non-primary')
    for f,h in cfg['code'].items():
        if model.sha(Path(model.__file__).parent/f)!=h:raise ValueError(f)
    series=weather.weather(cfg['years'],cfg['weather'])
    m=model.terrain(release/str(seed)/'stage6.npz',supply/f'{seed}-new.npz',seed)
    if cfg['input_sha256']!=m.info['input_sha256']:raise ValueError('history')
    with np.load(r/'sites.npz') as z:
        np.testing.assert_array_equal(z['ids'],m.obs)
        np.testing.assert_array_equal(z['met'],series)
    return m,series

def experiment(release,supply,source,out,seed,windows=None):
    out.mkdir(parents=True,exist_ok=True)
    t=time.monotonic()
    m,series=setup(release,supply,source,seed)
    net=implicit.Network(m)
    r=source/str(seed)
    weights=m.length[m.obs]*(m.mode[m.obs]==0)
    work=model.scratch(m)
    print(seed,'ready',len(m.obs),round(time.monotonic()-t,3),flush=True)
    def simulate(x,left,right,label,*,original=False,keep=True,**kw):
        Q=[];T=[]
        err=np.zeros(6)
        net.stats=[]
        tic=time.monotonic()
        for d in range(left,right):
            if original:q,v=model.advance(m,x,work,series[d],d,**kw)
            else:q,v=implicit.step(m,net,x,work,series[d],d,**kw)
            if np.min(q)<0. or not np.isfinite(q).all():raise ValueError('negative')
            err=np.maximum(err,abs(model.verify(v)))
            if keep:
                Q.append(q[m.obs]);T.append(v)
            if not original and (d==left or (d-left)%10==0):
                print(seed,label,d,net.stats[-1],round(time.monotonic()-tic,2),flush=True)
        stats=dict(max_ledger=err.tolist(),seconds=time.monotonic()-tic)
        if net.stats:stats.update(iteration=np.max(net.stats,axis=0).tolist(),attempts=int(np.sum(np.asarray(net.stats)[:,0])))
        print('done',label,left,right,round(stats['seconds'],2),flush=True)
        return (np.array(Q),np.array(T)),stats
    for key,l,h in refine.windows(series):
        if windows and key not in windows:continue
        x=model.start(m);yr=l//365
        run.restore(r/f'state-{yr-1}.npz',x)
        simulate(x,365*yr,l,'warmup',original=True,keep=False)
        orig,u=simulate(refine.copy(x),l,h,'S1',original=True)
        v=np.stack([np.load(r/f'q-{d//365}.npy',mmap_mode='r')[d%365] for d in range(l,h)])
        np.testing.assert_array_equal(orig[0].astype(np.float32),v)
        rec=dict(seed=seed,window=key,days=[l,h],start=m.info['input_sha256'],
                 driver=model.sha(Path(__file__)),solver=model.sha(Path(implicit.__file__)),
                 gauges=len(m.obs),ordinary_km=weights.sum()*.001,verified_S1=int(v.size),stats={'S1':u})
        filename=out/f'{seed}-{key}.json'
        runs={'S1':orig}
        for name,n,rev in [('1',1,False),('reverse',1,True),('2',2,False),('4',4,False)]:
            a,u=simulate(refine.copy(x),l,h,name,substeps=n,reverse=rev)
            runs[name]=a;rec['stats'][name]=u
            for other in (['S1'] if name=='1' else ['2','1','S1'] if name=='4' else ['1']):
                field=other+'_vs_'+name
                rec[field]=refine.comparison(runs[other],a,weights)
                print(seed,key,field,rec[field]['ratio'],flush=True)
            if name=='reverse':
                rec['reversal_ok']=bool(rec[field]['ratio']<=1.e-7)
            if name=='4':
                rec['shrinks']=bool(rec['2_vs_4']['ratio']<rec['1_vs_2']['ratio'])
            run.emit(filename,rec)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('release','supply','source','out'):p.add_argument(x,type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('--windows',nargs='+',choices=['dry','storm','week'])
    experiment(**vars(p.parse_args()))
