"""A moving pulse has a known centroid in uniform, unidirectional ice flow.
Measure numerical spreading, mesh orientation error and joint rotation."""
import argparse
import ctypes as ct
import json
import os
import sys
from types import SimpleNamespace as Simple
from stage_till import LAB
import test_till as T

if not __debug__:
    raise RuntimeError('Checks require asserts')
import numpy as np
from scipy.spatial import Delaunay


def delaunay(n,seed):
    axis=np.linspace(-1600.,1600.,n+1)
    pts=np.stack(np.meshgrid(axis,axis),-1).reshape((-1,2))
    interior=np.all(abs(pts)<1600.,axis=1)
    pts[interior]+=np.random.default_rng(seed).uniform(-.25,.25,(interior.sum(),2))*3200./n
    mesh=Delaunay(pts)
    tri=mesh.simplices
    a,b,c=(pts[tri[:,j]] for j in range(3))
    dx,dy=b-a,c-a
    cr=dx[:,0]*dy[:,1]-dx[:,1]*dy[:,0]
    assert np.all(cr>0.)
    A=np.bincount(tri.ravel(),np.repeat(cr/6.,3))
    # Replicate the native dual conductances, including the .02 cotangent
    # floor. This test leaves them visible rather than correcting the grid.
    I=[];J=[];C=[]
    for k in range(3):
        i,j=tri[:,(k+1)%3],tri[:,(k+2)%3]
        centre=pts[tri[:,k]]
        I.append(i);J.append(j)
        C.append(((pts[i]-centre)*(pts[j]-centre)).sum(1)/(2*cr))
    i,j=map(np.concatenate,(I,J))
    npts=len(A)
    keys=np.minimum(i,j).astype('i8')*npts+np.maximum(i,j)
    distinct,index=np.unique(keys,return_inverse=True)
    w=np.bincount(index,weights=np.concatenate(C))
    i,j=distinct//npts,distinct%npts
    src,dst=np.r_[i,j],np.r_[j,i]
    rank=np.lexsort((dst,src))
    src,dst=src[rank],dst[rank]
    L=np.linalg.norm(pts[dst]-pts[src],axis=1)
    return Simple(N=npts,p=np.r_[0,np.bincount(src,minlength=npts).cumsum()].astype('i4'),
                  xy=pts,nb=dst.astype('i4'),fw=np.maximum(.02,np.r_[w,w][rank])*L,
                  L=L,area=A,clipped=int((w<.02).sum()))


def position(F,m,angle):
    unit=np.array((np.cos(angle),np.sin(angle)))
    ortho=np.array((-unit[1],unit[0]))
    standard=90.
    initial=np.exp(-(m.xy*m.xy).sum(1)/(2.*standard**2))
    initial/=initial@m.area
    v=40.
    bed=np.ascontiguousarray(-.04*(m.xy@unit))
    row=T.case(F,m,vx=unit[0]*v,vy=unit[1]*v,internal=initial,bed=bed,years=8.,interval=.125)
    mass=m.area@row.c
    assert abs(mass-1.)<1.e-10 and not row.land.any() and not row.s.any()
    centre=(initial*m.area)@m.xy
    end=(row.c*m.area)@m.xy
    radial=radial0=0.
    for data,origin in ((initial,centre),(row.c,end)):
        displacement=m.xy-origin
        variance=(data*m.area)@(displacement**2).sum(1)
        if data is initial: radial0=variance
        else:radial=variance
    boundary=float((row.c*m.area)[np.any(abs(m.xy)>1400.,axis=1)].sum())
    return dict(degrees=float(np.degrees(angle)),mass=mass,
        error_parallel_m=(end-centre)@unit-320.,
        error_transverse_m=(end-centre)@ortho,
        initial_rms_radius_m=np.sqrt(radial0),final_rms_radius_m=np.sqrt(radial),
        expansion_m2=radial-radial0,near_boundary=boundary),row.c


def check(lib):
    out=[]
    for n in (20,40,80,160):
        m=delaunay(n,1837)
        profiles=[]
        delta=0.
        for angle in np.arange(12)*np.pi/6.:
            row,c=position(lib,m,angle)
            profiles.append(row)
            if not angle:
                original=m.xy.copy()
                theta=.392
                ca,sa=np.cos(theta),np.sin(theta)
                m.xy=original@np.array([[ca,sa],[-sa,ca]])
                _,rotated=position(lib,m,theta)
                delta=float(abs(c-rotated)@m.area)
                m.xy=original
                assert delta<1.e-10
        errors=np.array([np.hypot(r['error_parallel_m'],r['error_transverse_m']) for r in profiles])
        out.append(dict(pitch=3200./n,clipped_edges=m.clipped,co_rotation_l1=delta,
            mean_centroid_error_m=float(errors.mean()),max_centroid_error_m=float(max(errors)),
            max_boundary_mass=max(r['near_boundary'] for r in profiles),
            mean_expansion_m2=float(np.mean([r['expansion_m2'] for r in profiles])),
            profiles=profiles))
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build')
    args=parser.parse_args()
    path=LAB/args.build
    sys.path.insert(0,str(path/'engine'))
    import stores
    T.stores=stores
    rows=check(ct.CDLL(str(path/'engine/land.so')))
    (path/'irregular.json').write_text(json.dumps(rows,indent=1,allow_nan=False)+'\n')
    for row in rows: print({k:v for k,v in row.items() if k!='profiles'})
    assert rows[-1]['max_centroid_error_m']<rows[0]['max_centroid_error_m']
    assert all(a['mean_expansion_m2']>b['mean_expansion_m2'] for a,b in zip(rows,rows[1:]))
