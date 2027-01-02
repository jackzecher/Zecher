"""Continue S2 for one year, no within-year reset. Compare stored S1 at like precision."""
from pathlib import Path
import sys,time
import numpy as np
from repeat import setup, model, implicit, run, refine


def annual(release,supply,source,out,seed):
    out.mkdir(parents=True,exist_ok=True)
    m,series=setup(release,supply,source,seed)
    net=implicit.Network(m)
    state=model.start(m)
    run.restore(source/str(seed)/'state-1.npz',state)
    work=model.scratch(m)
    q0=np.load(source/str(seed)/'q-2.npy',mmap_mode='r')
    ledger=np.load(source/str(seed)/'year-2.npz')['budgets']
    q1=np.empty_like(q0)
    rows=np.empty_like(ledger)
    err=np.zeros(6)
    w=m.length[m.obs]*(m.mode[m.obs]==0)
    start=time.monotonic()
    for i in range(365):
        d=730+i
        q,v=implicit.step(m,net,state,work,series[d],d)
        if np.min(q)<0. or not np.isfinite(q).all():raise ValueError('negative')
        err=np.maximum(err,abs(model.verify(v)))
        q1[i]=q[m.obs]
        rows[i]=v
        n=i+1
        if n%30==0 or n in (1,365):
            a=refine.comparison((q0[:n].astype(float),ledger[:n]),(q1[:n].astype(float),rows[:n]),w)
            b=dict(days=n,seed=seed,elapsed=time.monotonic()-start,max_ledger=err.tolist(),
                   source=m.info['input_sha256'],driver=model.sha(Path(__file__)),solver=model.sha(Path(implicit.__file__)),
                   compared=a,iterations=np.max(net.stats,axis=0).tolist())
            run.emit(out/f'{seed}-annual.json',b)
            print(seed,n,round(b['elapsed'],1),a['ratio'],flush=True)
    np.save(out/f'{seed}-annual.npy',q1)
    np.savez(out/f'{seed}-budgets.npz',s1=ledger,s2=rows)


if __name__=='__main__':
    annual(*map(Path,sys.argv[1:5]),int(sys.argv[5]))
