"""Rebuild exact targets and recover both native observation streams offline."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import json
import panel
import audit
import oracle
import progressive

ROOT = Path(__file__).resolve().parent


def replay(label,rows,solver):
    path = ROOT/'evidence'/(label+'.json')
    data = json.loads(path.read_bytes())
    assert data['panel_sha256']==panel.digest(rows)
    recovered = audit.evaluate(rows,archive=data['exceptions'],solver=solver)
    for k,value in recovered.items():
        assert value==data[k],(label,k)
    calls = [dict(zip(data['columns'],v)) for v in data['checks']]
    print(label,'profiles',len(rows),'calls',len(calls),
          'outputs',sum(v['inputs'] for v in calls),
          'differing from correctly rounded',sum(v['rounding_count'] for v in calls),
          'max ULP',max(v['max_ulp'] for v in calls),flush=True)
    assert max(v['max_ulp'] for v in calls)==1
    assert sum(v['rounding_count'] for v in calls)==60
    for group in ('fixed','many','precision','supplement'):
        profiles = [p for p in data['profiles'] if p['group']==group]
        if not profiles:
            continue
        names = {p['case'] for p in profiles}
        subset = [v for v in calls if v['case'] in names]
        base = [v for v in subset if v['variant']=='base']
        print(group,'below maximum',sum(v['below_maximum'] for v in profiles),
              'calls',len(subset),'outputs',sum(v['inputs'] for v in subset),
              'changed variants',dict(Counter(v['variant'] for v in subset if v['transformed_count'])),
              'base overshoots',sum(v['over_levels']>0 for v in base),
              'largest base overshoot in m³',max(v['over_m3'] for v in base),flush=True)
        if group=='many':
            assert len(profiles)==48 and len(subset)==430
            assert sum(v['inputs'] for v in subset)==18232
            assert all(v['transformed_count']==v['rounding_count']==0 for v in subset)
            assert sum(v['over_levels']>0 for v in base)==7
            assert sum(v['below_maximum'] for v in profiles)==(5 if label=='c12' else 0)
        if label=='c14':
            assert all(not p['below_maximum'] for p in profiles)
    assert set(k.split('/')[0] for k in data['exceptions'])=={
        'tie_split','tie_merged','bounded_split','bounded_merged'}
    return data


def compare_bases(rows):
    # Use the exact allocations, with no dependence on compiled observations.
    results = {}
    higher = 0
    for row in rows:
        c = list(map(oracle.units,row['cap']))
        d = list(map(oracle.units,row['demand']))
        x,left = oracle.solve(c,d)
        y,right = progressive.solve(c,d)
        assert left==right and all(a<=b for a,b in zip(x,y))
        assert (sum(x)==left)==(x==y)
        higher += sum(a<b for a,b in zip(x,y))
        results[row['name']] = (sum(x)/oracle.UNIT,sum(y)/oracle.UNIT)
    assert results['impossible']==(1,10)
    assert results['shared8']==(F(10000,11),F(2125,2))
    assert results['shared16']==(F(14000,19),F(2125,2))
    assert results['crowded']==(F(7100,21),475)
    assert results['bounded_split']==results['bounded_merged']==(768,768)
    print('Strictly increased requests on the shared base profiles',higher,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    primary = panel.panel()
    extra = progressive.cases()
    assert extra[:len(primary)]==primary
    old = replay('c12',primary,oracle.solve)
    new = replay('c14',extra,progressive.solve)
    assert old['exceptions']==new['exceptions']
    compare_bases(primary)
    print('Exact constraints, progressive fairness, and archived native streams verified.')

