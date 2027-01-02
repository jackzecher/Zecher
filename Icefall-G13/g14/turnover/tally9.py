"""Aggregate matched histories by original and current denominators."""
import sys
from pathlib import Path
from record import read,SEEDS


def measures(rows):
    assert rows and len({(r['turns'],r['clock'],r['rain']) for r in rows})==1
    assert len(set(r['step'] for r in rows))==len(rows)
    flow = sum(r['final']['flow'] for r in rows)
    bad = sum(r['final']['bad'][1] for r in rows)
    final = [r['records'][-1] for r in rows]
    allsteps = [p for r in rows for p in r['records']]
    def current(a):
        return 100*sum(p['current'][1] for p in a)/sum(p['flow'] for p in a)
    d = dict(original=100*bad/flow,latest=current(final),pooled=current(allsteps))
    d['first'] = 100*sum(r['original_first'][1] for r in rows)/sum(r['first_flow'] for r in rows)
    for name in ('visited','persisted'):
        d[name] = 100*sum(r[name][1] for r in rows)/flow
        d[name+'_bad'] = 100*sum(r[name+'_bad'][1] for r in rows)/max(bad,1.e-9)
    for key in ('input_m3','wave_m3','rock_m3','export_m3','water_in_m3'):
        d[key] = sum(p['marine'][key] for p in allsteps)
    for key,i in [('uplift',3),('clip',8),('slides',10),('precip',23)]:
        d[key] = sum(p['ledger'][i] for p in allsteps)
    d['relative'] = max(abs(p['ledger'][6]) for p in allsteps)
    d['rain_change'] = max(p['rain_change'] for p in allsteps)
    d['water_relative'] = max(abs(p['ledger'][31])/max(1.,p['ledger'][23]+p['ledger'][28])
                              for p in allsteps)
    return d


def table(folder,groups):
    for seed in SEEDS:
        rows = [r for g in groups for r in read(folder,g+str(seed))]
        for last in (False,True):
            for n,c,h in sorted(set((r['turns'],r['clock'],r['rain']) for r in rows)):
                a = [r for r in rows if (r['turns'],r['clock'],r['rain'])==(n,c,h)
                     and (r['step']==332)==last]
                assert len(a)==(1 if last else 5)
                yield seed,'boundary' if last else 'primary',n,c,h,measures(a)


if __name__=='__main__':
    first = True
    for *key,datum in table(Path(sys.argv[1]),sys.argv[2:]):
        if first:
            print('seed','dates','turns','level','rain',*datum)
            first = False
        print(*key,*[format(x,'.6g') for x in datum.values()])
