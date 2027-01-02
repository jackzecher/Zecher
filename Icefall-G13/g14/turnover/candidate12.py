"""T12. Carry freshly fallen talus as real loose material on the T11 islands."""
import sys,json,time
from pathlib import Path
import numpy as np
import turns,chronology,bench5,bar,debris
from island11 import history,BUILD,REF,SEEDS,digest,restore,Grade,read,HERE,write_bed
from fringe import Separated
from bench6 import DIAG


def cycle_for(build,fraction):
    op = debris.Attack(build/'bar0.so',fraction)
    baseline = bar.Attack(build/'bar0.so',1.1)
    def coupled(form,M,x,b,s,notch,wear,stock,start,n,clock,rule,attack=None,period=25000.):
        op.rows.clear()
        before,loose = b.copy(),s.copy()
        ice = np.flatnonzero(x['H']>0.)
        protected = Separated(M,ice,op) if len(ice) else op
        if fraction==0:
            # Evaluate the real T6 kernel separately, with the same buffers on entry.
            virgin = [t.copy() for t in (b,s,notch,wear)]
            baseline.rows.clear()
            check = turns.cycle(form,M,x,*virgin,stock.copy(),start,n,clock,rule,
                                Separated(M,ice,baseline) if len(ice) else baseline,period)
        out = turns.cycle(form,M,x,b,s,notch,wear,stock,start,n,clock,rule,protected,period)
        r = out[2]
        assert len(op.rows)==n
        if len(ice):
            assert protected.calls==n
        if fraction==0:
            assert check[2]==r
            for a,y in zip([*virgin,*check[:2],*check[3:]],[b,s,notch,wear,*out[:2],*out[3:]]):
                np.testing.assert_array_equal(a,y)
            np.testing.assert_array_equal(np.array(op.rows)[:,:10],baseline.rows)
        change = float(((before-loose)-(b-s))@M.area)
        assert abs(change-r['rock_m3'])<max(1.e-4,change*1.e-10)
        amounts = dict(zip(DIAG+debris.EXTRA,np.sum(op.rows,axis=0).tolist()))
        assert amounts['broken_m3']<=change+max(1.e-4,change*1.e-10)
        amounts.update(retained=fraction,ice=int(len(ice)),checked=n if len(ice) else 0,
                       net_loose_m3=float((s-loose)@M.area),gross_rock_m3=change)
        balance = amounts['net_loose_m3']-change-x['river'].sum()+out[0][0]
        assert abs(balance)<max(1.e-4,(out[0][3]+change)*1.e-10)
        amounts['balance_m3'] = float(balance)
        r['debris'] = amounts
        return out
    return coupled


def integrate(work,dest,seed,n,build,fraction):
    assert seed in SEEDS and n in (4,8,16)
    np_,form,_ = history.setup(BUILD,REF,0)
    top = work/f't{seed}_0'
    chronology.cycle = cycle_for(build,fraction)
    model = chronology.Chronology(form)
    dest.mkdir(parents=True,exist_ok=False)
    base = form.Island(seed,dest,log=False)
    base.pitch = 120.
    base.start(120.,-11.e6)
    s = restore(np,base,top/'pre320.npz')
    M = s.mesh
    assert s.step==319 and s.t==-3025000.
    first = read(HERE/'evidence',f't{seed}_0')['rows'][318]
    assert digest(s.f['bed'])==first['bed']
    a = {k:s.f[k] for k in ('bed','sed','cum','river','marine','glac','rot','wear')}
    with (dest/'start.npz').open('xb') as out:
        np.savez_compressed(out,**a,xy=M.xy,tri=M.tri,area=M.area,t=s.t)
    with np.load(top/'stages320.npz') as x:
        ref = Grade(x)
    s.boundary_stock = np.zeros(M.N)
    tic = time.perf_counter()
    with (dest/'steps.jsonl').open('x') as out:
        for k in range(320,333):
            for j in range(1,n+1):
                s.boundary_stock,row = model.step(s,n,ref,s.boundary_stock)
                f = s.f
                assert s.t==-11.e6+25000.*(k-1+j/n)
                assert row['ledger'][0]==s.t and s.step==319+(k-320)*n+j
                assert f['sed'].min()>=0 and s.boundary_stock.min()>=0
                row.update(seed=seed,k=k,j=j,n=n,bed=digest(f['bed']),
                           stock_m3=float(s.boundary_stock.sum()),t1_flow=ref.flow)
                print(json.dumps(row,allow_nan=False,separators=(',',':')),file=out,flush=True)
            if k in (320,326,331,332):
                write_bed(s,dest,k)
            print(seed,n,k,row['bed'][:16],round(row['ledger'][20]*100.,4),
                  round(time.perf_counter()-tic,2),flush=True)
    assert s.t==-2700000.


def protocols(group):
    for n in {0:[8],1:[4,8,16,32],2:[64,128],3:[256,512]}[group]:
        yield n,'dated','water'
        if group==1:
            yield n,'fixed','water'


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    action,folder,build,seed,treatment,size,*tail = sys.argv[1:]
    work,b = Path(folder),Path(build)
    seed,f,n = int(seed),float(treatment),int(size)
    if action=='island':
        integrate(work,Path(tail[0]),seed,n,b,f)
    elif action=='bench':
        bench5.cycle = cycle_for(b,f)
        bench5.protocols = protocols
        bench5.bench(work,seed,list(map(int,tail)),n)
    else:
        raise ValueError(action)
