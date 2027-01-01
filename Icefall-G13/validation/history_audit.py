"""Read-only audit of saved G13 ledgers, checkpoint states and littoral solves.
Run: python validation/history_audit.py 321492 [281115]. Never invokes formation.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import argparse,json,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
# Zero-based offsets in form.py:Island.advance. Each stage is a cumulative prefix.
TIME,SEA,DT,UP,EXPORT,BULK_ERR=range(6)
WATER=slice(23,32); FLOOD=slice(32,38); MOUTH=slice(38,46)
def total(x):return float(np.sum(x,dtype=np.longdouble))
def maximum(x):return float(np.max(x,initial=0))
def absolute(x):return maximum(np.abs(x))
def n(x):return int(np.count_nonzero(x))
def balance(t,inputs,outputs,delta,reported=None):
    """Signed inputs are split before calling. No absent floor is invented."""
    d=inputs-outputs-delta
    through=np.maximum(np.maximum(inputs,outputs),np.abs(delta))
    rel=np.divide(np.abs(d),through,out=np.zeros_like(d),where=through>0)
    stats=dict(input_m3=total(inputs),output_m3=total(outputs),change_m3=total(delta),
               sum_residual_m3=total(d),sum_abs_residual_m3=total(abs(d)),
               max_abs_residual_m3=absolute(d),worst_abs_time_yr=int(t[abs(d).argmax()]),
               max_fraction=maximum(rel),worst_fraction_time_yr=int(t[rel.argmax()]),
               above_point_one_percent_before_floor=n(abs(d)>.001*through),
               nonzero_intervals=n(through>0))
    if reported is not None:stats['max_difference_from_logged_residual_m3']=absolute(d-reported)
    return stats

def budget(L):
    t=L[:,TIME]; up=L[:,UP]; lost=L[:,EXPORT]
    rain,et,run,gw,ice,shift,fast,submerged,logged=L[:,WATER].T
    out,sand,mud,load,isolated,out_s,out_m,rem=L[:,MOUTH].T
    # In land.cpp fb[4] is a deposition limiter, not an export.
    # Material blocked by the fluvial deposit cap stays in the flux.
    zero=np.zeros_like(t); dgw=gw-submerged
    # Island.total solid residual is stored as end-start-in+out.
    # Here end-start is inferred for diagnostics only, never an independent test.
    ds=up-lost+L[:,BULK_ERR]
    bulk=balance(t,np.maximum(up,0.),lost+np.maximum(-up,0.),ds,-L[:,BULK_ERR])
    # Net uplift is signed. This is only a scale proxy because simultaneous
    # uplift and subsidence are combined in the solver log.
    # No net precipitation source is granted for unresolved ice transfers.
    water=balance(t,rain,et+run+submerged,dgw+ice,logged-shift)
    coast=balance(t,load,sand+mud+out,zero,rem)
    return dict(intervals=len(t),start_year=int(t[0]-L[0,DT]),end_year=int(t[-1]),
        step_years=np.unique(L[:,DT]).astype(int).tolist(),
        logged_bulk_proxy=bulk,land_water=water,mouth=coast,
        coarse=balance(t,.42*load,sand+out_s,zero),fine=balance(t,.58*load,mud+out_m,zero),
        mouth_split_export_mismatch_m3=absolute(out-out_s-out_m),
        flux_generated_but_not_quick_m3=total(run-fast),
        oversupplied_isolated_load_rows=n(isolated>sand+mud+1.e-6),
        bulk_max_abs_logged_m3=absolute(L[:,BULK_ERR]),bulk_signed_logged_m3=total(L[:,BULK_ERR]),
        signed_net_uplift_m3=total(up),solid_loss_m3=total(lost),
        solid_other_loss_by_difference_m3=total(lost-out),negative_other_loss_rows=n(lost<out),
        mouth_offshore_m3=total(out),mouth_isolated_redeposited_m3=total(isolated),
        mouth_sand_settled_m3=total(sand),mouth_mud_settled_m3=total(mud),
        water_precip_m3=total(rain),water_et_m3=total(et),water_generated_runoff_m3=total(run),
        water_inundated_groundwater_m3=total(submerged),net_groundwater_storage_change_m3=total(dgw),
        net_ice_storage_change_m3=total(ice),water_abs_ice_redistribution_net_m3=total(abs(shift)),
        water_max_abs_logged_m3=absolute(logged),
        invalid_water_rows=n((rain<0)|(et<0)|(run<0)|(fast<0)|(fast>run)|(submerged<0)),
        invalid_mouth_rows=n((L[:,38:45]<0).any(1)),
        ice_solver_max_reported_share=maximum(L[:,21]),ice_solver_recorded_nonzero=n(L[:,21]),
        adverse_after_fluvial_max_flow_share=maximum(L[:,7]),
        adverse_before_reroute_max_flow_share=maximum(L[:,20]),
        adverse_before_reroute_at_year=int(t[L[:,20].argmax()]),
        adverse_before_reroute_rows=n(L[:,20]>0),
        twelve_pass_fluvial_exhausted=n(L[:,9]>=12),
        twelve_pass_exhaustion_years=t[L[:,9]>=12].astype(int).tolist(),
        fluvial_calls_reaching_one_way_branch=n(L[:,9]>=6),
        fluvial_deposition_proposal_limited_m3=total(L[:,8]),
        overbank_settled_m3=total(L[:,32]),overbank_settled_above_offer_rows=n(L[:,32]>L[:,35]),
        spill_diversion_exceeds_representative_pulse_rows=n(L[:,33]>L[:,34]))

def snapshot(z):
    A=z['area']; N=len(A); land=z['l_ocean']==0; sea=z['led'][-1,SEA]
    rim=z['rim']!=0; r=z['l_rec']; order=z['l_ord']; mode=z['l_mode']
    q=z['l_Q']; run=z['l_run']; w=z['l_w']; b=z['f_bed']
    faults=[]
    for key in z.files:
        if not key.startswith(('f_','l_')):continue
        p=z[key]
        if p.shape!=(N,) or not np.isfinite(p).all():faults.append(key)
    if r.shape!=(N,) or r.min()<0 or r.max()>=N or order.min()<0 or order.max()>=N:
        raise ValueError('invalid stored graph indices')
    idx=np.arange(N,dtype=np.int32); rank=np.zeros(N,np.int32); rank[order]=idx
    bad=n(rank[order]!=idx)+n(land&(rank[r]>=rank))+n(~land&(r!=idx))
    p=z['p']; nb=z['nb']; xy=z['xy']
    if np.any(np.diff(p)<=0) or p[-1]!=len(nb) or not np.isfinite(xy).all():
        raise ValueError('missing neighbours or invalid coordinates')
    on_edge=np.logical_or.reduceat(nb==np.repeat(r,np.diff(p)),p[:-1])
    # Independently sum the direct donor equations. This also tests ocean
    # receiver cells and low-discharge nodes that are not drawn by the viewer.
    local=A*run*land
    received=np.bincount(r[land],weights=q[land],minlength=N)
    mismatch=q-local-received
    inside=land&land[r]&(mode==0)&(mode[r]==0)
    mapped=inside&(q>=.008*3.156e7)
    xyedge=xy[land]-xy[r[land]]
    length_error=absolute(np.hypot(*xyedge.T)-z['l_len'][land])
    stores={}; low={}
    for key in ('sed','pend','onice','gw','iceprev'):
        x=z['f_'+key];low[key]=float(x.min()); stores[key]=total(x*A)
    stores['overbank_tracer']=total(A*z['f_overbank'])
    # A refreshed route can classify previously terrestrial water as marine
    # before the next geological water-budget update. Keep the stock visible.
    stores['gw_under_refreshed_ocean']=total((A*z['f_gw'])[~land])
    stores['bed']=total(A*b)
    stores['ice_we']=.9*stores.pop('iceprev')
    stores['bulk']=stores['bed']+stores['pend']+stores['onice']
    stores['loose']=stores['sed']+stores['pend']+stores['onice']
    stores['bedrock_datum']=stores['bed']-stores['sed']
    stores['pond_geometry_only']=total(np.maximum(w-b,0.)*A*(mode==2))
    return dict(nonlocal_receiver_edges=n(~on_edge&land),max_edge_length_error_m=length_error,
         dry_rim_nodes=n(rim&(b>=sea)),nodes=N,land_nodes=n(land),bad_nodal_fields=faults,nonpositive_areas=n(A<=0),
         domain_area_error_m2=total(A)-38400.**2,land_rim_nodes=n(rim&land),
         least_rim_depth_m=float(sea-b[rim].max()),storage_minima_m=low,stores_m3=stores,
         max_nodal_q_error_m3_y=absolute(mismatch),all_flow_nodes=n(land&(q>0)),
         negative_rate_nodes=n((q<0)|(run<0)),graph_order_or_root_errors=bad,
         ocean_terminal_error_m3_y=total(q[~land])-total(local),
         mapped_direct_edges=n(mapped),banked_bed_rises_above_8cm=n(inside&(b[r]-b>.08)),
         mapped_max_positive_bed_rise_m=maximum((b[r]-b)[mapped]),
         max_stage_rise_m=maximum((w[r]-w)[land]),land_edges=n(land),
         max_relative_node_error=maximum(abs(mismatch)/np.maximum.reduce([abs(q),abs(local+received),np.full(N,1.e-30)])))

def stage_history(path,prior,times):
    with np.load(path,allow_pickle=False) as z:
        t=z['t']; prefix=len(prior['times'])
        if len(t)==0 or np.any(np.diff(t)<=0) or not np.isin(t,times).all():
            raise ValueError(f'unmatched history timestamps in {path}')
        if prior['times']!=t[:prefix].tolist():raise ValueError('changed history prefix')
        dig={}; faults=[]; low={}
        for k in ('bed','ice','pond','sea'):
            arr=z[k]
            if len(arr)!=len(t) or not np.isfinite(arr).all():faults.append(k)
            if k in ('ice','pond'):low[k]=float(arr.min())
            if prefix and hashlib.sha256(arr[:prefix].tobytes()).hexdigest()!=prior['digest'][k]:
                raise ValueError(f'history overwrite in {path} {k}')
            dig[k]=hashlib.sha256(arr.tobytes()).hexdigest()
        prior.update(times=t.tolist(),digest=dig)
    return dict(frames=len(t),first_year=int(t[0]),last_year=int(t[-1]),
                matches_previous_prefix=True,invalid_arrays=faults,minimum_m=low)

def littoral(path,L):
    rows=np.atleast_2d(np.loadtxt(path,skiprows=1,delimiter=','))
    if rows.shape[1]!=9 or not np.isfinite(rows).all():raise ValueError('invalid littoral log')
    # Later rows can arrive while auditing a completed stage. Report extras.
    extra=n(rows[:,0]>L[-1,0]);rows=rows[rows[:,0]<=L[-1,0]]
    t,active,links,ties,res,tol,cap,init,it=rows.T
    dt=L[:,DT]; mask=(dt>250)|(np.arange(len(L))%2==1)
    want=L[mask,TIME]; limit=np.clip(np.where(dt>250,dt,dt*2)*.004/200,.004,.015)[mask]
    same=bool(np.array_equal(want,t))
    return dict(rows=len(t),later_unsampled=extra,expected_rows=len(want),
       schedule_match=same,thresholds_match=same and bool(np.allclose(tol,limit,rtol=0,atol=1.e-13)),
       active_intervals=n(active>0),worst_residual_m=maximum(res),
       maximum_fraction=maximum(res/tol),worst_time_yr=int(t[(res/tol).argmax()]),
       threshold_m_at_worst=float(tol[(res/tol).argmax()]),
       at_or_above_threshold=n(res>=tol),capped=n(cap),max_iterations=int(it.max()),
       total_iterations=int(it.sum()),intervals_with_unequal_directional_ties=n(ties>0))

def inspect(folder,last):
    # Use the completed stage count, as the snapshot is written before
    # timing.json is advanced. Refuse a partial NPZ rather than claiming it.
    timing=json.loads((folder/'timing.json').read_text())
    last=min(last,len(timing['stages']))
    stages=[];prior={'times':[]};L=np.empty((0,46)); dv=0.; prev=None
    for k in range(1,last+1):
        path=folder/f'stage{k}.npz'
        if not path.exists():raise FileNotFoundError(path)
        with np.load(path,allow_pickle=False) as z:
            old=L; L=z['led']; seed=int(z['seed']); remap=np.asarray(z['remesh_dv']).reshape(-1,2)
            if seed!=int(folder.name) or L.shape!=(int(z['step']),46) or not np.isfinite(L).all():
                raise ValueError(f'seed or ledger schema error: {path}')
            if not np.array_equal(old,L[:len(old)]) or L[-1,0]!=float(z['t']) or np.any(L[:,2]<=0) or not np.array_equal(np.diff(L[:,0]),L[1:,2]):
                raise ValueError(f'changed ledger prefix or time discontinuity: {path}')
            chunk=L[len(old):]; row=dict(stage=k,pitch_m=float(z['pitch']),account=budget(chunk),
                    snapshot=snapshot(z),history=stage_history(folder/f'stage{k}-hist.npz',prior,L[:,0]))
        v=row['snapshot']['stores_m3']; s=row['account']
        change=total(remap[:,1])-dv; dv+=change
        # Initial groundwater, ice and loose deposits are zero. No initial
        # absolute elevation field was archived. Keep the first solid check null.
        gw0,ice0=(prev['gw'],prev['ice_we']) if prev is not None else (0.,0.)
        ds=s['signed_net_uplift_m3']-s['solid_loss_m3']+change
        de=(v['bulk']-prev['bulk']-ds) if prev is not None else None
        dg=v['gw']-gw0-s['net_groundwater_storage_change_m3']
        di=v['ice_we']-ice0-s['net_ice_storage_change_m3']
        row['endpoints_m3']=dict(remap_bed_change=change,bulk_residual=de,
            overbank_tracer_residual=v['overbank_tracer']-(prev['overbank_tracer'] if prev else 0.)-s['overbank_settled_m3'],
            gw_residual=dg,ice_we_residual=di,water_endpoint_residual=s['land_water']['sum_residual_m3']-dg-di,
            supply_needed_for_loose_sediment=v['loose']-(prev['loose'] if prev else 0.)+s['solid_loss_m3'],
            bedrock_loss_inferred_from_datums=(prev['bedrock_datum']+s['signed_net_uplift_m3']+change-v['bedrock_datum']) if prev is not None else None)
        stages.append(row);prev=v
    if not stages:raise FileNotFoundError(f'No complete state under {folder}')
    return dict(seed=seed,profile=timing['profile'],stages=stages,coverage='through present' if L[-1,0]==0 else 'incomplete',
        totals=budget(L),littoral=littoral(folder/'littoral.csv',L),
        saved_ledger_sha256=hashlib.sha256(L.tobytes()).hexdigest(),
        history_digests=prior['digest'],history_matches_ledger_times=True,remesh_bed_dv_m3=remap.tolist())

LIMITS={
'M02':'Rim and volume checks cover saved meshes. The marine load records offshore export. Other solid loss is the difference of two totals. Boundary location and class are missing. Temporary nearshore transfers and all ice-boundary fluxes cannot be independently reconciled.',
'M03':'Each saved post-routing node is checked against local runoff plus immediate donors, order, adjacency and sea termination. Only checkpoints have those arrays. Final hydro() reroutes after terrain change. The adverse share before rerouting measures stale connectivity. It cannot establish visible contact, initiation, or continuous flow under a jet.',
'M04':'The land-water account stops at runoff generation. Drowned groundwater is charged to the ocean once. Routed pond depths are spill geometry. No time-dependent pond or channel storage ledger, basin exchange accounts or event histories exist in these logs. Signed uplift combines source and subsidence. Bed elevation already includes sediment. The bulk record cannot independently verify conversion between intact rock and loose material.',
'M08':'Stage history timestamps and prefix bytes are checked. Stages retain 80 m snapshots of the central 25.6 km square. The first absolute ground inventory, intermediate full meshes, individual landform ancestry, failure and recovery histories are absent. Endpoint continuity cannot establish every precursor.'}
def markdown(results):
    m=['# G13 history audit','',
       'Read-only evidence from release checkpoints. All four criteria remain **unverified** as complete requirements. Volumes are cubic metres. Percentages are interval residuals relative to throughput, with zero added numerical floor. The proposed 0.1% screen is diagnostic. A complete independent floor calibration is absent.','']
    for R in results:
        S=R['stages']; x=R['totals']; a=R['littoral']; end=S[-1]
        p=[r['snapshot'] for r in S]; ep=[r['endpoints_m3'] for r in S]
        m.extend([f"## Seed {R['seed']} · stage {len(S)} · {R['coverage']}",'',
            f"{x['intervals']:,} intervals from year {x['start_year']:,} to {x['end_year']:,}. All {end['history']['frames']} snapshot times match ledger rows. Earlier ledger and raster prefixes are unchanged. The minimum step was {min(x['step_years'])} years.",'',
            '| Scope | Largest absolute residual (m³) | Largest fraction (%) | Intervals above 0.1% |',
            '|---|---:|---:|---:|'])
        for key,title in [('land_water','Land water'),('mouth','Marine load'),('coarse','Coarse fraction'),('fine','Fine fraction'),('logged_bulk_proxy','Bulk solids, logged proxy')]:
            q=x[key]; z=x['bulk_max_abs_logged_m3'] if key=='logged_bulk_proxy' else q['max_abs_residual_m3']
            m.append(f"| {title} | {z:.4g} | {q['max_fraction']*100:.4g} | {q['above_point_one_percent_before_floor']} |")
        def mx(k):return max(v[k] for v in p)
        def count(k):return sum(v[k] for v in p)
        def avail(k):
            v=[abs(x[k]) for x in ep if x[k] is not None]
            return f'{max(v):.5g}' if v else 'unavailable'
        m.extend(['','| Stage | End year | Intervals | Land nodes | Maximum pre-reroute adverse share | Exhausted fluvial calls |',
          '|---:|---:|---:|---:|---:|---:|'])
        for row in S:
            r=row['account']
            m.append(f"| {row['stage']} | {r['end_year']:,} | {r['intervals']} | {row['snapshot']['land_nodes']:,} | {r['adverse_before_reroute_max_flow_share']*100:.3f}% | {r['twelve_pass_fluvial_exhausted']} |")
        checks='Matched scheduled times and thresholds.' if a['schedule_match'] and a['thresholds_match'] else 'Schedule or threshold mismatch. Inspect the JSON.'
        m.extend(['',
         f"**Endpoint checks.** Maximum absolute inventory discrepancies in m³ were {avail('gw_residual')} for groundwater, {avail('ice_we_residual')} for ice water equivalent, {avail('overbank_tracer_residual')} for the overbank deposition tracer and {avail('bulk_residual')} for bulk solids after stage 1. Remeshing bed changes are included explicitly. Offshore sediment export was {x['mouth_offshore_m3']:.6g} m³ plus {x['solid_other_loss_by_difference_m3']:.6g} m³ of other losses. Cumulative groundwater debited on inundation was {x['water_inundated_groundwater_m3']:.6g} m³. At the latest checkpoint {p[-1]['stores_m3']['gw_under_refreshed_ocean']:.6g} m³ of groundwater remains beneath cells now classified as sea. The read-only hydrograph refresh leaves this pre-refresh inventory intact. Its subsequent fate needs a later committed update.",'',
         f"**Routing.** Across {count('land_edges'):,} saved land-node checks, there were {count('graph_order_or_root_errors')} order or terminal errors, {count('nonlocal_receiver_edges')} non-neighbour routes and {count('dry_rim_nodes')} exposed boundary nodes. Worst local discharge mismatch was {mx('max_nodal_q_error_m3_y'):.4g} m³/year. Maximum routed water level rise was {mx('max_stage_rise_m'):.4g} m. Maximum mapped bed rise was {mx('mapped_max_positive_bed_rise_m'):.4g} m. Invalid node fields numbered {sum(len(q['bad_nodal_fields']) for q in p)}. Negative checkpoint stocks occurred in {sum(min(q['storage_minima_m'].values())<0 for q in p)} stages.",'',
         f"**Warnings.** {x['fluvial_calls_reaching_one_way_branch']} fluvial calls reached the one-way material switch. Of these, {x['twelve_pass_fluvial_exhausted']} reached the 12-pass limit with unresolved active-set changes. After terrain updates and before rerouting, {x['adverse_before_reroute_rows']} steps had a bed rise above 8 cm. The worst discharge-weighted share of eligible edges was {x['adverse_before_reroute_max_flow_share']*100:.2f}% at year {x['adverse_before_reroute_at_year']:,}. This sum counts downstream water repeatedly. The largest saved ice-solver residual ratio was {x['ice_solver_max_reported_share']:.4g} under its own normalization.",'',
         f"**Littoral solver.** {a['rows']} of {a['expected_rows']} expected rows, {a['active_intervals']} active. {checks} {a['at_or_above_threshold']} residuals reached or exceeded tolerance and {a['capped']} calls reached the iteration cap. Peak residual {a['worst_residual_m']:.7g} m. Closest approach to tolerance {100*a['maximum_fraction']:.5f}% at year {a['worst_time_yr']:,}. This is a pre-limiter linear-equation residual in metres.",''])
    m.extend(['## Why the evidence is partial',''])
    for key,value in LIMITS.items():m.extend([f'**{key}.** {value}',''])
    m.extend(['## Reproducible accounting','',
      'Run `python validation/history_audit.py 321492 281115` from G13. The JSON includes each stage separately, hashes of cumulative arrays and all aggregate checks. The script reads through the last completed stage reported in each timing.json. Use `--through 5` to stop at stage 5.','',
      '* `engine/form.py` appends 46 ledger values. The water terms in columns 23–31 follow `yield13` in `engine/watershed.hpp`. For each interval use rainfall minus ET, generated runoff and drowned storage, then subtract net groundwater and ice changes. No unexplained ice import is allowed. The solver ice ratio in column 21 uses ending stock plus melt and calving, so it is ineligible as an M04 throughput ratio. Calving and source volume from `glacier` in `engine/land.cpp` are omitted from the saved ledger.',
      '* Bulk storage equals the integral of bed elevation plus pending and ice-borne debris. Its per-step change is inferred from column 5 and signed uplift minus export. The proxy separates the sign of net uplift only. Stage endpoint differences after stage 1 use directly integrated stocks. Rock-to-sediment transfer inferred from bedrock change and the sediment needed to explain deposition are algebraically coupled. Neither is an independent process log.',
      '* Floodplain columns 32–37 record settling and representative pulse diagnostics. Marine columns 38–45 follow `mouths13` in `engine/shore.hpp`. Check incoming load against settled material plus offshore export, separately checking the model’s 42% coarse and 58% fine split. Initially isolated mass is already included in settled volumes. The split applies to this operator only.',
      '* `engine/spread_pc.hpp` reports the linear residual before available-sediment limiting. The fluvial exhaustion count uses column 9 and the loop in `land.cpp`. After six passes that loop prevents switches back from rock to sediment, so a smaller count alone cannot certify consistency. Column 8 records limited deposition proposals, separate from exported material. Column 20 measures adverse direct edges after all bed updates. Receiver checks use the refreshed arrays written by `hydro()`.',''])
    return '\n'.join(m)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('seeds',nargs='*',type=int,default=[321492,281115])
    p.add_argument('--through',type=int,choices=range(1,7),default=6)
    p.add_argument('--root',type=Path,default=ROOT/'release')
    p.add_argument('--out',type=Path,default=ROOT/'evidence')
    args=p.parse_args();results=[]
    for seed in args.seeds:
        state=inspect(args.root/str(seed),args.through);results.append(state)
        print(seed,len(state['stages']),state['coverage'],state['totals']['intervals'],'intervals',flush=True)
    report=markdown(results)
    encoded=json.dumps(dict(limits=LIMITS,results=results),indent=2,allow_nan=False)
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/'history-audit.json').write_text(encoded+'\n')
    (args.out/'history-audit.md').write_text(report)

if __name__=='__main__':main()
