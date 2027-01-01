import numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'viewer'))
from sections import solve,capacity,cross
q,slope,share=np.meshgrid(np.geomspace(.008,24.,20),np.geomspace(.00025,1.5,20),np.linspace(0,1,9))
W,H,h=solve(q,q*share,slope)
err=np.max(np.abs(capacity(W*np.sqrt(h/H),h,slope)/q-1))
err2=np.max(np.abs(capacity(W,H,slope)/(q+3*q*share)-1))
assert max(err,err2)<1.e-8
assert (h<=H).all() and (h>0).all() and np.allclose(h[...,0],H[...,0])
print('PASS',q.size,'cross sections; maximum relative error in mean and bankfull discharge',err,err2)
for w,d in [(2.,.15),(4.,1.),(3.,6.)]:
    x=np.linspace(-w/2,w/2,40000)
    area,perimeter=cross(w,d)
    assert np.isclose(perimeter,np.hypot(np.diff(x),np.diff(d*(2*x/w)**2)).sum(),rtol=1.e-7)
    assert np.isclose(area,np.trapezoid(d*(1-(2*x/w)**2),x),rtol=1.e-7)
print('PASS area and perimeter against independent quadrature')
from sections import bank_shift
a=bank_shift(W,H,q*(1+3*share),H,np.sin(W))
assert (np.abs(a)<.5).all()
W,H,h=solve(q,q*share,slope,a)
err=np.max(np.abs(capacity(W*np.sqrt(h/H),h,slope,a*np.sqrt(h/H))/q-1))
assert err<1.e-8
for skew in [-.49,0,.23,.49]:
    u=np.linspace(-1,1,20001); x=1.5*(u+skew*(1-u*u)); z=1.3*u*u
    area,perim=cross(3.,1.3,skew)
    assert np.all(np.diff(x)>0) and abs(area-np.trapezoid(1.3-z,x))<1.e-6
    assert abs(perim-np.hypot(np.diff(x),np.diff(z)).sum())<1.e-6
print('PASS bent sections, positive Jacobian and area, wet perimeter and conveyance',err)
