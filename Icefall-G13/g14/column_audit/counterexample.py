"""An eight-vertex manufactured drainage with seven switching columns."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS',
            'OMP_THREAD_LIMIT','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path
import argparse
import ctypes as ct
import hashlib
import json
import numpy as np

KEYS = ('rec length ord area ocean mode w q Kr Ks Kt qc m dt gl extra trap bed sed '
        'out book p nb L fast hist age freq floodlog').split()
CONSTANT = {'Kt','m','dt','trap'}
COVER = [
    0., .8250535431756714, 1.3987853215754937,
    1.820195736297036, 1.8979720973279015,
    .20765742627734796, 7.395053291278023
]


def case():
    """Plain arrays in the native fluvial13 argument order. Index 7 is marine."""
    n = 8
    bed = np.array([156.,130.,104.,78.,52.,26.,52.,0.])
    return dict(
        rec=np.array([1,2,3,4,5,7,5,7],'i4'),length=np.full(n,120.),
        ord=np.array([7,5,4,3,2,1,0,6],'i4'),area=np.full(n,18000.),
        ocean=np.array([0]*7+[1],'u1'),mode=np.zeros(n,'u1'),
        w=bed.copy(),q=8000.*np.array([1,2,3,4,5,17,11,17]),
        Kr=np.array([2.e-7]*6+[2.4e-6,2.e-7]),Ks=np.full(n,9.6e-6),Kt=4.e-6,
        qc=np.array([20000.]*5+[500000.,20000.,20000.]),m=.5,dt=25000.,
        gl=np.zeros(n),extra=np.zeros(n),trap=1200.,bed=bed,
        sed=np.array(COVER+[0.]),out=np.zeros(n),book=np.zeros(8),
        p=np.zeros(n+1,'i4'),nb=np.empty(0,'i4'),L=np.empty(0),
        fast=np.zeros(n),hist=np.zeros(n),age=np.zeros(n),freq=np.zeros(n),
        floodlog=np.zeros(6))


def call(file,x):
    """No dependency on the candidate driver's matrix logic or checks."""
    f = ct.CDLL(str(file.resolve())).fluvial13
    f.restype = ct.c_int
    f.argtypes = [ct.c_int]+[ct.c_double if k in CONSTANT else ct.c_void_p for k in KEYS]
    w = {k:x[k] if k in CONSTANT else x[k].copy() for k in KEYS}
    args = [w[k] if k in CONSTANT else w[k].ctypes.data_as(ct.c_void_p) for k in KEYS]
    w['passes'] = int(f(len(x['rec']),*args))
    return w


def terms(x):
    """Dense simultaneous equations for erosion depths on the fixed tree."""
    n = len(x['rec'])-1
    r = x['rec'][:n]
    assert x['ocean'][-1] and not x['ocean'][:n].any() and not x['mode'].any()
    assert not x['fast'].any() and not x['extra'].any()
    # R times the vector of cuts gives the cut of each receiving column.
    R = np.eye(n+1)[r,:n]
    # T maps local release volumes to volumes passing each point.
    T = np.linalg.inv(np.eye(n)-R.T)
    q = x['q'][:n]
    P = q**x['m']*(-np.expm1(-q/x['qc'][:n]))/x['length'][:n]
    B = x['Kt']*q
    dt = x['dt']
    Ks,Kr = x['Ks'][:n],x['Kr'][:n]
    slope = np.diag(P)@(np.eye(n)-R)
    transport = T*x['area'][None,:n]/(dt*B[:,None])
    M = slope+transport+np.diag(1./(dt*Ks))
    rhs = P*(x['bed'][:n]-x['bed'][r])
    penalty = (1./Kr-1./Ks)/dt
    return M,rhs,penalty


def solve(x,rock):
    M,rhs,penalty = terms(x)
    v = penalty*rock
    return np.linalg.solve(M+np.diag(v),rhs+v*x['sed'][:-1])


def residual(x,d):
    """True cost on the final branch, evaluated independently of solver labels."""
    s = x['sed'][:-1]
    q = x['q'][:-1]
    h = x['bed'].copy()
    h[:-1] -= d
    detached = (np.minimum(d,s)/x['Ks'][:-1]+np.maximum(d-s,0.)/x['Kr'][:-1])/x['dt']
    # Direct upstream accumulation in m³/yr. No matrix factorization here.
    flux = np.r_[x['area'][:-1]*d/x['dt'],0.]
    for i in x['ord'][:0:-1]:
        flux[x['rec'][i]] += flux[i]
    drop = h[:-1]-h[x['rec'][:-1]]
    assert (drop>0.).all() and (flux>=0.).all()
    slope = drop/x['length'][:-1]
    power = q**x['m']*(-np.expm1(-q/x['qc'][:-1]))*slope
    error = detached+flux[:-1]/(x['Kt']*q)-power
    fixed = 1./(x['dt']*np.where(d>s,x['Kr'][:-1],x['Ks'][:-1]))
    derivative = fixed+x['area'][:-1]/(x['dt']*x['Kt']*q)+power/drop
    return dict(power_error=error.tolist(),relative_error=float(np.max(abs(error)/power)),
                max_local_depth_error_m=float(np.max(abs(error/derivative))),
                min_final_slope=float(slope.min()),min_flux_m3yr=float(flux.min()))


def enumerate_labels(x):
    """Brute force all seven binary choices. No use of a pass count."""
    s = x['sed'][:-1]
    answers = []
    for k in range(1<<len(s)):
        rock = ((k>>np.arange(len(s)))&1)!=0
        d = solve(x,rock)
        if np.all(np.where(rock,d>=s-1.e-11,d<=s+1.e-11)):
            answers.append((rock,d))
    assert len(answers)==1
    rock,d = answers[0]
    data = residual(x,d)
    assert data['max_local_depth_error_m']<1.e-11
    return dict(valid=1,examined=1<<len(s),rock=np.flatnonzero(rock).tolist(),
                cut_m=d.tolist(),max_condition=float(np.linalg.cond(
                    terms(x)[0]+np.diag(terms(x)[2]*rock))),**data)


def expected_path(x,freeze=True):
    s = x['sed'][:-1]
    rock = np.zeros(len(s),bool)
    log = []
    for k in range(12):
        d = solve(x,rock)
        forward = ~rock & (d>s*(1.+1.e-12)+1.e-12)
        backward = rock & (d<s)
        log.append(dict(index=k,rock=np.flatnonzero(rock).tolist(),
            next_rock=np.flatnonzero(forward).tolist(),next_loose=np.flatnonzero(backward).tolist(),
            final_junction_excess_m=float(d[5]-s[5]),tributary_excess_m=float(d[6]-s[6])))
        if freeze and k>=6:
            backward[:] = False
        if not (forward|backward).any():
            break
        rock ^= (forward|backward)
    return log,d


def construction():
    """Deterministic stress construction. The rounded fixture itself is fixed above."""
    x = case()
    s = x['sed'][:-1]
    s[:] = 0.
    seq = []
    for k in range(7):
        d = solve(x,np.arange(7)<k)
        seq.append(d)
        if 0<k<6:
            s[k] = seq[k-1][k]+.03*(d[k]-seq[k-1][k])
    s[6] = .5*(seq[5][6]+seq[6][6])
    return s


def compare(path,x,valid,frozen):
    result = call(path,x)
    d = x['bed'][:-1]-result['bed'][:-1]
    err = residual(x,d)
    delta = d-np.asarray(valid['cut_m'])
    volume = float((result['bed']-x['bed'])@x['area']+result['out'].sum())
    return dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                pass_index=result['passes'],reported_changes=int(result['book'][5]),
                clip_m3=float(result['book'][4]),spill_m3=float(result['floodlog'][0]),
                volume_error_m3=volume,remaining_tributary_m=float(result['sed'][6]),
                max_difference_oracle_m=float(abs(delta).max()),
                max_difference_frozen_m=float(abs(d-frozen).max()),
                cut_m=d.tolist(),**err)


def check(files):
    x = case()
    np.testing.assert_allclose(construction(),COVER,atol=1.e-12,rtol=0.)
    valid = enumerate_labels(x)
    log,frozen = expected_path(x)
    path,released = expected_path(x,False)
    np.testing.assert_allclose(valid['cut_m'],released,atol=1.e-12,rtol=0.)
    return dict(reference=valid,freeze=log,without_freeze=path,
        reference_tributary_m=float(x['sed'][6]-valid['cut_m'][6]),
        controls=[compare(file,x,valid,frozen) for file in files])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='*',type=Path,help='optional fluvial13 shared objects')
    print(json.dumps(check(**vars(p.parse_args())),allow_nan=False,indent=1))

