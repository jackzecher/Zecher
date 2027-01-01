"""Synthetic mesh exact solutions and nonconvergence rejection."""
from pathlib import Path
import tempfile,ctypes as ct
import numpy as np
from scipy.spatial import Delaunay
from system import isolated,root
from bench import ptr
import json

def generate(pitch,seed):
    rng=np.random.default_rng(seed)
    xy=rng.uniform(-.23,.23,size=(196,2))+np.indices((14,14)).reshape(2,-1).T
    xy*=pitch
    tri=Delaunay(xy)
    p,nb=tri.vertex_neighbor_vertices
    i=np.repeat(np.arange(len(xy)),np.diff(p))
    L=np.linalg.norm(xy[i]-xy[nb],axis=-1)
    fw=np.full(len(i),pitch)
    bed=rng.integers(-5,6,len(xy)).astype(float)
    bed[:60]=2.
    sed=rng.uniform(.1,3,len(xy))
    sed[::13]=0.
    mob=rng.uniform(.5,260.,len(xy))
    return dict(p=p,nb=nb,L=L,fw=fw,A=np.full(len(xy),pitch**2),pot=np.zeros(len(xy)),bed=bed,sed=sed,mob=mob)

def compare(lib,a,dt):
    n=len(a['A'])
    p,nb,m,A,bed,sed,pot,fw,L=(a[k] for k in ('p','nb','mob','A','bed','sed','pot','fw','L'))
    lev=bed+pot
    mask=(m>.03)&(m*dt>.05*A)&(sed>1e-4)
    i=np.repeat(np.arange(len(A)),np.diff(p));j=nb
    mask[j[mask[i]]]=True
    k=np.flatnonzero(mask[i]&mask[j]);i=i[k];j=j[k]
    eff=m*np.minimum(1.,sed/.5)*(sed>1e-4)
    mob=np.where(lev[i]>lev[j],eff[i],eff[j])
    mob=np.where(lev[i]==lev[j],.5*(eff[i]+eff[j]),mob)
    w=mob*dt*fw[k]/L[k]
    H=np.diag(A.copy())
    np.add.at(H,(i,i),w)
    np.add.at(H,(i,j),-w)
    assert np.allclose(H,H.T)
    truth=np.linalg.solve(H,A*lev)
    b=bed.copy();s=sed.copy();y=lev.copy();diag=np.zeros(8)
    def run(max_count):
        return lib.spread_pc(n,*[ptr(a[k]) for k in ('p','nb','L','fw','A','mob','pot')],ct.c_double(dt),max_count,ptr(b),ptr(s),ct.c_double(1.),ptr(diag),ptr(y))
    assert run(1)==-1 and diag[5]==1
    assert np.array_equal(b,bed) and np.array_equal(s,sed)
    niter=run(900)
    assert 0<=niter<900
    residual=float(np.max(np.abs(H@y-A*lev)/A))
    error=float(np.max(abs(y-truth)))
    rel=abs(float(((s-sed)*A).sum()))/max(1.,float((abs(s-sed)*A).sum()))
    assert error<=residual+1e-8 and residual<diag[4]
    assert rel<1.e-10 and s.min()>=0
    return dict(n=n,pitch_m=float(A[0]**.5),dt_y=dt,solver_error_vs_direct_m=error,
                true_residual_m=residual,threshold_m=diag[4],iterations=niter,unequal_ties=int(diag[2]),
                relative_sediment_residual=rel,rejected_cap_without_commit=True)
if __name__=='__main__':
    rows=[]
    with tempfile.TemporaryDirectory() as folder:
        lib=isolated(Path(folder))
        for seed in [281115,321492]:
            for pitch,dt in [(120,25000),(120,5000),(60,5000),(30,1750),(20,400),(20,5000)]:
                rows.append(dict(seed=seed,**compare(lib,generate(float(pitch),seed),dt)))
    out=root/'evidence/solver/direct-controls.json'
    out.write_text(json.dumps(rows,indent=2)+'\n')
    print(len(rows),'direct controls. Maximum deviation',max(r['solver_error_vs_direct_m'] for r in rows))
