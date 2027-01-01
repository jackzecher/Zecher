"""One-way, lagged mantle pressure sensitivity. Keep climate, calving, exposed
geometry, basal curvature and the solid inventory independent of load head."""
import argparse
import ctypes as ct
import hashlib
import os
from pathlib import Path
import subprocess
from stage_till import HERE,LAB,once


def observed_pressure(src):
    # Same accepted ice observer, a separate input for true ground geometry.
    # Only the mechanical pressure potential sees the column head in b.
    preamble=src[:src.index('#include "watershed.hpp"')]
    defs=src[src.index('#ifndef TOL1'):src.index('X int glacier(')]
    i=src.index('X int observe_ice(')
    j=src.index('// ---- raster helpers',i) if '// ---- raster helpers' in src[i:] else src.index('#include "equilibrate.cpp"',i)
    body=src[i:j]
    body=once(body,'X int observe_ice(I n,D dx,const D*b,',
                   'X int pressure_ice(I n,D dx,const D*b,const D*terrain,')
    body=once(body,'D dp=sea-b[k]','D dp=sea-terrain[k]')
    a=body.index('bxx=(b[k+1]')
    b=body.index('D cv=ax*ax',a)
    body=once(body,body[a:b],body[a:b].replace('b[','terrain['))
    return preamble+defs+body


def compile_pressure(path):
    if path.resolve()!=path.absolute() or path.parent!=LAB:
        raise ValueError('Only a local till build is supported')
    root=path/'engine'
    body=observed_pressure((root/'land.cpp').read_text())
    with (root/'lagged_pressure.cpp').open('x') as out:
        out.write(body)
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-march=native',
        '-fno-math-errno','-fopenmp','-shared','-fPIC','lagged_pressure.cpp',
        '-o','lagged_pressure.so'],cwd=root,check=True)
    print('Built lagged pressure sensitivity',hashlib.sha256(body.encode()).hexdigest())


def load(M,H,depth,dx):
    import numpy as np
    n=H.shape[0]
    if H.shape!=(n,n) or not np.isfinite(H).all() or not np.all(depth>=0.):
        raise ValueError('Bad load or ice field')
    ids=np.flatnonzero(depth)
    q=M.xy[ids]/dx-.5
    x,y=q.T
    ix,iy=np.floor(q).astype(np.int64).T
    fx,fy=x-ix,y-iy
    nodes=[]
    weights=[]
    for i,j,f in ((0,0,(1.-fx)*(1.-fy)),(1,0,fx*(1.-fy)),(0,1,(1.-fx)*fy),(1,1,fx*fy)):
        idx=np.clip(iy+j,0,n-1)*n+np.clip(ix+i,0,n-1)
        nodes.append(idx)
        weights.append(f*(H.ravel()[idx]>5.))
    norm=sum(weights)
    volume=depth[ids]*M.area[ids]
    supported=norm>0.
    background=volume[~supported].sum()
    source=volume[supported].sum()
    adjusted=np.divide(volume,norm,where=supported,out=np.zeros_like(volume))
    # Bilinear area-weighted scatter restricted to the supporting ice.
    projected=np.zeros(n*n)
    for p,w in zip(nodes,weights):
        projected+=np.bincount(p,weights=adjusted*w,minlength=n*n)
    residual=projected.sum()-source
    if abs(residual)>1.e-8+1.e-10*source:
        raise ArithmeticError(('load projection',residual))
    head=projected.reshape((n,n))/(dx*dx*.34)
    return head,dict(surface_m3=volume.sum(),loaded_m3=source,without_support_m3=background,
                   pressure_projection_m3=residual,peak_head_m=head.max(),
                   peak_weight_ratio=np.divide(head,H,where=H>0.,out=np.zeros_like(H)).max())


def inject(src):
    src=once(src,'        s._moments=None','        s._moments=None\n        s._pressure=None')
    src=once(src,'        lib.observe_ice(m,d(dx),v(b),','''        mantle=s.f.get('onice',np.zeros(M.N))
        pressure_head,s._pressure=pressure.load(M,H,mantle,dx)
        mechanical=b+pressure_head
        pressure_solver.pressure_ice(m,d(dx),v(mechanical),v(b),''')
    src=once(src,'        s.H=H; s.icebook=bk;', '''        s._pressure['remaining_unsupported_m3']=float((pressure_head*(H<=5.)).sum()*dx*dx*.34)
        s.H=H; s.icebook=bk;''')
    return src


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    args=p.parse_args()
    if not args.build.replace('-','').isalnum():
        raise ValueError('Use a local build')
    compile_pressure(LAB/args.build)
