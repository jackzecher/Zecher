"""Replay-independent ledger checks for the T5 and T6 per-date experiments."""
import json,gzip,sys
from pathlib import Path
from record import lines,read,SEEDS
from trace import DATES
import numpy as np


def frozen(path,key,data):
    encoded = json.dumps(data,separators=(',',':'),allow_nan=False).encode()+b'\n'
    with (path/(key+'.json.gz')).open('xb') as f:
        f.write(gzip.compress(encoded,mtime=0))


def tally(row):
    parts = row['records']
    assert row['turns']==len(parts)
    def total(k):
        return sum(p[k] for p in parts)
    prior = row['initial_m3']
    assert prior==0.
    river = row['input_m3']/len(parts)
    for c in parts:
        available = prior+c['water_in_m3']
        accounted = c['water_out_m3']+c['post_stock_m3']
        assert abs(available-accounted)<max(1.e-5,1.e-10*available)
        assert abs(c['passed_water_m3']+c['release_m3']-c['water_out_m3'])<max(1.e-5,1.e-10*available)
        prior = c['post_stock_m3']
        assert abs(c['arriving_m3']+c['river_drop_m3']-river)<max(1.e-5,1.e-10*river)
        assert abs(c['rock_m3']+c['cover_m3']-c['wave_m3'])<max(1.e-5,c['wave_m3']*1.e-10)
        assert min(c[k] for k in ('river_drop_m3','arriving_m3','post_stock_m3','water_out_m3',
                                   'water_in_m3','wave_m3','rock_m3','cover_m3'))>=-1.e-4
    assert abs(prior-row['post_release_m3']-row['stored_m3'])<max(1.e-5,prior*1.e-10)
    for k in ('rock_m3','wave_m3','water_in_m3','water_out_m3','export_m3'):
        assert np.isclose(total(k),row[k],rtol=1.e-12,atol=1.e-5)
    summary = {k:total(k) for k in ['river_drop_m3','arriving_m3','blocked_river_m3',
               'blocked_wave_m3','cover_m3','work_m4','loose_edge_m3']}
    summary.update({k:max(abs(c[k]) for c in parts) for k in
                   ['solid_error_m3','water_error_m3','attack_error_m3','post_stock_m3']})
    summary.update(first_level=parts[0]['sea'],end_level=parts[-1]['sea'],
                   low=min(c['sea'] for c in parts),high=max(c['sea'] for c in parts))
    return summary


def audit(row):
    end = row['final']
    st = row['sums']
    n = row['turns']
    x = row['book']
    tol = max(1.e-4,1.e-10*x[3])
    assert abs(x[3]-row['input_m3']-row['wave_m3'])<tol
    assert abs(st['arriving_m3']+st['river_drop_m3']-row['input_m3'])<tol
    assert abs(st['cover_m3']+row['rock_m3']-row['wave_m3'])<tol
    assert abs(st['blocked_wave_m3']+st['blocked_river_m3']-x[4])<tol
    assert max(abs(x[0]-x[5]-x[6]),abs(x[7]),abs(x[3]-x[0]-x[1]-x[2]))<tol
    assert max(abs(row['net_m3']),st['solid_error_m3'],st['attack_error_m3'])<tol
    assert abs(row['water_in_m3']-row['water_out_m3']-row['post_release_m3']-row['stored_m3'])<max(
        1.e-5,row['water_in_m3']*1.e-10)
    assert row['solve']['min_s_m']>=0. and row['solve']['residual_m']<1.e-8
    assert row['before']['flow']==end['flow'] and end['bad'][0]==sum(c[0] for c in end['fate'])
    assert abs(end['bad'][1]-sum(c[1] for c in end['fate']))<max(1.e-5,end['flow']*1.e-10)
    if row['clock']=='fixed':
        assert st['low']==st['high']==st['end_level']
    if 'bar' in row:
        d = row['bar']
        assert d['attempts']==d['through']+d['partial']
        assert d['initial_m3']+tol>=d['stripped_m3']>=0.
    return row


def pack(source,dest,seed,names,key):
    rows = []
    for name in names:
        for row in lines(source/(name+str(seed)+'.log')):
            assert row['seed']==seed
            row['sums'] = tally(row)
            row.pop('records')
            rows.append(audit(row))
    rows.sort(key=identity)
    assert len(set(map(identity,rows)))==len(rows)
    frozen(dest,key+str(seed),rows)


def identity(r):
    return r['step'],r.get('bar',{}).get('band_m',0.),r['clock'],r['rule'],r['turns']


def check(dest,seed,key,methods):
    from bench5 import protocols
    expected = set()
    for k in DATES:
        for band,gen,groups in methods:
            for group in groups:
                for n,clock,rule in gen(group):
                    expected.add((k,band,clock,rule,n))
    state = {}
    a = read(dest,key+str(seed))
    for r in a:
        audit(r)
        expected.remove(identity(r))
        reference = (r['input_m3'],r['water_in_m3'],r['final']['flow'],r['sums']['end_level'])
        np.testing.assert_allclose(reference,state.setdefault(r['step'],reference),rtol=1.e-12,atol=1.e-6)
    assert not expected and set(state)==set(DATES)
    print(key,seed,len(a),'matched conditions',sum(r['turns'] for r in a),'wave turns')
    return a


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    from bench5 import protocols
    key = sys.argv[1]
    dest = Path(sys.argv[2])
    if key=='T5':
        methods = [(0.,protocols,[32,-128,-512])]
        names = ['t5a','t5b','t5c']
    elif key=='T6':
        from bench6 import sensitivity,treatment
        methods = [(1.1,treatment,[32,-128,-512]),(.55,sensitivity,[128]),(2.2,sensitivity,[128])]
        names = ['t6a','t6b','t6c','t6low','t6high']
    else:
        raise ValueError(key)
    for seed in SEEDS:
        if len(sys.argv)==4:
            dest.mkdir(exist_ok=True,parents=True)
            pack(Path(sys.argv[3]),dest,seed,names,key)
        check(dest,seed,key,methods)
