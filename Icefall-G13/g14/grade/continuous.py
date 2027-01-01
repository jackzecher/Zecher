"""Continuous-rate first-grade reference on the 24 still-downhill pulse trees.

Only a smooth branch before the first event is needed here. Bounds below
test this assumption separately for every input. Failure is explicit.
"""
from decimal import Decimal as D,localcontext
from math import factorial
import json
from grade import panel,digest

ZERO,ONE = D(0),D(1)
TERMS = 24


def system(x):
    """Build v = a + M d for cumulative cut d and incision rate v."""
    n = x['n']
    r = x['receiver']
    h = list(map(D,x['initial']))
    cover = list(map(D,x['cover']))
    # Each affine row stores a constant and n coefficients of d.
    incoming = [[D(u)]+[ZERO]*n for u in x['supply']+[0.]]
    v = []
    flux = []
    rock = []
    for i,j in enumerate(r):
        q = D(x['q'][i])
        area = D(x['area'][i])
        B = D(x['Kt'])*q
        P = q.sqrt()*(ONE-(-q/D(x['qc'][i])).exp())/D(x['length'][i])
        drive = [-u/B for u in incoming[i]]
        drive[0] += P*(h[i]-h[j])
        drive[i+1] -= P
        if j<n:
            drive[j+1] += P
        bare_cut = cover[i]==0 and drive[0]>0
        K = D(x['Kr' if bare_cut else 'Ks'][i])
        gamma = ONE/K+area/B
        row = [c/gamma for c in drive]
        outgoing = [u+area*a for u,a in zip(incoming[i],row)]
        assert outgoing[0]>0.
        incoming[j] = [p+b for p,b in zip(incoming[j],outgoing)]
        v.append(row)
        flux.append(outgoing[0])
        if bare_cut:
            rock.append(i)
    return [row[0] for row in v],[row[1:] for row in v],flux,rock


def bounds(series,tail):
    return (series[0]+sum((min(ZERO,a) for a in series[1:]),ZERO)-tail,
            series[0]+sum((max(ZERO,a) for a in series[1:]),ZERO)+tail)


def integral(series,u,H):
    """Integral of the rate polynomial from t=0 to u H."""
    p = ZERO
    for k in range(len(series)-1,-1,-1):
        p = p*u+series[k]/(k+1)
    return p*u*H


def first(x,precision=64):
    with localcontext() as ctx:
        ctx.prec = precision
        return event(x)


def event(x):
    n = x['n']
    r = x['receiver']
    z = list(map(D,x['initial']))
    s = list(map(D,x['cover']))
    g0 = [z[i]-z[j] for i,j in enumerate(r)]
    v,M,load,rock = system(x)
    initial = v+[ZERO]
    estimate = min(g0[i]/(initial[i]-initial[j]) for i,j in enumerate(r)
                   if initial[i]>initial[j])
    H = estimate*D('1.05')
    assert ZERO<H<D(x['dt'])
    series = [v]
    for k in range(1,TERMS):
        series.append([H*sum((a*b for a,b in zip(row,series[-1])),ZERO)/k for row in M])
    rates = [list(c) for c in zip(*series)]+[[ZERO]*TERMS]
    scaled_norm = H*max(sum(map(abs,row)) for row in M)
    tail = max(map(abs,v))*scaled_norm.exp()*scaled_norm**TERMS/D(factorial(TERMS))
    # The analytical remainder bound excludes decimal roundoff. Carry a
    # separate cushion under both 64- and 84-digit working precision.
    guard = tail+D('1e-48')
    max_use = ZERO
    for i in range(n):
        low,high = bounds(rates[i],guard)
        if s[i]>0:
            fraction = H*max(ZERO,high)/s[i]
            max_use = max(max_use,fraction)
            assert fraction<ONE,(x['name'],i,'possible depletion')
        elif i not in r and x['supply'][i]==0.:
            # With no input the sign of v is the sign of the grade.
            assert i in rock
        elif i in rock:
            assert low>ZERO,(x['name'],i,'possible reburial')
        else:
            assert high<ZERO,(x['name'],i,'possible exposure')
    roots = []
    for i,j in enumerate(r):
        rate = [a-b for a,b in zip(rates[j],rates[i])]
        low,high = bounds(rate,2*guard)
        if g0[i]+min(ZERO,low)*H>ZERO:
            continue
        assert high<ZERO,(x['name'],i,'nonmonotone candidate')
        def drop(u):
            return g0[i]+integral(rate,u,H)
        error = H*2*guard+D('1e-46')
        if drop(ONE)>error:
            continue
        assert drop(ONE)<-error
        lo,hi = ZERO,ONE
        for _ in range(80):
            mid = (lo+hi)/2
            if drop(mid)>ZERO:
                lo = mid
            else:
                hi = mid
        assert drop(lo)>error and drop(hi)<-error
        roots.append((lo*H,hi*H,i,high))
    roots.sort()
    assert roots and (len(roots)==1 or roots[0][1]<roots[1][0])
    lo,hi,edge,upper = roots[0]
    assert r[edge]!=n
    t = (lo+hi)/2
    d = [integral(a,t/H,H) for a in rates]
    change = -sum((D(a)*v for a,v in zip(x['area'],d)),ZERO)
    source = t*sum(map(D,x['supply']))
    delivered = [t*D(u) for u in x['supply']]+[ZERO]
    for i,j in enumerate(r):
        delivered[i] += d[i]*D(x['area'][i])
        assert delivered[i]>=ZERO
        delivered[j] += delivered[i]
    closure = change+delivered[n]-source
    assert abs(closure)<D('1e-40')
    return dict(name=x['name'],barrier=edge,receiver=r[edge],
        initial_solid_m3yr=list(map(float,load)),initial_cut_myr=list(map(float,v)),
        bare_incising=rock,constant_velocity_year=float(estimate),
        tested_horizon_year=float(H),scaled_norm=float(scaled_norm),
        rate_tail_bound_myr=float(tail),max_cover_use_bound=float(max_use),
        grade_rate_upper_myr=float(upper),event_year=float(t),
        event_fraction=float(t/D(x['dt'])),bracket_width_year=float(hi-lo),
        source_m3=float(source),export_m3=float(delivered[n]),bed_change_m3=float(change),
        balance_m3=float(closure))


def run():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    trees = panel()
    rows = [first(x) for x in trees]
    for x,y in zip(trees,rows):
        more = first(x,84)
        for k in ('barrier','event_year','receiver','export_m3','initial_solid_m3yr'):
            assert more[k]==y[k]
    return dict(pulse_sha256=digest(trees),terms=TERMS,digits=[64,84],results=rows)


if __name__=='__main__':
    print(json.dumps(run(),indent=1,allow_nan=False))

