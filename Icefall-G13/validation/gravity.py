import numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'viewer'))
from falls import hit,match,G
z=np.zeros((200,200))
assert hit(z,1,100,100,4.,0.) is None
z[:,0:31]=40
for dx in [1.,.5,.25]:
 for sign in (-1.,1.):
    r=hit(z if sign==1 else z[:,::-1],dx,30 if sign==1 else 169,80,sign*5,0.)
    assert r and abs(r[2]-40)<1.e-8 and abs(r[1]-np.sqrt(80/G))<1.e-9
    print('PASS 40 m unobstructed ledge',dx,sign)
z[:,33:34]=39.99
assert hit(z,1,30,80,5,0.)[2]<2
assert hit(z,1,30,80,500,0.) is None
f=dict(release=[0,0,31],impact=[11,0,0],height=31)
assert match(f,[f])[1]
assert not match(f,[dict(f,impact=[11,6,0])])[1]
assert not match(f,[dict(f,release=[0,0,34])])[1]
assert not match(f,[dict(f,height=35)])[1]
print('PASS flat bed, contact, domain exit, same-ledge controls and perturbations')
