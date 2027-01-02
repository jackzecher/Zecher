"""Three ordinary reaches that cycle under simultaneous reversible updates.

Deliberately heterogeneous numerical stress. This is not a terrain sample.
"""
from bounds import line, stats
from counterexample import call, solve, residual
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np


def case():
    """Choose normalized matrix entries, then recover physical inputs."""
    x = line(3)
    x['q'][:] = q = 4.e6
    x['sed'][:3] = .03
    s = x['sed'][:3]
    T = x['dt']
    scale = .08
    a = np.array([25.,1.,1.])
    p = np.array([125.,25.,.1])
    ks = np.array([50.,56.,.8])
    kr = np.array([3500.,20.,56.])
    r = np.array([-1.,.389,-.037])
    x['area'][:3] = a*T*(q*x['Kt'])*scale
    x['qc'][:3] = -q/np.log1p(-p*scale*x['length'][:3]/q**x['m'])
    x['Ks'][:3] = 1./(ks*T*scale)
    x['Kr'][:3] = 1./(kr*T*scale)
    drop = (r+ks*s+np.cumsum(a*s))/p+s-x['sed'][1:]
    x['bed'][:3] = np.cumsum(drop[::-1])[::-1]
    x['w'][:] = x['bed']
    assert (drop>0.).all()
    return x


def check(files):
    x = case()
    table = []
    s = x['sed'][:-1]
    for m in range(8):
        rock = ((m>>np.arange(3))&1)!=0
        d = solve(x,rock)
        label = int(np.dot(d>s,[1,2,4]))
        err = residual(x,d)
        assert d.min()>0. and err['min_flux_m3yr']>0. and err['min_final_slope']>0.
        table.append(dict(mask=m,next_mask=label,cut_m=d.tolist(),
                          min_margin_m=float(abs(d-s).min()),**err))
    transition = [w['next_mask'] for w in table]
    assert transition==[6,0,2,0,6,2,3,3]
    assert [i for i,j in enumerate(transition) if i==j]==[2]
    assert table[2]['max_local_depth_error_m']<1.e-10
    path = [0]
    for _ in range(9):
        path.append(transition[path[-1]])
    assert path==[0,6,3]*3+[0]
    assert min(table[m]['min_margin_m'] for m in (0,6,3))>1.e-5
    controls = []
    for f in files:
        w = call(f,x)
        d = x['bed'][:-1]-w['bed'][:-1]
        v = dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                 pass_return=w['passes'],changes=int(w['book'][5]))
        # A diagnostic routine can signal failure before writing a valid bed.
        if w['passes']>=0 and np.isfinite(d).all() and np.all(d>0.):
            v.update(stats(x,w),cut_m=d.tolist(),
                max_oracle_error_m=float(abs(d-np.array(table[2]['cut_m'])).max()),
                **residual(x,d))
        controls.append(v)
    return dict(oracle_mask=2,transition=transition,simultaneous_path=path,
                table=table,controls=controls)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='*',type=Path,help='optional fluvial13 shared objects')
    print(json.dumps(check(**vars(p.parse_args())),allow_nan=False,indent=1))

