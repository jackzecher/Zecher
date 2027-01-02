"""Cross-check independent replays, the basin geometry and static supply ledgers."""
from pathlib import Path
import json,sys
import numpy as np
from record import lines,read,SEEDS
from pulses5 import frozen
from supply7 import TREATMENTS,PERIODS,DATES


def validate(data):
    expected = {(s,k,t) for s in SEEDS for k in DATES for t in TREATMENTS}
    for r in data['samples']:
        expected.remove((r['seed'],r['step'],r['tag']))
        assert r['routing_error_m']<1.e-7
        assert len(r['durations'])==len(PERIODS)
        p = 0.
        for years,row in zip(PERIODS,r['durations']):
            assert row['years']==years and abs(years*r['annual_m3']-row['input_m3'])<max(
                1.e-6,1.e-12*row['input_m3'])
            tol = max(1.e-6,row['input_m3']*1.e-10)
            assert abs(row['sea_m3']+row['held_m3']-row['input_m3'])<tol
            assert max(abs(row[k]) for k in ('residual_m3','reverse_residual_m3',
                                              'ties_residual_m3'))<tol
            assert row['held_m3']>=p-1.e-5
            p = row['held_m3']
            assert abs(row['held_m3']+row['unfilled_m3']-r['storage_m3'])<max(
                1.e-5,1.e-11*r['storage_m3'])
            assert row['sea_m3']>=row['direct_m3']-tol
            assert row['wet'][0]+row['missed'][0]==r['potential'][0]
            assert row['wet'][0]+r['marine'][0]+row['dry_flow'][0]==r['warning'][0]
            assert row['at_receiver'][0]<=r['reachable'][0]
    assert not expected
    print('Verified 12 matched states, five beds and eight supply windows each.')


def compare(folder,seed,data,source):
    snap = lines(folder/f'capture7{seed}.log')
    legacy = read(source,'delivery')['matched']
    for item in snap:
        assert item['seed']==seed
        k = item['step']
        trace = read(source,f't{seed}_0')['rows'][k-1]
        assert trace['bed']==item['T1']['sha256']
        t, = [r for r in legacy if r['seed']==seed and r['step']==k and
              r['parts']==1 and r['rule']=='water']
        assert item['T2']['final']==t['refresh_end'] and item['T4']['final']==t['final']
        for name,fn in [('T5','t5a'),('T6','t6a')]:
            trial, = [r for r in lines(folder/f'{fn}{seed}.log') if r['step']==k and
                      r['clock']=='dated' and r['turns']==8 and r['rule']=='water']
            assert item[name]['final']==trial['final']
            assert item[name]['rock_m3']==trial['rock_m3']
            assert item[name]['export_m3']==trial['book'][0]
        with np.load(folder/f'display{seed}/state{k}.npz') as f:
            from hashlib import sha256
            for key in TREATMENTS:
                assert item[key]['sha256']==sha256(f[key].tobytes()).hexdigest()
    assert sorted(r['step'] for r in snap)==list(DATES)
    data['replays'].extend(snap)
    data['samples'].extend(lines(folder/f'water7{seed}.log'))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    path = Path(sys.argv[1])
    if len(sys.argv)==3:
        data = dict(samples=[],replays=[])
        for seed in SEEDS:
            compare(Path(sys.argv[2]),seed,data,Path(__file__).parent/'evidence')
        validate(data)
        path.mkdir(exist_ok=True,parents=True)
        frozen(path,'T7',data)
    validate(read(path,'T7'))
