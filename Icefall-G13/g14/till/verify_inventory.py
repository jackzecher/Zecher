"""Read-only reconstruction of endpoint, provenance and loading checks."""
import json
import math
import itertools

import verify_carrier

if not __debug__:
    raise RuntimeError('Checks require asserts')

SEEDS=(321492,281115)
VARIANTS=('stock','moving')
PAIRS=tuple(itertools.product(SEEDS,VARIANTS))


def close(a,b):
    assert math.isfinite(a) and math.isfinite(b)
    assert abs(a-b)<=1.e-8+1.e-10*max(abs(a),abs(b)), (a,b)


def controls(data,cpp):
    x=data['response-controls.json']
    assert x['flat'] and x['dry_barrier'] and x['vanishing_wetting_front'] and x['cpp']==cpp
    thin=x['unresolved_sliding_limit']
    assert thin[-1]['observed_mpy']==0.<thin[-2]['observed_mpy']
    for row in thin[:-1]:
        assert abs(row['observed_mpy']/row['continuous_extension_mpy']-1.)<1.e-5
    assert abs(x['plane']['wanted_mpy']-x['plane']['observed_mpy'])<1.e-5
    assert x['opposed']['passive']['gain']>0. and x['opposed']['coupled']['gain']==0.
    assert x['opposed']['passive']['uphill_ice_m3']<0.<x['opposed']['coupled']['uphill_ice_m3']
    close(x['ablation']['implied_energy_m'],1.)
    close(x['exposure']['deposit'],2160.)
    assert x['exposure']['repeat']==0.
    x=data['basal-controls.json']
    assert x['support'][0]['factor']<1.<x['support'][1]['factor']
    for k in ('no_space','barrier'):
        assert x[k]['operations']==0
    assert x['paid_ascent']['cover_loss_m4']>x['paid_ascent']['geometric_uphill_gain_m4']>0.
    assert 0.<x['loaded']['net_moved_m3']<x['piston']['net_moved_m3']


def trace(t,seed,variant,notes):
    k=f'{seed}-5-500-{variant}-f50-d1-native-primary.json'
    case=notes['runs'][k]
    assert case['runs'][0]['hash']==t['state_sha256'] and case['runs'][0]['calls']==1
    assert case['checkpoint']==t['original_sha256']
    assert t['matched'] and t['shadow_equal']==6
    assert len(t['events'])==t['contact_count']
    close(sum(e['inbound_m3'] for e in t['events']),t['impact_m3'])
    if variant=='stock':
        close(t['impact_m3'],t['final_surface_m3'])
    for s in t['selected']:
        close(s['A_m2']*s['surface_m'],s['surface_m3'])
        if s['h_m']>0.:
            close(s['nominal_ratio'],s['surface_m']/(.34*s['h_m']))
        for f in s['ledger']:
            if f['kind']=='slides':
                close(f['delivered_m3'],sum(x['inbound_m3'] for x in f['contacts']))
                continue
            total=f['initial_m3']+f.get('source_m3',0.)+f['arrive_m3']
            use=f['send_m3']+sum(f.get(k,0.) for k in (
                'terminal_m3','internal_m3','surface_m3','exposed_m3','calved_m3'))
            close(total,use)
    if variant=='moving':
        z=t['origin']
        assert z['labels']==['all_inherited','largest_source']
        close(z['initial_m3'][0],t['initial_surface_m3'])
        if z['top']:
            close(z['top'][0]['volume_m3'],z['initial_m3'][1])
        for step in z['operations']:
            for j in range(2):
                close(step['stored_m3'][j]+step['retired_m3'][j],z['initial_m3'][j])
                close(step['inbound_m3'][j],step['outbound_m3'][j])
        for row in z['selected']:
            remaining=[row['total_surface_m3']]
            for a in row['labels']:
                close(a['initial_m3']+a['received_m3'],a['sent_m3']+a['retired_m3']+a['retained_m3'])
                remaining.append(a['retained_m3'])
            for q,r in zip(remaining,remaining[1:]):
                close(max(q,r),q)
    if t.get('frozen',{}).get('toe_H_m',0.)>5.:
        covered=[e for e in t['events'] if e['receiver']==e['toe'] and e['H_m']>5.]
        peak=max(covered,key=lambda r:r['fall_m3'])
        assert peak['event']==t['frozen']['event']
        close(peak['fall_m3'],t['frozen']['volume_m3'])


def basal(t,b):
    if 'frozen' not in t:
        assert b['status']=='no cut wedge observed'
        return 0
    assert b['event']==t['frozen'] and b['source_sha256']==t['state_sha256']
    assert b['complete'] and len(b['cut_sha256'])==64
    if b['event']['toe_H_m']>5.:
        toe=b['at_toe']
        close(toe['implied_height_m']*toe['area_m2'],b['event']['volume_m3'])
        close(toe['implied_work_deficit_m4'],
              b['event']['volume_m3']*(toe['implied_centre_m']-toe['source_centre_m']))
    for r in b['plane']['checks']:
        close(r['factor']*r['gravity_m3'],r['friction_m3']+
            r['total_support_m3']*r['normal_fraction']+r['cohesion_m3'])
    index=set(itertools.product(('roof','lifting','head'),('loose','scree'),(0.,.5,1.),(False,True)))
    for r in b['rows']:
        index.remove((r['mode'],r['material'],r['normal_fraction'],r['reverse']))
        close(r['input_m3'],b['event']['volume_m3'])
        close(r['terminal_m3'],r['input_m3'])
        assert r['total_loss_m4']>=0. and r['total_loss_m4']>=r['min_friction_cost_m4']-1.e-8
        diff=r['rock_loss_m4']+r['cover_loss_m4']-r['total_loss_m4']
        assert abs(diff)<1.e-5+1.e-10*r['total_loss_m4']
        if r['mode']!='head':
            assert r['geometric_uphill_gain_m4']==r['geometric_uphill_traffic_m3']==0.
        if r['mode']=='roof':
            assert r['peak_lift_m']==0.
        for node in r['nodes']:
            close(node['area_m2']*node['before_m']+node['inbound_m3'],
                  node['area_m2']*node['after_m']+node['outbound_m3'])
    assert not index
    return len(b['rows'])


def response(t,r,cpp):
    assert r['complete'] and r['cpp_sha256']==cpp
    assert r['source_sha256']==t['state_sha256']
    assert r['initial']['peak_node']==t['highest']
    assert r['initial']['peak_thick_node']==t['worst_load']
    identities=set()
    for row in r['results']:
        item=(row['mode'],row['years'],row['steps'],row['reverse'])
        assert item not in identities
        identities.add(item)
        assert row['initial']==r['results'][0]['initial']
        assert row['checks']['initial_energy']==r['results'][0]['checks']['initial_energy']
        assert row['feedback']==(row['mode']!='passive')
        assert row['thermal']==(row['mode']!='mechanical')
        assert row['gravity']
        assert row['attenuation_m']==(0. if row['mode']=='unshielded' else .066)
        assert row['dissipation']==(0. if row['mode']=='static' else 1.)
        if row['reverse']:
            assert 'reverse_order_delta' in row
        g=row['checks']
        if row['feedback']:
            assert g['unfunded_work']==0.
        assert row['summary']['surface_on_zero_ice_m3']==0.
        end=row['end']
        start=row['initial']
        close(end['H']+row['totals']['melt'],start['H'])
        close(sum(end[k] for k in ('inside','onice','ground')),
              sum(start[k] for k in ('inside','onice','ground')))
        terms=[g[k] for k in ('initial_energy','terminal_energy','sliding',
                              'deformation','repose','melt_work')]
        imbalance=math.fsum([terms[0]]+[-v for v in terms[1:]])
        bound=1.e-5+1.e-10*sum(map(abs,terms))
        assert abs(imbalance)<=bound and abs(g['energy_error'])<=bound
        # The solver accumulates in extended precision, then rounds each
        # term and the residual independently to binary64. In addition to
        # the physical tolerance above, compare the published terms to the
        # residual at a rounding-scale bound for six terms and five sums.
        roundoff=8*math.fsum(math.ulp(x) for x in terms)
        assert abs(imbalance-g['energy_error'])<=roundoff
        for label in ('H','C','D','fall'):
            close(row['totals']['in_'+label],row['totals']['out_'+label])
        for node in row['nodes']:
            q=node['accounts_m3']
            for k,invent,out in (
                ('H',('in_H',),('out_H','melt')),
                ('inside',('in_C',),('out_C','emergence')),
                ('onice',('in_D','in_fall','emergence'),('out_D','out_fall','deposit')),
                ('ground',('deposit',),())):
                close(node['initial'][k]*node['area_m2']+sum(q[v] for v in invent),
                      node['end'][k]*node['area_m2']+sum(q[v] for v in out))
    expected={(mode,years,steps,reverse) for mode in ('coupled','passive')
              for years,steps in ((0.,1),(1.,4),(1.,16),(1.,64)) for reverse in (False,True)}
    assert identities==expected
    return len(r['results'])


def ordered(t,q):
    rows=q['rows']
    assert q['complete'] and rows['late']['state_sha256']==q['reference']==t['state_sha256']
    assert len({r['initial'] for r in rows.values()})==1
    first=rows['first']
    post=rows['immediate']
    for f in ('before_hash','after_hash','root_hash','moved_m3','rock_loss_m4'):
        assert first['mineral'][f]==post['mineral'][f]
    assert first['bed_at_ice']==first['mineral']['after_hash']
    assert post['bed_at_ice']==post['mineral']['before_hash']
    assert post['ice_hash']==rows['late']['ice_hash']
    if t['variant']=='moving':
        assert rows['swap']['ice_hash']==post['ice_hash']
    for case in rows.values():
        m=case['mineral']
        assert m['shadow'] and m['moved_m3']>=0.
        assert max(abs(case['budget'][f]) for f in ('relative','water_relative'))<=.001
        assert m['unfunded_m4']>=0.
        for n in m['nodes']:
            close(n['area_m2']*n['sed_before_m']+n['incoming_m3'],
                  n['area_m2']*n['sed_after_m']+n['outgoing_m3'])
    return len(rows)


def verify(data,notes):
    cpp=notes['code']['coupled.cpp']
    controls(data,cpp)
    verify_carrier.verify(data,notes)
    nr=nb=no=0
    for seed,variant in PAIRS:
        t=data[f'ledger-{seed}-{variant}.json']
        assert (t['seed'],t['variant'])==(seed,variant)
        trace(t,seed,variant,notes)
        b=data[f'basal-{seed}-{variant}-primary.json']
        nb+=basal(t,b)
        q=data[f'phase-{seed}-{variant}-primary.json']
        no+=ordered(t,q)
        prefix=f'response-{seed}-{variant}-'
        for file,r in data.items():
            if file.startswith(prefix):
                assert (r['seed'],r['variant'])==(seed,variant)
                nr+=response(t,r,cpp)
    assert all(f'response-{seed}-{v}-stable.json' in data for seed,v in PAIRS)
    assert (no,nb,nr)==(14,144,64)
    print('One-step order treatments',no)
    print('Matched endpoint signatures',len(PAIRS),'wedge cases',nb,'ice responses',nr)
    return len(PAIRS),nb,nr


def select(root):
    paths=[root/'response-controls.json',root/'basal-controls.json',root/'windows.json',
           root/'carrier-controls.json']
    for seed in SEEDS:
        paths.extend(root/f'{name}-{seed}-native.json' for name in ('carrier','passive','subdivide'))
    for seed,variant in PAIRS:
        paths.append(root/f'ledger-{seed}-{variant}.json')
        paths.append(root/f'basal-{seed}-{variant}-primary.json')
        paths.append(root/f'phase-{seed}-{variant}-primary.json')
        for f in sorted(root.glob(f'response-{seed}-{variant}-*.json')):
            if f.name=='response-321492-moving-short.json':
                # First exploratory binary overflowed on a vanishing ice
                # thickness. See the preserved failure in the experiment log.
                continue
            paths.append(f)
    return {f.name:json.loads(f.read_text()) for f in paths}
