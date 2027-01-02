"""Two-layer, short-horizon disturbance trials on the complete tracer endpoint."""
import argparse
import ctypes as ct
import hashlib
import json
import math
import os
import resource
import subprocess
import time
from stage_till import HERE,LAB

if not __debug__:
    raise RuntimeError('Run without Python optimization')
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np

BOOK=('initial_energy','terminal_energy','sliding','deformation','repose',
      'peak_driving_head_m','peak_unlimited_fraction','exhausted','face_moves',
      'peak_repose_sweeps','ice_error','embedded_error','surface_error','ground_error',
      'ice_checked','embedded_checked','surface_checked','ground_checked','melt_work',
      'unfunded_work','energy_error','enrolled','faces','reserved')
LOCAL=('in_H','out_H','in_C','out_C','in_D','out_D','in_fall','out_fall',
       'emergence','melt','deposit')
STOCK=('H','inside','onice','ground')


def compile_model(base):
    assert base.resolve()==base.absolute() and base.parent==LAB and base.is_dir()
    src=HERE/'coupled.cpp'
    dest=base/'engine/coupled.so'
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-fPIC','-shared',
                    str(src),'-o',str(dest)],check=True)
    return ct.CDLL(str(dest)),hashlib.sha256(src.read_bytes()).hexdigest()


def read(file):
    with np.load(file) as x:
        f=dict(x)
    n=len(f['area'])
    assert f['p'].shape==(n+1,) and f['p'].dtype==np.int32
    assert f['nb'].dtype==np.int32 and f['p'][-1]==len(f['nb'])
    assert f['nb'].min()>=0 and f['nb'].max()<n
    assert f['length'].shape==f['fw'].shape==f['nb'].shape
    assert f['bed'].shape==f['ablation'].shape==(n,)
    for k in ('length','fw','area','bed','H','inside','onice','ablation'):
        assert f[k].dtype==np.float64 and f[k].flags.c_contiguous
    for k in STOCK[:-1]:
        assert f[k].shape==(n,)
    f['ground']=np.zeros(n)
    return f


def run(lib,f,years,steps,feedback=True,reverse=False,thermal=True,gravity=True,attenuation=.066,
        dissipation=1.):
    area=f['area']
    n=len(area)
    state=[f[k].copy() for k in STOCK]
    local=np.empty((n,len(LOCAL)))
    book=np.empty(len(BOOK))
    p=lambda a:a.ctypes.data_as(ct.c_void_p)
    d=ct.c_double
    start=time.process_time()
    code=lib.respond(n,*[p(f[k]) for k in ('p','nb','length','fw','area','bed','ablation')],
                     *map(p,state),p(local),p(book),d(float(f['Gs'])*dissipation),
                     d(float(f['Gd'])*dissipation),d(.68),d(attenuation),d(years),steps,
                     int(feedback),int(reverse),int(thermal),int(gravity))
    elapsed=time.process_time()-start
    if code:
        raise ArithmeticError(('coupled response',code,years,steps,feedback,reverse,book.tolist()))
    assert min(x.min() for x in state)>=0.
    assert np.isfinite(local).all() and np.isfinite(book).all()
    logs=dict(zip(BOOK,map(float,book)))
    assert not feedback or logs['unfunded_work']==0.
    # Independent volume and local continuity reconstruction.
    vals=dict(zip(LOCAL,local.T))
    results=dict(zip(STOCK,state))
    before={k:area@f[k] for k in STOCK}
    after={k:area@results[k] for k in STOCK}
    totals=dict(zip(LOCAL,local.sum(axis=0)))
    ice=math.fsum((after['H'],-before['H'],totals['melt']))
    solid=math.fsum([after[k]-before[k] for k in STOCK[1:]])
    assert abs(ice)<1.e-8+1.e-10*before['H']
    assert abs(solid)<1.e-8+1.e-10*sum(before[k] for k in STOCK[1:])
    errors={}
    for k,donors,receivers in (
            ('H',('in_H',),('out_H','melt')),
            ('inside',('in_C',),('out_C','emergence')),
            ('onice',('in_D','in_fall','emergence'),('out_D','out_fall','deposit')),
            ('ground',('deposit',),())):
        source=area*f[k]+sum(vals[name] for name in donors)
        used=area*results[k]+sum(vals[name] for name in receivers)
        diff=np.abs(source-used)
        assert np.all(diff<=1.e-8+1.e-10*np.maximum(source,used))
        errors[k]=float(diff.max())
    for k in ('H','D','C','fall'):
        a,b=totals['in_'+k],totals['out_'+k]
        assert abs(a-b)<=1.e-8+1.e-10*max(a,b)
    return results,vals,dict(checks=logs,initial=before,end=after,totals=totals,errors=errors,
           ice_error_m3=ice,rock_error_m3=solid,cpu_s=elapsed,years=years,steps=steps,
           feedback=feedback,reverse=reverse,thermal=thermal,gravity=gravity,
           attenuation_m=attenuation,dissipation=dissipation)


def metrics(f,a):
    area=f['area']
    s=a['onice']
    h=a['H']
    ratio=np.divide(s,.34*h,out=np.zeros_like(s),where=h>5.)
    force=s>.34*h
    # Report thin ice separately. Never drop its mass from the inventory.
    thick=h>5.
    return dict(peak_surface_m=s.max(),peak_node=int(s.argmax()),
        peak_H_m=h[s.argmax()],dominant_m3=area[force]@s[force],
        dominant_km2=area[force].sum()/1.e6,surface_over_10m_km2=area[s>10.].sum()/1.e6,
        surface_over_50m_km2=area[s>50.].sum()/1.e6,
        thin_ice_load_m3=area[~thick]@s[~thick],
        surface_on_zero_ice_m3=area[h==0.]@s[h==0.],peak_thick_ratio=ratio.max(),
        peak_thick_node=int(ratio.argmax()),nominal_stress_kpa=9.*(h+a['inside']/.34+s/.34).max())


def entry(f,a,receipts,i):
    return dict(node=int(i),area_m2=f['area'][i],bed_m=f['bed'][i],ablation_mpy=f['ablation'][i],
        initial={k:f[k][i] for k in STOCK},end={k:a[k][i] for k in STOCK},
        accounts_m3={k:r[i] for k,r in receipts.items()})


def compare(f,x,y):
    area=f['area']
    report={}
    for k in STOCK:
        diff=abs(x[k]-y[k])
        report[k]=dict(integral_m3=diff@area,maximum_m=diff.max())
    return report


def evaluate(base,lib,signature,seed,variant,args):
    name=f'ledger-{seed}-{variant}'
    src=json.loads((base/(name+'.json')).read_text())
    assert src['matched'] and src['variant']==variant
    f=read(base/(name+'.npz'))
    highest=int(f['onice'].argmax())
    assert src['highest']==highest
    original=metrics(f,f)
    assert src['worst_load']==original['peak_thick_node']
    report=dict(seed=seed,variant=variant,source_sha256=src['state_sha256'],
       cpp_sha256=signature,initial=original,results=[])
    target=base/f'response-{seed}-{variant}-{args.label}.json'
    if target.exists():
        raise FileExistsError(target)
    for mode in args.regimes:
        if mode=='frozen':
            # Intentionally suppress only basal sliding. Deformation remains.
            base_gs=f['Gs']
            f['Gs']=0.
        cfg=dict(feedback=mode!='passive',thermal=mode!='mechanical',
             attenuation=0. if mode=='unshielded' else .066,
             dissipation=0. if mode=='static' else 1.)
        for years in args.years:
            prior=None
            for steps in ([1] if years==0. else args.steps):
                first=None
                for rev in ([False,True] if args.reverse else [False]):
                    a,ledger,rec=run(lib,f,years,steps,reverse=rev,**cfg)
                    result=metrics(f,a)
                    idx=sorted({highest,original['peak_thick_node'],result['peak_node'],result['peak_thick_node']})
                    rec.update(mode=mode,summary=result,
                         nodes=[entry(f,a,ledger,i) for i in idx])
                    if rev:
                        rec['reverse_order_delta']=compare(f,first,a)
                    else:
                        if prior is not None:
                            rec['time_refinement_delta']=compare(f,prior,a)
                        first=prior=a
                    print(seed,variant,mode,years,steps,rev,'peak',round(result['peak_surface_m'],3),
                        'load',round(result['peak_thick_ratio'],3),'deposited',round(rec['end']['ground'],1),
                        'work error',format(rec['checks']['energy_error'],'.3g'),
                        'CPU',round(rec['cpu_s'],3),flush=True)
                    report['results'].append(rec)
                    report['max_rss_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
                    target.write_text(json.dumps(report,allow_nan=False)+'\n')
        if mode=='frozen':
            f['Gs']=base_gs
    report['complete']=True
    target.write_text(json.dumps(report,allow_nan=False)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('--seed',type=int,default=321492)
    p.add_argument('--variants',choices=['stock','moving'],nargs='+',default=['moving'])
    p.add_argument('--regimes',choices=['coupled','mechanical','passive','static','frozen','unshielded'],
            nargs='+',default=['coupled','passive'])
    p.add_argument('--years',type=float,nargs='+',default=[0.,1.])
    p.add_argument('--steps',type=int,nargs='+',default=[4,16,64])
    p.add_argument('--reverse',action='store_true')
    p.add_argument('--label',default='short')
    args=p.parse_args()
    assert args.build.replace('-','').isalnum() and args.label.isalnum()
    assert args.steps==sorted(set(args.steps)) and min(args.steps)>0 and min(args.years)>=0.
    base=LAB/args.build
    lib,signature=compile_model(base)
    for variant in args.variants:
        evaluate(base,lib,signature,args.seed,variant,args)
