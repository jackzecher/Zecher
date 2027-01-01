"""Read-only evidence reduction. Units in the table and accompanying notes."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from terrain import DEFAULT, HERE, SEEDS, digest, emit
from pulses import scenarios
from refine import EXTRA, LEVELS


def row(meta):
    r = meta['result']
    a,b = r['pulse'],r['recovery']
    phase = (a,b)
    total = lambda key: a[key]+b[key]
    extreme = lambda key: max(a[key],b[key])
    peak = lambda key: np.maximum(a[key],b[key])
    info = meta['site']
    given = np.array(r['inputs'])
    share = np.array(r['exit_share'])
    w0 = np.array(a['exit'])/given
    settled = np.array(r['final_settled_m3'])/given[1:]
    stay = np.array(b['stored'])/given
    np.testing.assert_allclose(share+stay+np.r_[0.,settled],1.,rtol=.001,atol=0.)
    lower,upper = np.array(r['outside_exit_share'])
    lo,hi = np.array(r['outside_deposit_share'])
    if (upper < lower).any() or (hi < lo).any():
        raise ArithmeticError('inverted bounds')
    e = r['edge_error_m']
    d = r['planes_error_m']
    if e is None or d is None:
        decision = 'unknown'
    elif np.linalg.norm(np.array(r['original_exit'])-r['ray_exit']) < 1.e-8:
        decision = 'same'
    elif e[1] < d[0]:
        decision = 'edge'
    elif d[1] < e[0]:
        decision = 'planes'
    else:
        decision = 'overlap'
    e,d = e or [None]*2,d or [None]*2
    rel = peak('max_cell_ratio')
    patch = peak('ratio')
    raw = peak('max_cell_error')
    count = sum(sum(p['large_cell_count']) for p in phase)
    loss = total('implicit_loss_m4')
    return dict(label=info['label'], donor=info['donor'], radius_m=meta['radius'],
                division=2**meta['sub'], dt_s=meta['dt'], case=meta['case'],
                water_in_m3=given[0], cells=r['cells'], first_exit_s=r['first_export_s'],
                water_out120=w0[0], water_out360=share[0], water_stored360=stay[0],
                fine_out120=w0[1], sand_out120=w0[2], fine_out360=share[1], sand_out360=share[2],
                fine_settled360=settled[0],sand_settled360=settled[1],
                fine_suspended360=stay[1],sand_suspended360=stay[2],
                water_interface=r['exterior_to_storage_or_ice_or_sea'][0]/given[0],
                water_beyond_lo=lower[0],water_beyond_hi=upper[0],
                fine_beyond_lo=lower[1],fine_beyond_hi=upper[1],
                sand_beyond_lo=lower[2],sand_beyond_hi=upper[2],
                fine_deposit_beyond_lo=lo[0],fine_deposit_beyond_hi=hi[0],
                sand_deposit_beyond_lo=lo[1],sand_deposit_beyond_hi=hi[1],
                decision=decision,edge_lo_m=e[0],edge_hi_m=e[1],planes_lo_m=d[0],planes_hi_m=d[1],
                shift_m=np.linalg.norm(r['source_displacement_m']),
                origin_dry_share=r['inlet_fraction_with_dry_origin'],
                inlet_mean_delta_m=r['source_energy_difference_m'],
                inlet_peak_delta_m=r['source_peak_excess_m'],
                area120_m2=a['wet_area_m2'],area360_m2=b['wet_area_m2'],
                wet_faces120=a['active_contacts'],gap_faces120=a['contact_gap_over_5cm'],
                jump120_m=a['max_contact_gap_m'],jump360_m=b['max_contact_gap_m'],
                pressure_ratio=extreme('peak_pressure_ratio'),
                energy_in_m4=total('input_m4'),energy_out_m4=total('exit_m4'),
                stored_m4=total('storage_delta_m4'),face_loss_m4=total('dissipation_m4'),
                drag_m4=total('drag_m4'),implicit_m4=loss,
                implicit_share=loss/r['bulk_motion_m4'] if r['bulk_motion_m4'] > 0. else None,
                exchanges=total('exchanges'),roundoff_roots=total('unresolved_roots'),
                bracket_sum_m3=total('unresolved_width_m3'),max_bracket_m3=extreme('max_bracket_m3'),
                volume_reconstruction_m3=extreme('storage_inversion_l1_m3'),
                cell_water_m3=raw[0], cell_fine_m3=raw[1], cell_sand_m3=raw[2],
                cell_water_rel=rel[0],cell_fine_rel=rel[1],cell_sand_rel=rel[2],
                cell_gt_0p1pct=count,patch_water_rel=patch[0],patch_fine_rel=patch[1],
                patch_sand_rel=patch[2])


def get(work,seed,extra=True):
    ref = work/f'{seed}-network.json'
    sites = json.loads(ref.read_text())['sample']['sites']
    for site in sites:
        label = site['label']
        root = work/'pulses'/str(seed)/label
        sources = [root/f'{r}-{s}-{dt:.1f}-{case}.json' for r,s,dt,case,_ in scenarios()]
        if extra and label in EXTRA:
            sources += [work/'refined'/str(seed)/label/f'{s}-{dt}.json' for s,dt in LEVELS]
        for path in sources:
            r = json.loads(path.read_text())
            if r['seed'] != seed or r['site'] != site:
                raise ValueError('site mismatch')
            sig = r['signature']
            if sig['network'] != digest(ref) or sig['input'] != digest(work/f"{seed}-{label}-{r['radius']}.npz"):
                raise ValueError('unpaired evidence')
            if any(digest(HERE/k) != v for k,v in sig['code'].items()):
                raise ValueError('code changed')
            yield row(r)


def triple(values):
    data = [v for v in values if v is not None]
    return np.quantile(data,[0.,.5,1.]) if data else None


def describe(rows):
    def find(radius=60,division=4,dt=.5,case='ref'):
        return [a for a in rows if a['radius_m']==radius and a['division']==division and
                a['case']==case and a['dt_s']==dt]

    def maximum(key):
        worst = max(rows,key=lambda a:a[key])
        return [worst[key],worst['label'],worst['radius_m'],worst['division'],worst['dt_s'],worst['case']]

    def brief(group):
        counts = {k:sum(a['decision']==k for a in group) for k in
                  ('planes','edge','same','overlap','unknown')}
        keys = ('water_out120','water_out360','fine_settled360','sand_settled360',
                'water_beyond_lo','water_beyond_hi','fine_deposit_beyond_lo',
                'sand_deposit_beyond_lo','shift_m','origin_dry_share','inlet_mean_delta_m',
                'jump120_m','implicit_share','first_exit_s')
        stats = {k:triple([a[k] for a in group]) for k in keys}
        return dict(cases=len(group),distinct_donors=len(set(a['donor'] for a in group)),
                    exits=counts, water_majority_certainly_beyond=sum(a['water_beyond_lo']>.5 for a in group),
                    jump_over_5cm=sum(a['jump120_m']>.05 for a in group),stats=stats)

    def changes(src,alt):
        if not src or [a['label'] for a in src] != [b['label'] for b in alt]:
            raise ValueError('unmatched cases')
        keys = ('water_out120','water_out360','fine_settled360','sand_settled360',
                'shift_m','jump120_m','area120_m2','water_beyond_lo')
        return {k:triple([abs(a[k]-b[k]) for a,b in zip(src,alt)]) for k in keys}

    result = dict(runs=len(rows), cases_over_limit=sum(a['cell_gt_0p1pct'] for a in rows),
                  interval_statistics='minimum, median, maximum',
                  extreme_key='maximum, label, radius, division, dt, case',
                  upper={key:maximum(key) for key in ['max_bracket_m3','bracket_sum_m3',
                    'volume_reconstruction_m3','pressure_ratio','patch_water_rel','patch_fine_rel',
                    'patch_sand_rel','cell_water_rel','cell_fine_rel','cell_sand_rel','shift_m',
                    'jump120_m','inlet_peak_delta_m','implicit_share']},
                  stats={str(r):brief(find(r)) for r in (60,120)},
                  sensitivity={'radius':changes(find(),find(120)),
                               'coarse_time':changes(find(dt=1.),find()),
                               'coarse_space':changes(find(division=2),find()),
                               'first_refinement':changes(find(division=1),find(division=2)),
                               **{k:changes(find(),find(case=k)) for k in ('free','surge','reverse')}})
    if find(60,16,.125,'refine'):
        a = [s for s in find() if s['label'] in EXTRA]
        b = find(60,8,.25,'refine')
        c = find(60,16,.125,'refine')
        dif = changes(a,b)
        result['finer'] = dict(
            fine=brief(c),first_change=dif,last_change=changes(b,c),
            paired_time=changes(find(60,8,.5,'refine'),b),
            growing_differences={key:[x['label'] for x,y,z in zip(a,b,c)
                                if abs(z[key]-y[key])>abs(y[key]-x[key])] for key in dif},
            displacement_and_jump_both_fall=[x['label'] for x,y,z in zip(a,b,c)
                if x['shift_m']>y['shift_m']>z['shift_m'] and
                x['jump120_m']>y['jump120_m']>z['jump120_m']])
    return result


def write(work,seed,extra=True):
    rows = list(get(work,seed,extra))
    name = 'pulses' if extra else 'baseline'
    with (work/f'{seed}-{name}.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow({k:format(v,'.10g') if isinstance(v,float) else v for k,v in r.items()})
    result = describe(rows)
    result.update(seed=seed, table=digest(work/f'{seed}-{name}.csv'),
                  code=digest(Path(__file__)), plan=digest(HERE/'PLAN.md'))
    emit(work/f'{seed}-{name}.json',result)
    print(seed,result['runs'],result['cases_over_limit'],flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT)
    p.add_argument('--baseline',action='store_true')
    a = p.parse_args()
    for s in SEEDS:
        write(a.work,s,not a.baseline)
