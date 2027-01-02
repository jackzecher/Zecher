"""T19. Audit exact timing, slopes, ice-aware marine connection and conservation."""
import sys,json
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from island11 import SEEDS,HERE,read,MODES,digest
from record9 import check,DATES
from minimax import spill
from pulses5 import frozen
from midpoint19 import distance
from outlets10 import level
from tally9 import measures


def verified(folder,seed,case,work):
    k = case['k']
    with np.load(work/f'display{seed}'/'mesh.npz') as f:
        M = SimpleNamespace(**dict(f))
    rim = np.any((M.xy==0.)|(M.xy==38400.),axis=1)
    states = {}
    with np.load(work/f'display{seed}'/f'state{k}.npz') as g:
        rec,Q = g['rec'],g['Q']
        dry = (g['ocean']==0)&(g['mode']==0)
        active = dry&dry[rec]&(rec!=np.arange(len(rec)))
        endpoint = float(g['sea'])
    for row in case['rows']:
        n = row['turns']
        ctrl, = [r for r in read(HERE/'chronicles',MODES[n]+str(seed))
                 if r['step']==k and r['clock']=='dated']
        assert endpoint==row['endpoint']
        for pos,r in enumerate((ctrl,row)):
            p = (work/f'sync_{seed}_{MODES[n]}_73'/f'{k}_{n}_dated.npz'
                 if pos==0 else folder/f'bed{k}_{n}.npz')
            with np.load(p) as f:
                z = f['bed']
                assert digest(z)==r['sha256'] and f['sed'].min()>=0.
                wet,h = spill(len(z),M.u,M.v,rim,z,f['H'],endpoint)
                if pos:
                    np.testing.assert_array_equal(wet,f['water'])
                final = r['final']
                flag = active&(z<z[rec]-.08)
                assert [int(flag.sum()),float(Q[flag].sum())]==final['bad']
                assert float(Q[active].sum())==final['flow']
                assert abs(M.area[~wet].sum()/1.e6-final['area_km2'])<1.e-8
                space = np.where((~wet)&(f['H']<=5),np.maximum(h-z-f['H'],0.),0.)@M.area
                assert abs(space-final['spill_space_m3'])<1.e-4
                states[n,pos] = z,wet
        assert row['shift']==distance(M,states[n,0],states[n,1])
    for i in (0,1):
        assert case['refinement'][i]==distance(M,states[8,i],states[16,i])


def validate(seed,cases):
    assert [c['k'] for c in cases]==list(DATES)
    for c in cases:
        assert c['seed']==seed
        assert [r['turns'] for r in c['rows']]==[8,16]
        for r in c['rows']:
            n,k = r['turns'],c['k']
            check(r)
            assert r['seed']==seed and r['step']==k
            ctrl, = [s for s in read(HERE/'chronicles',MODES[n]+str(seed))
                     if s['step']==k and s['clock']=='dated']
            assert r['control']==ctrl['sha256']
            assert r['endpoint']==ctrl['records'][-1]['ledger'][1]
            assert r['final']['flow']==ctrl['final']['flow']
            for (time,sea,index),step in zip(r['samples'],r['records'],strict=True):
                assert time==step['ledger'][0]-12500./n
                assert time<-2.7e6 and abs(level(time)-sea)<1.e-10
                assert sea==step['ledger'][1]==step['marine']['records'][0]['sea']
                assert index==max(0.,-sea/125.)
        for p in c['refinement']+[r['shift'] for r in c['rows']]:
            assert min(p['max_m'],p['changed_km2'],p['sea_delta_km2'])>=0.
            assert abs(p['signed_m3'])<=p['abs_m3']+1.e-5
    for jump in (False,True):
        part = [c for c in cases if (c['k']==332)==jump]
        for n in (8,16):
            rows = [r for c in part for r in c['rows'] if r['turns']==n]
            a = measures(rows)
            print(seed,jump,n,'original, last, pooled, maximum residual, clipping',
                *[a[x] for x in ('original','latest','pooled','relative','clip')])
        for i in (0,1):
            print(seed,jump,i,'ocean, volume, peak',
                sum(c['refinement'][i]['sea_delta_km2'] for c in part),
                sum(c['refinement'][i]['abs_m3'] for c in part)/1.e9,
                max(c['refinement'][i]['max_m'] for c in part))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    path,*args = sys.argv[1:]
    dest = Path(path)
    if args:
        work,folder = map(Path,args[:2])
        seed = int(args[2])
        assert seed in SEEDS
        cases = [json.loads((folder/f'case{k}.json').read_text()) for k in DATES]
        validate(seed,cases)
        for case in cases:
            verified(folder,seed,case,work)
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest,f'middle{seed}',cases)
        assert read(dest,f'middle{seed}')==cases
    else:
        for seed in SEEDS:
            validate(seed,read(dest,f'middle{seed}'))
