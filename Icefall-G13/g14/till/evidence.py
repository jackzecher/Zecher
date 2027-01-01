"""Read raw development measurements, independently check accounts, summarize.
This validator has no simulation imports and never writes to a release tree."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import statistics as stats
from stage_till import ROOT,HERE,LAB

if not __debug__:
    raise RuntimeError('Checks require asserts')


def digest(x):
    return hashlib.sha256(x).hexdigest()


def sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def code():
    return {p.name:sha(p) for p in sorted(HERE.iterdir()) if p.suffix in ('.cpp','.inc','.hpp','.py')}


def branches():
    return {q['seed']:{r['n']:r['final_hash'] for r in q['runs']}
        for q in json.loads((ROOT/'g14/numerics/results.json').read_text())['records']
        if q['variant']=='g13'}


def independent(report):
    calls=[r['calls'] for r in report['levels']]
    assert calls==sorted(set(calls))
    assert [r['levels'] for r in report['history']]==[list(pair) for pair in zip(calls,calls[1:])]
    for run in report['levels']:
        assert run['calls']==len(run['steps'])
        if report['stage']==5:
            assert run['start_year']==-22000. and run['pitch']==30.
        previous=None
        now=run['start_year']
        assert run['end_year']-run['start_year']==sum(s['dt'] for s in run['steps'])
        for s in run['steps']:
            now+=s['dt']
            assert s['dt']>0. and s['t']==now
            rock=math.fsum((s['change_m3'],-s['uplift_m3'],s['export_m3']))
            h2o=math.fsum((s['rain_m3'],s['orphaned_m3'],-s['runoff_m3'],
                 -s['evaporation_m3'],-s['gw_change_m3'],-s['ice_water_change_m3'],
                 -s['marine_loss_m3']))
            assert abs(rock-s['error_m3'])<1.e-7 and abs(h2o-s['water_error_m3'])<1.e-7
            assert abs(rock)<=.001*s['solid_m3'] and abs(h2o)<=.001*s['water_m3']
            assert min(s['minimum'].values())>=0.
            c=s['tracer']
            if c is None:
                assert report['variant']=='stock'
                continue
            assert c['start_year']==s['t']-s['dt'] and c['dt']==s['dt']
            if previous is not None:
                for field in ('internal_m3','surface_m3'):
                    assert c['initial_'+field]==previous[field]
            previous=c
            for frame in c['frames']:
                assert frame['slices']>0 and frame['node_checks']>=0
                assert frame['max_node_residual_m3']<=frame['abs_sum_node_residual_m3']
                if c['passive']:
                    assert frame['surface_gain_m4']<=1.e-8+1.e-10*frame['surface_drop_m4']
            initial=math.fsum(c[k] for k in ('initial_internal_m3','initial_surface_m3',
                                             'wear_entrained_m3','rockfall_received_m3'))
            final=math.fsum(c[k] for k in ('internal_m3','surface_m3','deposited_m3'))
            assert abs(final-initial)<=1.e-8+1.e-10*initial
            assert abs(c['deposited_m3']-s['event_landing_m3'])<=1.e-8+1.e-10*initial
            assert abs(c['surface_m3']-s['stocks_m3']['onice'])<=1.e-8+1.e-10*initial
            assert abs(c['internal_m3']-s['stocks_m3']['inside'])<=1.e-8+1.e-10*initial
            if 'contact' in c:
                m=c['contact']
                assert m['loss_m4']>=0.
                assert abs(m['mobile_m3']-m['dry_m3']-m['ice_m3'])<=1.e-8+1.e-10*m['mobile_m3']
            if 'pressure' in s and s['pressure'] is not None:
                p=s['pressure']
                assert abs(p['surface_m3']-p['loaded_m3']-p['without_support_m3'])<=1.e-8+1.e-10*p['surface_m3']
    assert report['archive_unchanged']


def compare(x):
    land=x['both_nonmarine']
    worst=x['worst_nonmarine_bed_change']
    return dict(calls=x['levels'],node=worst['node'],bed=land['abs_bed_delta_p50_95_99_max_m'],
        mean=land['abs_bed_delta_area_mean_m'],A1=land['over_1m_km2'],A10=land['over_10m_km2'],
        receiver=land['changed_receiver_km2'],outlet=land['outlet_shift_over_250m_km2'],
        outlet1k=land['outlet_shift_over_1km_km2'],Q=land['abs_discharge_delta_p50_95_99_max_m3s'],
        shore=x['marine_class_flips_km2'],threshold=x['changed_channel_threshold_km2'],
        support=x['support'])


def flatten(group):
    steps=[s for r in group['levels'] for s in r['steps']]
    carriers=[s['tracer'] for s in steps if s['tracer']]
    frames=[f for c in carriers for f in c['frames']]
    contact=[c['contact'] for c in carriers if 'contact' in c]
    pressures=[s['pressure'] for s in steps if s.get('pressure')]
    def peak(series,k):
        return max([abs(x[k]) for x in series],default=0.)
    return dict(seed=group['seed'],variant=group['variant'],stage=group['stage'],
        clock=group['levels'][0]['clock'],config=group['config'],steps=len(steps),
        comparisons=[compare(t) for t in group['history']],
        focus=group['focus'],
        runs=[dict(calls=r['calls'],hash=r['final_sha256'],source=r['source'],
            wall=r['wall_s'],cpu=r['cpu_s'],
            focus_bed_m=r['steps'][-1]['focus_m']['bed'],
            focus_surface_debris_m=r['steps'][-1]['focus_m']['onice'],
            focus_H_m=r['steps'][-1]['focus_ice_m'],
            focus_landed_m=r['steps'][-1]['focus_m'].get('ice_landing'),
            focus_pending_m=r['steps'][-1]['focus_m'].get('pend'),
            ice_clock=sum(s['tracer']['glacier_years'] for s in r['steps'] if s['tracer']) if carriers else None,
            ice_landing=sum(s['event_landing_m3'] for s in r['steps']),last=r['steps'][-1]['stocks_m3'],
            load=r.get('load'),sweeps=sum(s['spread'] for s in r['steps'])) for r in group['levels']],
        checks=dict(engine=peak(steps,'engine_error'),ice=peak(steps,'glacier_ledger'),
            solid=peak(steps,'relative'),water=peak(steps,'water_relative'),
            water_unaided=peak(steps,'unaided_water_relative'),
            peak_release_m3=peak(steps,'released_m3'),peak_local_change_m=peak(steps,'max_local_change_m'),
            transport_node_checks=sum(f.get('node_checks',0.) for f in frames),
            peak_transport_node_m3=max([f.get('max_node_residual_m3',0.) for f in frames] or [0.]),
            peak_transport_node_relative=max([f.get('max_node_relative',0.) for f in frames] or [0.]),
            static_node_checks=sum(f.get('static_node_checks',0.) for f in carriers),
            peak_static_node_m3=max([f.get('max_static_node_residual_m3',0.) for f in carriers] or [0.]),
            peak_static_node_relative=max([f.get('max_static_node_relative',0.) for f in carriers] or [0.]),
            frame_mass_m3=peak(frames,'residual_m3'),tracer_m3=peak(carriers,'residual_m3'),
            static_energy_error_m4=peak(carriers,'max_static_energy_check_m4'),
            max_ice_fraction=peak(frames,'max_internal_fraction'),
            peak_internal_excess_m3=peak(frames,'peak_excess_ice_m3'),
            max_surface_m=max((s['maximum']['onice'] for s in steps),default=0.),
            peak_before_static_m=peak(frames,'max_surface_m'),
            peak_refused_m3=peak(frames,'passive_refusals_m3'),
            peak_surface_gain_m4=peak(frames,'surface_gain_m4'),
            peak_mixed_area_km2=peak(carriers,'mixed_coverage_km2'),
            peak_transitions_km2=peak(carriers,'coverage_transitions_km2'),
            max_support_area_km2=peak(carriers,'changed_support_km2'),
            max_lost_support_before_release_m3=peak(carriers,'end_support_loss_m3'),
            contact_energy_error_m4=peak(contact,'max_energy_error_m4'),
            contact_residual_m3=peak(contact,'max_residual_m3'),
            max_held_after_retreat_m3=peak(pressures,'remaining_unsupported_m3'),
            max_pressure_head_m=peak(pressures,'peak_head_m'),
            max_courant=peak(frames,'max_courant'),
            peak_speed_mpy=max((f['surface_speed_mpy'][3] for f in frames if f['surface_speed_mpy']),default=0.),
            median_speed_mpy=stats.median([f['surface_speed_mpy'][0] for f in frames if f['surface_speed_mpy']] or [0.]),
            blocked=peak(frames,'blocked_donors'),
            start_surface_m3=carriers[0]['initial_surface_m3'] if carriers else None,
            start_inside_m3=carriers[0]['initial_internal_m3'] if carriers else None,
            max_step_outflow_m3=peak(carriers,'deposited_m3'),
            max_step_wear_m3=peak(carriers,'wear_entrained_m3'),
            max_step_rockfall_change_m3=peak(carriers,'rockfall_received_m3'),
            max_step_surface_shift_m3=peak(carriers,'summed_static_edge_m3'),
            cpu_s=sum(x['cpu_s'] for x in steps),wall_s=sum(x['wall_s'] for x in steps),
            tracer_cpu_s=sum(c['transit_cpu_s']+c['finish_cpu_s'] for c in carriers),
            max_rss_MiB=peak(group['levels'],'max_rss_MiB')))


def write_summary(paths,case,release=None):
    stock=branches()
    result={}
    for p in sorted(paths):
        raw=p.read_bytes()
        data=json.loads(raw)
        independent(data)
        seed=data['seed']
        if release is not None:
            assert data['source_sha256']==sha(release/str(seed)/f"stage{data['stage']}.npz")
        if data['stage']==5 and data['variant']=='stock':
            for run in data['levels']:
                if run['clock']=='native' and run['end_year']==-21500.:
                    assert run['final_sha256']==stock[seed][run['calls']]
        report=flatten(data)
        report['raw_sha256']=digest(raw)
        report['checkpoint']=data['source_sha256']
        report['code']=data['files']
        result[p.name]=report
    assert result
    status=dict(G02='UNVERIFIED',G03='UNVERIFIED',G13_recurrence_diagnostic='FAILED',M04='UNVERIFIED')
    note=dict(checks=status,code=code(),runs=result)
    case.write_text(json.dumps(note,allow_nan=False,indent=1)+'\n')
    return note


def table(summary):
    for name,entry in summary['runs'].items():
        print(name)
        for c in entry['comparisons']:
            print(' '.join([str(c['calls']),str(c['node'])]+[f'{x:.5f}' for x in
                   [*c['bed'][1:],c['mean'],c['A10'],c['outlet'],c['Q'][-1]]]))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('label')
    p.add_argument('--release',type=Path)
    args=p.parse_args()
    assert args.build.replace('-','').isalnum() and args.label.isalnum()
    dest=LAB/args.build
    paths=list(dest.glob('[0-9]*-'+args.label+'.json'))
    table(write_summary(paths,dest/(args.label+'-summary.json'),args.release))
