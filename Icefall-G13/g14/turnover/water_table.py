"""Recompute the tables in WATER.md from the archived quantities."""
from record import read,SEEDS
from supply7 import TREATMENTS,PERIODS
from pathlib import Path
import sys


def table(samples):
    for seed in SEEDS:
        for late in [False,True]:
            for tag in TREATMENTS:
                a = [r for r in samples if r['seed']==seed and r['tag']==tag and (r['step']==332)==late]
                assert len(a)==(1 if late else 5)
                den = sum(r['warning'][1] for r in a)
                def share(k,j=None):
                    return 100*sum((r if j is None else r['durations'][j])[k][1] for r in a)/den
                def filled(j):
                    return 100*sum(r['durations'][j]['held_m3'] for r in a)/sum(r['storage_m3'] for r in a)
                cols = [share('marine'),share('potential'),share('wet',1),share('wet',2),
                        share('wet',3),share('at_receiver',3),share('at_receiver',7),
                        share('rerouted',7),filled(3)]
                print(seed,'boundary' if late else 'primary',tag,sum(r['warning'][0] for r in a),
                      *['%.2f'%p for p in cols])
    for k in ('reverse_gap_m','ties_gap_m','ties_gap_m3','residual_m3'):
        print(k,max((abs(t[k]),r['seed'],r['step'],r['tag'],t['years'])
                    for r in samples for t in r['durations']))
    for j,dt in enumerate(PERIODS):
        print(dt,'years',sum(r['durations'][j]['ties_gap_m']>1.e-7 for r in samples),'changed beds')


if __name__=='__main__':
    table(read(Path(sys.argv[1]),'T7')['samples'])
