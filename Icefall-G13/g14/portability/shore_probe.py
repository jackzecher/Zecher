"""Save every shore input on the unmodified R1 histories, then repeat a single operator exactly."""
from pathlib import Path
import argparse,os,sys,json
from probe import sha


def setup(build,root,n):
    if n>1:
        os.environ.update(OPENBLAS_CORETYPE='NEHALEM',NPY_DISABLE_CPU_FEATURES=
           'AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX2,FMA3,F16C,AVX')
    folder=root/f'full{n}'
    eng=build.resolve()/'engine'
    spec=json.loads((folder/'audit.json').read_text())
    target=eng/'land.so' if n%2==0 else (folder/'portable.so').resolve()
    assert sha(target.read_bytes())==spec['binary'] and spec['seed']==281115
    os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',
        NUMEXPR_NUM_THREADS='1',MESH='0',ICE_DRIFT_MODE='standard',LANDSO=str(target))
    sys.path.insert(0,str(eng))
    import numpy as np,form
    return np,form,folder


def replay(np,form,f):
    metrics=np.empty(8)
    bed,sed=f['bed'].copy(),f['sed'].copy()
    arrays=[f[k] for k in ['p','nb','L','fw','area','mob','pot']]
    v=form.v
    k=form.lib.spread_pc(len(bed),*map(v,arrays),form.d(25000.),900,v(bed),v(sed),form.d(1.),v(metrics))
    assert k>=0 and metrics[3]<metrics[4]
    return bed,sed,metrics


def main(build,root,work,n):
    np,form,folder=setup(build,root,n)
    work.mkdir(parents=True,exist_ok=True)
    m=form.Island(281115,work,log=False);m.pitch=120.;m.start(120.,-1.1e7)
    ref=np.load(folder/'bed.npy',mmap_mode='r')
    for step in range(1,74):
        watch=step in (9,50,73)
        if watch:
            data={}
            def capture(frame,event,arg):
                if frame.f_code is not form.Island.advance.__code__:return None
                if event=='line' and frame.f_lineno==226:
                    l=frame.f_locals
                    for k in ('bed','sed'):data[k]=m.f[k].copy()
                    for k in ('p','nb','fw','L','area','xy'):data[k]=getattr(m.mesh,k)
                    for k in ('mob','nbo','ocean','depth','oc2','w','sea'):data[k]=l[k]
                    zone=((l['depth']<25)&(l['oc2']==1)|l['nbo'])&(data['bed']<l['sea']+4)
                    data['pot']=form.shoreface(m.mesh,l['src'],data['bed'],l['sea'],zone,m.pitch)
                return capture
            sys.settrace(capture)
        try:m.advance(25000.)
        finally:sys.settrace(None)
        np.testing.assert_array_equal(m.f['bed'],ref[step])
        if watch:
            b,z,met=replay(np,form,data)
            np.testing.assert_array_equal(b,m.f['bed'])
            np.testing.assert_array_equal(z,m.f['sed'])
            print(n,step,met,flush=True)
            if n>0:
                for k in ('p','nb','L','fw','area','xy'):del data[k]
            np.savez(work/f'a{n}-{step}.npz',**data,result=b,cover=z,diagnostics=met)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('build','root','work'):p.add_argument(k,type=Path)
    p.add_argument('n',type=int,choices=range(4))
    main(**vars(p.parse_args()))
