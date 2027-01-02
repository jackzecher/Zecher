"""Mechanical controls on the same moving-wedge functions used on real replays."""
from basal import *
import sys


def chain(before,d,H):
    old=np.asarray(before,dtype=float)
    h=np.asarray(H,dtype=float)
    n=len(d)
    nb=np.array([[i-1,i+1] for i in range(n)]).ravel()[1:-1]
    return dict(before=old,H=h,pressure=.34*h,area=np.ones(n),
           p=np.r_[0,np.arange(1,2*n-2,2),2*n-2],nb=nb,length=np.ones(2*n-2),
           cut=np.asarray(d,dtype=float))


def exercise():
    out={}
    angle=math.radians(40.)
    mu=math.tan(math.radians(34.))
    d=np.array([2.,2.])
    area=np.array([3.,1.])
    p=np.full_like(d,20.*.34)
    c=np.zeros_like(d)
    free=stress(d,area,angle,mu,c,p,0.)
    held=stress(d,area,angle,mu,c,p,1.)
    assert abs(free['factor']-mu/math.tan(angle))<1.e-12
    assert held['factor']>1. and free['factor']<1.
    out['support']=[free,held]
    a=chain([3.,2.],[2.,0.],[1.,1.])
    x,ledger=pose(a,'roof',0.,.25)
    assert np.array_equal(x,a['cut'])
    out['no_space']=ledger
    x,ledger=pose(a,'lifting',0.,.25)
    assert np.allclose(x,[1.625,.375],rtol=0.,atol=1.e-12)
    out['piston']=ledger
    x,ledger=pose(a,'lifting',1.,.25)
    v=x[1]
    assert abs((1.-2.*v-.25)*(2.-v)-.25*.34)<1.e-12
    assert 0.<v<.375
    out['loaded']=ledger
    a=chain([3.,2.,0.],[1.,1.,0.],[1.,1.,0.])
    x,ledger=pose(a,'roof',0.,.25)
    assert np.allclose(x,[0.,.5,1.5],rtol=0.,atol=1.e-12)
    out['full_evacuation']=ledger
    a=chain([2.5,2.,0.],[1.,1.,0.],[1.,1.,0.])
    x,ledger=pose(a,'roof',0.,.25)
    assert np.allclose(x,[1./6.,5./12.,17./12.],rtol=0.,atol=.001)
    out['evacuated']=ledger
    a=chain([2.,2.2],[1.,0.],[4.,1.])
    x,ledger=pose(a,'lifting',0.,.25)
    assert np.array_equal(x,a['cut'])
    x,ledger=pose(a,'head',0.,.25)
    assert ledger['geometric_uphill_gain_m4']>0.
    assert ledger['cover_loss_m4']>ledger['geometric_uphill_gain_m4']
    assert ledger['total_loss_m4']>0.
    out['paid_ascent']=ledger
    a=chain([3.,1.,0.],[1.,0.,0.],[20.,10.,0.])
    x,ledger=pose(a,'roof',0.,.25)
    assert np.array_equal(x,a['cut'])  # Cannot jump the closed site.
    out['barrier']=ledger
    for config in [(-1.,.4),(2.,.4),(.5,0.)]:
        try:
            pose(a,'lifting',*config)
        except ValueError:
            continue
        raise AssertionError('Invalid parameters were accepted')
    return out


if __name__=='__main__':
    base=LAB/sys.argv[1]
    assert base.resolve()==base.absolute() and base.parent==LAB and base.is_dir()
    result=exercise()
    (base/'basal-controls.json').write_text(json.dumps(result,allow_nan=False,indent=1)+'\n')
    print('Verified',list(result))
