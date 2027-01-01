"""Mechanical counterexamples for stock G13 slide routing versus finite storage."""
import argparse
import ctypes as ct
import json
import os
import sys
from stage_till import LAB

if not __debug__:
    raise RuntimeError('Checks require asserts')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np

D=ct.c_double


def ptr(x):
    assert x.dtype in (np.float64,np.int32) and x.flags.c_contiguous
    return x.ctypes.data_as(ct.c_void_p)


def slide(lib,H,modern=False,angle=0.,length=30.,cover=0.,glide=.10):
    n=3
    p=np.array([0,1,3,4],dtype='i4')
    nb=np.array([1,0,2,1],dtype='i4')
    xy=np.column_stack((np.arange(n)*length*np.cos(angle),np.arange(n)*length*np.sin(angle)))
    dist=np.full(4,length,dtype=float)
    area=np.full(3,length*length,dtype=float)
    friction=np.ones(n)
    cohesion=np.full(n,30000.)
    ice=np.array([0.,0.,float(H)])
    mantle=np.array([0.,0.,float(cover)])
    bed=np.array([108.,32.,0.])
    source=bed.copy()
    on=np.zeros(n)
    up=np.zeros(n)
    sed=np.zeros(n)
    slid=np.zeros(n)
    scar=np.zeros(n)
    book=np.zeros(8)
    diag=np.zeros(16)
    # A steep release at one end. The lower glacier's bare bed is 32 m
    # below the middle node. It can have a free surface above the crest.
    k=lib.slides_contact if modern else lib.slides
    tail=[ptr(mantle),D(glide),ptr(diag)] if modern else []
    code=k(n,*map(ptr,(p,nb,xy,dist,area,cohesion,friction)),
           D(-np.sin(angle)),D(np.cos(angle)),D(26500.),D(1.e5),D(2500.),D(.62),
           ct.c_uint64(1729),D(-250.),*map(ptr,(ice,on,up,bed,sed,slid,scar,book)),
           D(1.e9),D(3600.),D(.68),D(.15),D(150.),*tail)
    if code<0:
        raise ArithmeticError(('slide',code))
    imbalance=float(area@(bed-source)+on.sum())
    before=.5*(area@source**2)
    after=.5*(area@bed**2)+on@(bed+ice+mantle+.5*on/area)
    assert abs(imbalance)<1.e-8+1.e-10*book[1]
    assert book[0]>=1.
    return dict(H=H,slide_volume_m3=book[1],ice_landing_m3=float(on.sum()),
       bed_delta_m=(bed-source).tolist(),on_ice_depth_m=(on/area).tolist(),budget_m3=imbalance,
       gain_m4=after-before,equivalent_lift_m=(after-before)/book[1],diag=diag.tolist())


def controls(lib):
    before=slide(lib,150.)
    assert before['gain_m4']>0. and before['ice_landing_m3']>0.
    output=dict(stock=before)
    print('Stock impossible lift',before,flush=True)
    if hasattr(lib,'slides_contact'):
        after=slide(lib,150.,modern=True)
        assert after['gain_m4']<=0. and after['ice_landing_m3']==0.
        for theta in np.linspace(-np.pi,np.pi,37):
            covered=slide(lib,150.,modern=True,angle=theta)
            assert covered['ice_landing_m3']==0.
            assert abs(covered['gain_m4']-after['gain_m4'])<1.e-6
            ordinary=slide(lib,15.,modern=True,angle=theta)
            assert ordinary['ice_landing_m3']>0. and ordinary['gain_m4']<0.
            blocked=slide(lib,15.,modern=True,angle=theta,cover=125.)
            assert blocked['ice_landing_m3']==0.
        output.update(contact=after,open_route=ordinary,covered=blocked,rotations=37)
        print('Contact',after)
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build')
    args=parser.parse_args()
    path=LAB/args.build
    obj=controls(ct.CDLL(str(path/'engine/land.so')))
    (path/'contact.json').write_text(json.dumps(obj,indent=1,allow_nan=False)+'\n')
