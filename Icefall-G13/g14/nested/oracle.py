"""Exact rational evaluation by independent set queries, no cumulative scan."""
from fractions import Fraction as F
from random import Random
import math

UNIT = 1<<1074


def units(v):
    """An integer counts units of 2⁻¹⁰⁷⁴ m³ for any finite input float."""
    n,d = v.as_integer_ratio()
    assert UNIT%d==0
    return n*(UNIT//d)


def physical(v):
    return float(F(v)/UNIT)


def solve(c,d):
    """Arguments are integer volumes. Return accepted rational volumes."""
    assert len(c)==len(d)>0
    total = sum(d)
    ratios = {}
    ceiling = total
    for h in set(c):
        eligible = sum(v for z,v in zip(c,d) if z<=h)
        if eligible>0:
            ratios[h] = F(h,eligible)
        ceiling = min(ceiling,h+total-eligible)
    rates = [min([F(1)]+[f for h,f in ratios.items() if h>=z]) for z in c]
    accepted = [v*f for v,f in zip(d,rates)]
    assert all(0<=a<=v for a,v in zip(accepted,d))
    assert sum(accepted)<=ceiling
    for h in set(c):
        used = sum((a for z,a in zip(c,accepted) if z<=h),F(0))
        assert used<=h
    previous = F(0)
    for h,f in sorted(set(zip(c,rates))):
        assert previous<=f
        previous = f
    # A separate increasing-level filling calculation verifies the upper bound.
    greedy = 0
    for h in sorted(set(c)):
        greedy = min(h,greedy+sum(v for z,v in zip(c,d) if z==h))
    assert greedy==ceiling
    return accepted,ceiling


def variants(row):
    """Maps index each variant's senders back to their original identity."""
    c,d = row['cap'],row['demand']
    n = len(c)
    natural = list(range(n))
    shuffled = natural.copy()
    Random(20270101+n).shuffle(shuffled)
    orders = [('base',natural),('reverse',natural[::-1]),('shuffle',shuffled),
              ('ascending',sorted(natural,key=d.__getitem__)),
              ('descending',sorted(natural,key=d.__getitem__,reverse=True))]
    seen = set()
    for label,order in orders:
        if tuple(order) in seen:
            continue
        seen.add(tuple(order))
        yield label,[c[i] for i in order],[d[i] for i in order],order,F(1)
    i = row['split']
    half = d[i]/2.
    if d[i] and half*2==d[i]:
        yield ('split',c[:i]+[c[i],c[i]]+c[i+1:],d[:i]+[half,half]+d[i+1:],
               natural[:i]+[i,i]+natural[i+1:],F(1))
    yield 'zero',c+[max(c)/2.],d+[0.],natural+[None],F(1)
    for k in (-20,20):
        try:
            w = [math.ldexp(v,k) for v in c+d]
        except OverflowError:
            continue
        if all(math.ldexp(a,-k)==b for a,b in zip(w,c+d)):
            yield 'scale'+str(k),w[:n],w[n:],natural,F(2)**k


def restore(values,order,factor,n):
    grouped = [F(0)]*n
    for y,i in zip(values,order):
        if i is not None:
            grouped[i] += y
        else:
            assert y==0
    return [v/factor for v in grouped]

