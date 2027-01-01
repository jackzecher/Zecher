"""Isolated, same-checkpoint paired sensitivity experiment. Single CPU."""
import argparse
import functools
import gc
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import tempfile
import time
import types
from build import BRANCH, HERE, LAB, ROOT, once, transform

for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS',
          'NUMEXPR_NUM_THREADS','NUMBA_NUM_THREADS'):
    os.environ[k]='1'
sys.dont_write_bytecode = True
os.environ['ICE_RECURRENCE_ENGINE'] = str(BRANCH/'engine')
os.environ['LANDSO'] = 'land.so'
sys.path.insert(0, str(ROOT/'validation'))
import recurrence as R
import numpy as np
import world
import material
# Only immutable geologic inputs are reused. The mutable node projection, mesh,
# arrays, and all process history are freshly loaded for every branch.
world.Geology=functools.lru_cache(maxsize=1)(world.Geology)

REF = ROOT/'evidence/recurrence'
FIELDS = ('bed','sed','pend','onice','gw','iceprev')
VARIANTS = {'g13':set(), 'repose':{'repose'}, 'clock':{'clock'},
            'debris':{'debris'}, 'cadence':{'cadence','duration'},
            'linked':{'debris','clock'},
            'trial':{'debris','clock','duration','cadence'},
            'shield':{'shield'},
            'fresh':{'fresh','shield'},
            'refreshed':{'fresh','shield','debris','clock','duration','cadence'},
            'steady':{'debris','clock','duration','cadence','shield'},
            'clean':{'debris','clock','duration','repose','shield'}}


def install(variant,focus):
    """Instrument a private copy and observe the G13 worst node without feedback."""
    src = transform((BRANCH/'engine/form.py').read_text(), VARIANTS[variant])
    marks = [('start','        up=s.geo.rate'),('ice','        run,fast,wb='),
             ('source','        ps=lib.fluvial13'),
             ('fluvial','        # Repose on current' if 'debris' in VARIANTS[variant] else '        mor=np.zeros(N)'),
             ('margin','        vol=np.zeros(N)'),('chutes','        s.slipped='),
             ('slip','        f[\'river\']+='),('creep','        tph=q['),
             ('rock','        both='),('repose','        # sea\n'),
             ('coast','        mb=np.zeros'),('delta','        vexp=mb'),
             ('shore_diagnosis','        # swash:'),
             ('shore_start','        if both:\n'),('littoral',"        f['marine']+=")]
    trace = []
    def observe(stage, local):
        age, fields = local['t0'], local['f']
        row = dict(stage=stage,t0=age,dt=local['dt'])
        for k in ('bed','sed','onice','pend','slid'):
            row[k] = float(fields[k][focus])
        for k in ('gs','mor','vol','oni','gl','H'):
            if k in local:
                row[k]=float(local[k][focus])
        if stage=='shore_diagnosis':
            s=local['s']
            exposed=(local['ocean']==0)&(local['H']==0)
            if 'head' in local:
                actual=local['lake']
            else:
                actual,_ = material.pond_head(ns.lib,ns.v,ns.d,s.mesh,fields['bed'],local['H'],local['sea'])
            s.dry_lake_km2=float(local['A'][exposed & local['lake'] & ~actual].sum()*1.e-6)
            s.missed_lake_km2=float(local['A'][exposed & ~local['lake'] & actual].sum()*1.e-6)
        if stage=='shore_start':
            s=local['s']
            original=(local['ocean']==0)&(local['H']>0.)
            overlap=original&local['lake']
            active=overlap&(local['mob']>.03)&(local['mob']*local['dts']>.05*local['A'])&(fields['sed']>1.e-4)
            s.cold_region=dict(false_pond_km2=s.dry_lake_km2,missed_pond_km2=s.missed_lake_km2,grounded_km2=float(local['A'][original].sum()*1.e-6),
                               in_lake_mask_km2=float(local['A'][overlap].sum()*1.e-6),
                               eligible_for_spread_km2=float(local['A'][active].sum()*1.e-6))
            s.held_before=fields['bed'][original].copy()
        if stage=='littoral':
            s=local['s']
            original=(local['ocean']==0)&(local['H']>0.)
            change=fields['bed'][original]-s.held_before
            s.cold_region.update(max_abs_spread_m=float(abs(change).max(initial=0.)),
                abs_spread_m3=float(local['A'][original]@abs(change)))
            del s.held_before
        trace.append(row)
    for stage, anchor in marks:
        src = once(src, anchor, f"        observe('{stage}',locals())\n"+anchor)
    ns=types.ModuleType('private_form')
    ns.__file__=str(BRANCH/'engine/form.py')
    ns.observe=observe
    exec(compile(src,ns.__file__,'exec'),ns.__dict__)
    R.form=ns
    return ns,trace,src


def evaluate(ns, trace, path, folder, n, xy, area, focus):
    wall, cpu = time.monotonic(), time.process_time()
    I=ns.Island.load(path,folder)
    assert I.pitch==30. and I.t==-22000.
    I.budget_trace=[]
    times=[]
    trace.clear()
    dt = 500./n
    import math
    for _ in range(n):
        pre={k:I.f[k].copy() for k in FIELDS}
        prev=len(getattr(I,'diffusion',[]))
        a,b = time.monotonic(),time.process_time()
        I.advance(dt)
        wall_step,cpu_step=time.monotonic()-a,time.process_time()-b
        f=I.f
        led=I.led[-1]
        # Independent solid inventory. Sediment and rock are part of bed;
        # never count the loose layer again.
        store = (f['bed']-pre['bed'])+(f['pend']-pre['pend'])+(f['onice']-pre['onice'])
        solid_delta=float(store@area)
        solid_error=math.fsum((solid_delta,-led[3],led[4]))
        forcing=max(max(led[3],0.),led[4]+max(-led[3],0.),abs(solid_delta))
        # Water closure on the actual pre-routing land mask. Integrate local
        # end states, include loss of old groundwater where marine nodes drown.
        land=(I.last['ocean']==0)
        rain=I.rainN*(1.-.2*ns.world.cold(I.t))
        p=float((area*land)@rain)*dt
        flow=float((area*land)@I.last['run'])*dt
        dgw=float(area@(f['gw']-pre['gw']))
        dic=float((area*land)@(f['iceprev']-pre['iceprev']))*.9
        wb=led[23:32]
        h2o=math.fsum((p,wb[5],-flow,-wb[1],-dgw,-dic,-wb[7]))
        water_throughput=max(p,flow+wb[1]+wb[7],abs(dic+dgw))
        unfunded=math.fsum((p,-flow,-wb[1],-dgw,-dic,-wb[7]))
        minimum={k:float(np.min(f[k])) for k in FIELDS[1:]}
        if any(not np.isfinite(f[k]).all() for k in FIELDS) or min(minimum.values()) < 0:
            raise ArithmeticError(('invalid inventory',minimum))
        if abs(solid_error)>.001*forcing or abs(h2o)>.001*water_throughput:
            raise ArithmeticError(('closure',solid_error,h2o))
        times.append(dict(t=I.t,dt=dt,wall_s=wall_step,cpu_s=cpu_step,
            grounded_bed=I.cold_region,
            new_slides=int(led[10]),released_m3=led[11],largest_slide_m3=led[12],
            spread_called=len(getattr(I,'diffusion',[]))>prev,
            uplift_m3=led[3],export_m3=led[4],delta_m3=solid_delta,engine_error_m3=led[5],
            independent_error_m3=solid_error,independent_relative=solid_error/forcing,solid_throughput_m3=forcing,
            rain_m3=p,runoff_m3=flow,ice_delta_m3=dic,gw_delta_m3=dgw,
            evaporation_m3=wb[1],old_marine_loss_m3=wb[7],unresolved_ice_m3=wb[5],
            unresolved_share=wb[5]/water_throughput,water_relative=h2o/water_throughput,
            water_throughput_m3=water_throughput,water_unaided_fraction=unfunded/water_throughput,
            water_residual_m3=h2o,ice_solver_residual=led[21],minima_m=minimum,
            store_max_m={k:float(f[k].max()) for k in ('pend','onice','sed')},
            pending_m3=float(area@f['pend']),onice_m3=float(area@f['onice']),
            max_bed_m=float(f['bed'].max()),reversals_before_refresh=led[20]))
        del pre,store
    assert I.t==-21500.
    I.hydro()
    hashes=R.signature(I)
    state={k:I.f[k] for k in R.FIELDS}
    state.update({k:I.last[k] for k in ('rec','ord','mode','ocean','H','Q','run','w')})
    state['ocean']=state['ocean']==1
    state['Q']=state['Q']/R.YEAR
    I.log.close()
    record=dict(subdivisions=n,dt=dt,steps=times,transfers=I.budget_trace,
        cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-wall,
        focus_trace=trace.copy() if n<=2 else [],
        final_reversed=I.final_reversed,focus_bed_m=float(f['bed'][focus]),
        final_hash=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest(),
        rss_max_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    return state,record,hashes


def evaluate_set(seed,path,variant,levels,repeats):
    archived=json.loads((REF/f'{seed}-500y.json').read_text())
    focus=archived['changes']['worst_nonmarine_bed_change']['node']
    digest=R.hashfile(path)
    assert digest==archived['checkpoint_sha256']
    with np.load(path) as source:
        xy,area=source['xy'],source['area']
        assert int(source['seed'])==seed
    ns,log,src=install(variant,focus)
    report=dict(seed=seed,source_sha256=digest,variant=variant,
        operators=sorted(VARIANTS[variant]),focus=focus,focus_area_m2=area[focus],
        sha256={f.name:R.hashfile(f) for f in (HERE/'build.py',HERE/'material.py',
            HERE/'physics.hpp',HERE/'trial.py',BRANCH/'engine/land.cpp',BRANCH/'engine/land.so',
            BRANCH/'engine/world.py',ROOT/'validation/recurrence.py')},
        instrumented_copy_sha256=hashlib.sha256(src.encode()).hexdigest(),
        G02='UNVERIFIED',G03='UNVERIFIED',M04='UNVERIFIED',runs=[],adjacent=[],reruns=[])
    target=LAB/f'{variant}-{seed}-levels.json'
    previous=None
    with tempfile.TemporaryDirectory(dir=LAB) as td:
        for n in levels:
            state,record,hashes=evaluate(ns,log,path,Path(td)/f'n{n}',n,xy,area,focus)
            gc.collect()
            if variant=='g13' and n<=2:
                ref=(archived['full_steps'][0] if n==1 else archived['split_steps'])['hashes']
                record['changed_fields_vs_archive']=[k for k in sorted(hashes.keys()|ref.keys()) if hashes.get(k)!=ref.get(k)]
                if record['changed_fields_vs_archive']:
                    print('Archive mismatch',record['changed_fields_vs_archive'],flush=True)
            report['runs'].append(record)
            if previous is not None:
                diff=R.difference(previous,state,xy,area)
                diff['levels']=[prev_n,n]
                report['adjacent'].append(diff)
                pop=diff['both_nonmarine']
                print(seed,variant,prev_n,n,*(round(v,6) for v in pop['abs_bed_delta_p50_95_99_max_m']),
                      'mean',round(pop['abs_bed_delta_area_mean_m'],6),'area>10m',round(pop['over_10m_km2'],6),
                      'peak',diff['worst_nonmarine_bed_change']['node'],'s',round(record['wall_s'],2),
                      'MiB',round(record['rss_max_MiB'],1),flush=True)
            previous,prev_n=state,n
            del state
            gc.collect()
            target.write_text(json.dumps(report,indent=1,allow_nan=False))
        del previous
        gc.collect()
        for j in range(1,repeats):
            state,item,hashes=evaluate(ns,log,path,Path(td)/f'rerun{j}',levels[0],xy,area,focus)
            report['reruns'].append(dict(level=levels[0],final_hash=item['final_hash'],
                identical=item['final_hash']==report['runs'][0]['final_hash'],
                wall_s=item['wall_s'],cpu_s=item['cpu_s']))
            del state
            gc.collect()
    report['checkpoint_unchanged']=R.hashfile(path)==digest
    assert report['checkpoint_unchanged']
    target.write_text(json.dumps(report,indent=1,allow_nan=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('release',type=Path)
    parser.add_argument('--variants',nargs='+',choices=VARIANTS,default=['g13','trial'])
    parser.add_argument('--seeds',nargs='+',type=int,choices=[321492,281115],default=[321492,281115])
    parser.add_argument('--levels',nargs='+',type=int,choices=(1,2,4,8,16,32),default=[1,2,4,8])
    parser.add_argument('--repeats',type=int,default=1)
    args=parser.parse_args()
    if any(b!=2*a for a,b in zip(args.levels,args.levels[1:])):
        parser.error('provide consecutive doublings')
    for seed in args.seeds:
        world.Geology.cache_clear()
        for mode in args.variants:
            evaluate_set(seed,args.release/str(seed)/'stage5.npz',mode,args.levels,args.repeats)
