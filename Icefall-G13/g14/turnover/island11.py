"""T11. Carry all fields across thirteen T1 intervals with the T9 law."""
import sys,time,json
from pathlib import Path
from hashlib import sha256
import numpy as np
from trace import BUILD,REF,history
from chronology import Chronology
from restart import restore
from drift8 import Grade
from record import read,SEEDS

HERE = Path(__file__).resolve().parent
MODES = {1:'anchor',4:'early',8:'middle',16:'late'}


def digest(x):
    return sha256(x.tobytes()).hexdigest()


def write_bed(s,dest,k):
    a = {name:s.f[name] for name in ('bed','sed','cum','river','marine','glac','rot',
                                      'wear','gw','pend','onice')}
    a.update({key:s.last[key] for key in ('mode','rec','Q','run','ocean','H','sea')})
    a.update(stock=s.boundary_stock,t=s.t,rain=s.rainN)
    with (dest/f'ground{k}.npz').open('xb') as out:
        np.savez_compressed(out,**a)


def integrate(work,dest,seed,n):
    assert seed in SEEDS and n in MODES
    np_,form,_ = history.setup(BUILD,REF,0)
    top = work/f't{seed}_0'
    model = Chronology(form)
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
            if k==320 and n in (1,4,8):
                prior, = [r for r in read(HERE/'chronicles',MODES[n]+str(seed))
                          if r['clock']=='dated' and r['step']==320 and r['turns']==n]
                assert prior['sha256']==row['bed']
                assert prior['final']['bad']==row['spread']['after']
            if n==8 or k in (320,326,331,332):
                write_bed(s,dest,k)
            print(seed,n,k,row['bed'][:16],round(row['ledger'][20]*100.,4),
                  round(time.perf_counter()-tic,2),flush=True)
    assert s.t==-2700000.


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    integrate(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
