"""Validate individual-step attribution and paired process differences."""
import json,sys
from pathlib import Path
import numpy as np
from record import read,SEEDS
from account13 import DAYS,NAMES,points,HERE
from pulses5 import frozen


def totals(rows):
    q = sum(r['flow'] for r in rows)
    flag = sum(r['flagged'][1] for r in rows)
    parts = np.sum([r['last'] for r in rows],axis=0)
    assert abs(flag-parts.sum())<1.e-10*q
    return [100*flag/q,(100*parts/flag).tolist()]


def verify(data):
    seed,n = data['seed'],data['n']
    assert n in (8,16) and seed in SEEDS and data['names']==list(NAMES)
    baseline = read(HERE/'atlas-data',f'rivers{seed}')['cases'][str(n)]['steps']
    assert len(baseline)==len(data['steps'])==13*n
    for p,b in zip(data['steps'],baseline):
        assert p['bed']==b['bed'] and p['t']==b['ledger'][0]
        assert p['flow']==b['flow'] and p['flagged']==b['current']
        assert sum(p['counts'])==b['current'][0] and min(p['counts'])>=0
        assert abs(sum(p['last'])-b['current'][1])<max(1.e-5,1.e-11*p['flow'])
        assert min(p['last'])>=0 and p['error_m']<1.e-8 and p['rock_error_m']<1.e-8
        assert np.shape(p['sites'])==(len(NAMES),len(data['sites']))
    for j in (12,13):
        print(seed,n,j,totals(data['steps'][:n*j]))


def difference(a,b,ids,site):
    i = ids.index(site)
    u = np.asarray([s['sites'][-1][i] for s in a])
    v = np.asarray([s['sites'][-1][i] for s in b[1::2]])
    delta = v-u
    result = {}
    for threshold in (.01,1.,10.,50.):
        ix, = np.where(np.abs(delta)>threshold)
        if ix.size:
            j = int(ix[0])
            p = a[j]['sites']
            q,r = b[2*j]['sites'],b[2*j+1]['sites']
            x = np.asarray(p)[:,i]
            y = np.vstack((q,r))[:,i]
            dif = np.diff(y,prepend=v[j-1] if j else y[0]).reshape(2,-1).sum(axis=0)
            dif -= np.diff(x,prepend=u[j-1] if j else x[0])
            # Include any first-step uplift difference at the identical opening.
            if j==0:
                dif[0] += y[0]-x[0]
            assert abs(dif.sum()-delta[j]+(delta[j-1] if j else 0.))<1.e-8
            result[str(threshold)] = dict(t=a[j]['t'],difference=float(delta[j]),
                                          contributions=dif.tolist())
    return result


def compare(base,finer,left,right):
    pair = [json.loads((folder/'account.json').read_text()) for folder in (left,right)]
    for data in pair:
        verify(data)
    p,q = pair
    assert p['sites']==q['sites'] and p['points']==q['points']==points(base,finer)
    assert p['seed']==q['seed'] and p['n']==8 and q['n']==16
    rows = []
    for k in DAYS:
        with np.load(left/f'sum{k}.npz') as a,np.load(right/f'sum{k}.npz') as b:
            dz = b['dz']-a['dz']
            rock = b['rock']-a['rock']
        with np.load(base/f'ground{k}.npz') as x,np.load(finer/f'ground{k}.npz') as y:
            diff = y['bed']-x['bed']
            dr = diff-y['sed']+x['sed']
        for field,parts in [(diff,dz),(dr,rock)]:
            np.testing.assert_allclose(field,parts.sum(axis=0),rtol=0.,atol=1.e-8)
        ix = 8*(k-319)
        cases = []
        for r in p['points']:
            if r['k']!=k:
                continue
            i = r['id']
            assert abs(diff[i])==r['error_m']
            first = difference(p['steps'][:ix],q['steps'][:2*ix],p['sites'],i)
            cases.append(dict(**r,delta_m=float(diff[i]),bed=dz[:,i].tolist(),
                              rock=rock[:,i].tolist(),first=first))
        with np.load(base/'start.npz') as x:
            area = x['area']
        def sums(d):
            return dict(signed_m3=(d@area).tolist(),abs_m3=(abs(d)@area).tolist(),
                        max_m=np.max(abs(d),axis=1).tolist())
        rows.append(dict(k=k,sites=cases,bed=sums(dz),rock=sums(rock),
                         abs_m3=float(abs(diff)@area),signed_m3=float(diff@area)))
    return dict(cases=pair,contrasts=rows)


def check(report,seed):
    for h in report['cases']:
        assert h['seed']==seed
        verify(h)
    p,q = report['cases']
    assert q['sites']==p['sites'] and q['points']==p['points']
    assert [row['k'] for row in report['contrasts']]==list(DAYS)
    for row in report['contrasts']:
        k = row['k']
        index = 8*(k-319)
        assert abs(sum(row['bed']['signed_m3'])-row['signed_m3'])<max(1.e-4,row['abs_m3']*1.e-10)
        assert row['abs_m3']<=sum(row['bed']['abs_m3'])+1.e-4
        assert [r['group'] for r in row['sites']]==['global','basin','river']
        for r in row['sites']:
            site = r['id']
            assert r['first']==difference(p['steps'][:index],q['steps'][:2*index],q['sites'],site)
            assert abs(r['delta_m']-sum(r['bed']))<1.e-8 and r['error_m']==abs(r['delta_m'])
            x = p['steps'][index-1]['sites'][-1][p['sites'].index(site)]
            y = q['steps'][2*index-1]['sites'][-1][p['sites'].index(site)]
            assert y-x==r['delta_m']
            print(seed,k,r['group'],site,round(y-x,3),
                  {key:round(d,3) for key,d in zip(NAMES,r['bed']) if abs(d)>.1})


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    dest = Path(sys.argv[1])
    if len(sys.argv)>2:
        seed = int(sys.argv[2])
        assert seed in SEEDS
        r = compare(*map(Path,sys.argv[3:]))
        check(r,seed)
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest,f'account{seed}',r)
    else:
        for seed in SEEDS:
            check(read(dest,f'account{seed}'),seed)
