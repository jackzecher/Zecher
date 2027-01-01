"""Independent mechanical decomposition and kinematic contacts on frozen runs."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace as NS
import ctypes as ct
import hashlib
import resource
import time
import numpy as np
import model
from model import B,REAL,WORK,EVIDENCE,INPUT,HERE,signature,read,emit,table
from field import terrain,TIMES,pack,TYPES
from extended import fresh,code

inc=(HERE/'energy.inc').read_text()
fields=[k.strip() for k in inc.split('enum WorkFields {')[1].split('};')[0].split(',')][:-1]
I=NS(**{k:i for i,k in enumerate(fields)})


def build(work):
    folder=work/'energy'
    folder.mkdir(parents=True,exist_ok=True)
    for k in model.FILES:
        text=code(k)
        if k=='step.cpp':
            text=fresh(text,'namespace join {','namespace join {\n'+inc)
            text=fresh(text,'d.storage(true);','d.storage(true);\n        Observer inspector(d);')
            text=fresh(text,'d.trace(dt);','inspector.start(d,dt,input);\n                d.trace(dt);')
            end='d.time=dt>=R(remain)?limit:d.time+dt;'
            text=fresh(text,end,end+'\n                inspector.finish(d,obs,dt,defect,final.wet);')
        (folder/k).write_text(text)
    try:
        model.HERE=folder
        app=model.Model(work)
        app.lib.observe.argtypes=[ct.c_void_p,ct.c_void_p]
        return app
    finally:
        model.HERE=HERE


def locations(m):
    p=m.x[:,:2]
    distances=np.full(len(p),np.inf)
    for a,b in m.aperture:
        u=b-a
        fraction=np.maximum(0.,np.minimum(1.,((p-a)@u)/(u@u)))
        distances=np.minimum(distances,np.linalg.norm(p-a-fraction[:,None]*u,axis=1))
    outside=np.zeros(len(p),bool)
    outside[m.conn[m.boundary&~m.adjacent,:2]]=True
    assert np.all(distances[outside]>0.)
    distances[~outside]=-1.
    return np.ascontiguousarray(distances,'f8')


def replay(m,c,row,app):
    dist=locations(m)
    # One entry per permitted update. Spotting a drift cannot overrun it.
    trace=np.zeros((100000,len(fields)),REAL)
    if app.lib.observe(trace.ctypes.data,dist.ctypes.data)!=len(fields):
        raise ArithmeticError('observer layout')
    start=time.monotonic()
    try:
        r=app.run(m,TIMES,dt=c['dt'],fraction=c['fraction'],n=.043,
                  rate=c['rate'],head=m.head,stop=120.,limit=100000)
    finally:
        spent=time.monotonic()-start
        app.lib.observe(None,None)
    checksum=hashlib.sha256()
    for name in TYPES:
        checksum.update(pack(getattr(r,name)))
    digest=checksum.hexdigest()
    if digest!=row['snapshot']:
        raise ValueError('instrumented trajectory differs from archived snapshot')
    n=int(r.book[:,B.Steps].sum())
    trace=trace[:n]
    if not np.isfinite(trace).all() or not np.all(np.diff(trace[:,I.At])>0):
        raise ArithmeticError('invalid time log')
    return r,trace,dist,digest,spent


def measure(m,r,s,dist,key):
    aggregates=[]
    changes=[]
    arrivals=[]
    top=np.sqrt(6.*model.G*(m.head-m.x[:,2].min()))
    for threshold,column in [(0.,I.PositiveNode),(.001,I.FirstMm)]:
        active=np.flatnonzero(s[:,column]>=0.)
        item=dict(key=key,threshold=threshold,reach=int(len(active)>0),source_bound=top)
        arrivals.append(item)
        if len(active):
            ix=active[0]
            vertex=int(s[ix,column])
            at=s[ix,I.At]
            h=s[ix,column+1]
            item.update(step=ix+1,vertex=vertex,time=at,distance=dist[vertex],speed=dist[vertex]/at,
                        envelope=s[ix,I.SpeedReach],early=int(dist[vertex]>s[ix,I.SpeedReach]),
                        depth=str(h),log_depth=np.log10(h))
    for j,at in enumerate(TIMES):
        p=s[s[:,I.Period]==j]
        b=r.budgets[j]
        np.testing.assert_allclose(p[-1,I.At],at,atol=1.e-14)
        np.testing.assert_allclose(p[-1,I.NewArea],b['FinalWet'],atol=1.e-12)
        t=p.sum(0)
        np.testing.assert_allclose(t[I.Measured],b['EnergyDefect'],rtol=1.e-12,atol=1.e-12)
        high=p[:,I.Measured].argmax()
        power=np.maximum(0.,p[:,I.Measured]).sum()
        np.testing.assert_allclose(power,b['PositiveDefect'],rtol=1.e-12,atol=1.e-12)
        q=dict(key=key,at=at,count=len(p),rises=(p[:,I.Measured]>0.).sum(),positive=power,
               max_residual=abs(p[:,I.Closure]).max(),abs_residual=abs(p[:,I.Closure]).sum())
        q.update({name:t[i] for i,name in enumerate(fields) if I.Measured<=i<=I.PriorVolume})
        aggregates.append(q)
        for k in np.flatnonzero((p[:,I.Measured]>0.)|(np.arange(len(p))==high)):
            changes.append(dict(key=key,end=at,largest=int(k==high),**dict(zip(fields,p[k],strict=True))))
    return aggregates,changes,arrivals


def run(evidence,work,inputs):
    app=build(work)
    old=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    elapsed=read(work/'probe-time.json')['total_elapsed']
    trials=[]
    events=[]
    intervals=[]
    contacts=[]
    for c,row in zip(old['cases'],manifest['records'],strict=True):
        assert c['key']==row['key']
        if row['status']!='integrated':
            continue
        key=c['key']
        if elapsed>=6000.:
            trials.append(dict(key=key,status='budget'))
            continue
        m=terrain(c,inputs)
        r,s,dist,digest,spent=replay(m,c,row,app)
        elapsed+=spent
        trials.append(dict(key=key,status='matched',snapshot=digest))
        emit(work/'energy-time.json',dict(total_elapsed=elapsed,records=trials))
        agg,steps,arrivals=measure(m,r,s,dist,key)
        intervals.extend(agg)
        events.extend(steps)
        contacts.extend(arrivals)
        print(len(trials),key,round(elapsed,2),len(steps),
              float(abs(s[:,I.Closure]).max()),'peak KiB',
              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
    table(evidence/'energy.csv.gz',intervals)
    table(evidence/'arrivals.csv.gz',contacts)
    for j in range(0,len(events),450):
        table(evidence/f'energy-events-{j//450+1:02d}.csv.gz',events[j:j+450])
    emit(evidence/'energy.json',dict(original=old['build'],diagnostic=app.build,
        sources={k:signature(HERE/k) for k in ['energy.py','energy.inc','ENERGY.md']},
        manifest=signature(evidence/'manifest.json'),records=trials))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=INPUT)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    run(opts.evidence,opts.work,opts.inputs)
