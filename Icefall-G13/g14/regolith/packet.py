"""Read-only cross-check of the small, published R1 evidence. Standard library only."""
from pathlib import Path
import json
import hashlib
import math
from verify import budget, check_peak

HERE = Path(__file__).resolve().parent
DATA = HERE/'evidence'


def read(name):
    return json.loads((DATA/name).read_text())


def verify_files():
    expected = {}
    for row in (DATA/'SHA256SUMS').read_text().splitlines():
        digest,name = row.split('  ',1)
        assert Path(name).name==name and name not in expected
        expected[name] = digest
    assert len(expected)==19
    actual = {file.name for file in DATA.iterdir() if file.name!='SHA256SUMS'}
    assert actual==set(expected)
    for name,digest in expected.items():
        data = (DATA/name).read_bytes()
        assert len(data)<185000 and hashlib.sha256(data).hexdigest()==digest,name
    print('Verified all 19 evidence files')


def main():
    if not __debug__:
        raise RuntimeError('run Python without the -O flag')
    verify_files()
    stages = read('stages.json')
    for seed in ('281115','321492'):
        r,t,v,w,top,a,f = [read(seed+'-'+key+'.json') for key in
            ('replay','terminal','timeline','water','terrain','trial','fresh')]
        assert len(stages[seed]['stages'])==6
        assert len(r['advances'])==len(a['ledger'])==52
        assert len(r['comparison'])==25 and all(q['equal'] for q in r['comparison'].values())
        assert r['equal'] and t['entire_ledger'] and t['identity']
        assert all(x['unequal']==[] and x['max_abs_difference']==0. for x in r['advances'])
        for k in (5,6):
            assert r[f'stage{k}_sha256']==stages[seed]['stages'][k-1]['sha256']==a[f'stage{k}_sha256']
        assert r['counts']==a['counts']
        assert r['v1_sha256']==a['v1_sha256']
        for rec in (r,t,w,a,f):
            check_peak(rec)
        for op in ('creep','repose','spread'):
            assert t[op]['terminal_bytes_equal']
            budget(t[op]['transport'])
            if op!='spread':
                assert t[op]['details']['observer_same']
        assert w['observer']['terminal_bytes_equal']
        assert t['spread']['after']==w['reference']['bands']==stages[seed]['stages'][-1]['bands']
        assert t['spread']['before']==w['incoming']['bands']
        assert top['hills']['soil'].items()<=w['reference']['bands']['hills'].items()
        for kind in ('reference','dry','ice','both'):
            data = w[kind]
            budget(data['budget'])
            assert data['metrics'][3]<data['metrics'][4]
        assert w['both']['covered_motion_m3']==w['ice']['covered_motion_m3']==0.
        for group,n in r['counts'].items():
            c = w['base'][group]
            assert n==c['n']==v['groups'][group]['samples']==sum(c['incoming'].values())
            for k in ('active','loss','sent','mobile','capped','thick_to_thin'):
                assert c[k]['n']==sum(c[k]['incoming'].values())
            for field in ('thin','thick','zero'):
                z = r['trace']['last'][group][field]
                assert (sum(z['by_stage'].values())==sum(z['by_end_year'].values())
                        ==w['reference']['groups'][group][field])
        assert len(a['ledger'])==52 and all(len(k)==46 for k in a['ledger'])
        assert [k[0] for k in a['ledger']]==[x['time'] for x in r['advances']]
        assert max(abs(x[6]) for x in a['ledger'])==f['peak_solid_relative']
        assert a['final_bed']==a['trace']['spread']['bed_sha256']
        assert a['final_sed']==a['trace']['spread']['soil_sha256']
        assert f['direct_check']['verified_final_bytes']
        for k in ('corrected','reintroduced'):
            budget(f[k]['budget'])
            assert f[k]['stats'][3]<f[k]['stats'][4]
        assert f['corrected']['covered_motion_m3']==0.
        assert f['terrain']['hills']['soil'].items()<=f['corrected']['bands']['hills'].items()
        for k in ('reference','corrected'):
            row = f['flow'][k]
            assert math.isclose(row['land_outlet_q_m3s'],row['local_yield_m3s'],rel_tol=1.e-12)
        selected = w['base']['barer']
        print(seed, 'matched',len(r['advances']),'advances and',len(r['comparison']),'terminal arrays')
        print('  Dry bare centres',selected['incoming']['draining'],'/',selected['n'],
              '| Gross donors',selected['sent']['n'],'| At supply limit',selected['capped']['n'])
        print('  Soil-only hill edges and singletons')
        for tag,x in (('Released',w['reference']),('Dry exclusion',w['dry']),
                      ('Ice exclusion',w['ice']),('Both',w['both']),
                      ('Coupled',f['corrected']),('Restored once',f['reintroduced'])):
            b = x['bands']['hills']
            print(f"  {tag:<16} {b['jump']:>7} of {b['edges']:>7}   "
                  f"{100*b['jump']/b['edges']:6.2f}%   {b['higher']+b['lower']:>6}")
        print("  Peak bed difference %.2f m | Changed outlet >250 m %.3f km²" %
              (f['flow']['peak_bed_m'],f['flow']['shifted_250m_km2']))
    print('Portable checks passed. Reproduction from the original stocks is a separate test.')


if __name__=='__main__':
    main()

