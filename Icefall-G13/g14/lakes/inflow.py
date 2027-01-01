"""S4. Contract daily supply at exact native basin perimeters without changing aquifer or atmospheric state."""
from pathlib import Path
import sys,time,json,hashlib
from types import SimpleNamespace
import numpy as np
from numba import njit
from census import parts
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'transient'))
from repeat import setup,run,model


@njit(cache=True)
def assignment(order,rec,labels):
    result=labels.copy()
    for v in order[::-1]:
        if result[v]<0:result[v]=result[rec[v]]
    return result


def group(raw,m):
    with np.load(raw) as f:
        p,nb,ice=f['p'],f['nb'],f['l_H']
    def near(i):return nb[p[i]:p[i+1]]
    keep=(m.stage>m.bed+np.where(ice>5,ice,0.))&~m.sea
    pools=sorted(parts(np.flatnonzero(keep),near),key=lambda x:x[0])
    group=np.full(len(m.area),-1,np.int32)
    for j,ids in enumerate(pools):group[ids]=j
    part=assignment(m.order,m.rec,group)
    outlets=[]
    terminals=[]
    for ids in pools:
        exits=ids[~np.isin(m.rec[ids],ids)]
        sill=np.unique(m.rec[exits])
        assert len(sill)==1
        outlets.append(exits)
        terminals.append(sill[0])
    terminal=np.array(terminals)
    downstream=part[terminal]
    rank=np.empty_like(m.rec)
    rank[m.order]=np.arange(len(rank))
    order=np.argsort(rank[terminal])
    places=np.argsort(order)
    assert np.all((downstream==-1)|(places<places[downstream]))
    def bypond(x):return np.bincount(group[keep],x[keep],minlength=len(pools))
    area=bypond(m.area)
    local=bypond(m.pet*m.area)/area
    old_area=bypond(m.footprint)
    old_pet=np.divide(bypond(m.footprint*m.pet),old_area,out=np.zeros_like(area),where=old_area>0)
    node=np.concatenate(outlets)
    return SimpleNamespace(group=group,part=part,exits=node),dict(
        ids=np.array([ids[0] for ids in pools]),spill=terminal,down=downstream,order=order,
        old_area=old_area,old_cap=bypond(m.volume),old_width=bypond(m.sill),old_pet=old_pet,pet=local)


def collect(release,supply,source,out,seed):
    out.mkdir(exist_ok=True,parents=True)
    tic=time.monotonic()
    m,series=setup(release,supply,source,seed)
    x=model.start(m)
    run.restore(source/str(seed)/'state-1.npz',x)
    y=model.scratch(m)
    g,a=group(release/str(seed)/'stage6.npz',m)
    n=len(a['ids'])
    q0=np.load(source/str(seed)/'q-2.npy',mmap_mode='r')
    a['initial']=np.bincount(g.group+1,x.pond,minlength=n+1)[1:]
    D=np.zeros((365,n+1))
    Q=np.zeros((365,n))
    store=Q.copy()
    errors=np.zeros((365,6))
    total=np.empty((365,19))
    balance=[]
    for i in range(365):
        d=730+i
        q,r=model.advance(m,x,y,series[d],d)
        np.testing.assert_array_equal(q[m.obs].astype('f4'),q0[i])
        errors[i]=model.verify(r)
        total[i]=r
        D[i]=np.bincount(g.part+1,y.quick+y.returns,minlength=n+1)
        Q[i]=np.bincount(g.group[g.exits],y.q[g.exits],minlength=n)
        store[i]=np.bincount(g.group+1,x.pond,minlength=n+1)[1:]
        # At terminal basins, the exact S1 discharges plus the direct
        # complement deliver the entire marine export.
        err=[D[i].sum()-r[5]-r[12],D[i,0]+Q[i,a['down']<0].sum()-r[17]]
        balance.append(err)
        if max(abs(z) for z in err)>2.e-5+2.e-10*max(r[0],r[17]):raise ArithmeticError(err)
        if i%30==0:print(seed,i,round(time.monotonic()-tic,2),err,flush=True)
    path=out/f'{seed}-inflow.npz'
    np.savez(path,**a,year=2,weight=model.WEIGHT,local=D[:,1:],direct=D[:,0],outflow=Q,
             stock=store,checks=errors,led=total)
    report=dict(seed=seed,sha=m.info['input_sha256'],basins=n,values=q0.size,
                checks=np.max(abs(errors),axis=0).tolist(),collapse=np.max(abs(np.array(balance)),axis=0).tolist(),
                seconds=time.monotonic()-tic)
    run.emit(path.with_suffix('.json'),report)
    print(report,flush=True)


if __name__=='__main__':
    collect(*map(Path,sys.argv[1:-1]),int(sys.argv[-1]))
