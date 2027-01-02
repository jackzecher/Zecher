"""T6 control on actual archived attacks, independent of delivery."""
import sys,json
from pathlib import Path
import numpy as np
from bar import Attack,kernel
from mouth import cases
from bench5 import initial
from trace import DATES


def test(work,seed,lib):
    for form,M,x,step in cases(work,seed,DATES):
        base = initial(work,seed,step)
        v,d = form.v,form.d
        def call(f):
            b,s = x['z_repose'].copy(),x['s_repose'].copy()
            o,e = x['ocean'].copy(),x['expo'].copy()
            rate = form.PAR['wave']*np.minimum(x['K'],9.)**1.6
            load = x['river'].copy()
            notch,wear = base['notch'].copy(),base['wear'].copy()
            total = f(M.N,*map(v,(M.p,M.nb,M.L,M.area,o,e,rate)),
                      d(x['sea']),d(25000.),*map(v,(notch,b,s,load,wear)))
            return [o,e,notch,b,s,load,wear,np.array(total)]
        for draw in (0,1):
            so = lib/f'bar{draw}.so'
            ref = kernel(so,'coast13') if draw else form.lib.coast13
            a = call(ref)
            if not draw:
                for u,k in zip((a[0],a[1],a[3],a[4],a[5]),
                               ('oc2','ex2','z_coast13','s_coast13','total')):
                    assert np.array_equal(u,x[k]),k
            old = Attack(so,0.)
            b = call(old)
            mismatch = [int(np.count_nonzero(i!=j)) for i,j in zip(a,b)]
            delta = [float(np.max(abs(i.astype(float)-j))) for i,j in zip(a,b)]
            print(json.dumps(dict(seed=seed,step=step,draw=draw,errors=mismatch,
                                  difference=delta,diagnostics=old.rows[0].tolist())),flush=True)
            assert all(i.tobytes()==j.tobytes() for i,j in zip(a,b))


if __name__=='__main__':
    test(Path(sys.argv[1]),int(sys.argv[2]),Path(sys.argv[3]))
