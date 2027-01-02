"""Audit T17 through the original T11 archive and two closing surveys."""
from pathlib import Path
from itertools import combinations
import sys,json
import numpy as np
from boundary17 import T,RULES,HERE,digest,SEEDS,level
from record import read
from record11 import audit
from pulses5 import frozen
from same16 import pair
from finebanks import precise
import same16

SIZES = (4,8,16)


def audit_step(rec,seed,n):
    history = read(HERE/'atlas-data',f'rivers{seed}')['cases'][str(n)]
    initial = history['steps']
    assert rec['prefix']==len(initial)-1==len(rec['banks'])
    assert rec['seed']==seed and rec['n']==n and rec['start']==initial[-2]['bed']
    assert rec['before']==level(T) and rec['after']==initial[-1]['ledger'][1]
    assert set(rec['cases'])==set(RULES)
    for k,c in rec['cases'].items():
        r = c['advance']
        a = initial[:-1]+[r]
        l = r['ledger']
        assert r['k']==332 and r['j']==n and l[1]==rec['after' if k=='original' else 'before']
        assert c['cold']==max(0.,-(rec['before'] if k=='left' else rec['after'])/125.)
        assert c['ice_m3']>=0. and c['gw_m3']>=0. and c['rain_range'][0]>=0.
        assert set(c['surveys'])=={'before','after'}
        for label,s in c['surveys'].items():
            assert s['sea']==rec[label] and s['step']==332 and s['bed']==r['bed']
            audit(a,history['water'][:-1]+[s],seed,n)
        assert c['surveys']['after']['land_km2']>=c['surveys']['before']['land_km2']
        if k=='original':
            assert r==initial[-1]
            assert all(c['surveys']['after'][key]==v for key,v in history['water'][-1].items())
        banks = rec['banks']+[c['bank']]
        for i,g in enumerate(banks):
            assert g['seed']==seed*7919+319+i
            assert g['peak_m']==g['old_m']-g['new_m'] and 0<=g['credit']<1.
            assert min(g['rock_m3'],g['loose_m3'],g['delivered_m3'],g['peak_m'])>=-1.e-5
            assert max(abs(g['m3']-g['delivered_m3']),abs(g['m3']-g['rock_m3']-g['loose_m3']))<max(
               1.e-4,1.e-10*g['m3'])
        s = c['surveys']['after']
        print(seed,n,k,'active, pooled, T1, last/total rock, ice, land, main river',
              *[round(v,5) for v in (l[20]*100,100*sum(z['current'][1] for z in a)/sum(z['flow'] for z in a),
                100*r['spread']['after'][1]/r['t1_flow'],r['marine']['rock_m3']/1.e6,
                sum(z['marine']['rock_m3'] for z in a)/1.e6,c['ice_m3']/1.e6,s['land_km2'],s['route_km'])])


def checks(a):
    seed = a['seed']
    assert seed in SEEDS and len(a['trials'])==3
    for item,n in zip(a['trials'],SIZES,strict=True):
        audit_step(item,seed,n)
    assert len(a['pairs'])==15
    for label,d in a['pairs'].items():
        assert d['maximum']==max(-d['low'],d['high'])
        assert max(d['quantile']+[d['path_m'],d['path_back_m']])<=d['maximum']
        assert abs(d['signed_m3'])<=d['unsigned_m3']+1.e-5
        assert 0<=d['above10_km2']<=d['land_km2']
        assert d['forward']['old']==d['back']['largest']
        for r in (d['forward'],d['back']):
            assert 0<=r['same_stem']<=r['edges']
            for name in ('area','source'):
                lost,heir,main,near,far = r[name]
                assert min(r[name])>=0. and near<=far
                assert lost+max(heir,main,far)<=1.+1.e-10
        assert abs(d['signed_m3']-d['rock_m3']-d['loose_m3'])<1.e-3
        print(label,'peak, path, switched, heir share',d['maximum'],d['path_m'],
              d['changed_km2'],d['forward']['area'][1])


def evidence(seed,atlas,folders):
    same16.trace = precise
    with np.load(atlas/'start.npz') as x:
        area,xy = x['area'],x['xy']
    trials,worlds,pairs = [],{},{}
    for n,folder in zip(SIZES,folders,strict=True):
        item = json.loads((folder/'closing.json').read_text())
        trials.append(item)
        for rule in RULES:
            src = folder/rule
            with np.load(src/'ground332.npz') as x,np.load(src/'after.npz') as w:
                b,s,h,xr = x['bed'],x['sed'],x['H'],x['rain']
                c = item['cases'][rule]
                assert digest(b)==c['advance']['bed'] and digest(xr)==c['rain']
                assert float(h@area)==c['ice_m3'] and digest(x['stock'])==c['stock']
                assert w['main'][-1]==c['surveys']['after']['outlet']
                worlds[n,rule] = (b,dict(w)),s

    keys = [((n,x),(n,y)) for n in SIZES for x,y in combinations(RULES,2)]
    keys += [((8,r),(n,r)) for r in RULES for n in (4,16)]
    for i,j in keys:
        (a,sa),(b,sb) = worlds[i],worlds[j]
        diff = pair(a,b,area,xy)
        diff.update(rock_m3=float(area@((b[0]-sb)-(a[0]-sa))),loose_m3=float(area@(sb-sa)))
        pairs['%s%d_%s%d'%(i[1],i[0],j[1],j[0])] = diff
    return dict(seed=seed,trials=trials,pairs=pairs)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        for seed in SEEDS:
            result = read(dest,'event%d'%seed)
            assert result['seed']==seed
            checks(result)
    else:
        seed = int(sys.argv[2])
        result = evidence(seed,Path(sys.argv[3]),list(map(Path,sys.argv[4:])))
        checks(result)
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest,'event%d'%seed,result)
