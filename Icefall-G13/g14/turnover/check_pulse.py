"""T3 small evidence packet. Verify locally without invoking either integrator."""
from pathlib import Path
import gzip, hashlib, json, sys
from math import fsum
from pulse import panel, GRADE


def pack(folder,dest):
    dest.mkdir(parents=True,exist_ok=False)
    for name in ('pulse256','rates'):
        raw = (folder/f'{name}.log').read_bytes()
        items = [json.loads(x) for x in raw.splitlines()]
        assert all('failure' not in x for x in items)
        (dest/f'{name}.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))


def read(dest,name):
    data = gzip.decompress((dest/f'{name}.jsonl.gz').read_bytes())
    return [json.loads(line) for line in data.splitlines()]


def compare(rows,ref):
    def error(row):
        y = ref[row['name']]
        bed = max(abs(a-b) for a,b in zip(row['terminal_m'],y['terminal_m']))
        store = abs(row['water_store_m3']-y['water_store_m3'])
        out = abs(row['export_m3']-y['export_m3'])
        return bed,store,out
    return [max(a) for a in zip(*(error(row) for row in rows))]


def verify(dest):
    trees = {x['name']:x for x in panel()}
    rows = read(dest,'pulse256')
    continuous = read(dest,'rates')
    exact = {r['name']:r for r in json.loads((GRADE/'evidence/continuous.json').read_text())['results']}
    assert set(exact)==set(trees)
    assert len(continuous)==2*len(trees)
    ref = {r['name']:r for r in continuous if r['method']=='DOP853'}
    rk = [r for r in continuous if r['method']=='RK45']
    assert len(rk)==len(ref)==len(trees) and {r['name'] for r in rk}==set(ref)
    for item in continuous:
        tree = trees[item['name']]
        n = tree['n']
        assert len(item['events'])==n-1
        assert abs(item['solid_error_m3'])<1.e-5
        assert abs(item['water_error_m3'])<1.e-5
        assert item['events'][0]['edge']==exact[item['name']]['barrier']
    def first_error(d):
        return max(abs(r['events'][0]['year']-exact[r['name']]['event_year']) for r in d)
    report = dict(reference_gap=compare(rk,ref),first_year=first_error(ref.values()),
                  largest_solid_m3=max(abs(r['solid_error_m3']) for r in ref.values()),
                  largest_water_m3=max(abs(r['water_error_m3']) for r in ref.values()))
    assert len(rows)==3*9*len(trees)
    for r in rows:
        tree = trees[r['name']]
        n,rec = tree['n'],tree['receiver']
        z = r['terminal_m']+[tree['initial'][-1]]
        w = z.copy()
        for i in reversed(range(n)):
            w[i] = max(w[i],w[rec[i]])
        dv = fsum((w[i]-z[i])*tree['area'][i] for i in range(n))
        ds = fsum((z[i]-tree['initial'][i])*tree['area'][i] for i in range(n))
        assert abs(dv-r['water_store_m3'])<=1.e-7
        assert abs(ds+r['export_m3']-fsum(tree['supply'])*tree['dt'])<=1.e-6
        assert 0<r['min_flow_ratio']<=1.
        assert r['warning_links']==sum(z[i]<z[j]-.08 for i,j in enumerate(rec) if j<n)
        assert min(r['cover_m'])>=0. and r['export_m3']>=0.
        assert abs(r['solid_error_m3'])<=1.e-6
        debt = dv if r['policy']=='free' else 0.
        assert abs(r['water_error_m3']-debt)<=1.e-5
        assert abs(dv+r['outflow_m3']-tree['q'][-1]*tree['dt']-debt)<=1.e-5
        if r['policy']!='fixed':
            assert len(r['events'])==n-1
            assert r['events'][0]['edge']==exact[r['name']]['barrier']
    for policy in ('event','fixed','free'):
        report[policy] = {}
        for n in (1,2,4,8,16,32,64,128,256):
            group = [r for r in rows if r['policy']==policy and r['parts']==n]
            assert {r['name'] for r in group}==set(trees)
            report[policy][n] = dict(max_error=compare(group,ref),
                first_year=first_error(group) if policy!='fixed' else None,
                warning_links=sum(r['warning_links'] for r in group),
                events=sum(len(r['events']) for r in group),
                min_water_m3=min(r['water_store_m3'] for r in group),
                max_water_m3=max(r['water_store_m3'] for r in group),
                min_flow_ratio=min(r['min_flow_ratio'] for r in group),
                solid_m3=max(abs(r['solid_error_m3']) for r in group),
                water_m3=max(abs(r['water_error_m3']) for r in group))
    return report


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    root = Path(sys.argv[1])
    if len(sys.argv)==3:
        pack(Path(sys.argv[2]),root)
    print(json.dumps(verify(root),allow_nan=False,indent=1))
