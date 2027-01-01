"""T19 third step. Use the unmodified T9 driver for the right endpoints."""
import json,sys
from pathlib import Path
import numpy as np
from midpoint19 import Coupled,run,Chronology,restore,SEEDS,check,history,BUILD,REF,fresh
from bench9 import run as right
from trace import DATES


def experiment(work,out,seed,dates):
    assert seed in SEEDS
    _,form,_ = history.setup(BUILD,REF,0)
    out.mkdir(parents=True,exist_ok=True)
    master = form.Island(seed,out,log=False)
    master.pitch = 120.
    master.start(120.,-11.e6)
    M = master.mesh
    folder = work/f't{seed}_0'
    models = [Chronology(form),Coupled(form)]
    for k in dates:
        assert k in DATES
        with np.load(folder/f'stages{k}.npz') as f:
            x = {u:f[u] for u in ('Q','ocean','mode','rec','H')}
            x['sea'] = float(f['sea'])
        for p,model in enumerate(models):
            dst = out/f'case{k}_{p}.json'
            if dst.exists():
                with np.load(out/f'ground{k}_{p}.npz') as z:
                    from island11 import digest
                    prev = json.loads(dst.read_text())
                    assert digest(z['bed'])==prev['sha256']
                    assert (prev['seed'],prev['step'],prev['pos'])==(seed,k,p)
                    check(prev)
                continue
            s = restore(np,master,folder/f'pre{k}.npz')
            model.phase,model.samples = .5,[]
            row = (run if p else right)(model,s,32,'dated','native',x)
            row.update(seed=seed,step=k,pos=p,samples=model.samples,endpoint=x['sea'])
            check(row)
            b,H = s.f['bed'],s.last['H']
            water = fresh(np,form,M,b,H,x['sea'])[0]
            with (out/f'ground{k}_{p}.npz').open('xb') as f:
                np.savez_compressed(f,bed=b,H=H,sed=s.f['sed'],water=water)
            with dst.open('x') as f:
                json.dump(row,f,allow_nan=False,separators=(',',':'))
            print(seed,k,p,row['sha256'][:16],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    work,out,seed,*dates = sys.argv[1:]
    experiment(Path(work),Path(out),int(seed),list(map(int,dates)) or list(DATES))
