"""T12. Audit every debris transfer and the continuous four-date surveys."""
from pathlib import Path
import sys
import numpy as np
from record import SEEDS,lines,read
from record11 import compare
from pulses5 import frozen
from island11 import digest

DATES = (320,326,331,332)


def balance(r,book,f):
    """Independent account in solid volume. Net cover change has either sign."""
    d = r['debris']
    assert d['retained']==f and f in (0.,.5,1.)
    assert d['checked']==(r['turns'] if d['ice'] else 0)
    assert d['attempts']==d['through']+d['partial']
    assert 0<=d['partial_bars']<=d['new_bars']<=d['failures']
    ex,c,fine,load,bad,cx,fx,res = book
    tol = max(1.e-4,1.e-10*(load+r['rock_m3']))
    assert min(ex,c,fine,load,bad,cx,fx)>=0
    assert 0<=d['broken_m3']<=min(d['collapsed_m3'],r['rock_m3'])+tol
    assert abs(d['placed_m3']-f*d['collapsed_m3'])<tol
    assert 0<=d['cleared_m3']<=min(d['placed_m3'],d['stripped_m3'])+tol
    assert 0<=d['stripped_m3']<=d['initial_m3']+tol
    assert d['collapsed_m3']-d['placed_m3']+d['stripped_m3']<=r['wave_m3']+tol
    assert r['wave_m3']-r['rock_m3']+d['placed_m3']+tol>=0
    assert max(abs(load-ex-c-fine),abs(ex-cx-fx),abs(ex-r['export_m3']),abs(res),
        abs(r['net_m3']),abs(r['rock_m3']-d['gross_rock_m3']),abs(d['balance_m3']),
        abs(r['input_m3']+r['rock_m3']-d['net_loose_m3']-ex),
        abs(load-r['input_m3']-r['wave_m3']))<tol
    if f==0.:
        assert d['placed_m3']==d['failures']==d['broken_m3']==d['area_time_m2yr']==0.
    prior = r['initial_m3']
    parts = r['records']
    assert len(parts)==r['turns']
    for p in parts:
        amt = prior+p['water_in_m3']
        assert min(prior,p['water_in_m3'],p['water_out_m3'],p['post_stock_m3'],
            p['wave_m3'],p['arriving_m3'],p['river_drop_m3'])>=0 and p['rock_m3']>=-1.e-5
        assert max(abs(amt-p['water_out_m3']-p['post_stock_m3']),
                   abs(p['water_out_m3']-p['passed_water_m3']-p['release_m3']),
                   abs(p['water_error_m3']))<max(1.e-5,amt*1.e-10)
        prior = p['post_stock_m3']
        assert max(abs(p['arriving_m3']+p['river_drop_m3']-r['input_m3']/r['turns']),
                   abs(p['wave_m3']-p['rock_m3']-p['cover_m3']),
                   abs(p['solid_error_m3']),abs(p['attack_error_m3']))<tol
    assert abs(prior-r['post_release_m3']-r['stored_m3'])<max(1.e-5,prior*1.e-10)
    assert abs(sum(p['blocked_wave_m3']+p['blocked_river_m3'] for p in parts)-bad)<tol
    for k in ('water_in_m3','water_out_m3','rock_m3','wave_m3','export_m3'):
        assert abs(sum(p[k] for p in parts)-r[k])<=max(1.e-5,1.e-11*r[k])


def audit(history,seed,n,f):
    a,h = history['steps'],history['water']
    assert len(a)==13*n and [p['step'] for p in h]==list(DATES)
    old = 0.
    for i,r in enumerate(a):
        assert (r['k'],r['j'],r['seed'],r['n'])==(320+i//n,1+i%n,seed,n)
        b,m = r['ledger'],r['marine']
        assert b[0]==-3025000.+(i+1)*25000./n and b[2]==25000./n
        assert abs(b[6])<1.e-8 and r['column'][5]==0.
        assert abs(b[5]/max(1.,abs(b[3])+b[4])-b[6])<1.e-15
        assert b[13]==m['wave_m3'] and b[20]==r['current'][1]/max(r['flow'],1.e-9)
        assert r['t1_flow']==a[0]['t1_flow'] and len(r['bed'])==64
        w = b[23:32]
        assert max(abs(w[8]),abs(w[0]+w[5]-sum(w[1:5])))<max(1.e-5,1.e-10*(w[0]+w[5]))
        balance(m,r['book'],f)
        assert m['turns']==1 and m['initial_m3']==old and m['clock']=='dated' and m['rule']=='water'
        amt = old+w[2]
        old = m['stored_m3']
        assert old==r['stock_m3'] and old>=0
        assert max(abs(amt-old-m['post_release_m3']-m['water_out_m3']),
            abs(m['water_in_m3']-w[2]))<max(1.e-5,amt*1.e-10)
        s = r['spread']
        assert s['min_s_m']>=0 and max(s['residual_m'],s['rock_err_m'])<1.e-8
    for p in h:
        r = a[n*(p['step']-319)-1]
        assert p['flow']==r['flow'] and p['flagged']==r['current'] and p['bed']==r['bed']
        assert p['n']==n and p['seed']==seed
        trial = p['annual']
        assert p['book'][4]==p['book'][5]==0.
        tol = 1.e-10*trial['input_m3']
        assert max(abs(trial['input_m3']-trial['held_m3']-trial['sea_m3']),
                   abs(trial['input_m3']-p['book'][2]),abs(trial['residual_m3']),
                   abs(trial['input_m3']-p['flux_m3']),abs(p['net_error_m3']),
                   abs(p['book'][8]),abs(p['local_error_m3']))<tol
        assert p['reverse_m']<1.e-7 and trial['held_m3']<=p['ponds_m3']+tol


def stats(history):
    a = history['steps']
    w = history['water'][-1]
    return dict(current_pct=100*sum(r['current'][1] for r in a)/sum(r['flow'] for r in a),
        last_pct=100*a[-1]['ledger'][20],opening_pct=100*a[-1]['spread']['after'][1]/a[-1]['t1_flow'],
        route_km=w['route_km'],basin_km2=w['upstream_km2'],gaps=w['annual_gaps'],
        rel=max(abs(r['ledger'][6]) for r in a),
        **{k:sum(r['marine'][k] for r in a) for k in ('rock_m3','wave_m3','export_m3','input_m3')},
        **{k:sum(r['marine']['debris'][k] for r in a) for k in
           ('placed_m3','cleared_m3','broken_m3','failures')})


def collect(folder,log,seed,n,f,atlas,middle):
    # Give the three controls distinct names so labels survive collection.
    a = lines(folder/'steps.jsonl')
    water = lines(log/('survey'+folder.name+'.log'))
    history = dict(steps=a,water=water,seed=seed,n=n,fraction=f)
    audit(history,seed,n,f)
    if n==8:
        history['vs_atlas'] = compare(atlas,folder,DATES,n)
    else:
        history['vs_eight'] = compare(middle,folder,DATES,n)
    return history


def check(h):
    n,seed,f = h['n'],h['seed'],h['fraction']
    assert n in (4,8,16) and seed in SEEDS and (n==8 or f!=.5)
    audit(h,seed,n,f)
    comparison = h['vs_atlas' if n==8 else 'vs_eight']
    assert [p['k'] for p in comparison]==list(DATES)
    for p in comparison:
        assert p['n']==n and p['max_m']>=p['max_basin_m']>=p['max_path_m']>=0
        assert abs(p['signed_m3'])<=p['abs_m3'] and 0<=p['basin_iou']<=1
    print(seed,n,f,stats(h))
    print(comparison[-1])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        packets = sorted(dest.glob('talus*.json.gz'))
        assert packets
        for path in packets:
            check(read(dest,path.name[:-8]))
    else:
        _,_,src,log,seed,n,f,atlas,middle = sys.argv
        dest.mkdir(exist_ok=True,parents=True)
        h = collect(Path(src),Path(log),int(seed),int(n),float(f),Path(atlas),Path(middle))
        check(h)
        frozen(dest,f'talus{seed}_{round(100*float(f))}_{n}',h)
