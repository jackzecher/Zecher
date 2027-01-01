"""Independent limiting solutions and counterexamples for the two-layer model."""
import argparse
import json
import math
import numpy as np
from response import run,compare,LAB,compile_model,STOCK

if not __debug__:
    raise RuntimeError('Checks require asserts')


def chain(n=2,dx=30.):
    links=[j for i in range(n) for j in (i-1,i+1) if 0<=j<n]
    return dict(area=np.full(n,dx**2),bed=np.zeros(n),H=np.full(n,30.),onice=np.zeros(n),
        inside=np.zeros(n),ground=np.zeros(n),ablation=np.zeros(n),Gs=2.,Gd=4.5e-6,
        p=np.array([0]+[2*i-1 for i in range(1,n)]+[2*n-2],dtype=np.int32),
        nb=np.asarray(links,dtype=np.int32),length=np.full(2*n-2,dx),fw=np.full(2*n-2,dx))


def controls(lib):
    out={}
    f=chain()
    f['onice'][:]=2.
    f['inside'][:]=.5
    a,v,q=run(lib,f,5.,10)
    assert all(np.array_equal(f[k],a[k]) for k in STOCK)
    assert q['checks']['face_moves']==0.
    out['flat']=True
    f=chain()
    f['bed'][0]=2.
    slope=2./math.hypot(30.,2.)
    want=(f['Gs']*30.**2+f['Gd']*30.**4)*slope**3
    dt=1.e-6
    a,v,q=run(lib,f,dt,1)
    observed=v['out_H'][0]/(dt*30.*30.)
    assert abs(observed/want-1.)<1.e-6
    out['plane']={'wanted_mpy':want,'observed_mpy':observed}
    f=chain()
    f['bed'][0]=10.
    f['onice'][1]=20.
    ctrl={}
    for load in (False,True):
        a,v,q=run(lib,f,.01,1,feedback=load,gravity=False)
        ctrl['coupled' if load else 'passive']=dict(
          uphill_ice_m3=v['out_H'][1]-v['in_H'][1],
          gain=q['checks']['unfunded_work'],
          drop=q['checks']['initial_energy']-q['checks']['terminal_energy'])
    assert ctrl['passive']['gain']>0. and ctrl['passive']['uphill_ice_m3']<0.
    assert ctrl['coupled']['gain']==0. and ctrl['coupled']['uphill_ice_m3']>0.
    assert ctrl['coupled']['drop']>0.
    out['opposed']=ctrl
    f=chain()
    f['bed'][1]=50.
    f['H'][:]=[10.,0.]
    f['onice'][0]=30.
    a,v,q=run(lib,f,2.,8,gravity=False)
    assert all(np.array_equal(a[k],f[k]) for k in STOCK)
    out['dry_barrier']=True
    # A barely wetted donor produced Gs/denom=infinity before the
    # stress quotient was rearranged. The cubic flux underflows to zero.
    f=chain()
    f['H'][:]=[6.889151702165e-312,0.]
    f['inside'][0]=6.327007e-316
    f['onice'][0]=3.9621296324e-314
    f['bed'][0]=2.
    a,v,q=run(lib,f,.25,1)
    assert all(np.array_equal(a[k],f[k]) for k in STOCK)
    out['vanishing_wetting_front']=True
    # A second limit is physical. At fixed loading the plug law has
    # nonzero finite speed even as the *supporting ice* tends to zero.
    # Record this discontinuity as a reason to reject the constitutive law.
    limits=[]
    for h in (30.,3.,.3,.003,3.e-6,3.e-9,0.):
        f=chain()
        f['bed'][0]=3.
        f['H'][:]=h
        f['onice'][:]=12.
        f['Gd']=0.
        a,v,q=run(lib,f,1.e-7,1)
        observed=v['out_D'][0]/(12.*30.*1.e-7)
        predicted=f['Gs']*(h+12./.34)**2*(3./math.hypot(30.,3.))**3
        if h:
            assert abs(observed/predicted-1.)<1.e-5
        else:
            assert observed==0. and np.all(a['ground']==12.)
        limits.append(dict(ice_m=h,continuous_extension_mpy=predicted,
                        observed_mpy=observed,grounded_m3=q['end']['ground']))
    assert limits[-2]['observed_mpy']>2. and limits[-1]['observed_mpy']==0.
    out['unresolved_sliding_limit']=limits
    f=chain()
    f['H'][:]=10.
    f['ablation'][:]=.5
    f['onice'][:]=.03
    f['inside'][:]=.01
    a,v,q=run(lib,f,2.,1)
    b,w,s=run(lib,f,2.,64)
    dh=10.-a['H'][0]
    implied=(1.+.03/.066)*dh+.5*.001*dh*dh/.066
    err=max(abs(a[k]-b[k]).max() for k in STOCK)
    assert abs(implied-1.)<1.e-13 and err<1.e-12
    out['ablation']=dict(melt=dh,implied_energy_m=implied,step_error_m=err)
    f['H'][:]=1.
    f['ablation'][:]=2.
    f['inside'][:]=.2
    f['onice'][:]=1.
    a,v,q=run(lib,f,1.,4,attenuation=0.)
    assert abs(a['ground']-1.2).max()<1.e-12
    assert all(a[k].sum()==0. for k in STOCK[:3])
    b,w,s=run(lib,dict(f,**a),1.,4,attenuation=0.)
    assert w['deposit'].sum()==0. and np.array_equal(a['ground'],b['ground'])
    out['exposure']=dict(deposit=q['totals']['deposit'],repeat=s['totals']['deposit'])
    f=chain()
    f['H'][:]=[5.,0.]
    f['onice'][0]=30.
    a,v,q=run(lib,f,0.,1)
    assert abs(a['ground'][1]-(35.-.68*30.)/2.)<1.e-12
    assert q['checks']['repose']>0.
    out['repose']=dict(deposit_m=a['ground'][1],loss=q['checks']['repose'])
    f=chain(21)
    x=np.arange(21.)
    f['H'][:]=20.
    f['onice'][:]=.1+1.2*np.exp(-((x-8.)/2.)**2)
    f['inside'][:]=.001
    f['ablation'][:]=.5
    f['bed'][:]=-.04*x*30.
    prior=None
    levels=[]
    for steps in (1,4,16,64,256):
        a,v,q=run(lib,f,1.,steps)
        b,w,s=run(lib,f,1.,steps,reverse=True)
        levels.append(dict(steps=steps,order_delta=compare(f,a,b),
             refinement=compare(f,a,prior) if prior is not None else None,
             energy=q['checks']['energy_error'],peak_local_m3=max(q['errors'].values())))
        prior=a
    for k in STOCK[:3]:
        assert levels[-1]['order_delta'][k]['integral_m3']<levels[0]['order_delta'][k]['integral_m3']
        assert levels[-1]['refinement'][k]['integral_m3']<levels[1]['refinement'][k]['integral_m3']
    out['temporal']=levels
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    args=p.parse_args()
    assert args.build.replace('-','').isalnum()
    base=LAB/args.build
    lib,sig=compile_model(base)
    result=controls(lib)
    result['cpp']=sig
    print('Verified',list(result))
    (base/'response-controls.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
