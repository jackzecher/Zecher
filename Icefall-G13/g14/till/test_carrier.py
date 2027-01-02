"""Analytical positive and negative controls for the carrier observers."""
import json
import sys
import numpy as np

from carrier import LAB, compile_shadow, FACES, check, v


def line(lib,nodes,elevation,old,speed,h):
    n=len(nodes)
    p=np.array([0]+[2*i-1 for i in range(1,n)]+[2*n-2],np.int32)
    nb=np.asarray([j for i in range(n) for j in (i-1,i+1) if 0<=j<n],np.int32)
    xy=np.column_stack([nodes,np.zeros(n)])
    spacing=np.abs(xy[nb,0]-np.repeat(nodes,np.diff(p)))
    width=np.full_like(spacing,3.)
    active=(h>5.).astype(np.uint8)
    out=np.zeros((n,len(FACES)))
    land=np.asarray(elevation,float)
    prior=np.asarray(old,float)
    y=np.zeros(n)
    code=lib.graph_flux(n,*map(v,[p,nb,spacing,width,xy,land,h,active,speed,y,prior,out]))
    assert code==0
    check(out[:,::2].sum(axis=0),out[:,1::2].sum(axis=0),'face cancellation')
    return out


def test(base):
    lib,signature=compile_shadow(base/'engine')
    vels=np.full(5,2.)
    h=np.full(5,10.)
    x=np.array([1.,10.,12.,20.,40.])
    profile=[4,3,2,1,0]
    # Every link carries 10 m × 2 m/y × 3 m. The three internal
    # cells retain the same thickness at any spacing.
    flat=line(lib,x,profile,profile,vels,h)
    assert np.all(flat[1:-1]==60.)
    assert np.all(flat[0,::2]==0.) and np.all(flat[-1,1::2]==0.)
    reflect=line(lib,-x,profile,profile,-vels,h)
    assert np.array_equal(flat,reflect)
    raised=line(lib,x,[4,3,2,5,0],profile,vels,h)
    # A bed change with no change in true water flux manufactures an
    # implied 60 m^3/y convergence immediately above the new obstacle.
    assert raised[2,0]==60. and raised[2,1]==0.
    assert raised[3,0]==0. and raised[3,1]==60.
    assert np.array_equal(raised[:,2:],flat[:,2:])
    reverse=line(lib,x,profile,profile,np.array([2.,2.,-2.,2.,2.]),h)
    # Shared flux cancels opposing donor velocities on the same face.
    assert reverse[1,6]==60. and reverse[1,7]==0.
    still=line(lib,x,profile,profile,vels*0.,h)
    assert not still.any()
    return dict(order=FACES,uniform=flat.tolist(),raised=raised.tolist(),
            reversed=reverse.tolist(),reflected=True,stationary=True,sha=signature)


if __name__=='__main__':
    root=LAB/sys.argv[1]
    assert root.resolve()==root.absolute() and root.parent==LAB
    values=test(root)
    (root/'carrier-controls.json').write_text(json.dumps(values,allow_nan=False)+'\n')
    print('Carrier controls verified',values['sha'])

