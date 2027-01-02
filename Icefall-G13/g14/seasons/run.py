"""Weather-to-sea integration with restartable 1-year checkpoints."""
from pathlib import Path
import argparse,json,time
import numpy as np
from numba import njit
from model import sha,terrain,start,scratch,advance,verify,weather,KEYS

@njit(cache=True)
def links(q,rom,mode,sea,rec,len_m,donor,ks,volume):
    # Count all transfers, including ones not visible in the annual map.
    m=0.;orig=0.;flood=0.;off=0.;zero=0.;over=0.;maxstart=0.;wu=-1
    donor[:]=0
    for i in range(len(q)):
        if q[i]>=.008 and not sea[i] and mode[i]!=1:donor[rec[i]]+=1
    for i in range(len(q)):
        if sea[i] or mode[i]==1:continue
        a=rom[i]>=.008*31560000.
        if mode[i]==0:
            if q[i]>=.008:
                m+=len_m[i]
                if a:orig+=len_m[i]
                if q[i]>=.03:flood+=len_m[i]
            elif a:
                off+=len_m[i]
                if q[i]<1.e-12:zero+=len_m[i]
            if ks:
                volume[i]+=q[i]
        if q[i]>=.008 and donor[i]==0 and q[i]>maxstart:
            maxstart=q[i];wu=i
    return m,orig,flood,off,zero,maxstart,wu

def statefile(file,x):
    tmp=file.with_suffix('.tmp.npz')
    np.savez_compressed(tmp,**vars(x))
    tmp.replace(file)

def restore(path,x):
    with np.load(path) as f:
        for k,a in vars(x).items():
            if f[k].shape!=a.shape:raise ValueError('wrong storage')
            a[:]=f[k]

def emit(filename,object):
    tmp=filename.with_suffix('.tmp')
    tmp.write_text(json.dumps(object,allow_nan=False,indent=1)+'\n')
    tmp.replace(filename)

def run(a):
    dest=a.out/str(a.seed)
    dest.mkdir(parents=True,exist_ok=True)
    load=time.monotonic()
    m=terrain(a.release/str(a.seed)/'stage6.npz',a.supply/f'{a.seed}-new.npz',a.seed)
    x=start(m,dry=a.dry)
    y=scratch(m)
    plan={k:v for k,v in vars(a).items() if k not in ('out','release','supply')}
    plan.update(m.info)
    plan['code']={k:sha(Path(__file__).parent/k) for k in ('weather.py','daily.py','model.py','run.py')}
    plan['annual_day_count']=365
    plan['ledger_names']=KEYS
    config=dest/'plan.json'
    if config.exists() and json.loads(config.read_text())!=plan:
        raise ValueError('different settings at restart')
    emit(config,plan)
    print('prepared',m.info,time.monotonic()-load,flush=True)
    series=weather.weather(a.years,a.weather)
    np.savez_compressed(dest/'sites.npz',ids=m.obs,xy=m.xy[m.obs],bed=m.bed[m.obs],mode=m.mode[m.obs],
            rec=m.rec[m.obs],length=m.length[m.obs],area=m.area_in[m.obs],annual=m.annual[m.obs],
            legacy=m.legacy[m.obs],met=series)
    donor=np.zeros(len(m.area),np.int32)
    g=m.g*a.mobility
    for yr in range(a.years):
        state=dest/f'state-{yr}.npz'
        gauges=dest/f'year-{yr}.npz'
        if state.exists() and gauges.exists():
            restore(state,x)
            continue
        start_time=time.monotonic()
        # Sequential output, flush at year boundaries.
        flows=np.lib.format.open_memmap(dest/f'q-{yr}.npy','w+',dtype='<f4',shape=(365,len(m.obs)))
        sea=np.zeros(365)
        budgets=np.zeros((365,len(KEYS)))
        errors=np.zeros((365,6))
        stats=np.zeros((365,7))
        qsum=np.zeros_like(m.area)
        source=np.zeros((365,4))
        origin=m.first
        ice=m.upstream[m.mode[m.upstream]==1]
        captured=[]
        for day in range(365):
            d=yr*365+day
            q,z=advance(m,x,y,series[d],d,substeps=a.steps,reverse=a.reverse,
                        delay=not a.instant,conduct=g)
            errors[day]=verify(z)
            budgets[day]=z
            if not np.all(np.isfinite(q)) or q.min()<0:raise ValueError('discharge')
            sea[day]=q[m.sea].sum()
            if abs(sea[day]*86400.-z[17])>1.e-5:raise ValueError('ocean')
            stats[day]=links(q,m.annual,m.mode,m.sea,m.rec,m.length,donor,True,qsum)
            source[day]=q[origin],q[ice].sum(),q[m.upstream].sum(),q[origin]-q[m.upstream].sum()
            flows[day]=q[m.obs]
            if (day+1)%30==0 or day==364 or day==0:
                print(yr+1,day+1,'wall',round(time.monotonic()-start_time,2),'Q',round(sea[day],4),
                      'closure',float(abs(errors).max()),flush=True)
            if day in (90,182,274,364):
                # Expose the same physical sample at seasonal boundaries.
                captured.append(np.stack((x.snow,x.ice,-x.water*m.ci,x.plant)).astype('f4'))
        flows.flush()
        del flows
        tmp=gauges.with_suffix('.tmp.npz')
        np.savez_compressed(tmp,sea=sea,budgets=budgets,errors=errors,stats=stats,
                            qsum=qsum,source=source,quarters=np.array(captured))
        tmp.replace(gauges)
        statefile(state,x)
        print('saved',yr,sha(gauges),sha(state),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path)
    p.add_argument('supply',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('seed',type=int,choices=(321492,281115))
    p.add_argument('--years',type=int,default=5)
    p.add_argument('--steps',type=int,default=1)
    p.add_argument('--mobility',type=float,default=1.)
    p.add_argument('--weather',type=int,default=20270101)
    for k in ('instant','reverse','dry'):p.add_argument('--'+k,action='store_true')
    a=p.parse_args()
    if min(a.years,a.steps,a.mobility)<=0:p.error('invalid simulation')
    run(a)
