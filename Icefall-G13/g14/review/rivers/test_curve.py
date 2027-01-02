"""Curvature on finer points: a broad dome reads the same as on 20 m points, a small ripple hardly at all."""
import sys,os,types,numpy as np
S=os.environ['COAST_WORK'];B=sys.argv[1];sys.path.insert(0,S+'/gpt/Icefall-G13/g14/integrated')
from pathlib import Path
import grow
cls,plan=grow.engine(Path(B).resolve());import form,river
from scipy.spatial import Delaunay
v=form.v;lib=form.lib
def mesh(sp,n,seed):
    g=np.random.default_rng(seed);p=(np.indices((n,n)).reshape(2,-1).T+.5+g.uniform(-.35,.35,(n*n,2)))*sp;T=Delaunay(p).simplices;e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]]),1),axis=0);N=len(p);i,j=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]];o=np.lexsort((j,i));return types.SimpleNamespace(xy=p.copy(),N=N,nb=j[o].astype('i4'),p=np.r_[0,np.cumsum(np.bincount(i,minlength=N))].astype('i4'),area=np.full(N,sp*sp),tri=T)
from scipy.spatial import cKDTree
C=mesh(18.4615,40,1);M=mesh(4.61538,160,2);M.m=np.full(M.N,4,'i4');own=cKDTree(C.xy).query(M.xy)[1];M.sq=types.SimpleNamespace(M=C,own=own,many=np.arange(M.N))
c0=C.xy-369;f0=M.xy-369;mid=(np.abs(f0)<230).all(1);midc=(np.abs(c0)<230).all(1)
def k(z,opt):
    river.OPT=opt;c=np.empty(M.N);lib.curvature13(M.N,v(M.p),v(M.nb),v(M.xy),v(z),v(c));river.curve(M,lib,z,c);return c[mid]
dome=lambda q:-.005*(q**2).sum(1);rip=lambda q:.3*np.sin(2*np.pi*q[:,0]/16.)
a=np.empty(C.N);z=dome(c0);lib.curvature13(C.N,v(C.p),v(C.nb),v(C.xy),v(z.copy()),v(a))
print('dome: on 20 m points %.4f, finer points felt point to point %.4f, felt over 20 m %.4f (spread %.4f)'%(a[midc].mean(),k(dome(f0).copy(),'').mean(),k(dome(f0).copy(),'k').mean(),k(dome(f0).copy(),'k').std()));print('ripple 0.3 m high, 16 m long: felt point to point, spread %.3f; over 20 m %.3f'%(k(rip(f0).copy(),'').std(),k(rip(f0).copy(),'k').std()))
assert abs(k(dome(f0).copy(),'k').mean()/a[midc].mean()-1)<.05 and k(dome(f0).copy(),'k').std()<.004;print('curvature rule passes')
