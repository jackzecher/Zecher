"""Chronological C9 substeps with a stop and a local bracket at first loss of grade."""
from pathlib import Path
import argparse
import hashlib
import json
from math import fsum,expm1
import sys

ORACLE = Path(__file__).resolve().parents[1]/'column_oracle'
sys.path.insert(0,str(ORACLE))
from cases import frozen,digest
import native

LEVELS = (1,2,4,8,16,32,64)
BISECTIONS = 40
TOL = native.DEPTH_TOL


def panel():
    p = frozen()
    source = json.loads((ORACLE/'evidence'/'reference.json').read_text())
    assert digest(p)==source['panel_sha256']
    selected = [x for x in p if x['kind']=='pulse']
    assert len(selected)==24
    return selected


def drops(x,z):
    return [z[i]-z[j] for i,j in enumerate(x['receiver']) if j!=x['n']]


def volume_limit(gross):
    return 1.e-7+5.e-12*gross


def check(condition,message,tree,dt,bed,cover,answer):
    if not condition:
        record = dict(failure=message,tree=tree,dt=dt,start=bed,cover=cover,observation=answer)
        raise ArithmeticError(json.dumps(record,allow_nan=True))


def proposal(f,x,bed,cover,dt,stats):
    """A side-effect-free trial. The caller decides whether to accept its state."""
    inp = dict(x,initial=bed,cover=cover,dt=dt)
    out = native.invoke(f,inp)
    args = (x,dt,bed,cover,out)
    check(out['code']>=0 and out['finite'] and not out['book'][5],
          'iteration or finite-value failure',*args)
    n = x['n']
    h = out['bed']
    s = out['sed'][:n]
    ocean = out['out'][n]
    check(not (set(out['changed'])-native.WRITES) and h[n]==0. and out['sed'][n]==0.
          and not any(out['out'][:n]) and not any(out['floodlog']) and min(s)>=-TOL,
          'outlet, storage or immutable field',*args)
    stats['calls'] += 1
    stats['max_code'] = max(out['code'],stats['max_code'])
    # Use interval volumes throughout, including very short bisection probes.
    flux = [u*dt for u in x['supply']]+[0.]
    detached = []
    max_error = 0.
    for i,j in enumerate(x['receiver']):
        d = bed[i]-h[i]
        A = x['area'][i]
        q = x['q'][i]
        B = x['Kt']*q
        ks,kr = x['Ks'][i],x['Kr'][i]
        K = ks if d<=cover[i] else kr
        P = q**x['m']*(-expm1(-q/x['qc'][i]))/x['length'][i]
        cost = min(d,cover[i])/ks+max(d-cover[i],0.)/kr
        detached.append(A*d)
        flux[i] += detached[-1]
        flux[j] += flux[i]
        Rdt = fsum((cost,flux[i]/B,-dt*P*(h[i]-h[j])))
        normalized = Rdt/(1./K+A/B+dt*P)
        max_error = max(max_error,abs(min(flux[i]/A,normalized)),
                        abs(s[i]-max(0.,cover[i]-d)))
    mismatch = abs(fsum(detached+[dt*fsum(x['supply']),-ocean]))
    gross = fsum(map(abs,detached))+ocean+dt*fsum(x['supply'])
    check(max_error<TOL and ocean>=-volume_limit(gross)
          and max(mismatch,abs(flux[n]-ocean))<volume_limit(gross),
          'balance, cover, export sign or complementarity failure',*args)
    stats['max_step_error_m3'] = max(stats['max_step_error_m3'],mismatch)
    stats['max_defect_m'] = max(stats['max_defect_m'],max_error)
    signed = drops(x,h)
    # In every selected fixture the only ocean edge starts at index n-1.
    return h,s,ocean,signed,flux


def advance(f,x,duration,steps):
    assert x['receiver'][-1]==x['n'] and x['receiver'].count(x['n'])==1
    assert min(drops(x,x['initial']))>0.
    stats = dict(calls=0,max_code=0,max_step_error_m3=0.,max_defect_m=0.)
    bed,cover = x['initial'],x['cover']
    exported = []
    dt = duration/steps
    used = 0
    event = None
    for k in range(steps):
        full = proposal(f,x,bed,cover,dt,stats)
        if min(full[3])>0.:
            bed,cover = full[:2]
            exported.append(full[2])
            used += 1
            continue
        lo,hi = 0.,dt
        safe = (bed,cover,0.,drops(x,bed),None)
        crossed = full
        for _ in range(BISECTIONS):
            mid = .5*(lo+hi)
            trial = proposal(f,x,bed,cover,mid,stats)
            if min(trial[3])>0.:
                lo,safe = mid,trial
            else:
                hi,crossed = mid,trial
        assert min(safe[3])>0. and min(crossed[3])<=0.
        bed,cover = safe[:2]
        exported.append(safe[2])
        event = dict(proposed_edges=[i for i,v in enumerate(full[3]) if v<=0.],
                     below_80mm=[i for i,v in enumerate(full[3]) if v<-.08],
                     proposed_min_m=min(full[3]),proposed_export_m3=full[2],
                     barrier_edges=[i for i,v in enumerate(crossed[3]) if v<=0.],
                     upper_year=k*dt+hi,safe_min_m=min(safe[3]),
                     upper_min_m=min(crossed[3]))
        elapsed = k*dt+lo
        break
    else:
        elapsed = duration
    change = [a*(z-z0) for a,z,z0 in zip(x['area'],bed,x['initial'])]
    incoming = fsum(x['supply'])*elapsed
    out = fsum(exported)
    residual = fsum(change+[out,-incoming])
    gross = fsum(map(abs,change))+incoming+out
    assert abs(residual)<volume_limit(gross)
    return dict(steps=steps,whole_steps=used,safe_year=elapsed,
        source_m3=incoming,export_m3=out,bed_change_m3=fsum(change),
        balance_m3=residual,event=event,**stats)


def run(library):
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    compiled = hashlib.sha256(library.read_bytes()).hexdigest()
    approved = [json.loads((ORACLE/'evidence'/f'active{j}.json').read_text())['sha256']
                for j in (0,1)]
    if compiled not in approved:
        print('This library differs from both archived C9 builds.',file=sys.stderr)
    trees = panel()
    f = native.load(library)
    results = []
    for x in trees:
        series = [advance(f,x,x['dt'],n) for n in LEVELS]
        first = series[0]['event']
        short = min(x['dt'],2.*first['upper_year']) if first else x['dt']
        refined = [advance(f,x,short,n) for n in LEVELS] if short<x['dt'] else series
        results.append(dict(name=x['name'],receiver=x['receiver'],initial_drop_m=drops(
            x,x['initial']),water_m3yr=x['q'][:-1],supply_m3yr=x['supply'],
            duration_year=x['dt'],short_year=short,original=series,prefix=refined))
    return dict(library=library.name,sha256=compiled,pulse_sha256=digest(trees),
                bisections=BISECTIONS,results=results)


def save(library,directory):
    data = run(library)
    for horizon in ('original','prefix'):
        path = directory/f'{library.stem}-{horizon}.json'
        obj = dict(data,horizon=horizon,results=[{k:v for k,v in row.items()
            if k not in ('original','prefix') or k==horizon} for row in data['results']])
        raw = json.dumps(obj,separators=(',',':'),allow_nan=False)+'\n'
        print(path,len(raw),flush=True)
        with path.open('x') as stream:
            stream.write(raw)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('library',type=Path)
    p.add_argument('directory',type=Path,help='existing empty destination for this build')
    save(**vars(p.parse_args()))

