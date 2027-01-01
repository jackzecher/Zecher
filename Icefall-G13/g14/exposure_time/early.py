"""Closed-window tests of the G13 standard clock. No terrain model imports."""
import ast
import csv
from hashlib import sha256
from itertools import pairwise
import json
from math import isclose, isfinite
from pathlib import Path
import sys

from forcing import branch, integrate, sea

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FABRIC = ROOT/'g14/fabric/evidence'
SEEDS = (281115,321492)
LEVELS = tuple(range(-24,13))
RAMPS = tuple((z,r) for z in (-20,-10,-6,0,8) for r in (-.4,.4))
CONTROLS = (-60,-20,0,4)
FACTORS = (1,2,4)


def check(ok, name):
    if not ok:
        raise ValueError(name)


def verify_clock():
    ast_plan, = (x for x in ast.parse((ROOT/'run.py').read_bytes()).body if isinstance(x, ast.Assign)
                 and any(isinstance(t,ast.Name) and t.id=='PLAN' for t in x.targets))
    plan = ast.literal_eval(ast_plan.value)
    engine = sha256((ROOT/'engine/world.py').read_bytes()).hexdigest()
    clock = []
    t = int(plan[0][0][3])
    for i, stage in enumerate(plan,1):
        for pitch, end, dt, *_ in stage:
            while t < end:
                t1 = int(min(end,t+dt))
                check(t1 > t,'clock order')
                clock.append((i,t,t1))
                t = t1
    for s in SEEDS:
        p = json.loads((FABRIC/f'G13-{s}.json').read_bytes())
        check(p['clock']==json.loads(json.dumps(plan)) and p['engine_world_sha256']==engine,'input identity')
    check(len(clock)==865 and clock[0]==(1,-11000000,-10975000)
          and clock[331]==(1,-2725000,-2700000) and clock[-1]==(6,-400,0),'standard clock')
    return clock


def parts(a,b,n):
    return pairwise([a+(b-a)*(i/n) for i in range(n+1)])


def write(out,name,rows):
    def convert(v):
        if isinstance(v,float):
            check(isfinite(v),name)
            return f'{v:.12g}'
        return v
    with (out/(name+'.csv')).open('x',newline='') as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows({k:convert(v) for k,v in r.items()} for r in rows)


def approximation(a,b,b0,b1,E,n,override=None):
    y=h=miss=false=0.
    for u,v in parts(a,b,n):
        dt = v-u
        wet = sum(max(0.,min(q,v)-max(p,u)) for p,q in E.spans)
        stage = override if override is not None and v == b else sea(v)
        z = b0+(b1-b0)*((v-a)/(b-a))
        if stage>z:
            y += dt
            h += dt*(stage-z)
            false += dt-wet
        else:
            miss += wet
    check(abs((y-E.years)-(false-miss))<1e-6,'missed years')
    return dict(y=y,h=h,miss=miss,false=false)


def window(a,b,z,rate):
    d = (b-a)*rate*.0005
    E = integrate(a,b,z-d,z+d)
    row = dict(t0=a,t1=b,sea_end=sea(b),years=E.years,head=E.head_m_years,
               unsplit=E.unresolved_years,unsplit_head=E.unresolved_m_years)
    for n in FACTORS:
        r = approximation(a,b,z-d,z+d,E,n)
        row.update({k+str(n):v for k,v in r.items()})
    return row


def summarize(stage,z,rate,windows):
    years = windows[-1]['t1']-windows[0]['t0']
    def total(key):
        return sum(r[key] for r in windows)
    for n in FACTORS:
        k = str(n)
        def absolute(key,ref):
            return sum(abs(r[key+k]-r[ref]) for r in windows)
        def count(op):
            return sum(op(r) for r in windows)
        yield dict(stage=stage,z_mid=z,mm_per_y=rate,split=n,
                   t0=windows[0]['t0'],t1=windows[-1]['t1'],n=len(windows),dt=years,
                   years=total('years'),head=total('head'),sample_y=total('y'+k),sample_h=total('h'+k),
                   abs_y=absolute('y','years'),abs_h=absolute('h','head'),
                   missed_y=total('miss'+k),false_y=total('false'+k),
                   lost_windows=count(lambda r:r['years']>0 and r['y'+k]==0),
                   invented_windows=count(lambda r:r['years']==0 and r['y'+k]>0),
                   partial=count(lambda r:0<r['years']<r['t1']-r['t0']),
                   all_wet_false=count(lambda r:r['years']<r['t1']-r['t0'] and r['y'+k]==r['t1']-r['t0']),
                   unsplit=total('unsplit'),unsplit_head=total('unsplit_head'))


def jumps(clock):
    rows=[]
    for t in (-2700000,-900000,-140000):
        cutoff = next((s,a,b) for s,a,b in clock if a < t <= b)
        s,a,b = cutoff
        older = branch(t-.5).height(t)
        younger = branch(t+.5).height(t)
        # At all three transitions report endpoint ownership even when not sampled.
        for z in (-60,-20,0):
            E = integrate(a,b,z)
            base = approximation(a,b,z,z,E,1)
            left = approximation(a,b,z,z,E,1,older if b==t else None)
            rows.append(dict(t=t,older=older,younger=younger,chosen=sea(t),stage=s,
                             start=a,end=b,z=z,years=E.years,head=E.head_m_years,
                             sampled_y=base['y'],sampled_h=base['h'],older_y=left['y'],older_h=left['h']))
    return rows


def run(out):
    clock = verify_clock()
    out.mkdir(parents=True,exist_ok=True)
    write(out,'jumps',jumps(clock))
    summary=[]
    spans=[]
    for stage in range(1,7):
        grid = [(a,b) for s,a,b in clock if s==stage]
        trials = ([(z,0.) for z in LEVELS]+list(RAMPS) if stage==1
                  else [(z,0.) for z in CONTROLS])
        for z,rate in trials:
            windows = [window(a,b,z,rate) for a,b in grid]
            merged = list(summarize(stage,z,rate,windows))
            summary += merged
            if z==0 and not rate:
                if stage==1:
                    write(out,'windows',windows)
                a,b = grid[0][0],grid[-1][1]
                total = integrate(a,b,0.)
                check(isclose(total.years, merged[0]['years'],abs_tol=1e-5)
                      and isclose(total.head_m_years,merged[0]['head'],abs_tol=1e-4),
                      'stage partition')
                spans += [dict(stage=stage,start=u,end=v) for u,v in total.spans]
    write(out,'summary',summary)
    write(out,'events',spans)


if __name__ == '__main__':
    run(Path(sys.argv[1]))
