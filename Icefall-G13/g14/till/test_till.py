"""Analytical and counterfactual checks for the isolated two-store transport."""
import ctypes as ct
import json
import math
import os
import sys
from types import SimpleNamespace as Simple

from stage_till import LAB, HERE

if not __debug__:
    raise RuntimeError('Run without Python optimization')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
from scipy.special import gammainc


def fixture(n,length=1.,area=1.):
    rows=[[j for j in (i-1,i+1) if 0<=j<n] for i in range(n)]
    m=Simple(N=n,p=np.cumsum([0]+list(map(len,rows)),dtype='i4'),
        nb=np.array(sum(rows,[]),'i4'),L=np.full(2*(n-1),length,float),
        fw=np.ones(2*(n-1)), area=np.full(n,area,float),
        xy=np.column_stack((np.arange(n)*length,np.zeros(n))),node=lambda q:q.copy())
    return m


def case(lib,m,**options):
    def product(q):
        if isinstance(q,np.ndarray):
            return np.asarray(q,float).copy()
        return np.full(m.N,q,float)
    fields=dict(bed=0.,H=20.,active=1.,vx=0.,vy=0.,ratio=1.,ablation=0.,
                calving=0.,input_depth=0.,internal=0.,surface=0.)
    extras=dict(years=10.,interval=1.,passive=True)
    for k,v in options.items():
        if k in fields: fields[k]=v
        elif k in extras: extras[k]=v
        else: raise KeyError(k)
    arrays={k:product(v) for k,v in fields.items()}
    landed,calved,stats=stores.march(lib,m,**arrays,**extras)
    return Simple(land=landed,calved=calved,stat=stats,c=arrays['internal'],s=arrays['surface'])


def stopped(lib):
    m=fixture(3,area=3.)
    state=case(lib,m,internal=2.,surface=1.,years=75.)
    assert np.all(state.c==2.) and np.all(state.s==1.) and not state.land.any()
    for interval in (75.,10.,1.,.25):
        a=case(lib,m,internal=2.,surface=1.,ablation=.01,input_depth=2.,years=75.,interval=interval)
        retained=2.*math.exp(-.75)+2.*(-math.expm1(-.75))/.75
        assert np.max(abs(a.c-retained))<1.e-12 and np.max(abs(a.s-(5.-retained)))<1.e-12
        a=case(lib,m,internal=2.,surface=1.,calving=.01,years=75.,interval=interval)
        assert np.max(abs(a.calved-3.*(-math.expm1(-.75))))<1.e-12
    a=case(lib,m,internal=2.,surface=1.,active=0.)
    assert np.all(a.land==3.) and not a.c.any() and not a.s.any()
    b=case(lib,m,internal=a.c,surface=a.s,active=0.)
    assert not b.land.any()
    for kw in (dict(H=0.),dict(calving=-.1),dict(input_depth=-1.),dict(interval=0.)):
        try:
            case(lib,m,**kw)
        except ArithmeticError:
            pass
        else:
            raise AssertionError(kw)
    return dict(negative_cases=4,stationary=True,exponential_melt=True,
                exponential_calving=True,single_release=True)


def network(lib):
    # Two unequal receiving faces, two exposed receivers, one moving source.
    m=fixture(3)
    m.p=np.array([0,2,3,4],np.int32)
    m.area[:]=[7.,1.,9.]
    m.nb=np.array([1,2,0,0],np.int32)
    m.L[:]=np.sqrt(2.)
    m.fw[:]=[1.,2.,1.,2.]
    m.xy[:]=np.array([[0.,0.],[1.,1.],[1.,-1.]])
    initial=np.array([1.,0.,0.])
    residual=0.
    for theta in np.linspace(-np.pi,np.pi,37):
        x,y=np.cos(theta),np.sin(theta)
        m.xy[:]=[[0.,0.],[x-y,y+x],[x+y,y-x]]
        state=case(lib,m,vx=x,vy=y,internal=initial,surface=initial,active=initial==1.)
        decay=math.exp(-3./np.sqrt(2.)/7.*10.)
        received=14.*(1.-decay)
        want=np.array([0.,received/3.,2.*received/3.])
        residual=max(residual,float(abs(m.area*state.land-want).max()))
        assert np.max(abs(state.c-initial*decay))<1.e-13
        assert np.max(abs(state.s-initial*decay))<1.e-13
        stalled=case(lib,m,vx=-x,vy=-y,internal=initial,surface=initial,active=initial==1.)
        assert np.array_equal(stalled.c,initial) and np.array_equal(stalled.s,initial)
    assert residual<1.e-11
    # Compressing a very thick external surface stock onto a small receiving
    # cell can demand net positive work. Exercise both mechanical end members.
    short=fixture(2)
    short.area[:]=[7.,1.]
    cfg=dict(bed=np.array([-19.,0.]),active=np.array([True,False]),years=1000.,
        vx=1.,surface=np.array([10.,0.]),interval=1000.)
    loose=case(lib,short,passive=False,**cfg)
    bound=case(lib,short,passive=True,**cfg)
    assert loose.stat['surface_gain_m4']>0.
    assert bound.stat['surface_gain_m4']==0.
    assert abs(bound.land[1]-11./(1.+1./7.))<1.e-11
    return dict(rotations=37,unequal_recipients_max_m3=residual,blocked_reverse=37,
                free_gain_m4=loose.stat['surface_gain_m4'],
                passive_gain_m4=bound.stat['surface_gain_m4'],
                passive_transfer_m3=bound.land[1])


def chain(lib,n,years,interval,split=False,surface=False):
    # 3.2 km, 40 m/year, travel-time expectation 80 years on every mesh.
    length=3200./n
    m=fixture(n+1,length=length,area=length)
    profile=-m.xy[:,0]*.10
    source=np.zeros(n+1)
    source[0]=1./length
    active=np.arange(n+1)<n
    init=dict(surface=source) if surface else dict(internal=source)
    output=0.
    for t in ([years/2.]*2 if split else [years]):
        row=case(lib,m,vx=40.,bed=profile,active=active,years=t,interval=interval,**init)
        init=dict(internal=row.c,surface=row.s)
        output+=float(row.land@m.area)
    assert abs(output+float((row.c+row.s)@m.area)-1.)<1.e-10
    return output


def timing(lib):
    responses=[]
    for n in (8,16,32,64,128,256):
        interval=.125
        lower=float(gammainc(n,n*.5))
        half=chain(lib,n,40.,interval)
        centre=chain(lib,n,80.,interval)
        late=chain(lib,n,120.,interval)
        responses.append(dict(cells=n,years_per_cell=80./n,early=half,
                     exact_early=lower,mean_time_cdf=centre,late=late))
    errors=[]
    for dt in (8.,4.,2.,1.,.5,.25,.125):
        exact=float(gammainc(32,32.*.8))
        mobile=chain(lib,32,64.,dt)
        cover=chain(lib,32,64.,dt,surface=True)
        assert abs(cover-mobile)<1.e-12
        errors.append(dict(interval=dt,exact=exact,measured=mobile,abs_error=abs(exact-mobile)))
    assert all(a['abs_error']>b['abs_error'] for a,b in zip(errors,errors[1:]))
    assert all(a['early']>b['early'] for a,b in zip(responses,responses[1:]))
    return dict(refine_clock=errors,refine_chain=responses)


def split(lib):
    # Slow glacier, no active slope changes, continuous wear source and pulse.
    # Keep every external factor fixed across the one-call and split histories.
    m=fixture(101,length=100.,area=100.)
    bed=-.09*m.xy[:,0]
    pulse=np.zeros(m.N);pulse[0]=.01
    def run(n):
        land=np.zeros(m.N)
        c=pulse.copy();s=pulse.copy()
        for k in range(n):
            state=case(lib,m,vx=20.,bed=bed,active=np.arange(m.N)<100,
               internal=c,surface=s,input_depth=pulse/n,years=500./n,interval=1.)
            land+=state.land
            c,s=state.c,state.s
        return np.concatenate((c,s,land))
    pair=run(1),run(2)
    err=float(np.max(np.abs(pair[0]-pair[1])))
    assert err<1.e-13
    return dict(max_depth_difference_m=err,landed_m3=pair[0][-1]*100.)


def intermittent(lib):
    m=fixture(3,length=10.)
    ns=Simple(mesh=m,f=dict(inside=np.ones(3),onice=np.ones(3),
        bed=np.zeros(3),sed=np.zeros(3)),par={},t=0.,_ice_years=75.)
    frames=np.zeros((3,7,m.N))
    frames[[0,2],0]=20.
    frames[[0,2],3]=22.
    frames[[0,2],6]=1.
    H=np.full(m.N,20.)
    ns._moments=frames
    ocean=np.zeros(m.N,np.uint8)
    stores.transfer(ns,lib,H,ocean,np.zeros(m.N),75.)
    stores.finish(ns,lib,H,H>5.)
    assert np.array_equal(ns.f['bed'],np.full(m.N,2.))
    assert np.array_equal(ns.f['sed'],ns.f['bed'])
    assert not np.any(ns.f['inside']) and not np.any(ns.f['onice'])
    assert abs(ns._cargo['deposited_m3']-6.)<1.e-12
    return ns._cargo


if __name__=='__main__':
    stage=LAB/sys.argv[1]/'engine'
    sys.path.insert(0,str(stage))
    if (stage/'stores.py').read_bytes()!=(HERE/'stores.py').read_bytes():
        raise ValueError('Changed staged code')
    import stores
    lib=ct.CDLL(str(stage/'land.so'))
    results=dict(stationary=stopped(lib),branches=network(lib),finite=timing(lib),
                 split=split(lib),intermittent=intermittent(lib))
    (stage.parent/'units.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    print('Verified controls',results['branches'],results['split'])
