"""Recompute independent references from compact fixtures without a C++ build."""
import counterexample as ex
from pathlib import Path
import json
import numpy as np
import bounds
import cycle
import order
import timing

EVIDENCE = Path(__file__).resolve().parent / 'evidence'


def read(name):
    return json.loads((EVIDENCE/name).read_text())


def near(a,b,tol=1.e-10):
    np.testing.assert_allclose(a,b,rtol=0.,atol=tol)


def branch():
    data = read('negative.json')
    x = ex.case()
    fresh = ex.check([])
    near(fresh['reference']['cut_m'],data['reference']['cut_m'])
    assert data['reference']['examined']==128 and data['reference']['valid']==1
    assert fresh['freeze'][-1]['index']==6 and fresh['freeze'][-1]['next_loose']==[6]
    assert fresh['without_freeze'][-1]['index']==7
    assert len(data['controls'])==2
    for w in data['controls']:
        assert w['pass_index']==6 and w['reported_changes']==0
        d = np.array(w['cut_m'])
        err = ex.residual(x,d)
        near(err['power_error'],w['power_error'])
        near(err['max_local_depth_error_m'],w['max_local_depth_error_m'])
        near(w['remaining_tributary_m'],x['sed'][6]-d[6])
        near(np.max(abs(d-data['reference']['cut_m'])),w['max_difference_oracle_m'])
        assert 2.51e-4 < err['max_local_depth_error_m'] < 2.53e-4
        assert abs(w['volume_error_m3'])<1.e-7 and w['spill_m3']==w['clip_m3']==0.
    return {w['file']:w['sha256'] for w in data['controls']}


def limits(files):
    checks = read('bounds.json')
    assert {v['file']:v['sha256'] for v in checks}==files
    x = bounds.cascade()
    s = x['sed'][:-1]
    a = ex.solve(x,np.arange(len(s))<len(s)-1)
    b = ex.solve(x,np.ones(len(s),bool))
    assert (b>s).all()
    for row in checks:
        v = row['cascade']
        assert v['pass_return']==12 and v['changes']==1
        near(s,v['cover_m'])
        near(abs(a-b).max(),v['max_difference_oracle_m'])
        near(ex.residual(x,a)['max_local_depth_error_m'],v['observed_local_error_m'])
        w = row['deposition']
        near(w['outgoing_m3yr'],w['input_m3yr']-w['deposit_m']*18000./25000.)
        near(w['outgoing_ratio'],w['outgoing_m3yr']/w['zero_erosion_load_m3yr'])
        assert w['infinite_Kdep_deposit_m']>w['deposit_m']>0.
        r = row['adverse']
        near(-r['unconstrained_outgoing_m3yr'][0]*25000.,r['clipped_m3'])
        near(r['final_bed_m'][0]-r['final_bed_m'][1],r['final_upper_drop_m'])
        assert r['final_upper_drop_m']<0.<r['initial_upper_drop_m']
        assert max(abs(c['volume_error_m3']) for c in (v,w,r))<1.e-7


def reversible(files):
    old = read('cycle.json')
    check = cycle.check([])
    assert old['transition']==check['transition']
    assert old['simultaneous_path']==check['simultaneous_path']
    for i in range(8):
        near(old['table'][i]['cut_m'],check['table'][i]['cut_m'])
    assert {v['file']:v['sha256'] for v in old['controls']}==files
    crossing = .03/np.array(check['table'][0]['cut_m'])
    assert crossing[1]<crossing[2]<1.<crossing[0]
    for v in old['controls']:
        assert v['pass_return']==8 and v['changes']==0
        near(v['cut_m'],check['table'][7]['cut_m'])
        near(v['max_local_depth_error_m'],check['table'][7]['max_local_depth_error_m'])
        assert v['max_oracle_error_m']>.005
        assert abs(v['volume_error_m3'])<1.e-7
    units = read('units0.json')
    for row in units[:2]:
        near([r['cut_m_year_inputs'] for r in row['pairs']],[.2,.2])
        near([r['cut_m_second_inputs'] for r in row['pairs']],[.2,0.])
    order.test()


def reference_substeps(x,n,drop):
    # Solve all four possible labels independently at each substep.
    u = dict(x,bed=x['bed'].copy(),sed=x['sed'].copy(),dt=x['dt']/n)
    for k in range(1,n+1):
        u['bed'][2] = x['bed'][2]-drop*k/n
        states = timing.endpoint_solutions(u,0.,True)
        assert len(states)==1
        d = np.array(states[0]['cut_m'])
        assert (d>0.).all()
        u['bed'][:2] -= d
        u['sed'][:2] = np.maximum(u['sed'][:2]-d,0.)
        assert np.all(np.diff(u['bed'])<0.)
    return x['bed'][:2]-u['bed'][:2]


def reference_time(name):
    data = read(name)
    x = {k:np.asarray(v) if k not in ex.CONSTANT else v for k,v in data['fields'].items()}
    for label in ('fixed','linear_fall'):
        v = data[label]
        drop = v['prescribed_drop_m']
        if label=='linear_fall':
            near(drop,x['bed'][2]-data['original_post_m'][2])
        else:
            assert drop==0.
        exact = timing.continuous(x,drop)
        near(exact['cut_m'],v['continuous']['cut_m'])
        near([e['at_year'] for e in exact['events']],
             [e['at_year'] for e in v['continuous']['events']],1.e-6)
        assert min(r['lower_bound_m_per_year'] for r in exact['events'])>0.
        old = timing.endpoint_solutions(x,drop,False)
        new = timing.endpoint_solutions(x,drop,True)
        assert len(new)==1
        near([r['cut_m'] for r in old],[r['cut_m'] for r in v['legacy_valid']])
        near(new[0]['cut_m'],v['c7_valid'][0]['cut_m'])
        if label=='linear_fall':
            recorded = x['bed'][:2]-data['original_post_m'][:2]
            assert min(np.max(abs(recorded-r['cut_m'])) for r in old)<1.e-10
        assert set(v['candidates'])=={'column0.so','column1.so'}
        errors = []
        for j in range(7):
            n = 2**j
            d = reference_substeps(x,n,drop)
            errors.append(float(d[1]-exact['cut_m'][1]))
            for rows in v['candidates'].values():
                a = rows[j]
                assert a['intervals']==n and a['max_pass_index']<6
                near(d,a['cut_m'])
                near(x['sed'][1]-d[1],a['cover_minus_cut_m'])
                near(errors[-1],a['target_error_m'])
                near(a['flux_m3'],d@x['area'][:2],1.e-7)
                assert a['max_mass_error_m3']<1.e-7
        assert abs(errors[-1])<1.e-3
        print(name,label,'legacy solutions',len(old),
              'C7 one-step and 64-step errors in m',errors[0],errors[-1])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    files = branch()
    limits(files)
    reversible(files)
    reference_time('timing0.json')
    if (EVIDENCE/'timing1.json').exists():
        reference_time('timing1.json')
    print('References, residuals and documented negative controls reproduced.')

