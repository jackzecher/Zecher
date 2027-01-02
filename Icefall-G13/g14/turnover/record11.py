"""Reconcile T11 links, bed hashes, local water and per-step material ledgers."""
from pathlib import Path
import sys
import numpy as np
from record import SEEDS,lines,read
from island11 import digest
from pulses5 import frozen


def audit(steps,water,seed,n):
    assert len(steps)==13*n and len(water)==(13 if n==8 else 4)
    assert [r['step'] for r in water]==(list(range(320,333)) if n==8 else [320,326,331,332])
    old = 0.
    for j,r in enumerate(steps):
        k = 320+j//n
        assert (r['k'],r['j'],r['seed'],r['n'])==(k,1+j%n,seed,n)
        book = r['ledger']
        assert book[0]==-3025000.+(j+1)*25000./n and book[2]==25000./n
        assert abs(book[6])<1.e-8 and r['column'][5]==0.
        assert abs(book[5]/max(1.,abs(book[3])+book[4])-book[6])<1.e-15
        assert r['current'][1]/max(r['flow'],1.e-9)==book[20]
        w = book[23:32]
        assert abs(w[8])<max(1.e-5,1.e-10*(w[0]+w[5]))
        assert abs(w[0]+w[5]-sum(w[1:5]))<max(1.e-5,1.e-10*(w[0]+w[5]))
        m = r['marine']
        t, = m['records']
        assert m['initial_m3']==old
        available = w[2]+old
        old = m['stored_m3']
        assert old==r['stock_m3'] and old>=0.
        assert abs(available-old-m['water_out_m3']-m['post_release_m3'])<max(1.e-5,available*1.e-10)
        ex,c,f,load,bad,cx,fx,res = r['book']
        tol = max(1.e-4,1.e-10*load)
        assert min(ex,c,f,load,bad,cx,fx)>=0.
        assert max(abs(load-ex-c-f),abs(ex-cx-fx),abs(res),abs(load-m['input_m3']-m['wave_m3']),
                   abs(m['net_m3']),abs(bad-t['blocked_wave_m3']-t['blocked_river_m3']),
                   abs(t['arriving_m3']+t['river_drop_m3']-m['input_m3']),
                   abs(t['rock_m3']+t['cover_m3']-m['wave_m3']))<tol
        assert r['spread']['min_s_m']>=0. and max(r['spread']['residual_m'],r['spread']['rock_err_m'])<1.e-8
        assert r['t1_flow']==steps[0]['t1_flow']
    for p in water:
        j = (p['step']-319)*n-1
        s = steps[j]
        assert p['flow']==s['flow'] and p['flagged']==s['current'] and p['bed']==s['bed']
        assert p['n']==n and p['seed']==seed
        trial = p['annual']
        assert p['book'][4]==p['book'][5]==0.
        tol = 1.e-10*trial['input_m3']
        assert max(abs(trial['input_m3']-trial['held_m3']-trial['sea_m3']),
                   abs(trial['input_m3']-p['book'][2]),abs(trial['residual_m3']),
                   abs(trial['input_m3']-p['flux_m3']),abs(p['net_error_m3']),
                   abs(p['book'][8]),abs(p['local_error_m3']))<tol
        assert p['reverse_m']<1.e-7 and trial['held_m3']<=p['ponds_m3']+tol

def compare(base,trial,days,n):
    from seagate import root
    baseline = lines(base/'steps.jsonl')
    variant = lines(trial/'steps.jsonl')
    records = []
    with np.load(base/'start.npz') as f,np.load(trial/'start.npz') as g:
        for key in f.files:
            np.testing.assert_array_equal(f[key],g[key])
        area = f['area']
    for k in days:
        with np.load(base/f'ground{k}.npz') as x,np.load(trial/f'ground{k}.npz') as y:
            b,z = x['bed'],y['bed']
            assert digest(b)==baseline[8*(k-319)-1]['bed']
            assert digest(z)==variant[n*(k-319)-1]['bed']
            diff = abs(z-b)
            peak = int(diff.argmax())
            with np.load(base/f'water/water{k}.npz') as primary, np.load(trial/f'water/water{k}.npz') as other:
                path = primary['main']
                basin = root(primary['rec'])==path[-1]
                land = (primary['sea_mask']==0)|(other['sea_mask']==0)
                downstream = root(other['rec'])
                alt = downstream==other['main'][-1]
                iou = float(area[basin&alt].sum()/area[basin|alt].sum())
                moved = float(area[primary['sea_mask']!=other['sea_mask']].sum()/1.e6)
                report = dict(k=k,n=n,peak_id=peak,max_m=float(diff[peak]),initial_m=float(b[peak]),
                    proposed_m=float(z[peak]),signed_m3=float(area@(z-b)),abs_m3=float(area@diff),
                    land_quantiles_m=np.percentile(diff[land],[50,95,99]).tolist(),
                    peak_in_basin=bool(basin[peak]),max_basin_m=float(diff[basin].max()),
                    max_path_m=float(diff[path].max()),switched_km2=moved,basin_iou=iou)
                records.append(report)
    return records


def report(data):
    seed = data['seed']
    for key,history in data['cases'].items():
        n = int(key)
        a = history['steps']
        water = history['water']
        audit(a,water,seed,n)
        p = water[-1]
        print(seed,n,'current, final, initial-reference, rock km3, route, basin, relative error',
            100*sum(r['current'][1] for r in a)/sum(r['flow'] for r in a),
            100*a[-1]['ledger'][20],100*a[-1]['spread']['after'][1]/a[-1]['t1_flow'],
            sum(r['marine']['rock_m3'] for r in a)/1.e9,p['route_km'],p['upstream_km2'],
            max(abs(r['ledger'][6]) for r in a))
    assert set(data['cases'])=={'4','8','16'}
    for d in data['contrast']:
        assert d['max_m']>=d['max_basin_m']>=d['max_path_m']
        assert abs(d['signed_m3'])<=d['abs_m3'] and 0<=d['basin_iou']<=1
        if d['k']==332:
            print(d)


def record(root,log,seed,folders):
    paths = {n:root/name for n,name in zip((4,8,16),folders,strict=True)}
    cases = {}
    delta = []
    for n,path in paths.items():
        a = lines(path/'steps.jsonl')
        b = lines(log/f'watermap{seed}_{n}.log')
        audit(a,b,seed,n)
        cases[str(n)] = dict(steps=a,water=b)
        if n!=8:
            delta.extend(compare(paths[8],path,[320,326,331,332],n))
    return dict(seed=seed,cases=cases,contrast=delta)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('require checks')
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    if len(sys.argv)>2:
        seed = int(sys.argv[4])
        assert seed in SEEDS
        data = record(Path(sys.argv[2]),Path(sys.argv[3]),seed,sys.argv[5:])
        report(data)
        frozen(out,f'rivers{seed}',data)
    for path in sorted(out.glob('rivers*.json.gz')):
        report(read(out,path.name[:-8]))
