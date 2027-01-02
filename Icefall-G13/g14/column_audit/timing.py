"""Event-resolved reference for the two captured upstream columns in C6.

The third height is prescribed, so neither benchmark claims to model the full
coupled island. No interpolation of the two active columns is used.
"""
from counterexample import KEYS, CONSTANT, call
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
from scipy.linalg import expm


def read_capture(file):
    with np.load(file,allow_pickle=False) as src:
        ids = np.array([10115,10120,10118])
        r = src['rec']
        assert np.array_equal(r[ids[:2]],ids[1:])
        assert not np.any(r==ids[0]) and np.array_equal(np.flatnonzero(r==ids[1]),ids[:1])
        assert not np.any(src['ocean'][ids]) and not np.any(src['mode'][ids])
        assert (src['q'][ids[:2]]/3.156e7<.008).all() and not src['extra'][ids[:2]].any()
        assert np.array_equal(src['bed'][ids],src['w'][ids])
        assert np.array_equal(src['post_hist'][ids[:2]],src['hist'][ids[:2]])
        x = {}
        for k in KEYS:
            if k in CONSTANT:
                x[k] = float(src[k])
            elif k not in ('p','nb','L','book','floodlog'):
                x[k] = np.ascontiguousarray(src[k][ids])
        x.update(p=np.zeros(4,'i4'),nb=np.empty(0,'i4'),L=np.empty(0),
                 rec=np.array([1,2,2],'i4'),ord=np.array([2,1,0],'i4'),
                 ocean=np.array([0,0,1],'u1'),book=np.zeros(8),floodlog=np.zeros(6))
        end = src['post_bed'][ids]
    return x,end


def generator(x,rock,drop):
    """For u=t/dt, y=(upstream incision, downstream incision, u, 1)."""
    q = x['q'][:2]
    P = q**x['m']*(-np.expm1(-q/x['qc'][:2]))/x['length'][:2]
    K = np.where(rock,x['Kr'][:2],x['Ks'][:2])
    total = np.array([[1.,0.],[1.,1.]])   # each channel exports local and upstream cuts
    M = np.diag(1./K)+total*x['area'][None,:2]/(x['Kt']*q[:,None])
    delta = x['bed'][:-1]-x['bed'][1:]
    shape = np.array([[-1.,1.,0.,delta[0]],[0.,-1.,drop,delta[1]]])
    A = np.zeros((4,4))
    A[:2] = x['dt']*np.linalg.solve(M,P[:,None]*shape)
    A[2,3] = 1.
    return A


def rate_floor(A,y,duration):
    """Conservative bound on each smooth interval. Positive means no recovery.

    For v = dy/du, v'(u+h)=exp(A h)v'(u), hence the maximum deviation
    of any component of v over h is at most h exp(h ||A||) ||v'(u)||.
    This bounds temporal sampling error, subject to floating-point rounding.
    """
    n = 16
    step = duration/n
    growth = np.exp(step*np.linalg.norm(A,ord=np.inf))
    floor = np.inf
    for i in range(n):
        v = A@(expm(A*(step*i))@y)
        bound = step*growth*np.linalg.norm(A@v,ord=np.inf)
        floor = min(floor,v[:2].min()-bound)
    return float(floor)


def continuous(x,drop):
    y = np.array([0.,0.,0.,1.])
    s = x['sed'][:2]
    rock = np.zeros(2,bool)
    events = []
    for k in range(3):
        A = generator(x,rock,drop)
        def at(h):
            return expm(A*h)@y
        lo,hi = 0.,1.-y[2]
        # The root bracket assumes increasing incision, checked independently
        # through a bound on each rate below.
        hits = ((at(hi)[:2]>=s)&~rock).any()
        if hits:
            for _ in range(48):
                mid = .5*(lo+hi)
                if ((at(mid)[:2]>=s)&~rock).any():
                    hi = mid
                else:
                    lo = mid
        minimum = rate_floor(A,y,hi)
        assert minimum>0.
        y = at(hi)
        arrived = (abs(y[:2]-s)<1.e-10)&~rock
        assert arrivals_valid(arrived,hits)
        events.append(dict(at_year=float(y[2]*x['dt']),cut_m=y[:2].tolist(),
                           new_rock=np.flatnonzero(arrived).tolist(),
                           lower_bound_m_per_year=minimum/x['dt']))
        rock |= arrived
        if not hits:
            break
    assert abs(y[2]-1.)<1.e-12
    return dict(events=events,cut_m=y[:2].tolist(),cover_minus_cut_m=float(s[-1]-y[1]))


def arrivals_valid(arrived,hits):
    return int(np.count_nonzero(arrived))==int(hits)


def split(file,x,intervals,drop,ref):
    fields = {k:x[k].copy() if k not in CONSTANT else x[k] for k in KEYS}
    fields['dt'] = x['dt']/intervals
    error,flux = 0.,0.
    maximum = 0
    for k in range(intervals):
        fields['bed'][2] = x['bed'][2]-drop*(k+1)/intervals
        fields['w'][:] = fields['bed']
        end = call(file,fields)
        z = end['bed']
        assert z[0]>z[1]>z[2]
        residual = (z[:2]-fields['bed'][:2])@fields['area'][:2]+end['out'][2]
        error = max(error,abs(residual))
        flux += end['out'][2]
        assert end['book'][4]==end['book'][5]==end['floodlog'][0]==0.
        assert end['passes']<6 and end['sed'].min()>=0.
        maximum = max(maximum,end['passes'])
        fields['bed'] = z
        fields['sed'] = end['sed']
    cut = x['bed'][:2]-fields['bed'][:2]
    return dict(intervals=intervals,cut_m=cut.tolist(),cover_minus_cut_m=float(x['sed'][1]-cut[1]),
                target_error_m=float(cut[1]-ref['cut_m'][1]),max_mass_error_m3=float(error),
                flux_m3=float(flux),max_pass_index=maximum)


def endpoint_solutions(x,drop,corrected):
    """Enumerate the four possible end-layer choices with one prescribed outlet."""
    q = x['q'][:2]
    P = q**x['m']*(-np.expm1(-q/x['qc'][:2]))/x['length'][:2]
    total = np.array([[1.,0.],[1.,1.]])
    transport = total*x['area'][None,:2]/(x['Kt']*q[:,None])
    offset = x['bed'][:-1]-x['bed'][1:]+[0.,drop]
    s = x['sed'][:2]
    solutions = []
    for mask in range(4):
        rock = np.array([bool(mask&1),bool(mask&2)])
        K = np.where(rock,x['Kr'][:2],x['Ks'][:2])
        pre = s*rock
        if corrected:
            pre *= (1.-K/x['Ks'][:2])
        slope = np.diag(P)@np.array([[1.,-1.],[0.,1.]])
        M = np.diag(1./K)+transport+x['dt']*slope
        y = pre/K+x['dt']*P*offset
        cut = np.linalg.solve(M,y)
        if np.all(np.where(rock,cut>=s,cut<s)):
            assert np.max(abs(M@cut-y))<1.e-8
            solutions.append(dict(rock=np.flatnonzero(rock).tolist(),cut_m=cut.tolist()))
    return solutions


def run(capture,legacy,candidates):
    x,end = read_capture(capture)
    data = dict(capture_sha256=hashlib.sha256(capture.read_bytes()).hexdigest(),
        capture=capture.name,ids=[10115,10120,10118],
        original_post_m=end.tolist(),definition='The third height is a prescribed outlet.',
        fields={k:v.tolist() if k not in CONSTANT else v for k,v in x.items()})
    for label,drop in (('fixed',0.),('linear_fall',float(x['bed'][2]-end[2]))):
        ref = continuous(x,drop)
        original = split(legacy,x,1,drop,ref)
        prior = endpoint_solutions(x,drop,False)
        corrected = endpoint_solutions(x,drop,True)
        assert len(corrected)==1
        assert min(np.max(abs(np.array(row['cut_m'])-original['cut_m'])) for row in prior)<1.e-11
        if label=='linear_fall':
            assert min(np.max(abs(x['bed'][:2]-end[:2]-row['cut_m'])) for row in prior)<1.e-11
        data[label] = dict(prescribed_drop_m=drop,continuous=ref,legacy=original,
             legacy_valid=prior,c7_valid=corrected,
             candidates={f.name:[split(f,x,n,drop,ref) for n in (1,2,4,8,16,32,64)]
                         for f in candidates})
    return data


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path)
    p.add_argument('legacy',type=Path)
    p.add_argument('candidates',type=Path,nargs='+')
    print(json.dumps(run(**vars(p.parse_args())),allow_nan=False,indent=1))

