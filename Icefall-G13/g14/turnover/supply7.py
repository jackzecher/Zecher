"""Independent water accounting after original link failures. No bed edits."""
from pathlib import Path
import sys,json
import numpy as np
from basins import Basins
from trace import DATES
from record import lines

PERIODS = (0.,1./365.,30./365.,1.,10.,100.,1000.,25000.)
TREATMENTS = ('T1','T2','T4','T5','T6')


def measure(M,x,tag,saved):
    z = x[tag]
    sea = float(x['sea'])
    marine = x['o_'+tag]!=0
    spill = x['depth_'+tag]
    terrain = z+x['H']
    rec = x['rec']
    dry = (x['ocean']==0)&(x['mode']==0)
    idx = np.arange(len(z))
    elig = dry&dry[rec]&(rec!=idx)
    flagged = elig&(z<z[rec]-.08)
    a = np.flatnonzero(flagged)
    b = rec[a]
    q = x['Q'][a]
    sw = marine[a]|marine[b]
    potential = ~sw & ((spill[a]>.05)|(spill[b]>.05))
    fillable = ~sw & (terrain[a]+spill[a]>=terrain[b]-1.e-9)
    def pair(mask):
        return [int(np.sum(mask)),float(q[mask].sum())]
    total = float(q.sum())
    assert int(flagged.sum())==saved['bad'][0] and total==saved['bad'][1]
    assert float(x['Q'][elig].sum())==saved['flow']
    assert pair(sw)==saved['fate'][0] and pair(potential)==saved['fate'][2]
    source = x['run']*M['area']*(x['ocean']==0)
    assert source.min()>=0.
    def model(alt):
        return Basins(terrain,M['area'],sea,marine,M['u'],M['v'],M['length'],flip=alt)
    primary,alternate = model(False),model(True)
    mismatch = max(abs(tree.limit-spill).max() for tree in (primary,alternate))
    assert mismatch<1.e-7,mismatch
    result = dict(warning=pair(np.ones(len(a),bool)),flow=saved['flow'],
                  marine=pair(sw),potential=pair(potential),reachable=pair(fillable),
                  routing_error_m=float(mismatch),storage_m3=primary.volume,
                  annual_m3=float(source.sum()),sinks=primary.k-1,durations=[])
    prior = np.zeros_like(z)
    for dt in PERIODS:
        supply = source*dt
        actual,r = primary.fill(supply)
        backward,rev = primary.fill(supply,reverse=True)
        other,alt = alternate.fill(supply)
        assert (prior-actual).max()<1.e-7
        prior = actual
        wet = (actual[a]>.05)|(actual[b]>.05)
        access = terrain[a]+actual[a]>=terrain[b]-1.e-9
        r.update(years=dt,wet=pair(wet&~sw),at_receiver=pair(access&~sw),
                 missed=pair(potential&~wet),dry_flow=pair(~sw&~wet),
                 rerouted=pair((x['rec_'+tag][a]!=b)&~sw&~wet),
                 unfilled_m3=float((spill-actual)@M['area']),
                 reverse_gap_m=float(abs(actual-backward).max()),
                 ties_gap_m=float(abs(actual-other).max()),
                 ties_gap_m3=float(abs(actual-other)@M['area']),
                 direct_m3=float(supply[marine].sum()),
                 reverse_residual_m3=rev['residual_m3'],ties_residual_m3=alt['residual_m3'])
        result['durations'].append(r)
    return result


def run(folder,seed,dates):
    root = folder/f'display{seed}'
    records = {r['step']:r for r in lines(folder/f'capture7{seed}.log')}
    with np.load(root/'mesh.npz') as mesh:
        M = dict(mesh)
    for step in dates:
        with np.load(root/f'state{step}.npz') as source:
            x = dict(source)
        if 'H' not in x:
            # Reuse the first completed pre-guard capture, checking its original ice.
            with np.load(folder/f't{seed}_0/stages{step}.npz') as original:
                x['H'] = original['H']
            assert not np.any(x['H'])
        for key in TREATMENTS:
            row = measure(M,x,key,records[step][key]['final'])
            row.update(seed=seed,step=step,tag=key)
            print(json.dumps(row,allow_nan=False,separators=(',',':')),flush=True)


if __name__=='__main__':
    run(Path(sys.argv[1]),int(sys.argv[2]),list(map(int,sys.argv[3:])) or DATES)
