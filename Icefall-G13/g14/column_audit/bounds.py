"""Small limits of the C7 step. Manufactured lines, no mesh or captures."""
from counterexample import call, case, solve, residual
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np


def line(n):
    """Ordinary channels 0 to n−1 draining to a marine outlet at n."""
    x = case()
    N = n+1
    bed = 26.*(n-np.arange(N))
    q = np.minimum(n,np.arange(1,N+1))*8000.
    x.update(rec=np.minimum(np.arange(1,N+1),n).astype('i4'),length=np.full(N,120.),
        ord=np.arange(N-1,-1,-1,dtype='i4'),area=np.full(N,18000.),
        ocean=np.array([0]*n+[1],'u1'),mode=np.zeros(N,'u1'),
        w=bed.copy(),q=q,Kr=np.full(N,2.e-7),Ks=np.full(N,9.6e-6),qc=np.full(N,20000.),
        gl=np.zeros(N),extra=np.zeros(N),bed=bed,
        sed=np.zeros(N),out=np.zeros(N),p=np.zeros(N+1,'i4'),
        fast=np.zeros(N),hist=np.zeros(N),age=np.zeros(N),freq=np.zeros(N))
    return x


def stats(x,w):
    change = (w['bed']-x['bed'])@x['area']
    err = change+w['out'].sum()-x['extra'].sum()*x['dt']
    assert np.isfinite(err) and abs(err)<1.e-7 and w['floodlog'][0]==0.
    return dict(pass_return=w['passes'],changes=int(w['book'][5]),
        volume_error_m3=float(err),clipped_m3=float(w['book'][4]),
        adverse_q_fraction=float(w['book'][6]),min_sed_m=float(w['sed'].min()),
        ocean_out_m3=float(w['out'].sum()))


def cascade(n=12):
    """Spread one genuine forward switch to each successive pass."""
    x = line(n)
    s = x['sed'][:-1]
    for k in range(n):
        d = solve(x,np.arange(n)<k)
        if k:
            s[k] = prev[k]+.03*(d[k]-prev[k])
        prev = d
    return x


def limit(file):
    x = cascade()
    s = x['sed'][:-1]
    n = len(s)
    rock = np.zeros(n,bool)
    margin = []
    for k in range(n+1):
        d = solve(x,rock)
        forward = (~rock)&(d>s*(1.+1.e-12)+1.e-12)
        assert not (rock&(d<s)).any()
        assert np.array_equal(forward,np.arange(n)==k)
        if k<n:
            margin.append(float(d[k]-s[k]))
        rock |= forward
    err = residual(x,d)
    assert rock.all() and err['max_local_depth_error_m']<1.e-11
    w = call(file,x)
    observed = x['bed'][:-1]-w['bed'][:-1]
    return dict(**stats(x,w),cover_m=s.tolist(),switch_excess_m=margin,
        exact_pass_index=n,minimum_rock_cut_m=float((d-s).min()),
        max_difference_oracle_m=float(abs(observed-d).max()),
        observed_local_error_m=residual(x,observed)['max_local_depth_error_m'])


def deposition(file):
    """Compare the inherited linear law for negative d to a zero-cost limit."""
    x = line(1)
    x['bed'][0] = x['w'][0] = .4
    x['q'][:] = 2.e5
    x['qc'][:] = 1.e6
    x['extra'][0] = 2.
    x['sed'][0] = .32
    w = call(file,x)
    q = x['q'][0]
    P = q**x['m']*(-np.expm1(-q/x['qc'][0]))/x['length'][0]
    B = x['Kt']*q
    T = x['dt']
    A = x['area'][0]
    U = x['extra'][0]
    drop = x['bed'][0]-x['bed'][1]
    rhs = P*drop-U/B
    d = rhs/(P+(A/B+1./x['Ks'][0])/T)
    free = rhs/(P+(A/B)/T)
    cap = B*P*(drop-d)
    outgoing = w['out'][1]/T
    assert free<d<0. and abs(w['bed'][0]-x['bed'][0]+d)<1.e-11
    assert abs(outgoing-U-A*d/T)<1.e-11
    assert abs(U+A*free/T-B*P*(drop-free))<1.e-11
    return dict(**stats(x,w),input_m3yr=float(U),deposit_m=float(-d),
        outgoing_m3yr=float(outgoing),zero_erosion_load_m3yr=float(cap),
        outgoing_ratio=float(outgoing/cap),infinite_Kdep_deposit_m=float(-free))


def adverse(file):
    """Adverse downstream grade and clipped negative flux after a sediment pulse."""
    x = line(2)
    x['bed'][:] = x['w'][:] = [1.01,1.,0.]
    x['qc'][:] = 1.e6
    x['extra'][1] = 1.
    x['sed'][:2] = .32
    w = call(file,x)
    q = x['q'][:-1]
    P = q**x['m']*(-np.expm1(-q/x['qc'][:-1]))/x['length'][:-1]
    B = x['Kt']*q
    D = np.array([[1.,-1.],[0.,1.]])
    accum = np.array([[1.,0.],[1.,1.]])
    M = np.diag(P)@D+np.diag(1./(x['Ks'][:-1]*x['dt']))
    M += accum*x['area'][None,:2]/(x['dt']*B[:,None])
    rhs = P*(D@x['bed'][:-1])-(accum@x['extra'][:-1])/B
    d = np.linalg.solve(M,rhs)
    Q = accum@(x['extra'][:-1]+x['area'][:-1]*d/x['dt'])
    assert (d<0).all() and Q[0]<0<Q[1]
    assert abs(w['book'][4]+Q[0]*x['dt'])<1.e-9
    assert w['bed'][0]==x['bed'][0] and w['bed'][0]<w['bed'][1]
    return dict(**stats(x,w),unconstrained_outgoing_m3yr=Q.tolist(),
        unconstrained_deposit_m=(-d).tolist(),final_bed_m=w['bed'].tolist(),
        initial_upper_drop_m=float(x['bed'][0]-x['bed'][1]),
        final_upper_drop_m=float(w['bed'][0]-w['bed'][1]))


def run(files):
    return [dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                 cascade=limit(f),deposition=deposition(f),adverse=adverse(f))
            for f in files]


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='+',type=Path,help='C7 fluvial13 shared objects')
    print(json.dumps(run(**vars(p.parse_args())),allow_nan=False,indent=1))

