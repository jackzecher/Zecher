"""Replay the coupled response under two builds without amending the G13 caller."""
from pathlib import Path
import sys,time,ctypes as ct,hashlib,json
import numpy as np
import history
from capture import snapshot,WRITES,KEYS
from joint import module,solve
from stages import digest


def advance(src,build,ref,output,seed,draw):
    old=history.setup
    lib=src/'c12/joint.so'
    so=module(lib)
    steps=0
    def bind(root,r,d):
        _,form,folder=old(root,r,d)
        def fn(n,*args):
            nonlocal steps
            steps+=1
            first=time.perf_counter()
            x=snapshot(np,n,args)
            trace=[]
            try:
                label=np.zeros(n,bool)
                info,y=solve(so,x,'full',label,trace)
                if not info['ok']:raise ArithmeticError('C12: outer iteration failed')
                valid=(x['mode']==0)&(x['ocean']==0)
                i=np.flatnonzero(valid&valid[x['rec']])
                j=x['rec'][i]
                a=x['bed'][i]-x['bed'][j]
                b=y['bed'][i]-y['bed'][j]
                clean=(a>=0)&(b<0)
                info.update(step=steps,year=-11000000+25000*steps,initial=digest(x['bed']),
                            after=digest(y['bed']),eligible=int((a>=0).sum()),adverse=int((b<0).sum()),
                            new=int(clean.sum()),beyond=int(((a>=0)&(b<-.08)).sum()),
                            exposure_m=float(-b[clean].min()) if np.any(clean) else 0.,
                            seconds=time.perf_counter()-first)
                with (output/'response.jsonl').open('a') as f:
                    print(json.dumps(info,allow_nan=False),file=f)
            except BaseException as e:
                np.savez(output/'failed.npz',**x)
                (output/'failed.json').write_text(json.dumps(dict(step=steps,trace=trace,
                    bed=digest(x['bed']),error=repr(e)),allow_nan=False)+'\n')
                raise
            # G13 writes are all contiguous doubles. Keep temporary outputs
            # separate until passing every test, including the ledger.
            for key in WRITES:
                raw=ct.cast(args[KEYS.index(key)],ct.POINTER(ct.c_double))
                np.ctypeslib.as_array(raw,shape=y[key].shape)[:]=y[key]
            return y['passes']
        form.lib.fluvial13=fn
        return np,form,folder
    history.setup=bind
    try:history.run(build,ref,output,src/'acc.so',draw,seed,'original',1,332)
    finally:
        history.setup=old
        if output.exists():
            (output/'binary.json').write_text(json.dumps(dict(column=hashlib.sha256(lib.read_bytes()).hexdigest(),
                                                    calls=steps))+'\n')


if __name__=='__main__':advance(*map(Path,sys.argv[1:5]),*map(int,sys.argv[5:]))

