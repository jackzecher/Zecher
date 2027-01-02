"""T18. Continue each branch from its exact last event update."""
from pathlib import Path
import sys,json
import numpy as np
from follow18 import Follow
from boundary17 import T,advance,interval,Grade,digest,SEEDS,HERE,read,write_bed
from island11 import restore,history,BUILD,REF
from network11 import survey
from trace import save_initial

DATES = (333,334,336)
RULES = ('original','left')


def run(work,src,dest,seed,n,rule):
    assert seed in SEEDS and n in (8,16) and rule in RULES
    case, = [x for x in read(HERE/'boundary',f'event{seed}')['trials'] if x['n']==n]
    assert json.loads((src/'closing.json').read_text())==case
    prior = case['cases'][rule]
    assert prior['advance']['marine']['initial_m3']==0.
    _,form,_ = history.setup(BUILD,REF,0)
    dest.mkdir(exist_ok=False,parents=True)
    base = form.Island(seed,dest,log=False)
    base.pitch = 120.
    base.start(120.,-11.e6)
    s = restore(np,base,src/'incoming.npz')
    assert s.t==T-25000./n and digest(s.f['bed'])==case['start']
    M = s.mesh
    model = Follow(form)
    with np.load(work/f't{seed}_0'/'stages320.npz') as x:
        ref = Grade(x)
    with interval(form.world,rule):
        stock,row = advance(model,s,n,ref,np.zeros(M.N),13*n-1)
    assert row==prior['advance'] and s.t==T and digest(stock)==prior['stock']
    with np.load(src/rule/'ground332.npz') as g:
        for k in g.files:
            if k in s.f:
                np.testing.assert_array_equal(s.f[k],g[k])
            elif k in s.last:
                np.testing.assert_array_equal(s.last[k],g[k])
    i = np.repeat(np.arange(M.N),np.diff(M.p))
    keep = i<M.nb
    edges = i.astype(np.int64)*M.N+M.nb
    nodes = np.arange(M.N)
    print(seed,n,rule,'opening reproduced',row['bed'],flush=True)
    with (dest/'steps.jsonl').open('x') as log,(dest/'water.jsonl').open('x') as flows:
        for j in range(4*n):
            stock,r = advance(model,s,n,ref,stock,13*n+j)
            s.boundary_stock = stock
            assert s.t==T+(j+1)*25000./n and s.t==r['ledger'][0]
            assert r['ledger'][1]==form.world.sealevel(s.t)
            assert s.step==319+13*n+j+1
            print(json.dumps(r,allow_nan=False,separators=(',',':')),file=log,flush=True)
            if r['j']!=n:
                continue
            k = r['k']
            print(seed,n,rule,k,s.t,r['bed'][:16],flush=True)
            if k not in DATES:
                continue
            write_bed(s,dest,k)
            with np.load(dest/('ground%d.npz'%k)) as g:
                x = dict(g)
            assert digest(x['bed'])==r['bed'] and x['stock'].sum()==r['stock_m3']
            info,w = survey(form,M,x,i[keep],M.nb[keep],M.L[keep])
            for p in (x['rec'],w['rec']):
                live = p!=nodes
                assert np.all(np.isin(nodes[live]*M.N+p[live],edges))
            assert info['flow']==r['flow'] and info['flagged']==r['current']
            info.update(step=k,n=n,seed=seed,sea=x['sea'].item())
            with (dest/('water%d.npz'%k)).open('xb') as out:
                np.savez_compressed(out,**w)
            print(json.dumps(info,separators=(',',':'),allow_nan=False),file=flows,flush=True)
    assert s.t==T+100000.
    save_initial(np,s,dest/'restart.npz')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    run(*map(Path,sys.argv[1:4]),int(sys.argv[4]),int(sys.argv[5]),sys.argv[6])
