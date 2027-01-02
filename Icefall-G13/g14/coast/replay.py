"""Run a matched marine sediment intervention on each fixed development seed.

Run from Icefall-G13 after a standard G13 history:
  python g14/coast/replay.py release/281115 runs/coast/281115
Only supply a directory containing the trusted local G13 stage5 and stage6.
The intervention starts after the common 6800 BP state on the 20 m mesh.
"""
from pathlib import Path
import os, sys, copy, tempfile, time, hashlib, json, argparse, subprocess, shutil, gc
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[k]='1'
import numpy as np
from ledger import v, array, ct, build, measure, ENGINE, ROOT


def isolated_engine(tmp):
    # Do not change any files in an existing run or build directory.
    src=tmp/'engine'
    shutil.copytree(ENGINE,src,ignore=shutil.ignore_patterns('*.so','__pycache__'))
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-shared','-fPIC',
                    str(src/'project.cpp'),'-o',str(src/'project.so')],check=True)
    sys.path.insert(0,str(ROOT))
    from validation.drift.bench import build as drift
    form=drift(tmp)
    # Only conservative.transfer uses the adjacent project.so path.
    sys.path.insert(0,str(src))
    import conservative
    if Path(conservative.__file__).parent!=src:
        raise ValueError('wrong remapper')
    form.lib.drift=form.lib.trial
    return form


def routed(lib,mesh,sea,bed,ice):
    n=mesh.N
    ocean=np.empty(n,'u1')
    w,ln=np.empty(n),np.empty(n)
    rec,order=np.empty(n,'i4'),np.empty(n,'i4')
    cnt=lib.route(n,v(mesh.p),v(mesh.nb),v(mesh.L),v(bed),v(ice),v(mesh.rim),
                  ct.c_double(sea),v(ocean),v(w),v(rec),v(ln),v(order))
    if cnt!=n:raise ArithmeticError('unrouted mesh')
    return ocean.astype(bool),w


def snapshot(obj,lib):
    b=obj.f['bed']
    ice=np.where(obj.last['H']>5,obj.last['H'],0.)
    ocean,water=routed(lib,obj.mesh,0.,b,ice)
    return {k:obj.f[k].copy() for k in ['bed','sed','cum','wear','marine']} | dict(
            ocean=ocean,dry=(~ocean)&(b>0.)&(ice==0.)&(water-b<.05))


class Boundary:
    def __init__(self,obj,solver,tracer,offshore):
        self.solver=solver
        self.tracer=tracer
        self.obj=obj
        self.divert=offshore
        self.before=None
        self.rows=[]
        self.sums={k:np.zeros(obj.mesh.N) for k in ('coarse','fine','shore','isolated','river_isolated',
                                                     'fluvial_cross','fluvial_delivery')}
    def __getattr__(self,n):
        return getattr(self.solver,n)
    def coast13(self,*args):
        if self.before is not None:raise RuntimeError('duplicate coastal input')
        self.before=array(args[13],args[0]).copy()
        return self.solver.coast13(*args)

    def mouths13(self,*args):
        n=args[0]
        tag=self.before
        self.before=None
        total=array(args[13],n)
        coarse=args[14].value
        sea=args[15].value
        if sea!=0 or tag is None or np.any(total<tag) or np.any(tag<0):
            raise ValueError('unregistered coast or source')
        book=array(args[18],8)
        bed=array(args[16],n)
        sed=array(args[17],n)
        a=self.obj.mesh.area
        supplied=float(tag.sum())
        wave=float((total-tag).sum())
        row=dict(fluvial_input=supplied,shore_input=wave)
        if self.divert:
            # Remove only what came into this interface before wave retreat.
            kept=total-tag
            self.solver.mouths13(*args[:13],v(kept),*args[14:])
            book[0]+=supplied
            book[3]+=supplied
            book[5]+=supplied*coarse
            book[6]+=supplied*(1.-coarse)
            book[7]=book[3]-book[1]-book[2]-book[0]
            row.update(offshore_diversion=supplied,settled=float(book[1]+book[2]),export=float(book[0]))
        else:
            sea_before,_=routed(self.solver,self.obj.mesh,sea,bed,array(args[9],n))
            prior=bed.copy()
            alt,stock,account,out,res=measure(self.tracer,args,tag)
            self.solver.mouths13(*args)
            delta=[float(np.max(np.abs(u-t))) for u,t in [(bed,alt),(sed,stock),(book,account)]]
            if (max(delta[:2])>1e-9 or delta[2]>max(1.e-7,1.e-10*book[3])):
                raise ArithmeticError(('shadow divergence',delta))
            # Distinguish direct open-water deposition from isolated placements.
            direct=out[:,0]+out[:,1]
            gain=(bed-prior)*a
            coast=gain-direct
            if coast.min()<-1e-7 or (out[:,4]>out[:,5]+1.e-7).any():
                raise ArithmeticError('invalid source separation')
            emerged=sea_before&(prior<sea)&(bed>=sea)&(out[:,5]==0.)
            necessary=emerged&(bed-direct/a<sea)
            for key,data in dict(coarse=out[:,0],fine=out[:,1],shore=coast,isolated=out[:,5],
                                 river_isolated=out[:,4],fluvial_cross=necessary,fluvial_delivery=tag).items():
                self.sums[key]+=data
            row.update(fluvial_sand=float(out[:,0].sum()),fluvial_fines=float(out[:,1].sum()),
                fluvial_export=float(out[:,2:4].sum()),fluvial_isolated=float(out[:,4].sum()),
                shore_settled=float(coast.sum()),all_isolated=float(out[:,5].sum()),
                export=float(book[0]),settled=float(book[1]+book[2]),
                emerged_m2=float(a[emerged].sum()),necessary_increment_m2=float(a[necessary].sum()),
                max_source_class_error_m3=float(max(map(abs,res))),shadow_max_error=delta)
        if abs(book[7])>max(1e-7,book[3]*1.e-10):
            raise ArithmeticError(('coastal budget',book))
        row.update(marine_residual_m3=float(book[7]))
        self.rows.append(row)


def clone(obj):
    # The mesh and its cached interpolation weights are fixed after the remesh.
    other=copy.copy(obj)
    for key in vars(obj):
        if key in ('mesh','g','geo','log','snap','out','last'):continue
        setattr(other,key,copy.deepcopy(getattr(obj,key)))
    other.last={}
    other.snap={}
    return other


def sediment_changes(start,control,diverted,obs,mesh):
    area=mesh.area
    A=lambda x:float(area[x].sum()/1.e6)
    from_water=start['ocean']&(start['bed']<0)
    won=from_water&control['dry']
    opposite=from_water&diverted['dry']
    sensitive=won&~opposite
    z=control['bed']-start['bed']
    dz=control['cum']-start['cum']
    cover=control['sed']-start['sed']
    active=(obs['fine']+obs['coarse']-obs['river_isolated'])>0
    def stats(x):
        def vol(h):return float(area[x]@h[x])
        return dict(km2=A(x),cells=int(x.sum()),directly_received_km2=A(x&active),
                    fluvial_crossed_zero_here_km2=A(x&(obs['fluvial_cross']>0)),
                    gross_fluvial_delivery_m3=float((obs['fine']+obs['coarse']-obs['river_isolated'])[x].sum()),
                    gross_coast_delivery_m3=float((obs['shore']-obs['isolated']+obs['river_isolated'])[x].sum()),
                    gross_isolated_m3=float(obs['isolated'][x].sum()),bed_gain_m3=vol(z),uplift_m3=vol(dz),
                    cover_change_m3=vol(cover),other_rock_change_m3=vol(z-dz-cover),
                    extra_elevation_volume_vs_offshore_m3=vol(control['bed']-diverted['bed']))
    return dict(former_seabed_now_dry=stats(won),former_seabed_dry_if_diverted=stats(opposite),
                sensitive_land=stats(sensitive),dry_in_both=stats(won&opposite),
                dry_only_if_diverted=stats(opposite&~won),
                now_submerged_connected=stats(from_water&control['ocean']))


def main(data,out):
    if (out/'summary.json').exists():
        raise ValueError('choose a fresh output folder')
    out.mkdir(parents=True,exist_ok=True)
    def emit(*parts):
        print(time.strftime('%H:%M:%SZ',time.gmtime()),*parts,flush=True)
    clock=time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        form=isolated_engine(tmp)
        base=form.lib
        tracer=build(tmp)
        s=form.Island.load(data/'stage5.npz',out)
        if s.t!=-22000. or s.pitch!=30.:raise ValueError('incorrect starting state')
        emit(s.seed,'remesh to 20 m and replay to 6800 BP')
        s.run([(20.,-16000.,500.),(20.,-6800.,400.)])
        if s.t!=-6800.:raise ValueError(s.t)
        m=s.mesh
        start=snapshot(s,base)
        alt=clone(s)
        emit(s.seed,'starting paired trials at 6800 BP')
        summary=dict(seed=int(s.seed),nodes=m.N,fork_BP=6800,steps=17)
        products={}
        for label,obj,divert in [('reference',s,False),('offshore',alt,True)]:
            obs=Boundary(obj,base,tracer,divert)
            form.lib=obs
            for step in range(17):
                row=obj.advance(400.)
                if len(obs.rows)!=step+1:raise ArithmeticError('missing observation')
                obs.rows[-1].update(year=obj.t,total_rock_residual_m3=row[5],normalized_rock_residual=row[6])
                emit(s.seed,label,obj.t,round(obs.rows[-1]['fluvial_input']),round(row[6],10))
            if obj.t!=0:raise ValueError(obj.t)
            form.lib=base
            products[label]=snapshot(obj,base)
            summary[label]=obs.rows
            if not divert:
                s.hydro()
                with np.load(data/'stage6.npz',allow_pickle=False) as f:
                    fields={'xy':m.xy,'area':m.area,'H':s.H}
                    fields.update({'f_'+k:h for k,h in s.f.items()})
                    fields.update({'l_'+k:h for k,h in s.last.items() if isinstance(h,np.ndarray)})
                    errors={}
                    for key,h in fields.items():
                        z=f[key]
                        if not np.array_equal(h,z):
                            errors[key]=float(np.max(abs(h.astype(float)-z)))
                    summary['replay']=dict(fields_checked=len(fields),max_error_by_changed_field=errors)
                    emit('archive comparison',summary['replay'])
                tags=obs.sums
                np.savez_compressed(out/'sources.npz',**tags)
            (out/(label+'.json')).write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
            np.savez_compressed(out/(label+'.npz'),**products[label])
        summary.update(sediment_changes(start,products['reference'],products['offshore'],tags,m))
        np.savez_compressed(out/'initial.npz',**start,xy=m.xy,area=m.area)
        summary['wall_s']=time.monotonic()-clock
        (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
        emit('complete',s.seed,summary['wall_s'])

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('data',type=Path)
    ap.add_argument('out',type=Path)
    options=ap.parse_args()
    main(options.data,options.out)
