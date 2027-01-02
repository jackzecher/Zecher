"""S6: recover exact pre-reservoir S2 forcing and all exits through one free year."""
from pathlib import Path
from types import SimpleNamespace
import sys,time,hashlib,json
import numpy as np
from inflow import group,model,setup,run
from repeat import implicit


def collect(release,supply,source,inputs,out,seed):
    start=time.monotonic()
    out.mkdir(exist_ok=True,parents=True)
    m,series=setup(release,supply,source,seed)
    x=model.start(m)
    run.restore(source/str(seed)/'state-1.npz',x)
    y=model.scratch(m)
    net=implicit.Network(m)
    g,a=group(release/str(seed)/'stage6.npz',m)
    with np.load(inputs/f'{seed}-inflow.npz') as original:
        for k,v in a.items():np.testing.assert_array_equal(v,original[k])
    n=len(a['ids'])
    a['initial']=np.bincount(g.group+1,x.pond,minlength=n+1)[1:]
    D=np.zeros((365,n+1))
    Q=np.zeros((365,n))
    store=Q.copy()
    total=np.zeros((365,19))
    errors=np.empty((365,6))
    gauges=np.lib.format.open_memmap(out/f'{seed}-stations.npy',mode='w+',dtype='float64',shape=(365,len(m.obs)))
    balance=[]
    for i in range(365):
        d=i+730
        q,r=implicit.step(m,net,x,y,series[d],d)
        gauges[i]=q[m.obs]
        errors[i]=model.verify(r)
        total[i]=r
        D[i]=np.bincount(g.part+1,y.quick+y.returns,minlength=n+1)
        Q[i]=np.bincount(g.group[g.exits],y.q[g.exits],minlength=n)
        store[i]=np.bincount(g.group+1,x.pond,minlength=n+1)[1:]
        err=[D[i].sum()-r[5]-r[12],D[i,0]+Q[i,a['down']<0].sum()-r[17]]
        balance.append(err)
        if max(abs(z) for z in err)>2.e-5+2.e-10*max(r[0],r[17]):raise ArithmeticError(err)
        if i%30==0 or i==364:
            print(seed,i,round(time.monotonic()-start,2),err,flush=True)
    gauges.flush()
    path=out/f'{seed}-inflow.npz'
    np.savez(path,**a,year=2,weight=model.WEIGHT,local=D[:,1:],direct=D[:,0],outflow=Q,
             stock=store,checks=errors,led=total)
    np.savez(out/f'{seed}-graph.npz',members=g.group,rec=m.rec,order=m.order,sea=m.sea,
             gauges=m.obs,mode=m.mode[m.obs],length=m.length[m.obs],mouths=m.info['mouths'])
    report=dict(seed=seed,sha=m.info['input_sha256'],solver=model.sha(Path(implicit.__file__)),
                basins=n,values=gauges.size,year=2,checks=np.max(abs(errors),axis=0).tolist(),
                collapse=np.max(abs(np.array(balance)),axis=0).tolist(),seconds=time.monotonic()-start)
    run.emit(path.with_suffix('.json'),report)


if __name__=='__main__':
    collect(*map(Path,sys.argv[1:-1]),int(sys.argv[-1]))
