"""Check the measured graph fluxes and native raster tracer controls from JSON."""
from math import fsum, isfinite


def close(a,b):
    assert isfinite(a) and isfinite(b)
    assert abs(a-b)<=1.e-8+1.e-10*max(abs(a),abs(b)), (a,b)


def graph(data,notes,seed):
    p=data['carrier-controls.json']
    q=data[f'carrier-{seed}-native.json']
    assert q['seed']==seed and q['clock']=='native' and q['observer_sha256']==p['sha']
    assert p['reflected'] and p['stationary']
    assert p['uniform'][2]==[60.,60.]*4 and p['raised'][2]==[60.,0.]+[60.,60.]*3
    assert p['reversed'][2]==[60.,0.]*2+[60.,60.,0.,0.]
    k=f'{seed}-5-500-moving-f50-d1-native-primary.json'
    base=notes['runs'][k]
    assert base['runs'][0]['hash']==q['state_sha256']
    assert base['checkpoint']==q['source_sha256']
    assert q['writables_equal']==44 and len(q['frames'])==8
    assert q['years']==500. and q['glacier_years']==400.
    close(q['total_m3'],base['runs'][0]['load']['inside_m3'])
    held=0.
    for f in q['frames']:
        close(held,f['initial_m3'])
        close(f['incoming_m3'],f['outgoing_m3'])
        close(held+f['incoming_m3']+f['source_m3'],
              fsum(f[key+'_m3'] for key in ('end','outgoing','melted','front','off')))
        held=f['end_m3']
    close(held+q['boundary_m3'],q['total_m3'])
    for group in ('volume_fraction','thickness_m'):
        rows=[r for r in q['concentrations'] if r['name']==group]
        assert rows[0]['threshold']==0.
        close(rows[0]['retained_m3'],q['total_m3'])
        for a,b in zip(rows,rows[1:]):
            assert b['threshold']>a['threshold']
            for key in ('n','area_m2','retained_m3'):
                assert 0.<=b[key]<=a[key]
    for field,peak in (('depth_m','peak_depth_m'),('retained_m3','peak_volume_m3'),
                       ('concentration','peak_fraction')):
        close(max(n[field] for n in q['nodes']),q[peak])
    for n in q['nodes']:
        close(n['area_m2']*n['depth_m'],n['retained_m3'])
        close(n['depth_m'],n['concentration']*(n['depth_m']+n['H_m']))
        close(n['supplied_m3']+n['received_m3']+n['boundary_adjustment_m3'],
              fsum(n[key+'_m3'] for key in ('retained','sent','front','off','melted')))
        if n['supported']:
            assert n['H_m']>5. and n['H0_m']>5. and n['active_years']==q['years']
            raw=n['H_m']-n['H0_m']-n['growth_m']
            change=n['heat_m']+n['front_m']+n['water_out_m']-n['water_in_m']
            close(n['discrepancy_m']['raster'],raw+n['native_heat_m']+n['native_net_m'])
            close(n['discrepancy_m']['native'],raw+q['glacier_years']/q['years']*change)
            close(n['discrepancy_m']['landscape'],raw+change)
    close(max(abs(n['discrepancy_m']['native']) for n in q['nodes'] if n['supported']),
          q['discrepancies']['native']['peak_m'])
    for row in q['discrepancies'].values():
        assert 0.<=row['mean_m']<=row['peak_m']
        assert 0.<=row['p95_m']<=row['p99_m']<=row['peak_m']
        assert 0.<=row['retained_over_ice_m3']<=q['persistent_m3']
        assert 0.<=row['area_over_ice_m2']<=q['persistent_area_m2']
    return q


def passive(data,q):
    p=data[f"passive-{q['seed']}-native.json"]
    assert p['seed']==q['seed'] and p['clock']==q['clock']
    assert p['source_sha256']==q['state_sha256']
    assert p['verified_ice_fields']==3 and p['accepted_steps']>0
    assert p['elapsed_years']==q['glacier_years'] and p['pitch_m']==q['raster']['pitch_m']
    assert p['totals']['rows']>0. and p['reverse']['rows']==p['totals']['rows']
    checks=p['controls']['data']
    assert len(checks)==4
    for case in checks:
        close(fsum(fsum(x[:4]) for x in case),20.)
    for a,b in zip(checks[2],checks[3]):
        for left,right in zip(a,b):
            close(left,right)
    close(checks[0][-1][0],5.)
    close(checks[1][-1][3],5.)
    close(checks[2][-1][0],20./7.)
    rows=p['measurements']
    assert set(rows)=={'duration','area','first','last','speed','uniform'}
    assert len(p['reversal_depth_m'])==len(rows)
    for label,r in rows.items():
        sums=r['totals']
        close(sums['received'],sums['exported'])
        close(sums['input']+r.get('initial_m3',0.),
              fsum(sums[k] for k in ('kept','melt','calve','dry')))
        if label=='uniform':
            assert abs(sums['kept']-r['expected_m3'])<=r['absolute_error_m3']+1.e-8
            continue
        close(sums['input']+r['unresolved_source_m3'],q['coarse_m3'])
        m=r['mapped']
        close(m['total_m3']+m['unsupported_m3'],r['supported_solid_m3'])
        close(r['thin_m3']+r['supported_solid_m3'],sums['kept'])
        assert m['old_peak_node']==max(q['nodes'],key=lambda n:n['retained_m3'])['node']
        assert 0.<=m['peak_fraction']<1. and 0.<=r['peak_concentration']<1.
        assert 0.<=m['area_10m_m2']<=m['area_2m_m2']
        assert 0.<=m['embedded_above_2m_m3']<=m['total_m3']
    return p


def verify(data,notes):
    runs=[passive(data,graph(data,notes,seed)) for seed in (321492,281115)]
    assert runs[0]['code_sha256']==runs[1]['code_sha256']
    probes=[subdivide(data,p) for p in runs]
    assert probes[0]['code_sha256']==probes[1]['code_sha256']
    print('Tracer subdivisions',sum(len(p['runs']) for p in probes))
    print('Graph audits',len(runs),'verified native glacier fields',
          sum(p['verified_ice_fields'] for p in runs))


def subdivide(data,base):
    from math import exp
    run=data[f"subdivide-{base['seed']}-native.json"]
    assert run['seed']==base['seed']
    assert run['source_sha256']==base['source_sha256']
    assert run['reference']==base['code_sha256']
    assert run['accepted']==base['accepted_steps'] and run['verified_ice_fields']==6
    counts=(1,4,16,64)
    assert len(run['runs'])==len(run['controls'])==len(counts)
    prev=float('inf')
    for n,c,item in zip(counts,run['controls'],run['runs']):
        assert n==c['pieces']==item['pieces']
        close(c['uniform'],1.)
        close(c['pulse'],(1.+5./n)**(-n))
        close(c['pulse']+c['exit'],1.)
        close(c['error'],abs(c['pulse']-exp(-5.)))
        assert c['error']<prev
        prev=c['error']
        rows=item['fields']
        assert set(rows)==set(base['measurements'])
        if n==64:
            assert set(item['reverse'])==set(rows)
            for delta in item['reverse'].values():
                close(delta['peak_m'],0.)
        if n>1:
            assert set(item['change'])==set(rows)
        for label,r in rows.items():
            earlier=base['measurements'][label]
            q=r['totals']
            close(q['received'],q['exported'])
            close(q['input'],earlier['totals']['input'])
            close(q['input']+r.get('initial_m3',0.),
                  fsum(q[k] for k in ('kept','melt','calve','dry')))
            if n==1:
                for k,v in q.items():
                    close(v,earlier['totals'][k])
            if label=='uniform':
                close(r['initial_m3'],earlier['initial_m3'])
                close(r['expected_m3'],earlier['expected_m3'])
                assert abs(q['kept']-r['expected_m3'])<=r['absolute_error_m3']+1.e-8
                continue
            close(r['unresolved_source_m3'],earlier['unresolved_source_m3'])
            m=r['mapped']
            close(m['total_m3']+m['unsupported_m3'],r['supported_solid_m3'])
            close(r['supported_solid_m3']+r['thin_m3'],q['kept'])
            assert 0.<=r['peak_concentration']<1. and 0.<=m['peak_fraction']<1.
    return run
