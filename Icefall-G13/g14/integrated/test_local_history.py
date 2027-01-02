"""Compare the production observer with the instrumented controls, at the ABI boundary."""
from pathlib import Path
import argparse,ctypes as ct
import numpy as np
from local_history import verify,Checked
from audit import write,digest
from test_forks import problem

def check(w,out):
    verify(w)
    run=Checked(ct.CDLL(str(w.resolve()/'law/probe.so')))
    cases=[]
    for n in (1,7,31,127):
        for index in range(24):
            args,profile,(z,loose,flux)=problem(n,index)
            x=[a.ctypes.data_as(ct.c_void_p) if isinstance(a,np.ndarray) else a for a in args]
            code,report,audit=run.call(x,profile)
            bed,stock,load,b=args[18:22]
            assert not audit['wrong'] and not audit['over']
            assert audit['crossing']==report['across']
            assert np.max(np.abs(bed-z))<=1.e-8 and np.max(np.abs(stock-loose))<=1.e-8
            assert abs(b[0]+b[1]-b[2])<=1.e-7 and abs(load.sum()-flux)<=1.e-7
            assert b[4]==b[5]==0
            cases.append(audit)
    result=dict(build=digest(w/'local.json'),test=digest(Path(__file__)),count=len(cases),
          totals={k:sum(c[k] for c in cases) for k in ('positive','rock','crossing','wrong','over')},
          max_passes=max(c['passes'] for c in cases),peak_m=max(c['peak_m'] for c in cases))
    write(out,result);print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('out',type=Path)
    check(**vars(p.parse_args()))
