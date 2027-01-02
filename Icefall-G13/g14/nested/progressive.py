"""Independent C14 oracle. Advance all unfrozen shares in exact arithmetic."""
from fractions import Fraction as F
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import math
from panel import panel,record
from audit import evaluate,library


def cases():
    h = math.nextafter(1.,math.inf)
    return panel()+[
        record('simultaneous','supplement',[1,2,4,5],[4,4,8,2]),
        record('multiple_stops','supplement',[1,5,5,6,10,17],[10,2,8,5,6,3]),
        record('coincident','supplement',[1,h,h,2],[8.,2.**-52,3.*2.**-52,2.]),
        record('tiny_late','supplement',[0.,2.**-70],[1.,2.**-66]),
        record('large_early','supplement',[1.,3.,3.],[1.e20,10.,10.])]


def solve(c,d):
    """No ordered vertices, convex hull, pooling or prefix slopes are used."""
    active = {i for i,b in enumerate(d) if b}
    constraints = {h:{i for i,v in enumerate(c) if v<=h and d[i]>0} for h in set(c)}
    admitted = [F(0)]*len(c)
    slack = {h:F(h) for h in constraints}
    fraction = F(0)
    while active:
        pace = {h:sum(d[i] for i in ids & active) for h,ids in constraints.items()}
        advance = min([1-fraction]+[slack[h]/p for h,p in pace.items() if p])
        assert advance>=0.
        for i in active:
            admitted[i] += d[i]*advance
        fraction += advance
        frozen = active.copy() if fraction==1 else set()
        for h,ids in constraints.items():
            slack[h] -= pace[h]*advance
            assert slack[h]>=0.
            if not slack[h]:
                frozen.update(ids & active)
        assert frozen
        active -= frozen

    # Bound the attainable total directly from each ceiling and the demand
    # strictly outside it. A matching feasible allocation is a maximum.
    total = sum(d)
    upper = total
    certified = set()
    assert all(0<=v<=w for v,w in zip(admitted,d))
    for h,ids in constraints.items():
        upper = min(upper,h+total-sum(d[i] for i in ids))
        usage = sum(admitted[i] for i in ids)
        assert usage<=h and h-usage==slack[h]
        if usage==h and ids:
            # Raising a rationed share requires taking from an equal or
            # smaller share under at least one binding ceiling.
            ratios = {i:admitted[i]/d[i] for i in ids}
            largest = max(ratios.values())
            certified.update(i for i in ids if ratios[i]==largest)
    assert sum(admitted)==upper
    assert all(v==d[i] or i in certified for i,v in enumerate(admitted))
    return admitted,upper


def run(path,case=None):
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    rows = [r for r in cases() if case is None or case==r['name']]
    if not rows:
        raise ValueError('unknown case')
    result = evaluate(rows,call=library(path),detail=case is not None,solver=solve)
    return dict(library=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                long_double_bytes=ctypes.sizeof(ctypes.c_longdouble),**result)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--case',help='one named profile, include full observations')
    print(json.dumps(run(**vars(p.parse_args())),separators=(',',':'),allow_nan=False))

