"""Reconstruct exact one-step incoming states and verify both solver boundaries."""
from pathlib import Path
from copy import copy
import ctypes as ct
import json
import sys

from trace import history, BUILD, REF, LINEAR, ROOT, DATES
from wetbed import fields
from capture import snapshot


def restore(np, base, file):
    s = copy(base)
    s.led, s.snap, s.f = [], {}, {}
    with np.load(file,allow_pickle=False) as source:
        for k in source.files:
            if k.startswith('field_'):
                s.f[k[6:]] = source[k]
            if k.startswith('attr_'):
                a = source[k]
                setattr(s,k[5:],a.item() if not a.ndim else a)
        s.T = [source[f'tensor_{i}'] for i in range(3)]
    assert s.seed==base.seed and s.f['bed'].shape==(s.mesh.N,)
    return s


def resume(source,dest,seed,dates):
    np,form,_ = history.setup(BUILD,REF,0)
    from finite import solve
    from krylov import GMRES
    gm = GMRES(LINEAR)
    dest.mkdir(exist_ok=False,parents=True)
    island = form.Island(seed,dest,log=False)
    island.pitch = 120.
    island.start(120.,-1.1e7)
    M = island.mesh
    lib = ROOT/'column0.so'
    native = ct.CDLL(str(lib.resolve())).fluvial13
    def channels(n,*args):
        c = snapshot(np,n,args)
        for key in ('p','nb','L','area','book','out','floodlog'):
            c.pop(key)
        loc = sys._getframe(1).f_locals
        c.update({k:loc[k] for k in ('Q','run','H','sea')})
        c['local_fast'] = loc['fast']
        np.savez_compressed(dest/f'river{step}.npz',**c)
        code = native(n,*args)
        assert 0<=code<12
        assert np.array_equal(s.f['bed'],saved['z_fluvial13'])
        assert np.array_equal(s.f['sed'],saved['s_fluvial13'])
        return code
    form.lib.fluvial13 = channels
    def spread(n,p,j,L,fw,A,mob,pot,years,limit,z,sed,relax,metrics):
        loc = sys._getframe(1).f_locals
        assert loc['s'] is s and years.value==25000.
        x = {k:loc[k] for k in ('sea','ocean','oc2','mode','rec','H','w','Q')}
        x['expo'] = s.expo
        for k in ('ocean','mode','w','H','Q','rec'):
            assert np.array_equal(x[k],saved[k]), k
        def view(ptr,size=n):
            return np.ctypeslib.as_array(ct.cast(ptr,ct.POINTER(ct.c_double)),shape=(size,))
        b0,s0 = view(z).copy(),view(sed).copy()
        assert np.array_equal(b0,saved['z_mouths13'])
        assert np.array_equal(s0,saved['s_mouths13'])
        m,h,w = fields(np,form,M,s.par,x,b0,s0,'original')
        assert np.array_equal(m,view(mob)) and np.array_equal(h,view(pot))
        c = dict(p=M.p,nb=M.nb,L=M.L,area=M.area,fw=w,pot=h,mob=m,bed=b0,sed=s0)
        gm.iterations.clear()
        bed,soil,info = solve(c,dt=years.value,linear=gm)
        assert np.array_equal(bed,saved['z_spread_pc'])
        assert np.array_equal(soil,saved['s_spread_pc'])
        np.savez_compressed(dest/f'coast{step}.npz',oc2=x['oc2'],expo=x['expo'])
        view(z)[:] = bed
        view(sed)[:] = soil
        count = sum(gm.iterations)
        view(metrics,8)[:] = [info['active'],2*info['edges'],-1,info['residual_m'],1.e-8,-1,-1,count]
        return count
    form.lib.spread_pc = spread
    for step in dates:
        assert step in DATES
        s = restore(np,island,source/f'pre{step}.npz')
        assert s.step+1==step
        with np.load(source/f'stages{step}.npz') as saved:
            ledger = s.advance(25000.)
            assert np.array_equal(s.f['bed'],saved['z_spread_pc'])
            row = json.loads((source/'trace.jsonl').read_text().splitlines()[step-1])
            assert ledger[20]==row['original'] and ledger[6]==row['residual']
            print(json.dumps(dict(step=step,seed=seed,hash=row['bed'],
                                  ledger=ledger[6],warning=ledger[20])),flush=True)


if __name__=='__main__':
    resume(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),list(map(int,sys.argv[4:])))
