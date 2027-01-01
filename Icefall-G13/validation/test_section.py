import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'viewer'))
import convey
x=np.linspace(-1,1,33)
wt=np.ones((20,33))/32;wt[:,[0,-1]]*=.5
ref=np.linspace(.05,2.,20)
z=ref[:,None]*(1.5*x*x-1.)
q=(wt*np.maximum(0,-z)**(5/3)).sum(1)
a,err=convey.invert(z,q,wt)
assert abs(a).max()<1.e-10
obs=z.copy();obs[:,13:20]+=4.
b,e=convey.invert(obs,q,wt)
assert np.all(b>a) and np.all(b<ref) and np.all(b<obs[:,16])
c,e=convey.invert(z+4.,q,wt)
assert np.allclose(c,4.)
d=np.array([3.,1.5,1.,3.,2.,2.,2.,1.8,1.9])
convey.pond(d,[[0,3,6],[3,6,6],[6,9,-1]])
assert np.allclose(d,[3.,2.,2.,3.,2.,2.,2.,1.9,1.9])
print('PASS unimpeded, partial obstruction, translation, confluence, still-water backfill',err)
