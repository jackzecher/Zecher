"""Compare passive labels against the original uninstrumented solver."""
from pathlib import Path
import ctypes as ct
import tempfile, unittest
import numpy as np
import ledger as l


def grid(case, step=20.):
    nx,ny=31,17
    n=nx*ny
    y,x=np.indices((ny,nx),dtype=np.int32).reshape(2,-1)
    xy=np.ascontiguousarray(np.stack((x,y),axis=1)*step)
    g=np.arange(n,dtype=np.int32).reshape(ny,nx)
    f,t=np.r_[g[:,1:].ravel(),g[1:].ravel()],np.r_[g[:,:-1].ravel(),g[:-1].ravel()]
    src,dst=np.r_[f,t],np.r_[t,f]
    indices=np.argsort(src,kind='stable')
    p=np.r_[0,np.cumsum(np.bincount(src))].astype(np.int32)
    nb=dst[indices]
    length=np.full(len(src),step)
    area=np.full(n,step*step)
    bed=-np.ones(n)*2.
    ocean=(x>0).astype('u1')
    rim=(x==nx-1).astype('u1')
    ice=np.zeros(n)
    rec=np.arange(n,dtype=np.int32)
    rec[x==0]+=1
    q=np.zeros(n)
    q[x==0]=3.156e7
    expo=x*.6/nx
    load=np.zeros(n)
    load[(x==1)&(y==ny//2)]=16420.
    load[(x==10)&(y==ny//2)]=800.
    load[(x==nx-1)&(y==ny//2)]=20.
    if case in ('wall','ice','gap'):
        bed[x==14]=2.
        if case in ('ice','gap'):
            gate=(x==14)&(y==ny//2)
            bed[gate]=-.2
            if case=='ice':ice[gate]=2.
    elif case=='empty':
        load.fill(0.)
    elif case!='open':raise ValueError(case)
    return (p,nb,xy,length,length,area,ocean,rim,ice,rec,q,expo,load),bed


def verify(lib, case,coarse):
    fields,bed=grid(case)
    n=len(bed)
    area,load=fields[5],fields[-1]
    sed=np.zeros(n)
    book=np.zeros(8)
    args=[n,*map(l.v,fields),ct.c_double(coarse),ct.c_double(0.),l.v(bed),l.v(sed),l.v(book)]
    rng=np.random.default_rng(4801124)
    some=load*rng.uniform(0,1,n)
    initial=bed.copy()
    zero,full,partial,rest=[l.measure(lib,args,t) for t in (load*0,load,some,load-some)]
    np.testing.assert_array_equal(initial,bed)
    lib.mouths13(*args)
    for run in [zero,full,partial,rest]:
        for a,b in zip(run[:3],(bed,sed,book)):
            np.testing.assert_array_equal(a,b)
    np.testing.assert_allclose(zero[3][:,:5],0.,atol=0.,rtol=0.)
    np.testing.assert_allclose(partial[3][:,:5]+rest[3][:,:5],full[3][:,:5],atol=1.e-10,rtol=1.e-11)
    result=full[3]
    np.testing.assert_allclose(result[:,0]+result[:,1],area*(bed-initial),atol=1.e-8,rtol=1.e-10)
    np.testing.assert_allclose(result[:,4],result[:,5],atol=1.e-10)
    np.testing.assert_allclose(result.sum(axis=0)[:5],book[[1,2,5,6,4]],atol=1.e-8,rtol=1.e-10)
    if case in ('ice','wall'):
        assert book[4]==17220.
    elif case in ('open','gap'):
        assert book[4]==0. and book[0]>=20.
    with np.testing.assert_raises(ValueError):
        l.measure(lib,args,load+100.)
    return max(abs(x) for run in [zero,full,partial,rest] for x in run[4])


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        lib=l.build(Path(td))
        records=[verify(lib,c,f) for c in ['open','empty','wall','gap','ice'] for f in [0.,.42,1.]]
        print('PASS',len(records),'fixtures x 4 labels, maximum source-by-class residual (m3)',max(records))
