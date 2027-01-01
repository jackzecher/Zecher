"""C3. Hold last-call geometry, vegetation cohorts, driver duration and forcings fixed."""
import ctypes as ct
import json
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import numpy as np
from krylov import GMRES
from finite import solve,graph
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'regolith'))
from audit import cohort,sha,content
from inventory import bands


def run(release,veg,work,acc,out,seed,exclude=None):
    seed=int(seed)
    folder=work/str(seed)
    log=json.loads((folder/'replay.json').read_text())
    build=work/'build'/'engine'
    for name,digest in log['code'].items():
        assert sha(build/name)==digest
    os.environ.pop('LANDSO',None)
    sys.path.insert(0,str(build.resolve()))
    import form
    t0=time.perf_counter()
    ids,groups,hashes=cohort(release,veg,seed)
    assert all(log[k]==v for k,v in hashes.items())
    assert all(not row['unequal'] for row in log['advances'])
    control=log['trace']['spread']
    assert sha(folder/'spread.npz')==control['input_sha256']
    with np.load(folder/'spread.npz') as f:
        c=dict(f)
    with np.load(release/str(seed)/'stage6.npz') as f:
        assert f['led'][-1,1]==0. and f['led'][-1,2]==400.
        fixed=f['f_bed']
        soil=(f['l_mode']==0)&(f['l_ocean']==0)
        assert np.array_equal(ids,np.flatnonzero(soil&(fixed>=200.)&(fixed<600.)))
        for k in ('p','nb','L','fw','area','xy'):c[k]=f[k]
    n=len(fixed)
    c['pot']=form.shoreface(SimpleNamespace(N=n,**c),None,c['bed'],0.,c['zone'],20.)
    del c['xy']
    assert all(c[k].dtype==np.float64 and c[k].flags.c_contiguous for k in ('L','fw','area','bed','sed','mob','pot'))
    assert all(c[k].dtype==np.int32 and c[k].flags.c_contiguous for k in ('p','nb'))
    z,b=c['bed'].copy(),c['sed'].copy()
    d=form.d; v=form.v
    metrics=np.zeros(8)
    k=form.lib.spread_pc(n,*(v(c[key]) for key in ('p','nb','L','fw','area','mob','pot')),
                         d(400.),900,v(z),v(b),d(1.),v(metrics))
    assert k>=0 and metrics[3]<metrics[4]
    assert content(z)==control['bed_sha256'] and content(b)==control['soil_sha256']
    def score(s):
        sample={}
        for name,group in groups.items():
            if group.size==0:continue
            x=s[ids[group]]
            sample[name]=dict(n=len(x),thin=int((x<=.03).sum()),mean_m=float(x.mean()),median_m=float(np.median(x)))
        return dict(groups=sample,bands=bands(fixed,soil,s,c['area'],c['p'],c['nb']),
                    gross_m3=float(c['area']@abs(s-c['sed'])),
                    max_change_m=float(abs(s-c['sed']).max()))
    result=dict(seed=seed,driver=hashes,expected=control,initial=score(c['sed']),unchanged=score(b),arms={})
    if exclude:
        with np.load(release/str(seed)/'stage6.npz') as f:
            result['mask']=exclude(c,f,form)
        z,b=c['bed'].copy(),c['sed'].copy()
        k=form.lib.spread_pc(n,*(v(c[key]) for key in ('p','nb','L','fw','area','mob','pot')),
                             d(400.),900,v(z),v(b),d(1.),v(metrics))
        assert k>=0 and metrics[3]<metrics[4]
        result['restricted']=score(b)
    gm=GMRES(acc)
    def write():
        out.write_text(json.dumps(result,allow_nan=False,indent=1)+'\n')
    write()
    one=None
    for parts,hold in [(1,False),(2,False),(4,False),(2,True),(4,True)]:
        label=('fixed' if hold else 'dynamic')+str(parts)
        trial=dict(c)
        arm=result['arms'][label]=dict(calls=[])
        support=None
        if hold:
            idx,i,j,g=graph(c,400.,'original')
            support=(idx,i,j,g/parts)
        for sub in range(parts):
            gm.iterations.clear()
            try:
                zz,ss,stats=solve(trial,dt=400./parts,linear=gm,support=support)
            except ArithmeticError as err:
                arm.update(failure=str(err),substep=sub)
                print(seed,label,sub,'failure',err,flush=True)
                break
            stats['iterations']=sum(gm.iterations)
            arm['calls'].append(stats)
            trial.update(bed=zz,sed=ss)
            print(seed,label,sub,stats['steps'],stats['active'],round(stats['seconds'],3),flush=True)
        else:
            if parts==1:one=ss.copy()
            arm.update(score(ss))
            arm.update(delta_stock_m3=float((ss-c['sed'])@c['area']),peak_vs_stock_m=float(abs(b-ss).max()),
                       peak_rock_err_m=float(np.max(abs((zz-ss)-(c['bed']-c['sed'])))))
            if one is not None:
                arm.update(peak_vs_single_m=float(abs(one-ss).max()),moved_vs_single_m3=float(abs(one-ss)@c['area']*.5))
            print(seed,label,arm['bands']['hills']['jump'],arm['groups']['barer']['thin'],flush=True)
        result.update(seconds=time.perf_counter()-t0)
        write()


if __name__=='__main__':
    run(*map(Path,sys.argv[1:-1]),sys.argv[-1])
