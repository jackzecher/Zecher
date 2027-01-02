"""Pair archived G13 and time-resolved debris histories on identical meshes."""
import argparse
import ctypes as ct
from functools import lru_cache
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import sys
import tempfile
import time
import types

from stage_till import ROOT,LAB,HERE

if not __debug__:
    raise RuntimeError('Run checks without Python optimization')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ.pop('LANDSO',None)
TRACK=('bed','sed','pend','onice','inside','ice_landing','gw','iceprev')
SOLID=('bed','pend','onice','inside')


def checksum(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.


def check_step(world,obj,before,A,dt,focus):
    f=obj.f
    l=obj.led[-1]
    assert dt==l[2]
    delta=np.zeros_like(A)
    for k in SOLID:
        if k in f:
            delta+=f[k]-before.get(k,0.)
    actual=float(delta@A)
    # Bed includes solid volume of the loose layer.
    residual=math.fsum((actual,-l[3],l[4]))
    solid=max(max(l[3],0.),l[4]+max(-l[3],0.),abs(actual))
    # Reintegrate water from the pre-step routing mask as in the stock audit.
    # Report unaccounted melt explicitly, even when the original ledger closes.
    wet=A*(obj.last['ocean']==0)
    rain=obj.rainN*(1.-.2*world.cold(obj.t))
    p=float(wet@rain)*dt
    runoff=float(wet@obj.last['run'])*dt
    dgw=float(A@(f['gw']-before['gw']))
    dice=float(wet@(f['iceprev']-before['iceprev']))*.9
    wb=l[23:32]
    water_error=math.fsum((p,wb[5],-runoff,-wb[1],-dgw,-dice,-wb[7]))
    water=max(p,runoff+wb[1]+wb[7],abs(dice+dgw))
    minimum={k:float(f[k].min()) for k in TRACK[1:] if k in f}
    if not np.isfinite(residual+water_error) or min(minimum.values())<0.:
        raise ArithmeticError(('nonphysical stock',minimum))
    if abs(residual)>.001*solid or abs(water_error)>.001*water:
        raise ArithmeticError(('budget',residual,solid,water_error,water))
    where=int(np.argmax(abs(delta)))
    landing=0.
    if 'ice_landing' in f:
        landing=float(A@(f['ice_landing']-before.get('ice_landing',0.)))
        assert abs(landing-obj._cargo['deposited_m3'])<=1.e-8+1.e-10*landing
    return dict(event_landing_m3=landing,t=obj.t,dt=dt,focus=focus,
             focus_m={k:float(f[k][focus]) for k in TRACK if k in f},
             focus_ice_m=float(obj.last['H'][focus]),
             engine_error=l[6],glacier_ledger=l[21],max_H_m=l[17],
             uplift_m3=l[3],export_m3=l[4],change_m3=actual,
             solid_m3=solid,error_m3=residual,relative=residual/solid,
             rain_m3=p,runoff_m3=runoff,evaporation_m3=wb[1],gw_change_m3=dgw,
             ice_water_change_m3=dice,orphaned_m3=wb[5],marine_loss_m3=wb[7],
             water_m3=water,water_error_m3=water_error,water_relative=water_error/water,
             unaided_water_relative=(water_error-wb[5])/water,
             new_slides=int(l[10]),released_m3=l[11],largest_slide_m3=l[12],
             glacial_cut_m3=l[19],reversal_before_refresh=l[20],
             maximum={k:float(f[k].max()) for k in TRACK if k in f},
             minimum=minimum,stocks_m3={k:float(A@f[k]) for k in TRACK[1:] if k in f},
             max_local_change_m=float(delta[where]),max_local_node=where,
             tracer=getattr(obj,'_cargo',None))


def clock(module,variant):
    src=Path(module.__file__).read_text()
    if args.clock=='physical':
        anchor='yrs=float(np.clip(dt,200,400)) if s.pitch<45 else 250.'
        assert src.count(anchor)==1 and args.years<=500.
        src=src.replace(anchor,'yrs=dt')
    if variant=='loaded':
        import pressure
        src=pressure.inject(src)
    if variant=='loaded' or args.clock=='physical':
        clone=types.ModuleType(module.__name__+'_sensitivity')
        clone.__file__=module.__file__
        if variant=='loaded':
            clone.pressure=pressure
            clone.pressure_solver=ct.CDLL(str(eng/'lagged_pressure.so'))
        exec(compile(src,clone.__file__,'exec'),clone.__dict__)
        module=clone
    return module,hashlib.sha256(src.encode()).hexdigest()


def support(a,b,A,diff):
    land=~(a['ocean']|b['ocean'])
    peak=diff['worst_nonmarine_bed_change']['node']
    flip=(a['H']>5.)!=(b['H']>5.)
    change=b['bed']-a['bed']
    column=change+b['onice']-a['onice']
    visible=column+b['H']-a['H']
    burden=column+b['inside']-a['inside']
    def profile(x):
        return np.percentile(abs(x[land]),[50,95,99,100]).tolist()
    return dict(peak_node=peak,head_change_m=float(change[peak]),
        on_ice_change_m=float(b['onice'][peak]-a['onice'][peak]),
        ice_change_m=float(b['H'][peak]-a['H'][peak]),
        inside_change_m=float(b['inside'][peak]-a['inside'][peak]),
        exposure_shift_km2=float(A[land&flip].sum()/1.e6),
        shift_over_10m_km2=float(A[land&flip&(abs(change)>10.)].sum()/1.e6),
        base_plus_debris_at_peak_m=float(column[peak]),
        nominal_top_at_peak_m=float(visible[peak]),
        bed_and_surface_m=profile(column),bed_and_total_debris_m=profile(burden),
        potential_top_m=profile(visible))


def load_ratios(obj,A):
    f=obj.f
    H=obj.last['H']
    d=f['onice']
    internal=f.get('inside',np.zeros_like(A))
    ice=H>5.
    # G13's pressure factor is rho_ice/rho_rock=.34 in slides().
    # A value >1 means an order-one load ignored by the passive assumption.
    stress=np.divide(d,.34*H,out=np.zeros_like(A),where=ice)
    delta=stress>1.
    peak=int(np.argmax(stress))
    return dict(
        nominal_ice_m3=float(A@H),surface_m3=float(A@d),inside_m3=float(A@internal),
        layer_over_ice_m3=float(A@np.maximum(internal-H,0.)),
        surface_dominant_km2=float(A[delta].sum()/1.e6),
        surface_dominant_m3=float(A[delta]@d[delta]),
        unsupported_post_hydro_m3=float(A[obj.last['mode']!=1]@(d+internal)[obj.last['mode']!=1]),
        peak=peak,max_surface_to_ice_stress_ratio=float(stress[peak]),
        peak_H_m=float(H[peak]),peak_debris_m=float(d[peak]),peak_inside_m=float(internal[peak]),
        over_2m_surface_km2=float(A[d>2.].sum()/1.e6),
        over_10m_surface_km2=float(A[d>10.].sum()/1.e6),
        over_50m_surface_km2=float(A[d>50.].sum()/1.e6))


def window(dest,xy,A,a,b,diff,focus):
    """Save post-hoc spatial diagnostics only. No feedback to the solver."""
    peak=diff['worst_nonmarine_bed_change']['node']
    for name,k in [('archive',focus),('current',peak)]:
        if name=='current' and peak==focus:
            continue
        sel=np.max(abs(xy-xy[k]),axis=1)<=1500.
        traces={label+'_'+key:z[sel] for label,state in (('a',a),('b',b))
                for key,z in state.items() if key in ('bed','sed','H','onice','inside',
                'mode','ocean','Q','rec','slid','river','marine','glac')}
        np.savez(dest.with_name(dest.stem+'-'+name+'.npz'),xy=xy[sel],area=A[sel],centre=xy[k],
                 peak=k,nodes=np.flatnonzero(sel),**traces)


def run(variant,fname,path,calls,A,focus,config):
    module,src_hash=clock(plain if variant=='stock' else form,variant)
    tw,tc=time.perf_counter(),time.process_time()
    I=module.Island.load(fname,path)
    I.par=I.par.copy()
    I.par.update(config)
    start=I.t
    dt=args.years/calls
    log=[]
    for _ in range(calls):
        before={k:I.f[k].copy() for k in TRACK if k in I.f}
        old=len(getattr(I,'diffusion',[]))
        wall,cpu=time.perf_counter(),time.process_time()
        I.advance(dt)
        elapsed,tic=time.perf_counter()-wall,time.process_time()-cpu
        info=check_step(world,I,before,A,dt,focus)
        if variant=='loaded':
            info['pressure']=I._pressure
        info.update(wall_s=elapsed,cpu_s=tic,spread=len(getattr(I,'diffusion',[]))>old)
        log.append(info)
        del before
    assert I.t==start+args.years
    I.hydro()
    hashes=R.signature(I)
    state={k:I.f[k] for k in R.FIELDS}
    state.update({k:I.last[k] for k in ('rec','ord','mode','ocean','H','Q','run','w')})
    state['onice']=I.f['onice']
    state['inside']=I.f.get('inside',np.zeros_like(A))
    state['ocean']=state['ocean']==1
    state['Q']=state['Q']/R.YEAR
    I.log.close()
    report=dict(calls=calls,load=load_ratios(I,A),clock=args.clock,source=src_hash,start_year=start,end_year=I.t,nodes=len(A),pitch=I.pitch,
               wall_s=time.perf_counter()-tw,cpu_s=time.process_time()-tc,
               steps=log,final_reversed=I.final_reversed,final_sha256=checksum(hashes),
               max_rss_MiB=rss())
    return report,state,hashes


def filetag(seed,variant):
    return (f'{seed}-{args.stage}-{args.years:g}-{variant}-'
            f'f{args.frame_years:g}-d{args.transport_years:g}-{args.clock}-{args.label}.json')


def evaluate(seed,variant):
    fname=args.release/str(seed)/f'stage{args.stage}.npz'
    digest=R.hashfile(fname)
    with np.load(fname) as f:
        assert seed==int(f['seed'])
        xy,A=f['xy'],f['area']
        focus=int(np.argmax(f['f_onice']))
    archived=None
    if args.stage==5 and args.years==500.:
        archived=json.loads((ROOT/'evidence/recurrence'/f'{seed}-500y.json').read_text())
        assert digest==archived['checkpoint_sha256']
        focus=archived['changes']['worst_nonmarine_bed_change']['node']
    config=dict(transport_years=args.transport_years,frame_years=args.frame_years,
                passive_cover=variant!='free',contact=variant=='contact',ice_mu=args.ice_mu)
    if variant=='stock':
        config={}
    dest=eng.parent/filetag(seed,variant)
    if dest.exists():
        raise FileExistsError(dest)
    sources={name:R.hashfile(eng/name) for name in ('land.cpp','land.so','stores.py','boxes.cpp',
             'contact.hpp','world.py','plain.py','form.py','equilibrate.cpp','conservative.py')}
    if variant=='loaded':
        sources['pressure.py']=R.hashfile(HERE/'pressure.py')
        for k in ('lagged_pressure.cpp','lagged_pressure.so'):
            sources[k]=R.hashfile(eng/k)
    sources['replay.py']=R.hashfile(Path(__file__))
    sources['recurrence.py']=R.hashfile(ROOT/'validation/recurrence.py')
    report=dict(seed=seed,stage=args.stage,source_sha256=digest,files=sources,config=config,
                focus=focus,variant=variant,levels=[],history=[],G02='UNVERIFIED',
                G03='UNVERIFIED',M04='UNVERIFIED',archive_unchanged=False)
    last=None
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        for calls in args.levels:
            rec,state,hashes=run(variant,fname,Path(tmp)/f'n{calls}',calls,A,focus,config)
            if archived and variant=='stock' and args.clock=='native' and calls in (1,2):
                orig=(archived['full_steps'][0] if calls==1 else archived['split_steps'])['hashes']
                changed=[k for k in sorted(hashes.keys()|orig.keys()) if hashes.get(k)!=orig.get(k)]
                rec['changed_vs_g13']=changed
                if changed:
                    raise AssertionError(('stock field mismatch',changed))
            if last is not None:
                diff=R.difference(last,state,xy,A)
                diff['support']=support(last,state,A,diff)
                if args.windows and (report['levels'][-1]['calls'],calls)==(1,2):
                    window(dest,xy,A,last,state,diff,focus)
                diff['levels']=[report['levels'][-1]['calls'],calls]
                report['history'].append(diff)
                bed=diff['both_nonmarine']
                print(seed,variant,diff['levels'],'m',
                      [round(x,5) for x in bed['abs_bed_delta_p50_95_99_max_m']],
                      'mean',round(bed['abs_bed_delta_area_mean_m'],5),
                      'peak',diff['worst_nonmarine_bed_change']['node'],flush=True)
            last=state
            del state
            gc.collect()
            rec['max_rss_MiB']=rss()
            report['levels'].append(rec)
            print(seed,variant,calls,'s',round(rec['wall_s'],2), 'MiB',round(rss(),2),flush=True)
            dest.write_text(json.dumps(report,allow_nan=False)+'\n')
    assert R.hashfile(fname)==digest
    report['archive_unchanged']=True
    dest.write_text(json.dumps(report,allow_nan=False)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('release',type=Path)
    p.add_argument('--stage',type=int,choices=range(1,6),default=5)
    p.add_argument('--years',type=float,default=500.)
    p.add_argument('--seeds',type=int,nargs='+',default=[321492,281115])
    p.add_argument('--levels',type=int,nargs='+',default=[1,2,4,8])
    p.add_argument('--variants',nargs='+',choices=['stock','moving','free','contact','loaded'],default=['stock','moving'])
    p.add_argument('--frame-years',type=float,default=50.)
    p.add_argument('--transport-years',type=float,default=1.)
    p.add_argument('--ice-mu',type=float,default=.10)
    p.add_argument('--windows',action='store_true')
    p.add_argument('--clock',choices=['native','physical','both'],default='native')
    p.add_argument('--label',default='audit')
    args=p.parse_args()
    assert args.label.isalnum() and args.build.replace('-','').isalnum()
    assert 0.<args.ice_mu<=1.
    assert min(args.years,args.transport_years,args.frame_years)>0. and min(args.levels)>0
    eng=LAB/args.build/'engine'
    os.environ['ICE_RECURRENCE_ENGINE']=str(eng)
    sys.path.insert(0,str(ROOT/'validation'))
    import recurrence as R
    import numpy as np
    import form,plain,world
    assert R.ENGINE==eng and R.form==form
    assert (eng/'plain.py').read_bytes()==(ROOT/'engine/form.py').read_bytes()
    world.Geology=lru_cache(maxsize=1)(world.Geology)
    clocks=['native','physical'] if args.clock=='both' else [args.clock]
    for seed in args.seeds:
        world.Geology.cache_clear()
        gc.collect()
        for which in clocks:
            args.clock=which
            for v in args.variants:
                evaluate(seed,v)
                gc.collect()
