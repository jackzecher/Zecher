"""Check the optional pressure end member separately from passive transport."""
from types import SimpleNamespace as Simple
import argparse
import ctypes as ct
import json
import os
import sys
from stage_till import LAB
from pressure import load
import test_flux as F

if not __debug__:
    raise RuntimeError('Checks require asserts')
import numpy as np


def pressure_step(solver,bed,H0,head,years,sea=-1000.):
    H=H0.copy()
    empty=np.zeros_like(H)
    cap=np.full_like(H,10.)
    speed=np.zeros_like(H)
    report=np.zeros((3,7,F.N,F.N))
    book=np.zeros(8)
    D,ptr=F.D,F.ptr
    mechanical=bed+head
    rc=solver.pressure_ice(F.N,D(F.DX),ptr(mechanical),ptr(bed),ptr(empty),
                    ptr(empty),ptr(cap),D(years),D(50.),D(sea),D(F.GDEFORM),D(F.GSLIDE),
                    D(600.),ptr(H),ptr(speed),ptr(book),400,3,ptr(report))
    assert rc==0 and np.all(H>=0.) and np.isfinite(H).all()
    return H,speed,book,report


def projection():
    m=Simple(area=np.array([2.,4.,1.]),xy=np.array([[.5,.5],[2.,2.],[1.2,.7]]))
    H=np.zeros((3,3))
    H[1:,1:]=10.
    depth=np.array([1.,3.,4.])
    head,report=load(m,H,depth,1.)
    assert abs(report['loaded_m3']-16.)<1.e-12
    assert abs(report['without_support_m3']-2.)<1.e-12
    assert np.max(abs(.34*head[1:,1:]-np.array([[7.,3.],[3.,3.]])))<1.e-12
    assert np.sum(head[H==0.])==0.
    return report


def evaluate(base,solver):
    report=dict(projection=projection())
    X,Y=F.X,F.Y
    blank=np.zeros_like(X)
    H=np.zeros_like(X)
    H[4:-4,4:-4]=90.
    terrain=np.ascontiguousarray(-.02*X)
    loaded=pressure_step(solver,terrain,H,blank,10.)
    stock=F.step(base,terrain,H,10.,count=3,sea=-1000.)
    assert all(np.array_equal(a,b) for a,b in zip(loaded,stock))
    report['zero_reproduces_ice']=True
    # A uniform pressure load cannot itself move ice or suppress calving.
    # The entire domain receives identical pressure to exclude edge effects.
    H_low=np.zeros_like(H)
    H_low[10:-10,10:-10]=10.
    a=pressure_step(solver,blank,H_low,blank,.25,sea=20.)
    b=pressure_step(solver,blank,H_low,np.full_like(H,120.),.25,sea=20.)
    assert abs(a[2][0]-b[2][0])<=1.e-10*a[2][0] and a[2][0]>0.
    assert np.max(abs(a[0]-b[0]))<=1.e-9
    report['calved_m3']=a[2][0]
    report['calving_error_m3']=b[2][0]-a[2][0]
    # A horizontal glacier under a linear pressure gradient should see
    # the same centre speed as an identical bare tilted slab. A uniform
    # pressure offset cannot change the answer.
    gradient=.03
    plain=pressure_step(solver,-gradient*X,H,blank,.1)
    press=pressure_step(solver,blank,H,100.-gradient*X,.1)
    i=F.N//2
    def speed(obj):
        y=obj[3].mean(axis=0)
        return y[1,i,i]/y[0,i,i]
    assert speed(press)>0. and abs(speed(press)-speed(plain))<1.e-8
    report['slope_velocity_mpy']=speed(plain)
    report['pressure_velocity_mpy']=speed(press)
    # Compact symmetric load. Its excess head should thin the centre and
    # direct divergent horizontal flux, with no ice-supply change.
    size=12.*np.exp(-.5*(X*X+Y*Y)/240.**2)
    no_pressure=pressure_step(solver,blank,H,blank,2.)
    ridge=pressure_step(solver,blank,H,size,2.)
    c=F.N//2
    diff=ridge[0]-no_pressure[0]
    assert diff[c,c]<0. and np.max(diff)>0.
    avg=ridge[3].mean(0)
    margin=(X**2+Y**2)<500.**2
    work=(X*avg[1]+Y*avg[2])[margin].sum()
    assert work>0.
    err=abs(diff.sum())/H.sum()
    assert err<1.e-5
    report.update(central_delta_m=diff[c,c],peak_gain_m=diff.max(),
        change_fraction=err,radial_transport_m3py=work)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    args=p.parse_args()
    home=LAB/args.build
    report=evaluate(ct.CDLL(str(home/'engine/land.so')),
                    ct.CDLL(str(home/'engine/lagged_pressure.so')))
    print(report)
    (home/'pressure.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
