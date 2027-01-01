"""Recompute the two reference panels and audit archived metrics without C++."""
from collections import Counter
from pathlib import Path
import json
import math
import cases
import challenge
import compare
import native
import reference

DATA = Path(__file__).resolve().parent/'evidence'


def load(name):
    obj = json.loads((DATA/(name+'.json')).read_text())
    json.dumps(obj,allow_nan=False)
    return obj


def audit(entry):
    errors = []
    for key in compare.METRICS:
        tolerance = entry['volume_tol_m3'] if key.endswith('m3') else native.DEPTH_TOL
        assert math.isfinite(entry[key]) and entry[key]>=0.
        if entry[key]>tolerance:
            errors.append(key)
    assert sorted(errors)==sorted(entry['failures'])
    assert entry['status']==('failed' if errors else 'passed')


def verify_build(log,panel,rows,failed):
    assert len(log['calls'])==2*len(panel)
    for k,entry in enumerate(log['calls']):
        assert entry['case']==panel[k//2]['name']
        assert entry['variant']==('reindexed_shifted' if k%2 else 'base')
        assert entry['limited']==('Z' in rows[k//2]['mask'])
        assert entry['code']>=0
        audit(entry)
    summary = compare.describe(log['calls'])
    assert json.loads(json.dumps(summary))==log['summary']
    assert summary['status'].get('failed',0)==failed
    print(log['library'],summary['status'],'max cut error',summary['worst']['cut_m']['value'])


def profile(panel,rows):
    report = Counter()
    for tree,sol in zip(panel,rows):
        n = tree['n']
        assert sol['examined']==3**n and sol['admissible']==1
        assert sol['max_normalized_defect_m']<1.e-35
        assert tree['name']==sol['name']
        d = sol['cut_m']+[0.]
        h = [z-v for z,v in zip(tree['initial'],d)]
        report['trees'] += 1
        report['limited_trees'] += 'Z' in sol['mask']
        report['limited_with_donor_trees'] += any(
            label=='Z' and i in tree['receiver'] for i,label in enumerate(sol['mask']))
        adverse = False
        moving = False
        for i,j in enumerate(tree['receiver']):
            assert tree['initial'][i]>tree['initial'][j]
            label = sol['mask'][i]
            report[label] += 1
            report['reaches'] += 1
            if label=='Z':
                assert abs(sol['flux_m3yr'][i])<1.e-35
                report['limited_with_deposit'] += d[i]<-1.e-12
            if h[i]<h[j]:
                adverse = True
                report['adverse'] += 1
                report['adverse_80mm'] += h[i]+.08<h[j]
                if label!='Z':
                    assert sol['flux_m3yr'][i]>0.
                    moving = True
                    report['adverse_exporting'] += 1
                    report['adverse_80mm_exporting'] += h[i]+.08<h[j]
        report['adverse_trees'] += adverse
        report['adverse_exporting_trees'] += moving
        # Independent round-trip through direct upstream flux accumulation.
        ideal = dict(code=0,finite=True,changed=[],initial=tree['initial'],bed=h,
            sed=sol['sed_m']+[0.],out=[0.]*n+[sol['export_m3']],
            floodlog=[0.]*6,book=[0.]*8)
        assert native.score(tree,sol,ideal)['status']=='passed'
    return dict(report)


def verify_abort(log,panels):
    counts = []
    for block,trees in zip(log['panels'],panels):
        assert block['panel_sha256']==cases.digest(trees)
        assert len(block['calls'])==2*len(trees)
        seen = Counter()
        for k,entry in enumerate(block['calls']):
            assert entry['tree']==trees[k//2]['name'] and entry['transformed']==bool(k%2)
            seen[entry['status']] += 1
            if entry['status']=='rejected':
                assert entry['code']==-1 and not entry['changed']
                assert entry['sentinel']=={'code':-1,'changed':[]}
            else:
                assert entry['status']=='passed' and entry['code']>=0
                audit(entry)
        assert dict(seen)==block['counts'] and seen['rejected']==block['sentinel_calls']
        assert block['atomicity_or_code_failures']==0
        counts.append(dict(seen))
    assert counts==[dict(rejected=120,passed=30),dict(rejected=26)]
    print(log['library'],counts,'all rejected calls and sentinel repeats preserved')


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    p = cases.frozen()
    q = cases.frozen('supplement')
    print('Generated inputs match archive',cases.digest(p)==cases.digest(cases.panel()),
          cases.digest(q)==cases.digest(list(challenge.supplemental())))
    a = load('reference')
    b = load('challenge')
    assert a==reference.run()
    assert cases.digest(q)==b['panel_sha256'] and b['solutions']==challenge.reference(q)
    assert b['policies']==sum(row['examined'] for row in b['solutions'])
    print('Primary',profile(p,a['solutions']))
    print('Supplement',profile(q,b['solutions']))
    for name,failures in (('column0',64),('column1',64),('active0',0),('active1',0)):
        log = load(name)
        assert log['panel_sha256']==cases.digest(p)
        verify_build(log,p,a['solutions'],failures)
        assert not log['summary']['failed_unlimited']
    assert len(b['builds'])==3
    for log in b['builds']:
        assert load(Path(log['library']).stem)['sha256']==log['sha256']
        verify_build(log,q,b['solutions'],22 if log['library']=='column0.so' else 0)
    verify_abort(load('abort'),(p,q))
    print('Independent reference and recorded call checks passed.')


if __name__=='__main__':
    main()

