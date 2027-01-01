"""Cross-check published observations without loading either terrain archive."""
import csv
import hashlib
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parent
EVIDENCE = BASE/'evidence'


def require(test,key):
    if not test:
        raise AssertionError(key)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code(values):
    for name,mark in values.items():
        require(digest(BASE/name)==mark,name)


def records(value):
    if 'records' in value:
        return value['records']
    data = []
    for name,mark in value['blocks'].items():
        file = EVIDENCE/name
        require(digest(file)==mark,name)
        data.extend(json.loads(file.read_text()))
    return data


def check(seed):
    def path(name):
        return EVIDENCE/f'{seed}-{name}'
    def get(name,protocol,program=None):
        d = json.loads(path(name+'.json').read_text())
        require(d['seed']==seed,name)
        signature = d.get('protocol',d.get('plan_sha256',d.get('plan')))
        code({protocol:signature})
        if isinstance(d['code'],dict):
            code(d['code'])
        else:
            code({program:d['code']})
        if 'network' in d:
            require(d['network']==digest(path('network.json')),name)
        return d

    main = get('network','PLAN.md')
    count = main['pairing']['ordinary']*3
    banks = main['banks']
    require(banks['paired_stations']==count,'station count')
    require(main['duplicated_Q_m3yr']==0.,'original runoff')
    for route in main['routes'].values():
        for key in ('water','wash_load'):
            r = route[key]
            require(all(r[level]['worst_ratio']<=.001 for level in ('cell','basin')),key)
            require(math.isclose(r['in_m3yr'],r['out_m3yr'],rel_tol=.001),key)
            require(0.<=r['net_share']<=r['foreign_source_share']+1.e-11,key)

    sides = get('side','SIDE.md')
    for key,parts in sides['groups'].items():
        stage,width = key.split('_',1)
        v = banks[stage][width]
        require(parts['original']['total']==v['edge']['exposed'],key)
        require(parts['new']['total']==v['new'],key)
        require(parts['continuing']['total']==v['edge']['exposed']-v['lost'],key)
        require(v['edge']['exposed']+v['new']-v['lost']==v['planes']['exposed'],key)
    cap = get('capacity','ENERGY.md')
    for width,d in cap['paired'].items():
        for r in ('edge','planes'):
            row = d[r]
            require(row['stations']==count,width)
            require(row['Q_all_insufficient']+row['Q_requires_disconnected_strips']
                    ==row['Q_axis_insufficient'],width)
        for mode in ('axis','all'):
            z = d['changes'][mode]
            key = f'Q_{mode}_insufficient'
            require(d['edge'][key]+z['new']-z['lost']==d['planes'][key],width)
    bounds = get('transfer','TRANSFER.md')
    for mode,d in bounds['scenarios'].items():
        for r in ('edge','planes'):
            x=d[r]
            require((x['valid']+x['missing'])*3==2*count,mode)
            require(0<=x['all_fail']<=x['axis_fail']<=x['contained_target_fail']<=x['valid'],mode)

    pulse = get('pulses','PLAN.md','report.py')
    require(pulse['table']==digest(path('pulses.csv')),'pulse CSV')
    with path('pulses.csv').open() as f:
        rows = list(csv.DictReader(f))
    require(len(rows)==pulse['runs']==132,'case count')
    base = sum(int(v['cell_gt_0p1pct']) for v in rows)
    require(base==pulse['cases_over_limit'],'cell flags')
    other = get('diversion','DIVERSION.md','diversion.py')
    code(other.get('physics',{}))
    require(other['pairing']==main['pairing'] and other['state_sha256']==main['state_sha256'],
            'outlet input')
    challenge = other.get('pulses',[])
    require(len(challenge)==2*len(other['sample']['sites']),'challenge')
    for v in rows+challenge:
        for keys in [('water_out360','water_stored360')]+[
                    (g+'_out360',g+'_settled360',g+'_suspended360') for g in ('fine','sand')]:
            values = [float(v[k]) for k in keys]
            require(min(values)>=0. and math.isclose(sum(values),1.,abs_tol=.001),v['label'])

    inner = get('nested','CONTINUATION.md','continuation.py')
    require(len(inner['records'])==len(main['sample']['sites']),'nested count')
    for v in inner['records']+other.get('nested',[]):
        source = v['nested']['pulse']['source']
        for r in ('edge','planes'):
            d = v[r]
            for j,q in enumerate(source):
                accounted = sum(d[k][j] for k in ('same','other','reentry','interface','flat'))
                require(math.isclose(accounted,v['exits'][j],abs_tol=.001*q),v['label'])
                require(abs(d['residual'][j])<=.001*q,v['label'])

    inlet = get('inlet','INLET.md')
    require(len(inlet['records'])==32,'inlet count')
    original = {(r['label'],r['division']):r for r in inlet['records']}
    allowed = set()
    for (label,n),r in original.items():
        require(math.isclose(r['minimum_volume']*n**3,original[label,1]['minimum_volume'],
                             rel_tol=1.e-10,abs_tol=1.e-9),label)
        require(r['eligible']==(r['depth']>0. and r['pool_potential']<=r['original_potential']),label)
        require(('release' in r)==(r['eligible'] and n<=4),label)
        if 'release' in r:
            allowed.add((label,n))
    released = get('release','RELEASE.md','release.py')
    code({'interval_review.py':released['review'],'INTERVALS.md':released['followup']})
    require(released['source']==digest(path('inlet.json')),'pool source')
    cases = records(released)
    expected = set()
    for label,n in allowed:
        end = max(4,2*n,8 if original[label,n]['within_archive'] else 0)
        m = n
        while m<=end:
            for dt in (.5,.25):
                expected.add((label,n,m,dt))
            m *= 2
    bad = 0
    for r in cases:
        expected.remove((r['label'],r['source_division'],r['division'],r['dt']))
        require([w['at'] for w in r['observations']]==[1,10,30,120,360],'sampling')
        for z in r['observations']:
            if not z['closed']:
                bad+=1
                require('diagnostic' in z or z['flags'],'missing failed interval')
    require(not expected,'release combinations')

    trace = get('events','EVENTS.md','events.py')
    code({'storage.cpp':trace['solver']})
    require(trace['source']==digest(path('release.json')),'event input')
    observed = [x for r in trace['records'] for x in r['intervals']]
    require(sum(x['original_failure'] for x in observed)==bad,'failure replays')
    require(not any(x['unexplained_units'] for x in observed),'unobserved transfers')

    audit = get('rounding','ROUNDING.md')
    expected_flags = base+sum(v['cell_gt_0p1pct'] for v in challenge)
    require(sum(r['original_flags'] for r in audit['replays'])==expected_flags,'replay coverage')
    counts = [0]*len(audit['replays'])
    for name,mark in audit['details'].items():
        p = EVIDENCE/name
        require(digest(p)==mark,name)
        for row in json.loads(p.read_text())['values']:
            counts[row[0]] += 1
    require(counts==[r['independent_flags'] for r in audit['replays']],'replay cells')
    print(seed,count,'sections,',len(rows)+len(challenge),'forced pulses,',expected_flags,
          'raw cell flags,',bad,'failed fixed-pool intervals')


if __name__=='__main__':
    for seed in (281115,321492):
        check(seed)
    print('Stored reductions and referenced digests agree. Physical failures stand.')
