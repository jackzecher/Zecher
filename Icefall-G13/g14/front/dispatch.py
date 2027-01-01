"""Frozen terrain and simultaneous work observers. No route enters the update."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import resource
import shutil
import time
from build import *
import field
import measure
from energy import I

INPUT=field.INPUT
TIMES=field.TIMES


def provenance(app,evidence):
    ref=read(BASE/'evidence/matrix.json')
    checks=read(evidence/'controls.json')
    geom=read(evidence/'geometric.json')
    assert app.build==geom['build']==checks['build']
    for info in [checks,geom]:
        for k,v in info['sources'].items():
            assert signature(HERE/k)==v
    for k,v in checks['base'].items():
        assert signature(BASE/k)==v
    assert max(geom['maxima'].values())<=1.e-10
    cases=field.scenarios()['cases']
    for c,d in zip(cases,ref['cases'],strict=True):
        assert all(c[k]==d[k] for k in c)
    records=('controls.json','geometric.json','triangles.csv','pieces.csv.gz','closed.csv',
             'sheet.csv.gz','dam.csv.gz','gate.csv.gz','shore-static.csv','shore-first.csv.gz','shore-gate.csv.gz')
    for v in rows(evidence/'closed.csv'):
        assert v['status']=='integrated' and float(v['CrossStep'])==0.
        if int(v['rest']):
            assert float(v['change'])<1.e-12
    history={k:signature(BASE/k) for k in ['evidence/matrix.json','evidence/manifest.json',
                                           'field.py','../transport/patches.py','../valley/water.py']}
    return dict(build=app.build,origin=history,base=checks['base'],
                sources={**checks['sources'],**geom['sources'],
                         **{k:signature(HERE/k) for k in ['dispatch.py','METHOD.md','TRIALS.md']}},
                controls={k:signature(evidence/k) for k in records},floor=checks['floor'],
                all_still_impulse=checks['all_still_impulse'],times=TIMES,cases=ref['cases'])


def step_records(m,c,r,s,dist):
    top=np.sqrt(6.*G*(m.head-m.x[:,2].min()))
    steps=[]
    contacts=[]
    for threshold,column in ((0.,I.PositiveNode),(.001,I.FirstMm)):
        active=np.flatnonzero(s[:,column]>=0.)
        row=dict(key=c['key'],threshold=threshold,reach=int(len(active)>0),source_bound=top)
        contacts.append(row)
        if len(active):
            ix=active[0]
            vertex=int(s[ix,column])
            at=s[ix,I.At]
            h=s[ix,column+1]
            row.update(step=ix+1,vertex=vertex,time=at,distance=dist[vertex],speed=dist[vertex]/at,
                       envelope=s[ix,I.SpeedReach],early=int(dist[vertex]>s[ix,I.SpeedReach]),
                       depth=str(h),log_depth=np.log10(h))
    lo=0
    for j,at in enumerate(TIMES):
        b=r.budgets[j]
        hi=lo+int(b['Steps'])
        a=s[lo:hi]
        lo=hi
        np.testing.assert_allclose(a[-1,I.At],at,atol=1.e-14)
        np.testing.assert_allclose(a[-1,I.NewArea],b['FinalWet'],atol=1.e-12)
        t=a.sum(0)
        positive=a[:,I.Measured]>0.
        up=a[positive].sum(0)
        np.testing.assert_allclose(t[I.Measured],b['EnergyDefect'],rtol=1.e-12,atol=1.e-12)
        np.testing.assert_allclose(up[I.Measured],b['PositiveDefect'],rtol=1.e-12,atol=1.e-12)
        q=dict(key=c['key'],at=at,count=len(a),rises=positive.sum(),
               max_residual=abs(a[:,I.Closure]).max(),abs_residual=abs(a[:,I.Closure]).sum(),
               first_wet_increase=int((positive&(a[:,I.NewCells]>0)).sum()))
        for name,vector in [('',t),('positive_',up)]:
            q.update({name+k:vector[i] for i,k in enumerate(energy.fields)
                      if I.Measured<=i<=I.PriorVolume})
        high=a[:,I.Measured].argmax()
        q.update({'peak_'+k:float(v) for k,v in zip(energy.fields,a[high],strict=True)})
        steps.append(q)
    return steps,contacts


def execute(c,m,app,work,info):
    key=c['key']
    dist=energy.locations(m)
    trace=np.zeros((100000,len(energy.fields)),REAL)
    if app.lib.observe(trace.ctypes.data,dist.ctypes.data)!=len(energy.fields):
        raise ArithmeticError('observer layout')
    start=time.monotonic()
    try:
        r=app.run(m,TIMES,dt=c['dt'],fraction=c['fraction'],n=.043,
                  rate=c['rate'],head=m.head,stop=120.,limit=100000)
    except ArithmeticError as failure:
        elapsed=time.monotonic()-start
        count=int(np.count_nonzero(trace[:,I.Step]))
        failed=dict(key=key,status='unresolved',reason=str(failure),completed_steps=count)
        if count:
            previous=trace[count-1]
            failed.update(last={name:previous[getattr(I,name)] for name in
                          ('At','Duration','Fastest','Deepest','Measured','NewArea','Closure')},
                          largest_defect=trace[:count,I.Measured].max(),
                          largest_speed=trace[:count,I.Fastest].max(),
                          minimum_dt=trace[:count,I.Duration].min(),
                          work=hashlib.sha256(field.pack(trace[:count])).hexdigest())
        return failed,elapsed
    finally:
        app.lib.observe(None,None)
    elapsed=time.monotonic()-start
    record=dict(key=key,status='integrated',snapshot=field.archive(work/(key+'.npz'),r))
    trace=trace[:int(r.book[:,B.Steps].sum())]
    record.update(work=hashlib.sha256(field.pack(trace)).hexdigest())
    try:
        if not np.isfinite(trace).all() or not np.all(np.diff(trace[:,I.At])>0.):
            raise ArithmeticError('invalid step log')
        steps,contacts=step_records(m,c,r,trace,dist)
        metrics=measure.combined(r,info['floor'])
        for k in ['Steps','Admitted','Exported','ClosedBefore','ClosedAfter','Broken',
                  'PositiveDefect','vertex_failed','impulse_failed','physical_failed']:
            record[k]=metrics[k]
        out=work/(key+'.json')
        emit(out,dict(steps=steps,arrivals=contacts))
        record['observer']=signature(out)
    except (AssertionError,ArithmeticError) as failure:
        record.update(status='audit failed',reason=str(failure))
    return record,elapsed


def run(evidence,work,inputs,resume):
    app=Front(work)
    info=provenance(app,evidence)
    header=evidence/'matrix.json'
    progress=work/'runtime.json'
    records=[]
    elapsed=0.
    if (evidence/'manifest.json').exists():
        raise ValueError('preserve completed matrix in a fresh evidence root')
    if resume:
        previous=read(progress)
        assert read(header)==model.native(info) and signature(header)==previous['matrix']
        records=previous['records']
        elapsed=previous['elapsed']
    else:
        if header.exists() or progress.exists():
            raise ValueError('use a fresh directory or --resume')
        emit(header,info)
    for i,c in enumerate(info['cases']):
        if i<len(records):
            assert c['key']==records[i]['key']
            continue
        key=c['key']
        if not c['registered']:
            row=dict(key=key,status='missing',reason=c['reason'])
        elif elapsed>=6000. or shutil.disk_usage(work).free<450*2**20 or sum(
                p.stat().st_size for p in work.rglob('*') if p.is_file())>106*2**20:
            row=dict(key=key,status='budget',reason='time' if elapsed>=6000. else 'disk')
        else:
            m=field.terrain(c,inputs)
            assert m.head==c['cap'] and len(m.t)==c['triangles']
            row,spent=execute(c,m,app,work,info)
            elapsed+=spent
        records.append(row)
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        tmp=progress.with_suffix('.tmp')
        emit(tmp,dict(matrix=signature(header),records=records,elapsed=elapsed,peak_kib=peak))
        tmp.replace(progress)
        print(len(records),key,row['status'],row.get('reason',''),row.get('Steps',''),
              row.get('ClosedAfter',''),f'{elapsed:.1f}s',peak,flush=True)
    emit(evidence/'manifest.json',dict(matrix=signature(header),records=records))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=OUT)
    p.add_argument('--work',type=Path,default=WORK)
    p.add_argument('--inputs',type=Path,default=INPUT)
    p.add_argument('--resume',action='store_true')
    cfg=p.parse_args()
    run(cfg.evidence,cfg.work,cfg.inputs,cfg.resume)
