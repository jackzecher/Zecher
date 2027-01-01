"""Frozen field matrix. Inputs never depend on downstream observations."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace as NS
import hashlib
import resource
import shutil
import sys
import time
import numpy as np
from extended import Extended
from model import B,N,T,E,REAL,HERE,OTHER,INPUT,EVIDENCE,WORK,domain,read,emit,rows,signature
from measure import combined
VALLEY=HERE.parent/'valley'
sys.path.insert(1,str(VALLEY))
sys.path.insert(2,str(OTHER))
from water import connections,divide
from patches import tags

SOURCE=OTHER/'evidence'
DAYS=(54,268)
TIMES=(1.,10.,30.,120.,180.)
TYPES=('node','tri','edge','book')


def scenarios():
    names=('281115-inputs.json','321492-inputs.json','pond.json')
    items=[read(SOURCE/n) for n in names]
    ordinary=[dict(r,seed=x['seed']) for x in items[:2] for r in x['cases'] if r['radius']==60]
    windows=items[-1]['windows']
    a,b=[v for v in windows if v['upstream']==93178 and v['radius']==60]
    assert a['label']=='peakQ' and b['label']=='lowSlope' and dict(a,label=b['label'])==b
    ponds=[v for v in windows if v is not b]
    cases=[]
    for radius,division,dt,is_pond in [(60,2,50,True),(60,2,50,False),(60,2,25,True),
                                       (60,1,50,True),(60,1,25,True),(120,2,50,True),
                                       (60,4,50,True),(60,4,25,True)]:
        for day in reversed(DAYS):
            for item in ponds if is_pond else ordinary:
                if item['radius']!=radius:
                    continue
                raw=item['raw' if is_pond else 'inlet']
                seed=item['seed']
                label=item['label']
                registered=item.get('registered',True)
                role='pond' if is_pond else 'ordinary'
                stem=f'{seed}-{label}-r{radius}-day{day}-d{division}-{dt}'
                key=stem+'-'+role
                old=stem+'-pond' if is_pond else stem.replace('-r60','')+'-primary'
                q=dict(key=key,seed=seed,label=label,radius=radius,division=division,day=day,
                       dt=dt/1000.,fraction=8.*dt/1000.,role=role,mesh=item['mesh'],
                       registered=registered,old=old,reason=raw.get('reason',''))
                if registered:
                    rate=raw['daily_q'][DAYS.index(day)]
                    head=(raw['sill']+(rate/(1.6*raw['dual']))**(2./3.)
                          if is_pond else raw['head_ceiling'])
                    q.update(rate=rate,ceiling=head,upstream=raw['upstream'],vertex=raw['vertex'])
                cases.append(q)
    assert len(cases)==len(set(x['key'] for x in cases))==74
    assert sum(x['registered'] for x in cases)==70
    return dict(cases=cases,inputs={k:signature(SOURCE/k) for k in names},
                duplicate=dict(retain=a['label'],also=b['label'],upstream=a['upstream'],
                               radius=a['radius'],mesh=a['mesh']))


def terrain(case,inputs=INPUT):
    s=NS(**case)
    folder=inputs/('pond' if s.role=='pond' else 'conditioned')
    path=folder/f'{s.seed}-{s.label}-{s.radius}.npz'
    if signature(path)!=s.mesh:
        raise ValueError('archived mesh signature')
    with np.load(path,allow_pickle=False) as f:
        a=NS(**{n:f[n] for n in f.files})
    if not s.registered:
        return None
    cn=connections(a.t)
    outer=cn[cn[:,1]<0,2:4]
    source=outer[tags(a.x,outer,a.aperture)]
    assert len(source)==2 and np.unique(source).size==3
    point=np.intersect1d(source[0],source[1]).item()
    if a.ids[point]!=s.vertex:
        raise ValueError('wrong inlet vertex')
    near=outer[np.isin(outer,source.ravel()).any(1)]
    x,t=a.x,a.t
    for _ in range(s.division.bit_length()-1):
        x,t=divide(x,t)
    c=connections(t)[:,[2,3,0,1]]
    bc=(c[:,3]<0).astype('i4')
    boundary=bc>0
    bc[boundary]=np.where(tags(x,c[boundary,:2],a.aperture),3,1)
    m=domain(x,t,c,bc)
    m.adjacent=np.zeros(len(c),bool)
    m.adjacent[boundary]=tags(x,c[boundary,:2],a.x[near,:2])
    assert np.all(m.adjacent[bc==3]) and (bc==3).sum()==2*s.division
    assert m.adjacent.sum()==len(near)*s.division and len(m.t)==len(a.t)*s.division**2
    m.aperture=a.aperture
    m.parent=a
    m.head=s.ceiling-float(a.origin[2])
    return m


def validation(app,evidence=EVIDENCE):
    original=read(evidence/'controls.json')
    report=read(evidence/'extended'/'controls.json')
    assert report['build']==app.build and report['original']==original['build']
    sources={**original['sources'],**report['sources']}
    for name,digest in sources.items():
        if signature(HERE/name)!=digest:
            raise ArithmeticError('archived source drift '+name)
    files=('closed.csv','dam.csv.gz','gate.csv.gz','sheet.csv.gz','triangles.csv','controls.json')
    checks={str(p.relative_to(evidence)):signature(p) for f in files
            for p in [evidence/f,evidence/'extended'/f]}
    for f in files[:4]:
        modes=rows(evidence/'extended'/f)
        for v in modes:
            if v.get('status','integrated')!='integrated':
                raise ArithmeticError('control unresolved')
            for k in ['vertex_failed','impulse_failed','Broken','ClosedAfter','CrossStep']:
                if f=='closed.csv' and k in ['vertex_failed','impulse_failed']:
                    # The calibration table was measured without its own floor.
                    name=k.split('_')[0]
                    if float(v[name+'_max'])>report['floor'][name]:
                        raise ArithmeticError('calibration floor')
                    continue
                if k in v and float(v[k])!=0.:
                    raise ArithmeticError('control '+k)
            if f=='closed.csv' and v['rest']=='1' and float(v['change'])>1.e-10:
                raise ArithmeticError('still water')
    for name in ['METHOD.md','FIELD.md','field.py']:
        sources[name]=signature(HERE/name)
    sources['../valley/water.py']=signature(VALLEY/'water.py')
    sources['../transport/patches.py']=signature(OTHER/'patches.py')
    return dict(build=app.build,sources=sources,controls=checks,times=TIMES,
                floor=report['floor'],all_still_impulse=report['all_still_impulse'])


def pack(x):
    # Remove non-value padding from x87 extended precision, without rounding
    # the least positive states or their ledger entries to binary64 zero.
    if not (np.little_endian and np.finfo(REAL).nmant==63 and np.dtype(REAL).itemsize==16):
        raise ArithmeticError('x87 long double required')
    return x.view('u1').reshape((*x.shape,16))[...,:10].copy()


def unpack(x):
    out=np.zeros((*x.shape[:-1],16),'u1')
    out[...,:10]=x
    return out.view(REAL)[...,0]


def archive(path,r):
    arrays={k:pack(getattr(r,k)) for k in TYPES}
    digest=hashlib.sha256()
    for k,raw in arrays.items():
        if not np.array_equal(unpack(raw),getattr(r,k)):
            raise ArithmeticError('precision lost in archive')
        digest.update(raw)
    np.savez_compressed(path,**arrays)
    return digest.hexdigest()


def recover(row,work=WORK):
    digest=hashlib.sha256()
    with np.load(work/(row['key']+'.npz'),allow_pickle=False) as f:
        arrays={}
        for name in TYPES:
            raw=f[name]
            digest.update(raw)
            arrays[name]=unpack(raw)
    if digest.hexdigest()!=row['snapshot']:
        raise ValueError('altered trajectory')
    r=NS(**arrays,times=np.asarray(TIMES))
    r.budgets=[dict(zip(B.names,a,strict=True)) for a in r.book]
    return r


def execute(evidence,work,inputs):
    app=Extended(work)
    report=validation(app,evidence)
    data=scenarios()
    matrix=evidence/'matrix.json'
    if matrix.exists() or (evidence/'manifest.json').exists():
        raise ValueError('preserve experiment, use a fresh evidence root containing both control suites')
    # Verify the whole registered matrix before dispatch. Only terrain,
    # roughness, source and clocks reach the integrator.
    for c in data['cases']:
        m=terrain(c,inputs)
        if m is not None:
            c.update(cap=m.head,triangles=len(m.t),vertices=len(m.x))
    emit(matrix,dict(**report,**data))
    record=[]
    elapsed=0.
    for c in data['cases']:
        row=dict(key=c['key'])
        record.append(row)
        if not c['registered']:
            row.update(status='missing',reason=c['reason'])
        elif elapsed>=6000.:
            row.update(status='budget',reason='time limit')
        elif shutil.disk_usage(work).free<950*2**20:
            row.update(status='budget',reason='disk limit')
        else:
            m=terrain(c,inputs)
            start=time.monotonic()
            try:
                r=app.run(m,TIMES,dt=c['dt'],fraction=c['fraction'],n=.043,
                          rate=c['rate'],head=m.head,stop=120.,limit=100000)
            except ArithmeticError as exc:
                row.update(status='unresolved',reason=str(exc))
            else:
                row.update(status='integrated')
            elapsed+=time.monotonic()-start
            if row['status']=='integrated':
                row.update(snapshot=archive(work/(c['key']+'.npz'),r))
                try:
                    stats=combined(r,report['floor'])
                except (AssertionError,ArithmeticError) as exc:
                    row.update(status='audit failed',reason=str(exc))
                else:
                    row.update(steps=int(stats['Steps']),admitted=stats['Admitted'],
                               exported=stats['Exported'],positive=stats['PositiveDefect'],
                               missing=stats['ClosedAfter'],vertex_failed=stats['vertex_failed'],
                               physical_failed=stats['physical_failed'])
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        emit(work/'runtime.json',dict(elapsed=elapsed,peak_kib=peak,records=record))
        print(len(record),f'{elapsed:.1f}s',peak,row,flush=True)
    emit(evidence/'manifest.json',dict(matrix=signature(matrix),records=record))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=INPUT)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    execute(opts.evidence,opts.work,opts.inputs)
