"""Independent continuation accounting and forward/backward basin matches."""
from pathlib import Path
import sys
import numpy as np
from record import lines,read,SEEDS
from onward18 import RULES,DATES,T,HERE,digest
from pulses5 import frozen
import same16
from finebanks import precise

CLOCKS = (8,16)
KEYS = [r+str(n) for n in CLOCKS for r in RULES]
PAIRS = [('original8','left8'),('original16','left16'),('original8','original16'),('left8','left16')]


def audit(case,seed,n,rule):
    a = case['steps']
    event, = [x for x in read(HERE/'boundary',f'event{seed}')['trials'] if x['n']==n]
    initial = event['cases'][rule]['advance']
    last = initial['stock_m3']
    assert len(a)==4*n and case['opening']==initial['bed']
    for i,r in enumerate(a):
        assert (r['k'],r['j'],r['seed'],r['n'])==(333+i//n,1+i%n,seed,n)
        b = r['ledger']
        assert b[0]==T+25000.*(i+1)/n and b[2]==25000./n
        assert b[20]==r['current'][1]/r['flow'] and r['t1_flow']==initial['t1_flow']
        assert abs(b[6])<1.e-8 and abs(b[5]/max(1.,abs(b[3])+b[4])-b[6])<1.e-15
        assert r['column'][5]==0.
        w = b[23:32]
        assert max(abs(w[8]),abs(w[0]+w[5]-sum(w[1:5])))<max(1.e-5,(w[0]+w[5])*1.e-10)
        m = r['marine']
        t, = m['records']
        assert m['initial_m3']==last and t['sea']==b[1]
        water = w[2]+last
        last = m['stored_m3']
        assert last==r['stock_m3'] and last>=0.
        assert max(abs(w[2]-m['water_in_m3']),abs(m['water_error_m3']),
                   abs(water-last-m['post_release_m3']-m['water_out_m3']))<max(1.e-5,water*1.e-10)
        ex,c,f,load,bad,cx,fx,res = r['book']
        tol = max(1.e-4,load*1.e-10)
        assert min(ex,c,f,load,bad,cx,fx)>=0. and b[13]==m['wave_m3']
        assert max(abs(ex-cx-fx),abs(load-ex-c-f),abs(res),abs(m['net_m3']),
            abs(load-m['input_m3']-m['wave_m3']),abs(t['solid_error_m3']),abs(t['attack_error_m3']),
            abs(t['blocked_river_m3']+t['blocked_wave_m3']-bad),
            abs(t['arriving_m3']+t['river_drop_m3']-m['input_m3']),
            abs(t['rock_m3']+t['cover_m3']-m['wave_m3']))<tol
        s = r['spread']
        assert s['min_s_m']>=0. and max(s['residual_m'],s['rock_err_m'])<1.e-8
    surveys = case['water']
    assert [s['step'] for s in surveys]==list(DATES)
    for v in surveys:
        step = a[(v['step']-332)*n-1]
        assert v['n']==n and v['seed']==seed and v['bed']==step['bed']
        assert v['flagged']==step['current'] and v['flow']==step['flow']
        assert v['book'][4]==v['book'][5]==0. and v['sea']==step['ledger'][1]
        annual = v['annual']
        tol = annual['input_m3']*1.e-10
        assert max(abs(annual['input_m3']-annual['held_m3']-annual['sea_m3']),
            abs(annual['input_m3']-v['book'][2]),abs(annual['residual_m3']),
            abs(annual['input_m3']-v['flux_m3']),abs(v['net_error_m3']),
            abs(v['book'][8]),abs(v['local_error_m3']))<tol
        assert v['reverse_m']<1.e-7 and annual['held_m3']<=v['ponds_m3']+tol
    print(seed,n,rule,'active, original, wave rock, clip, relative error',
        100*sum(r['current'][1] for r in a)/sum(r['flow'] for r in a),
        100*a[-1]['spread']['after'][1]/a[-1]['t1_flow'],
        sum(r['marine']['rock_m3'] for r in a)/1.e6,sum(r['ledger'][8] for r in a),
        max(abs(r['ledger'][6]) for r in a))


def audit_all(data):
    seed = data['seed']
    assert seed in SEEDS and set(data['cases'])==set(KEYS)
    for n in CLOCKS:
        for r in RULES:
            audit(data['cases'][r+str(n)],seed,n,r)
    assert [t['k'] for t in data['days']]==list(DATES)
    for tick,d in enumerate(data['days']):
        assert set(d['pairs'])=={x+'_'+y for x,y in PAIRS}
        for i,j in PAIRS:
            k = i+'_'+j
            a = d['pairs'][k]
            assert a['maximum']==max(-a['low'],a['high'])
            assert a['maximum']>=max(a['quantile']+[a['path_m'],a['path_back_m']])
            assert 0<=a['above10_km2']<=a['land_km2']
            assert abs(a['signed_m3'])<=a['unsigned_m3']+1.e-5
            assert abs(a['signed_m3']-a['rock_m3']-a['loose_m3'])<1.e-3
            u,v = [data['cases'][x]['water'][tick] for x in (i,j)]
            assert u['sea']==v['sea']==d['sea']
            assert abs(v['land_km2']-u['land_km2'])<=a['changed_km2']+1.e-8
            for r,h in ((a['forward'],u),(a['back'],v)):
                assert r['old']==h['outlet'] and 0<=r['same_stem']<=r['edges']
                for key in ('area','source'):
                    lost,part,main,near,far = r[key]
                    assert min(r[key])>=0 and near<=far and lost+max(part,main,far)<=1.+1.e-10
            print(seed,d['k'],k,'peak, path, changed, retained',
                  a['maximum'],a['path_m'],a['changed_km2'],a['forward']['area'][1])


def measure(seed,atlas,folders):
    same16.trace = precise
    with np.load(atlas/'start.npz') as f:
        area,xy = f['area'],f['xy']
    p = dict(zip(KEYS,folders,strict=True))
    cases = {}
    for key,path in p.items():
        with np.load(path/'restart.npz') as last:
            assert last['attr_t']==T+100000. and last['attr_seed']==seed
            a = lines(path/'steps.jsonl')
            assert digest(last['field_bed'])==a[-1]['bed']
            assert last['attr_boundary_stock'].sum()==a[-1]['stock_m3']
        cases[key] = dict(steps=a,water=lines(path/'water.jsonl'))
    events = read(HERE/'boundary',f'event{seed}')['trials']
    for n in CLOCKS:
        start, = [x for x in events if x['n']==n]
        for r in RULES:
            cases[r+str(n)]['opening'] = start['cases'][r]['advance']['bed']
    days = []
    for k in DATES:
        worlds = {}
        for key,path in p.items():
            with np.load(path/f'ground{k}.npz') as f,np.load(path/f'water{k}.npz') as w:
                assert digest(f['bed'])==cases[key]['water'][len(days)]['bed']
                assert w['main'][-1]==cases[key]['water'][len(days)]['outlet']
                worlds[key] = (f['bed'],dict(w)),f['sed']
        pairs = {}
        for i,j in PAIRS:
            (a,sa),(b,sb) = worlds[i],worlds[j]
            d = same16.pair(a,b,area,xy)
            d.update(rock_m3=float(area@((b[0]-sb)-(a[0]-sa))),loose_m3=float(area@(sb-sa)))
            pairs[i+'_'+j] = d
        days.append(dict(k=k,sea=cases[KEYS[0]]['water'][len(days)]['sea'],pairs=pairs))
    return dict(seed=seed,cases=cases,days=days)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    out = Path(sys.argv[1])
    if len(sys.argv)>2:
        seed = int(sys.argv[2])
        result = measure(seed,Path(sys.argv[3]),list(map(Path,sys.argv[4:])))
        audit_all(result)
        out.mkdir(exist_ok=True,parents=True)
        frozen(out,f'after{seed}',result)
    else:
        for seed in SEEDS:
            result = read(out,f'after{seed}')
            assert result['seed']==seed
            audit_all(result)
