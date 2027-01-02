"""Compare geology-clock and G13-clock variants of the same transport laws."""
import argparse
import ctypes as ct
import json
import os
from pathlib import Path
import subprocess
import types

from build import HERE, LAB
import trial
import numpy as np
import material
from form import d,v

SO=LAB/'limited.so'
base_install=trial.install
common={'fresh','shield','duration','cadence'}
trial.VARIANTS.update({
    'core':common,
    'coreclock':common|{'clock'},
    'transit':common|{'debris'},
    'energy':common|{'debris','limited'},
    'energyclock':common|{'debris','clock','limited'},
})


def audited_move(s,lib,v,d,H,iced,stage,dt=0.):
    f=s.f
    if not dt or not f['onice'].any():
        return material.move(s,lib,v,d,H,iced,stage,dt)
    # Evaluate the actual gravitational energy on the starting support.
    area=s.mesh.area
    start=f['bed'].copy()
    def potential(h):
        return float((area*h)@(start+H+.5*h))
    initial=potential(f['onice'])
    material.move(s,lib,v,d,H,iced,stage,dt)
    final=potential((f['bed']-start)+f['onice'])
    row=s.budget_trace[-1]
    advected=row.pop('advection_basal_drop_m4')
    row['bulk_advection_drop_m4']=advected
    discrepancy=(initial-final)-(advected+row['gravity_drop_m4'])
    row['bulk_check_m4']=discrepancy
    if advected<0. or abs(discrepancy)>1.e-5+1.e-12*max(abs(initial),abs(final),advected):
        raise ArithmeticError(('bulk energy',initial,final,advected,discrepancy))


def install(variant,focus):
    ns,trace,source=base_install(variant,focus)
    if 'limited' in trial.VARIANTS[variant]:
        ns.lib.ride=ct.CDLL(str(SO)).ride
        ns.material=types.SimpleNamespace(**vars(material))
        ns.material.move=audited_move
    return ns,trace,source


def unit():
    limited=ct.CDLL(str(SO))
    from form import lib
    # Two cells. A=3 m² and 7 m², 1 m of support drop, near-instant travel.
    # With 10 m on the donor the exact equilibrium volume is 11/(1/3+1/7).
    p=np.array([0,1,2],np.int32)
    nb=np.array([1,0],np.int32)
    H=np.array([8.,0.])
    ice=np.array([True,False])
    bed=np.array([-7.,0.])
    a=np.array([3.,7.])
    lengths=np.ones(2)
    incoming=np.array([10.,0.])
    def potential(x):
        return float((a*x)@(H+bed+.5*x))
    def run(library,stock,duration,theta):
        x=stock.copy()
        u=np.array([np.cos(theta),np.sin(theta)])
        xy=np.stack((np.zeros(2),u))
        book=np.zeros(4)
        status=library.ride(2,*map(v,(p,nb,lengths,lengths,xy,a,bed,H,
                                       ice,u[0]*lengths,u[1]*lengths)),d(duration),v(x),v(book))
        assert status==0 and x.min()>=0. and abs((x-stock)@a)<1.e-10
        return x,book
    y,base=run(lib,incoming,3.e8,0.)
    # Very small recipient area can permit a numerical gain in the original law.
    a[:]=[7.,1.]
    bad,_=run(lib,incoming,7.e8,0.)
    old_loss=potential(incoming)-potential(bad)
    assert old_loss<0.
    fixed,_=run(limited,incoming,7.e8,0.)
    loss=potential(incoming)-potential(fixed)
    assert loss>=0.
    a[:]=[3.,7.]
    for theta in np.linspace(0.,2.*np.pi,37):
        z,book=run(limited,incoming,3.e8,theta)
        assert abs(book[0]-11./(1./3.+1./7.))<1.e-10
        assert abs((z+H+bed)[0]-(z+H+bed)[1])<1.e-10
        assert abs((potential(incoming)-potential(z))-book[1])<1.e-10
        blocked=np.array([1.,2.1])
        assert np.array_equal(run(limited,blocked,3.,theta)[0],blocked)
        assert np.allclose(run(limited,incoming,.05,theta)[0],
                           run(lib,incoming,.05,theta)[0],rtol=0.,atol=1.e-12)
    # Simultaneous outflow towards unequal recipients. Reverse adjacency.
    p=np.array([0,2,3,4],np.int32)
    xy=np.array([[0.,0.],[1.,1.],[1.,-1.]])
    A=np.array([5.,1.,3.])
    Z=np.array([-7.,-1.,-2.])
    h=np.array([8.,0.,0.])
    ice=np.array([True,False,False])
    l=np.full(4,np.sqrt(2.))
    states=[]
    for order in ([1,2,0,0],[2,1,0,0]):
        nb=np.array(order,np.int32)
        x=np.array([4.,1.,2.])
        before=float(x@A)
        book=np.zeros(4)
        assert limited.ride(3,*map(v,(p,nb,l,l,xy,A,Z,h,ice,np.ones(3),np.zeros(3))),
                            d(1.e5),v(x),v(book))==0
        assert abs(before-float(x@A))<1.e-11
        assert np.ptp(x+Z+h)<1.e-10 and book[1]>0.
        states.append(x)
    assert np.allclose(*states,rtol=0.,atol=1.e-12)
    data=dict(old_energy_drop_m4=old_loss,new_energy_drop_m4=loss,rotation_cases=37,
              concurrent_outlet_permutations=2)
    (LAB/'energy-unit.json').write_text(json.dumps(data,indent=2,allow_nan=False))
    print('Mechanical controls',data,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('release',type=Path)
    parser.add_argument('--variants',nargs='+',choices=trial.VARIANTS,
                        default=['core','coreclock','transit','energy','energyclock'])
    parser.add_argument('--levels',nargs='+',type=int,choices=(1,2,4,8),default=[1,2])
    parser.add_argument('--seeds',nargs='+',type=int,choices=(321492,281115),default=[321492,281115])
    parser.add_argument('--repeats',type=int,default=1)
    parser.add_argument('--unit-only',action='store_true')
    args=parser.parse_args()
    if any(b!=2*a for a,b in zip(args.levels,args.levels[1:])):
        parser.error('provide consecutive doublings')
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-shared','-fPIC',
                    str(HERE/'limited.cpp'),'-o',str(SO)],check=True)
    unit()
    if not args.unit_only:
        trial.install=install
        for seed in args.seeds:
            trial.world.Geology.cache_clear()
            for variant in args.variants:
                trial.evaluate_set(seed,args.release/str(seed)/'stage5.npz',variant,args.levels,args.repeats)
