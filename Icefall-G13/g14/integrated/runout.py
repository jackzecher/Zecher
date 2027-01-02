"""Distribute only the prism volume selected by the finite hillslope calculation."""
import argparse,ctypes as ct
from pathlib import Path
import numpy as np
from audit import SEEDS,digest,write
from gauge import read
from wedge import inputs,verify

STATS=('loose pinned retained receipt net_cut net_deposition transfers path work friction potential '
       'sweeps max_rise max_drop excess mass_error energy_error support_error').split()
RUNS=dict(mobile=(1,True),drain=(1,False),reverse=(-1,True),stationary=(0,True))

class Relax:
    def __init__(self,so):
        self.sha=digest(so)
        self.dll=ct.CDLL(str(so.resolve()))
        self.ptr=ct.POINTER(ct.c_double)
        def arr(t):return np.ctypeslib.ndpointer(dtype=t,flags='C_CONTIGUOUS')
        r,i,b=arr('f8'),arr('i4'),arr('u1')
        self.call=self.dll.settle_slabs
        self.call.argtypes=[ct.c_int]*3+[r,i,r,r,b,r]+[ct.c_double]*3+[
            ct.c_int,r,ct.c_int,ct.c_int,r,i,ct.POINTER(self.ptr),ct.c_char_p]
        self.call.restype=ct.c_int
        self.dll.free_throws.argtypes=[self.ptr]
        self.dll.free_throws.restype=None

    def settle(self,m,n,slabs,depth=1.,ratio=9.80665/15.7,dry=.68,mode=1,detail=True):
        args=[np.ascontiguousarray(getattr(m,k),dtype=t) for k,t in zip(
            'xy tri z stock wet deficit'.split(),'f8 i4 f8 f8 u1 f8'.split())]
        xy,tr,z=args[:3]
        slabs=np.ascontiguousarray(slabs,dtype='f8')
        if (n not in (1,2,4,8) or tr.shape!=(len(tr),3) or xy.shape!=(len(z),2)
            or any(a.shape!=z.shape for a in args[3:]) or slabs.shape!=(len(slabs),10)
            or any(not np.isfinite(a).all() for a in args+[slabs])):
            raise ValueError('invalid array')
        if len(slabs) and (slabs[:,:4].min()<0 or slabs[:,0].max()>=len(tr) or
                  np.any(slabs[:,:4]!=slabs[:,:4].astype(int))):
            raise ValueError('cell id')
        result=self.ptr()
        error=ct.create_string_buffer(256)
        stats=np.empty(len(STATS))
        sizes=np.zeros(3,'i4')
        code=self.call(n,len(tr),len(z),*args,depth,ratio,dry,len(slabs),slabs,mode,int(detail),
                      stats,sizes,ct.byref(result),error)
        if code:raise ArithmeticError(error.value.decode())
        data={}
        try:
            at=0
            for k,cols,num in zip(('rows','receipts','budget'),[13,5,6],sizes):
                size=int(num)*cols
                a=np.empty((num,cols))
                if size:
                    a[:]=np.ctypeslib.as_array(result,shape=(at+size,))[at:].reshape(num,cols)
                    if not np.isfinite(a).all():raise ArithmeticError('output field')
                data[k]=a
                at+=size
        finally:
            if result:self.dll.free_throws(result)
        metrics=dict(zip(STATS,stats))
        if not np.isfinite(stats).all():raise ArithmeticError('nonfinite budget')
        gross=slabs[:,5].sum()*depth
        np.testing.assert_allclose(gross,metrics['loose'],atol=1.e-5,rtol=1.e-10)
        if detail:
            log=data['budget']
            boundary=data['receipts']
            if min(log[:,1:3].min(initial=0),boundary[:,4].min(initial=0))<-1.e-8:raise ArithmeticError('negative')
            np.testing.assert_allclose(log[:,1]+log[:,3]*log[:,5],log[:,2],atol=1.e-8,rtol=0.)
            np.testing.assert_allclose([log[:,1].sum()+metrics['pinned'],log[:,2].sum(),boundary[:,4].sum()],
                  [gross,metrics['retained'],metrics['receipt']],rtol=1.e-10,atol=1.e-5)
            potential=log[:,3]@((log[:,4]+.5*log[:,5])*log[:,5])+boundary[:,3]@boundary[:,4]
            np.testing.assert_allclose(potential,-metrics['work'],rtol=1.e-9,atol=1.e-5)
            if metrics['work']+1.e-6<metrics['friction']:raise ArithmeticError('energy')
            metrics.update(independent_work_m4=-potential,boundaries=len(boundary),active_vertices=len(log))
        return metrics,data

def run(w,s,so,series,trial,out,cases):
    home=w/'slide'/str(s)/series
    parent=read(home/f'{trial}.json')
    path=home/f'{trial}.npz'
    if digest(path)!=parent['output']:raise ValueError('archive')
    m,source=inputs(w,s)
    if parent['input']!=source:raise ValueError('source')
    with np.load(path) as f:slabs=f['release']
    n=parent['n']
    params=parent['material']
    if trial=='saturated':m.deficit[:]=0.
    verify(m,n,slabs,params)
    out.mkdir(exist_ok=False,parents=True)
    solver=Relax(so)
    for label in cases:
        mode,pore=RUNS[label]
        ratio=params['water']/params['weight'] if pore else 0.
        keep=label=='mobile'
        account,data=solver.settle(m,n,slabs,depth=params['depth'],ratio=ratio,mode=mode,detail=keep)
        result=dict(seed=s,trial=trial,mode=label,raw=source['terrain'],release=parent['output'],
            n=n,solver=solver.sha,code=digest(Path(__file__)),account=account)
        if keep:
            path=out/f'{label}.npz'
            with path.open('xb') as fp:np.savez_compressed(fp,**data)
            result['archive']=digest(path)
        write(out/f'{label}.json',result)
        print(s,trial,label,*[round(account[k],5) for k in ('loose','net_cut','receipt','work','sweeps')],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('so',type=Path)
    p.add_argument('series')
    p.add_argument('trial')
    p.add_argument('out',type=Path)
    p.add_argument('cases',nargs='+',choices=RUNS)
    run(**vars(p.parse_args()))
