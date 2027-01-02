"""Short stock and instrumented controls. No full history or reference writes."""
import argparse
from functools import lru_cache
import gc
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import tempfile
import time

from stage_till import ROOT,LAB,HERE

if not __debug__:
    raise RuntimeError('Run checks without Python optimization')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ.pop('LANDSO',None)


def stamp(item):
    return hashlib.sha256(json.dumps(item,sort_keys=True).encode()).hexdigest()


def mesh(n,seed):
    from scipy.spatial import Delaunay
    r=np.random.default_rng(seed)
    axis=np.linspace(0.,form.W,n+1)
    xy=np.stack(np.meshgrid(axis,axis),-1).reshape((-1,2))
    interior=((xy>0.)&(xy<form.W)).all(1)
    xy[interior]+=r.uniform(-.32,.32,(int(interior.sum()),2))*form.W/n
    tri=Delaunay(xy).simplices.copy()
    pts=xy[tri]
    a,b=pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]
    area=(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
    assert np.all(area>0.)
    m=form.Mesh.__new__(form.Mesh)
    m.N=len(xy)
    m.xy=xy
    m.tri=tri
    m.area=np.bincount(tri.ravel(),np.repeat(area/3.,3))
    return m


def remap():
    from conservative import transfer
    old=mesh(27,18)
    new=mesh(40,19)
    water=np.zeros(old.N)
    water[::9]=.25
    rng=np.random.default_rng(27190)
    fields=dict(inside=water,onice=rng.gamma(2.,.1,old.N),ice_landing=rng.gamma(2.,.25,old.N))
    original={k:float(old.area@v) for k,v in fields.items()}
    checked=[]
    for src,dest in ((old,new),(new,old)):
        fields=transfer(dest,src,fields)
        for key,v in fields.items():
            delta=float(dest.area@v)-original[key]
            assert abs(delta)<=max(.001,2.e-10*original[key])
            assert np.all(v>=0.) and np.isfinite(v).all()
            checked.append(dict(nodes=dest.N,field=key,original_m3=original[key],
                                delta_m3=delta,relative=delta/original[key],minimum_m=float(v.min())))
    return checked


def replay(module,source,root,dt):
    t=time.process_time()
    obj=module.Island.load(source,root)
    obj.advance(dt)
    signature=R.signature(obj)
    signature['icebook']=hashlib.sha256(np.asarray(getattr(obj,'icebook',[])).tobytes()).hexdigest()
    info=dict(fields=len(signature),signature=stamp(signature),max_H=float(obj.last['H'].max()),
              cpu_s=time.process_time()-t,engine_residual=obj.led[-1][6])
    if module is watched and obj._moments is not None:
        totals=obj._moments.mean(axis=0).sum(axis=(1,2))
        assert totals[0]>=0. and np.all(totals[4:]>=0.)
        dx=module.W/obj._moments.shape[-1]
        # From the unmodified glacier ledger, calving is cumulative over all
        # accepted substeps. Independently integrate its frame average.
        cv=totals[5]*obj._ice_years*dx*dx
        actual=obj.icebook[0]
        assert abs(cv-actual)<=1.e-8+1.e-10*actual
        info.update(mean_mobile_area_km2=totals[6]*dx*dx/1.e6,
                    calving_m3=actual,calving_residual_m3=cv-actual)
    if module is form:
        obj.shot()
        obj.save('step')
        with np.load(root/'step.npz') as saved:
            keys={'f_'+k for k in ('inside','onice','ice_landing','pend','bed','sed')}
            assert keys.issubset(set(saved.files))
        next_obj=module.Island.load(root/'step.npz',root/'reload')
        changed=[k for k,v in obj.f.items() if not np.array_equal(v,next_obj.f[k])]
        assert not changed
        info.update(cargo=obj._cargo,saved_fields=len(obj.f),changed_on_load=changed,
                    saved_volume_m3={k:float(obj.f[k]@obj.mesh.area) for k in ('inside','onice','ice_landing','pend')})
        if args.interface:
            # Native 120 m interface inputs only. No model state or run
            # directories are mutated by the separate mesh trial.
            assert obj.pitch==120.
            case=eng.parent/f'interface-{obj.seed}-{args.stage}-{dt:g}.npz'
            fields=dict(seed=obj.seed,pitch=obj.pitch,xy=obj.mesh.xy,tri=obj.mesh.tri,
                        area=obj.mesh.area,bed=obj.f['bed'],inside=obj.f['inside'],
                        onice=obj.f['onice'],ice_landing=obj.f['ice_landing'],H=obj.H)
            if not case.exists():
                np.savez(case,**fields)
            with np.load(case) as prior:
                assert set(prior)==set(fields)
                assert all(np.array_equal(prior[k],v) for k,v in fields.items())
            info.update(interface=case.name,interface_sha256=R.hashfile(case))
        next_obj.log.close()
        del next_obj
    obj.log.close()
    return signature,info


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build')
    ap.add_argument('release',type=Path)
    ap.add_argument('--stage',type=int,choices=[1,2,3],default=1)
    ap.add_argument('--years',type=float,default=500.)
    ap.add_argument('--seeds',type=int,nargs='+',default=[321492,281115])
    ap.add_argument('--interface',action='store_true')
    args=ap.parse_args()
    eng=LAB/args.build/'engine'
    os.environ['ICE_RECURRENCE_ENGINE']=str(eng)
    sys.path.insert(0,str(ROOT/'validation'))
    import recurrence as R
    import numpy as np
    import form,plain,watched,world
    world.Geology=lru_cache(maxsize=1)(world.Geology)
    assert R.ENGINE==eng
    assert (eng/'plain.py').read_bytes()==(ROOT/'engine/form.py').read_bytes()
    report=dict(remap=remap(),seeds={})
    for seed in args.seeds:
        world.Geology.cache_clear()
        ref=args.release/str(seed)/f'stage{args.stage}.npz'
        tag=R.hashfile(ref)
        records={}
        with tempfile.TemporaryDirectory(dir=LAB) as folder:
            for mod in (plain,watched,form):
                signature,records[mod.__name__]=replay(mod,ref,Path(folder)/mod.__name__,args.years)
                if mod is plain:
                    before=signature
                elif mod is watched:
                    assert signature==before, [k for k in signature if before.get(k)!=signature[k]]
                else:
                    for key in ('l_H','H','icebook'):
                        assert signature[key]==before[key]
                gc.collect()
                print(seed,mod.__name__,records[mod.__name__]['max_H'],
                      round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.,2),flush=True)
        assert R.hashfile(ref)==tag
        report['seeds'][seed]=dict(original_sha256=tag,stage=args.stage,
            years=args.years,unchanged=True,identical_observer=True,runs=records)
    report['max_rss_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
    ids='-'.join(map(str,args.seeds))
    path=eng.parent/f'storage-{args.stage}-{args.years:g}-{ids}.json'
    path.write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
