"""Exercise one fluvial13 build against the preregistered dense flux oracle."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
from cases import frozen,digest
import native

REF = Path(__file__).resolve().parent / 'evidence' / 'reference.json'
METRICS = ('cut_m','cover_m','supply_m','complement_m','balance_m3','export_m3')


def describe(entries):
    worst = {}
    for k in METRICS:
        values = [(e[k],e['case'],e['variant']) for e in entries if k in e]
        if values:
            value,case,variant = max(values)
            worst[k] = dict(value=value,case=case,variant=variant)
    return dict(status=dict(Counter(e['status'] for e in entries)),
        passed_limited=sum(e['limited'] and e['status']=='passed' for e in entries),
        failed_unlimited=sum(not e['limited'] and e['status']=='failed' for e in entries),
        failed_limited=sum(e['limited'] and e['status']=='failed' for e in entries),
        failure_types=dict(Counter(k for e in entries for k in e.get('failures',()))),
        code_counts=dict(sorted(Counter(e['code'] for e in entries).items())),
        adverse=sum(e.get('adverse',0) for e in entries),
        worst=worst)


def run(library,case=None):
    p = frozen()
    oracle = json.loads(REF.read_text())
    assert oracle['panel_sha256']==digest(p)
    assert len(p)==len(oracle['solutions'])
    f = native.load(library)
    entries = []
    details = []
    for x,y in zip(p,oracle['solutions']):
        assert x['name']==y['name']
        if case and case!=x['name']:
            continue
        for transformed in (False,True):
            obs = native.invoke(f,x,transformed)
            report = native.score(x,y,obs)
            entries.append(dict(case=x['name'],variant='reindexed_shifted' if transformed else 'base',
                                limited='Z' in y['mask'],**report))
            if case:
                details.append(dict(inputs=x,reference=y,observation=obs))
    if not entries:
        raise ValueError('unrecognized case')
    result = dict(library=library.name,sha256=hashlib.sha256(library.read_bytes()).hexdigest(),
                  panel_sha256=oracle['panel_sha256'],summary=describe(entries),calls=entries)
    if case:
        result['details'] = details
    return result


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('library',type=Path)
    p.add_argument('--case',type=str)
    print(json.dumps(run(**vars(p.parse_args())),allow_nan=False,indent=1))

