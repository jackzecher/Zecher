"""Standard-library audit of the registered static tests and retained limitations."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
from cases import D,ZERO,ONE,HERE,OUT,SOURCE,SCALES,GAPS,TOL,sha,read
from moments import MODES


def close(x,y,tol=TOL):
    assert abs(x-y)<tol*max(ONE,abs(y)),(x,y)


def signatures(root,items):
    for key,v in items.items():
        assert sha(root/key)==v,key


def table(folder,name):
    rows=read(folder/(name+'.csv.gz'))
    for row in rows:
        for k,v in row.items():
            if not v or k in ('clock','case','mode','test','constant'):
                continue
            x=D(v)
            assert x.is_finite()
            row[k]=x
            if k.endswith('_error'):
                assert abs(x)<TOL,(name,k,x)
    return rows


def check(folder):
    if not __debug__:
        raise RuntimeError('enable assertions')
    result=json.loads((folder/'study.json').read_text())
    assert result['precision']>=50 and D(result['tolerance'])==TOL
    signatures(HERE,result['source'])
    signatures(SOURCE,result['inputs'])
    signatures(folder,result['results'])
    assert all(result['tests'].values())
    conditions=json.loads((folder/'contact.json').read_text())
    signatures(HERE,conditions['source'])
    signatures(folder,conditions['outputs'])
    assert conditions['study']==sha(folder/'study.json')
    expected=dict(events=42,approach=63,rest=27,layers=249,simultaneous=18,subdivision=180)
    assert expected==result['count']
    data={n:table(folder,n) for n in expected}
    for k,q in data.items():
        assert len(q)==expected[k]
        assert Counter(r['mode'] for r in q)=={m:len(q)//3 for m in MODES}
    for v in data['layers']:
        close(v['bed']+v['quadratic'],v['potential'])
        assert v['quadratic']>=0 and v['volume']>=0
    initial={(v['case'],v['mode']):v for v in data['layers']}
    assert len(initial)==83*len(MODES)
    for v in data['subdivision']:
        original=initial[v['case'],v['mode']]
        close(v['water'],original['volume'])
        close(v['potential'],original['potential'])
        close(v['area'],original['wet'])
    for case in ('25-after','50-after'):
        q=[r for r in data['subdivision'] if r['case']==case and r['mode']=='primary']
        assert [int(t['n']) for t in q]==list(SCALES)
        assert q[-1]['sampling_volume']>D('.02')
    events={(v['clock'],v['mode'],v['relative']):v for v in data['events']}
    for c in ('25','50'):
        for m in MODES:
            q=[events[c,m,i] for i in range(-3,4)]
            for first,last in zip(q,q[1:]):
                close(last['change'],last['potential']-first['potential'])
                close(last['remainder'],last['change']-last['linear'])
            assert q[2]['reach']<1 and q[3]['reach']==1
            if m=='primary':
                assert q[2]['geometry_change']>D('.06')
                assert q[3]['change']<0<q[3]['remainder']
            if m=='original':
                assert q[3]['change']>D('.06')
    for case in ['25','50','pair']:
        for m in MODES:
            q=[v for v in data['approach'] if v['case']==case and v['mode']==m]
            assert [v['gap'] for v in q]==list(GAPS)+[ZERO]
            end=q[-1]
            for v in q[:-1]:
                close(v['potential']+v['remaining'],end['potential'])
                close(v['remaining'],v['gap']*v['secant'])
                close(v['volume_derivative'],ZERO)
                close(v['potential_derivative'],v['potential_central'])
            last=q[-2]
            if m=='original':
                assert last['remaining']>D('.001') and last['secant']>D('1e9')
            else:
                assert abs(last['remaining'])<TOL
                close(last['secant'],last['potential_derivative'])
                assert (last['remaining']>ZERO)==(case=='pair')
    for mode in MODES:
        q=[r for r in data['simultaneous'] if r['mode']==mode]
        last=q[-1]
        assert last['gap']==GAPS[-1]
        for k in ('volume','potential'):
            close(last[k+'_defect'],last[k+'_11']-last[k+'_01']-last[k+'_10'])
        close(last['volume_defect'],ZERO)
        close(last['potential_defect'],ZERO if mode=='primary' else ONE/24)
    for r in data['rest']:
        if r['head']!=ONE:
            close(r['dp'],r['head']*r['dv'])
            close(r['dv'],r['wet'])
    secondary=table(folder,'contact')
    assert conditions['count']==len(secondary)==18
    for r in secondary:
        if r['delta']!=GAPS[-1]:
            continue
        if r['test']=='saturation':
            assert r['potential_left']<D('-.16') and r['potential_right']==ZERO
        else:
            close(r['width_jump'],-ONE)
            if r['constant']=='depth':
                close(r['volume_jump'],ONE/30)
            else:
                close(r['volume_jump'],ZERO)
                if r['case']=='synthetic':
                    assert r['potential_left']<ZERO<r['potential_right']
    print('Verified',sum(expected.values()),'registered rows and',len(secondary),'switch observations')
    print('Retained positive geometric work, first-contact kink and interpolation errors')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=OUT)
    check(p.parse_args().evidence)
