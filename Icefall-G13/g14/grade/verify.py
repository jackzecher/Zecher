"""Offline verification and small tables for the grade packet."""
from pathlib import Path
from statistics import median
from math import fsum,ulp
import argparse
import json
from grade import panel,ORACLE,digest,LEVELS,BISECTIONS
from continuous import run as reference

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'evidence'


def read(file):
    d = json.loads(file.read_text())
    json.dumps(d,allow_nan=False)
    return d


def build_data(build,trees):
    linked = read(ORACLE/'evidence'/f'active{build}.json')
    rows = []
    for h in ('original','prefix'):
        y = read(DATA/f'active{build}-{h}.json')
        assert y['horizon']==h and y['bisections']==BISECTIONS
        assert y['sha256']==linked['sha256'] and y['pulse_sha256']==digest(trees)
        assert len(y['results'])==len(trees)
        if h=='original':
            rows = y['results']
        else:
            for a,b in zip(rows,y['results']):
                assert all(b[k]==a[k] for k in a if k!='original')
                a['prefix'] = b['prefix']
    return rows


def verify_pair(tree,series,ref,prior):
    n = tree['n']
    assert tree['name']==series['name']==ref['name']==prior['name']
    assert series['duration_year']==tree['dt'] and series['water_m3yr']==tree['q'][:-1]
    assert series['supply_m3yr']==tree['supply'] and series['receiver']==tree['receiver']
    initial = tree['initial']
    expected = [initial[i]-initial[j] for i,j in enumerate(tree['receiver'][:-1])]
    assert expected==series['initial_drop_m'] and min(expected)>0.
    assert all(f>0. for f in ref['initial_solid_m3yr'])
    assert ref['max_cover_use_bound']<1. and ref['grade_rate_upper_myr']<0.
    assert ref['receiver']==n-1 and ref['receiver']==tree['receiver'][ref['barrier']]
    assert ref['event_fraction']<1./64.
    # The uncut proposed first step has an independent dense C9 oracle.
    uncut = series['original'][0]['event']
    assert series['short_year']==2*uncut['upper_year']
    end = [z-d for z,d in zip(initial,prior['cut_m']+[0.])]
    proposed = [end[i]-end[j] for i,j in enumerate(tree['receiver'][:-1])]
    assert min(proposed)<0. and abs(min(proposed)-uncut['proposed_min_m'])<1.e-10
    assert [i for i,v in enumerate(proposed) if v<=0.]==uncut['proposed_edges']
    assert [i for i,v in enumerate(proposed) if v<-.08]==uncut['below_80mm']
    assert abs(prior['export_m3']-uncut['proposed_export_m3'])<1.e-7
    for kind in ('original','prefix'):
        duration = series['duration_year' if kind=='original' else 'short_year']
        assert [v['steps'] for v in series[kind]]==list(LEVELS)
        for v in series[kind]:
            step = duration/v['steps']
            event = v['event']
            low,high = v['safe_year'],event['upper_year']
            assert v['whole_steps']*step<=low<high<=(v['whole_steps']+1)*step+ulp(high)
            assert high-low<=step/(2**BISECTIONS)+3*ulp(high)
            assert event['barrier_edges']==[ref['barrier']]
            assert event['safe_min_m']>0.>=event['upper_min_m']
            assert event['proposed_min_m']<=0.
            assert set(event['below_80mm']).issubset(event['proposed_edges'])
            assert v['calls']==v['whole_steps']+1+BISECTIONS
            assert v['max_step_error_m3']<1.e-7 and v['max_defect_m']<2.e-9
            assert abs(v['source_m3']-fsum(tree['supply'])*low)<1.e-10
            assert abs(v['balance_m3'])<1.e-7
            assert abs(fsum((v['bed_change_m3'],v['export_m3'],-v['source_m3'],
                             -v['balance_m3'])))<1.e-10
            if kind=='original':
                assert v['whole_steps']==0
        if kind=='prefix':
            assert series[kind][-1]['whole_steps']==31
            absdiff = [abs(time(v)-ref['event_year']) for v in series[kind]]
            assert all(l>r for l,r in zip(absdiff[1:],absdiff[2:]))


def time(v):
    return .5*(v['safe_year']+v['event']['upper_year'])


def tables(series,ref):
    out = ['# Pulse cases at the first loss of grade','',
        'Each edge is identified by its local donor and receiver indices. The first two flows are fixed water discharges. The next two are initial sediment outfluxes from the continuous equations. All four are in m³/yr. Positive drop means the initial receiver bed is lower.','',
        '| Tree | First edge | Initial drop (mm) | Water donor | Water receiver | Sediment donor | Sediment receiver |',
        '|---|---|---:|---:|---:|---:|---:|']
    for a,b in zip(series,ref):
        i,j = b['barrier'],b['receiver']
        q,F = a['water_m3yr'],b['initial_solid_m3yr']
        out.append(f"| {a['name']} | {i} → {j} | {a['initial_drop_m'][i]*1000:.4f} | "
                   f"{q[i]:.2f} | {q[j]:.2f} | {F[i]:.6g} | {F[j]:.6g} |")
    out += ['','## Timing and solid volume','',
        'Times are in years. The first estimate bisects one proposed call. The refined estimate uses 64 equal subdivisions of the shorter horizon. Its solid volumes in m³ cover all accepted steps and the safe fraction of the last step. Bed gain is net deposition over the tree. The signed residual is bed gain plus export minus supply. Entries are rounded independently.','',
        '| Tree | Duration | One call | Refined | Continuous | Supply | Export | Bed gain | Residual |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for a,b in zip(series,ref):
        v = a['prefix'][-1]
        out.append(f"| {a['name']} | {a['duration_year']:g} | {time(a['original'][0]):.8f} | "
                   f"{time(v):.8f} | {b['event_year']:.8f} | {v['source_m3']:.5f} | "
                   f"{v['export_m3']:.5f} | {v['bed_change_m3']:.5f} | {v['balance_m3']:.2e} |")
    return '\n'.join(out)+'\n'


def main(create):
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    p = panel()
    ref = read(DATA/'continuous.json')
    assert ref==reference()
    c = ref['results']
    prior = {a['name']:a for a in read(ORACLE/'evidence'/'reference.json')['solutions']}
    builds = [build_data(j,p) for j in range(2)]
    for series in builds:
        for x,a,b in zip(p,series,c):
            verify_pair(x,a,b,prior[x['name']])
    for kind in ('original','prefix'):
        for a,b in zip(*builds):
            for x,y in zip(a[kind],b[kind]):
                assert x['safe_year']==y['safe_year']
                for field in ('upper_year','proposed_edges','below_80mm','barrier_edges'):
                    assert x['event'][field]==y['event'][field]
        rows = [v for a in builds[0] for v in a[kind]]
        print(kind,'calls per build',sum(v['calls'] for v in rows))
        for j in range(len(LEVELS)):
            r = [a[kind][j] for a in builds[0]]
            events = [v['event'] for v in r]
            errors = [abs(time(v)-t['event_year']) for v,t in zip(r,c)]
            relative = [e/t['event_year'] for e,t in zip(errors,c)]
            print('N',LEVELS[j],'edges',sum(len(e['proposed_edges']) for e in events),
                  'below -80 mm',sum(len(e['below_80mm']) for e in events),
                  'max reversal m',max(-e['proposed_min_m'] for e in events),
                  'max timing error yr',max(errors),'median/max fraction',median(relative),max(relative))
    table = ROOT/'PULSES.md'
    content = tables(builds[0],c)
    if create:
        with table.open('x') as stream:
            stream.write(content)
    assert table.read_text()==content
    print('Continuous solution, archived native comparisons and pulse tables verified.')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true',help='create the pulse table once')
    main(**vars(p.parse_args()))

