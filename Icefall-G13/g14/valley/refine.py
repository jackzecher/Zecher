"""Paired storage refinement. The original initial conditions stay fixed."""
import argparse
import json
from pathlib import Path
import resource
import time
from terrain import DEFAULT, HERE, SEEDS, digest, emit
from water import Water
from windows import read
from pulses import trial

EXTRA = ('draw1', 'peakCross', 'peakProduct', 'peakQ')
LEVELS = ((3,.5), (3,.25), (4,.125))


def refined(work,seed):
    w = Water(work)
    info = work/f'{seed}-network.json'
    source = json.loads(info.read_text())['sample']['sites']
    code = {k:digest(HERE/k) for k in ('terrain.py','pulses.py','water.py','storage.cpp','windows.py',
                                       'refine.py','REFINE.md')}
    t = time.monotonic()
    for sub,dt in LEVELS:
        for label in EXTRA:
            site = next(s for s in source if s['label'] == label)
            path = work/'refined'/str(seed)/label/f'{sub}-{dt}.json'
            signature = dict(code=code,input=digest(work/f'{seed}-{label}-60.npz'),network=digest(info))
            if path.exists():
                if json.loads(path.read_text())['signature'] != signature:
                    raise ValueError('different inputs')
                continue
            print(seed,label,sub,dt,round(time.monotonic()-t,2),flush=True)
            m = read(work,seed,label,60,sub)
            result,_,_ = trial(w,m,dt)
            emit(path,dict(signature=signature,site=site,seed=seed,radius=60,sub=sub,dt=dt,
                           case='refine',result=result))
    print(seed,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT)
    args = p.parse_args()
    for seed in SEEDS:
        refined(args.work,seed)
