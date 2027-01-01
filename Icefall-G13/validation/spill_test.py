"""Historical water observer controls. Run from G13."""
import numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'viewer'))
from paleohydro import spill
b=np.zeros((13,13))-3
b[2:11,2:11]=8
b[4:9,4:9]=1
h=np.zeros_like(b)
for level,head in [(0,8),(4,8),(9,0)]:
    p=spill(b,h,level)
    assert np.count_nonzero(p)==25*(head>0)
    assert p[6,6]==max(head-1,0)
b[2:5,6]=2
assert spill(b,h,0)[6,6]==1
h[2:4,6]=8
assert spill(b,h,0)[6,6]==7
b[:5,6]=-1;h.fill(0)
assert np.allclose(spill(b,h,0),0)
print('PASS basin, below spill, marine inundation, partial breach, ice obstruction, incision to sea')
