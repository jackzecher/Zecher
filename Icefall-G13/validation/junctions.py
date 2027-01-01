"""Exact native junction and advective donor checks, in the projected viewer coordinates."""
import sys,numpy as np,json
from pathlib import Path
p=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(p/'viewer'),str(p/'engine')]
import export
from load_state import state
def audit(file):
    I=state(file); export.resolve_ponds(I); export.window(I)
    (X,Y,Z,W,Q),R=export.rivers(I)
    bank,norm=I.sections
    assert np.isfinite([X,Y,Z,W,Q,bank,norm]).all()
    assert ((bank>=norm)&(norm>0)&(W>0)).all()
    n=0;bad=0;worst=0;inversions=0;peak=0.
    for a,b,e in R:
        if not np.array_equal(Q[a:b-1:2],Q[a+1:b:2]):raise AssertionError('Premature lateral or merging flux')
        rev=np.diff(Z[a:b]);inversions+=int((rev>.001).sum());peak=max(peak,float(rev.max()))
        if e<0:continue
        n+=1
        err=max(abs(float(z[b-1])-float(z[e])) for z in (X,Y,Z,W,Q,bank,norm))
        worst=max(worst,err)
        if err>0:bad+=1
    print(json.dumps(dict(seed=int(I.seed),time=I.t,reaches=len(R),knots=len(X),linked=n,not_identical=bad,maximum_joint_gap=worst,uphill_over_mm=inversions,max_uphill_m=peak)))
    assert not bad
for path in sys.argv[1:]: audit(path)
