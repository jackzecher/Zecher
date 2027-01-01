"""Check the preregistered T12 matched restarts and the zero-retention identity."""
from pathlib import Path
import sys
from itertools import product
from pulses5 import audit,read,lines,frozen,SEEDS,DATES
from record12 import balance
from bench6 import DIAG

HERE = Path(__file__).resolve().parent
CLOCKS = ('dated','fixed')
COUNTS = (4,8,16,32)


def sums(r):
    a = r['records']
    total = {k:sum(p[k] for p in a) for k in ('river_drop_m3','arriving_m3','blocked_wave_m3',
        'blocked_river_m3','cover_m3','work_m4','loose_edge_m3')}
    for k in ('solid_error_m3','water_error_m3','attack_error_m3','post_stock_m3'):
        total[k] = max(abs(p[k]) for p in a)
    total.update(first_level=a[0]['sea'],end_level=a[-1]['sea'],
        low=min(p['sea'] for p in a),high=max(p['sea'] for p in a))
    return total


def key(r):
    return r['step'],r['clock'],r['turns']


def control(seed):
    a = read(HERE/'clock','T6%d'%seed)
    return {key(r):r for r in a if r['rule']=='water' and r['bar']['band_m']==1.1}


def check(rows,seed,f):
    base = control(seed)
    keys = set(product(DATES,CLOCKS,COUNTS)) if f else set(product(DATES,['dated'],[8]))
    for r in rows:
        i = key(r)
        keys.remove(i)
        b = base[i]
        assert r['seed']==seed and r['rule']=='water' and r['initial_m3']==0.
        s = sums(r)
        assert r['sums']==s
        audit(r)
        balance(r,r['book'],f)
        assert r['solve']['rock_err_m']<1.e-8
        assert r['input_m3']==b['input_m3'] and r['water_in_m3']==b['water_in_m3']
        assert r['final']['flow']==b['final']['flow']
        for attr in ('first_level','end_level','low','high'):
            assert s[attr]==b['sums'][attr]
        if f==0:
            for k in ('net_m3','initial_m3','input_m3','water_in_m3','water_out_m3','wave_m3',
                      'rock_m3','export_m3','peak_load_m','closing_stock_m3','fetch_checked',
                      'book','before','stored_m3','post_release_m3','water_error_m3','final',
                      'solve','departure','sums'):
                assert r[k]==b[k],(seed,i,k)
            assert all(r['debris'][k]==b['bar'][k] for k in DIAG)
    assert not keys


def table(rows,seed,f):
    for clock in CLOCKS:
        for n in COUNTS:
            for ice in [False,True]:
                a = [r for r in rows if r['clock']==clock and r['turns']==n and (r['step']==332)==ice]
                assert len(a)==(1 if ice else 5)
                bad = sum(r['final']['bad'][1] for r in a)
                total = sum(r['final']['flow'] for r in a)
                print(seed,f,clock,n,'jump' if ice else 'earlier',100*bad/total,
                    sum(r['rock_m3'] for r in a)/1.e6,
                    max((r['previous']['max_m'] for r in a if 'previous' in r),default=None))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    dest = Path(sys.argv[1])
    if len(sys.argv)>2:
        src = Path(sys.argv[2])
        seed,percent = map(int,sys.argv[3:])
        assert seed in SEEDS and percent in (0,50,100)
        rows = lines(src/f'd12{seed}_{percent}_{int(percent>0)}.log')
        for r in rows:
            r['sums'] = sums(r)
            r.pop('transfer_s')
            r.pop('total_s')
        check(rows,seed,percent/100.)
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest,f'matched{seed}_{percent}',rows)
        print(seed,percent,len(rows),sum(r['turns'] for r in rows))
    else:
        for seed in SEEDS:
            for percent in (0,50,100):
                rows = read(dest,f'matched{seed}_{percent}')
                check(rows,seed,percent/100.)
                table(rows if percent else control(seed).values(),seed,percent/100.)
