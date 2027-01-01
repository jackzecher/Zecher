"""Compact the raw, unedited recurrence outputs into a portable numerical record."""
import json
import hashlib

from build import HERE, LAB, ROOT


def load(path):
    return json.loads(path.read_text())


def outcome(item):
    pair = item['both_nonmarine']
    high = item['worst_nonmarine_bed_change']
    strata={}
    for key in ('both_nonmarine_above_0m','both_nonmarine_open','nonmarine_in_either_flow_mask','nonmarine_below_present_sea_level'):
        metric=item[key]
        strata[key]=None if metric is None else {name:metric[name] for name in (
            'area_km2','abs_bed_delta_p50_95_99_max_m','abs_bed_delta_area_mean_m','over_10m_km2')}
    return dict(levels=item.get('levels',[1,2]),common_nonmarine=pair,strata=strata,
                flips_km2=item['marine_class_flips_km2'],
                threshold_change_km2=item['changed_channel_threshold_km2'],
                worst_node=high['node'],worst_xy_m=high['xy_m'],
                worst_differences_m=high['changes_m'],
                mode_change=[high['coarse']['mode'],high['half']['mode']])


def skim(path):
    report=load(path)
    steps=[s for run in report['runs'] for s in run['steps']]
    events=[entry for run in report['runs'] for entry in run['transfers']]
    def largest(items,name):
        return max((abs(i[name]) for i in items),default=0.)
    exposures=[s['grounded_bed'] for s in steps]
    return dict(variant=report['variant'],seed=report['seed'],focus=report['focus'],
        sha256=report['sha256'],instrumented_sha256=report['instrumented_copy_sha256'],
        input_sha256=report['source_sha256'],source_unchanged=report['checkpoint_unchanged'],
        g13_observation=[{k:r[k] for k in ('subdivisions','focus_trace')} for r in report['runs'] if r['focus_trace']] if report['variant']=='g13' else [],
        minimum_inventory_m=min(min(s['minima_m'].values()) for s in steps),
        runs=[dict(n=r['subdivisions'],dt=r['dt'],stage_cpu_s=sum(s['cpu_s'] for s in r['steps']),
                   stage_wall_s=sum(s['wall_s'] for s in r['steps']),
                   focus_end_m=r['focus_bed_m'],final_hash=r['final_hash'],
                   archive_diff=r.get('changed_fields_vs_archive'),rss_max_MiB=r['rss_max_MiB'],
                   slides=sum(s['new_slides'] for s in r['steps']),
                   slide_volume_m3=sum(s['released_m3'] for s in r['steps']),
                   start_ice_area_km2=r['steps'][0]['grounded_bed']['grounded_km2'],
                   start_ice_lake_km2=r['steps'][0]['grounded_bed']['in_lake_mask_km2'],
                   spreading_calls=sum(s['spread_called'] for s in r['steps']),
                   end_stores_m3=[r['steps'][-1][k] for k in ('pending_m3','onice_m3')])
              for r in report['runs']],
        comparisons=[outcome(d) for d in report['adjacent']],reruns=report['reruns'],
        all_levels_abs_max=dict(solid_m3=largest(steps,'independent_error_m3'),
            solid_fraction=largest(steps,'independent_relative'),
            water_m3=largest(steps,'water_residual_m3'),
            water_fraction=largest(steps,'water_relative'),
            water_without_lateral_credit_fraction=largest(steps,'water_unaided_fraction'),
            unresolved_ice_fraction=largest(steps,'unresolved_share'),
            ice_solver_residual=largest(steps,'ice_solver_residual'),
            spread_under_grounded_ice_m=largest(exposures,'max_abs_spread_m'),
            spread_under_grounded_ice_m3=largest(exposures,'abs_spread_m3'),
            grounded_eligible_km2=largest(exposures,'eligible_for_spread_km2'),
            false_pond_km2=largest(exposures,'false_pond_km2'),
            missed_pond_km2=largest(exposures,'missed_pond_km2'),
            queued_max_m=max(s['store_max_m']['pend'] for s in steps),
            carried_max_m=max(s['store_max_m']['onice'] for s in steps),
            bulk_energy_check_m4=max((abs(i.get('bulk_check_m4',0.)) for i in events),default=0.),
            bulk_advection_drop_m4=max((i.get('bulk_advection_drop_m4',0.) for i in events),default=0.),
            transfer_count=len(events),
            transfer_error_m3=largest(events,'total_residual_m3'),
            gravity_check_m4=largest(events,'gravity_check_m4'),
            repose_residual_m=largest(events,'slope_residual_m'),
            courant_max=largest(events,'courant_max'),
            stock_max_before_gravity_m=largest(events,'before_gravity_max_m'),
            stock_max_settled_m=largest(events,'settled_max_m')))



def compare(records):
    """Expose increases in errors. No proxy here can promote a SPEC item."""
    for r in records:
        reference=next(a for a in records if a['variant']=='g13' and a['seed']==r['seed'])
        for row in r['comparisons']:
            base=next(k for k in reference['comparisons'] if k['levels']==row['levels'])
            def vector(item):
                a=item['common_nonmarine']
                median,p95,p99,peak=a['abs_bed_delta_p50_95_99_max_m']
                return dict(median=median,p95=p95,p99=p99,peak=peak,area_mean=a['abs_bed_delta_area_mean_m'],
                    above_1m=a['over_1m_km2'],above_10m=a['over_10m_km2'],
                    receiver_change=a['changed_receiver_fraction'],
                    outlet_over_250m=a['outlet_shift_over_250m_km2'],
                    outlet_over_1km=a['outlet_shift_over_1km_km2'],
                    discharge_peak=a['abs_discharge_delta_p50_95_99_max_m3s'][-1],
                    marine_flip=item['flips_km2'],flow_threshold=item['threshold_change_km2'])
            prior=vector(base)
            row['larger_than_g13']=[k for k,v in vector(row).items() if v>prior[k]]

if __name__=='__main__':
    out=dict(G02='UNVERIFIED',G03='UNVERIFIED',M04='UNVERIFIED',unit=load(LAB/'unit.json'),
             unchanged={},avalanche_only={},records=[])
    out['scripts_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(HERE.iterdir()) if f.suffix in {'.cpp','.hpp','.py'}}
    if (LAB/'energy-unit.json').exists():
        out['energy_control']=load(LAB/'energy-unit.json')
    for seed in (321492,281115):
        for analysis, suffix in [('recurrence','-500y'),('avalanche','')]:
            name=f'{seed}{suffix}.json'
            want=load(ROOT/'evidence'/analysis/name)
            got=load(LAB/'control/evidence'/analysis/name)
            if analysis=='recurrence':
                out['unchanged'][seed]=dict(repeats=len(got['full_steps']),
                    all_repeats_equal=got['identical_fields'],
                    all_metrics_match_archive=want['changes']==got['changes'],
                    coarse_fields_match_archive=want['full_steps'][0]['hashes']==got['full_steps'][0]['hashes'],
                    split_fields_match_archive=want['split_steps']['hashes']==got['split_steps']['hashes'],
                    checkpoint_unchanged=got['source_unchanged'],cpu_s=got['cpu_s'],wall_s=got['wall_s'])
            else:
                out['avalanche_only'][seed]=dict(metrics_identical=want['difference']==got['difference'],
                                                comparison=outcome(got['difference']))
        for file in sorted(LAB.glob(f'*-{seed}-levels.json')):
            case=skim(file)
            out['records'].append(case)
            print(seed,case['variant'], ' | '.join(
                ' / '.join(f'{v:.4g}' for v in x['common_nonmarine']['abs_bed_delta_p50_95_99_max_m'])
                for x in case['comparisons']))
    compare(out['records'])
    (LAB/'results.json').write_text(json.dumps(out,allow_nan=False,indent=1)+'\n')
