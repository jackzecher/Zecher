"""Independent continuous-rate check on T3. No imports from the discrete solver."""
import json
import math
from pathlib import Path
import sys
import numpy as np
from scipy.integrate import solve_ivp

GRADE = Path(__file__).resolve().parents[1]/'grade'
sys.path.insert(0,str(GRADE))
from grade import panel


def continuous(x,method,rtol,limit):
    n,r,A,dt = (x[k] for k in ('n','receiver','area','dt'))
    water,source = x['q'][:n],x['supply']
    for i,j in enumerate(r):
        if j<n:
            water[j] -= x['q'][i]
    wet = set()
    when = []
    y = np.array(x['initial'][:-1]+x['cover']+[0.,0.])
    t = 0.
    count = 0
    worst = 0.
    while t<dt:
        # Continuous branch for the 24 rising-sill fixtures only. If any
        # submerged branch later dries, reject instead of using this check.
        crest = list(range(n+1))
        for i in reversed(range(n)):
            if i in wet:
                crest[i] = crest[r[i]]

        def rhs(time,state):
            nonlocal count,worst
            count += 1
            z = list(state[:n])+[x['initial'][n]]
            cover = state[n:2*n]
            guess = [0.]*(n+1)
            for iteration in range(65):
                W,F = water[:]+[0.],source[:]+[0.]
                v = [0.]*(n+1)
                for i,j in enumerate(r):
                    if i in wet:
                        # Sink speed Ks/Kt. Solve the positive quadratic
                        # A c v² + (A + c qbase) v = F at this sill rate.
                        base = W[i]-A[i]*guess[crest[i]]
                        c = x['Kt']/x['Ks'][i]
                        b = A[i]+c*base
                        assert b>0
                        v[i] = 2.*F[i]/(b+math.sqrt(b*b+4.*A[i]*c*F[i]))
                        q = base+A[i]*v[i]
                    else:
                        q = W[i]
                        drop = z[i]-z[crest[j]]
                        # Continue the dry branch for event location only.
                        # Evaluate zero power past the prospective contact.
                        P = q**x['m']*(-math.expm1(-q/x['qc'][i]))/x['length'][i]
                        net = F[i]-x['Kt']*q*P*max(0.,drop)
                        k = x['Kr'][i] if net<0 and cover[i]<=0 else x['Ks'][i]
                        v[i] = net/(A[i]+x['Kt']*q/k)
                    assert q>0. and F[i]-A[i]*v[i]>-1.e-10
                    W[j] += q
                    F[j] += F[i]-A[i]*v[i]
                departure = max([abs(v[crest[i]]-guess[crest[i]]) for i in wet]+[0.])
                if departure<1.e-16:
                    worst = max(worst,departure)
                    break
                guess = v
            else:
                raise ArithmeticError('rate iteration')
            ds = [a if a>=0 or cover[i]>0 else 0. for i,a in enumerate(v[:-1])]
            return v[:-1]+ds+[F[n],W[n]-math.fsum(water)]

        def barrier(i):
            def root(time,state):
                return state[i]-state[crest[r[i]]]
            root.terminal = True
            root.direction = -1
            return root
        dry = [i for i in range(n) if i not in wet and r[i]!=n]
        segment = solve_ivp(rhs,(t,dt),y,events=[barrier(i) for i in dry] or None,
                            rtol=rtol,atol=rtol*1.e-4,max_step=dt/limit,method=method)
        assert segment.success
        for i in wet:
            if (segment.y[i]-segment.y[crest[i]]).max()>1.e-10:
                raise ArithmeticError(('requires re-emergence',x['name'],i))
        if segment.y[n:2*n].min()<-1.e-10:
            raise ArithmeticError(('requires cover event',x['name']))
        y = segment.y[:,-1]
        t = float(segment.t[-1])
        if t<dt:
            k, = [k for k,times in enumerate(segment.t_events) if len(times)]
            wet.add(dry[k])
            when.append(dict(edge=dry[k],year=t))
    storage = sum(A[i]*(y[crest[i]]-y[i]) for i in wet)
    rock = math.fsum(A[i]*(y[i]-x['initial'][i]) for i in range(n))
    return dict(name=x['name'],method=method,events=when,evaluations=count,
                rate_myr=worst,terminal_m=y[:n].tolist(),cover_m=y[n:2*n].tolist(),
                water_store_m3=float(storage),export_m3=float(y[-2]),
                solid_error_m3=float(rock+y[-2]-dt*math.fsum(source)),
                water_error_m3=float(storage+y[-1]))


if __name__=='__main__':
    for tree in panel():
        for args in [('RK45',1.e-9,16),('DOP853',1.e-11,64)]:
            try:
                answer = continuous(tree,*args)
            except (ArithmeticError,AssertionError,ValueError) as exc:
                answer = dict(name=tree['name'],method=args[0],failure=repr(exc))
            print(json.dumps(answer,separators=(',',':'),allow_nan=False),flush=True)
