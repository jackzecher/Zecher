"""Replay the same ice and bed operators once, in alternative orders."""
import argparse
import ctypes as ct
from functools import lru_cache
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types
from stage_till import ROOT,LAB,HERE,once

if not __debug__:
    raise RuntimeError('Run with checks enabled')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ.pop('LANDSO',None)
import numpy as np
import replay
replay.np=np


def compile_mineral(eng):
    base=(ROOT/'engine/land.cpp').read_text()
    part=base[base.index('X D repose('):]
    part=part[:part.index('  return moved;')+len('  return moved;')]+'\n}\n'
    part=once(part,'X D repose(','''__attribute__((noinline)) static void account(
        I i,I j,D q,D before,D after,D dz,D dh,const D*support,D*ledger){
      D rock=q*(before-after-.5*(dz+dh));
      D load=q*(support[i]-support[j]);
      D* to=ledger+6*j;
      ledger[6*i+1]+=q;to[0]+=q;
      to[2]+=rock;to[3]+=load;
      to[4]+=max(0.,-rock-load);to[5]++;
}
X D audit_repose(''')
    part=once(part,'const D*root){','const D*root,const D*support,D*ledger){')
    part=once(part,'bed[i]-=v;sed[i]-=v;','D original=bed[i],target=bed[b];bed[i]-=v;sed[i]-=v;')
    part=once(part,'moved+=v*A[i];','''moved+=v*A[i];
      account(i,b,v*A[i],original,target,v,g,support,ledger);''')
    src=base[:base.index('#include "watershed.hpp"')]+part
    path=eng/'mineral.cpp'
    if path.exists():
        assert path.read_text()==src
    else:
        path.write_text(src)
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-march=native','-fno-math-errno',
                    '-fopenmp','-shared','-fPIC','mineral.cpp','-o','mineral.so'],cwd=eng,check=True)
    lib=ct.CDLL(str(eng/'mineral.so'))
    lib.audit_repose.restype=ct.c_double
    return lib,hashlib.sha256(src.encode()).hexdigest()


def digest(*fields):
    h=hashlib.sha256()
    for a in fields:
        h.update(a.tobytes())
    return h.hexdigest()


def overstep(z,i,M):
    ids=slice(M.p[i],M.p[i+1])
    return float(((z[i]-z[M.nb[ids]])/M.L[ids]).max())


def check_balance(s,u):
    err=abs(s-u)
    assert np.all(err<=1.e-8+1.e-10*np.maximum(abs(s),abs(u)))
    return float(np.max(err))


def mineral(island,lib,audit,H,root,sea):
    assert not hasattr(island,'_mineral')
    M,f=island.mesh,island.f
    A=M.area
    support=np.ascontiguousarray(.34*H+f['onice']+f.get('inside',0.))
    mobile=H+f['onice']+f.get('inside',0.)
    a=f['bed'].copy()
    b=f['sed'].copy()
    copy_a,copy_b=a.copy(),b.copy()
    log=np.zeros((M.N,6))
    p=lambda x:x.ctypes.data_as(ct.c_void_p)
    given=(M.N,p(M.p),p(M.nb),p(M.L),p(M.area),ct.c_double(sea),ct.c_double(.68),ct.c_double(.12),60)
    demand=audit.audit_repose(*given,p(copy_a),p(copy_b),p(root),p(support),p(log))
    lib.repose(*given,p(f['bed']),p(f['sed']),p(root))
    if not (np.array_equal(copy_a,f['bed']) and np.array_equal(copy_b,f['sed'])):
        raise ArithmeticError(('instrumented operator changed state',
            float(abs(copy_a-f['bed']).max()),float(abs(copy_b-f['sed']).max())))
    delta=copy_a-a
    arrivals,departure,rock,load,debt,n=log.T
    peak=check_balance(A*b+arrivals,A*copy_b+departure)
    check_balance(arrivals.sum(),demand)
    check_balance(departure.sum(),demand)
    rock_changes=A@(-.5*delta*(a+copy_a))
    load_changes=A@(-delta*support)
    # Domain energy balance. Reference scales include initial absolute
    # potential and gross traffic because the net load can be small.
    for observed,want,reference in (
            (rock.sum(),rock_changes,float(A@(a*a))),
            (load.sum(),load_changes,float(A@abs(support*a)))):
        assert abs(observed-want)<=1.e-5+1.e-10*reference
    selected=sorted(set(island._selection+[int(debt.argmax()),int((delta*support).argmax())]))
    start=a+mobile
    end=copy_a+mobile
    sample=[]
    for i in selected:
        sample.append(dict(node=int(i),area_m2=A[i],H_m=H[i],onice_m=f['onice'][i],
            bed_before_m=a[i],bed_after_m=copy_a[i],incoming_m3=arrivals[i],outgoing_m3=departure[i],
            sed_before_m=b[i],sed_after_m=copy_b[i],drop_before=overstep(start,i,M),
            drop_after=overstep(end,i,M),unfunded_m4=debt[i],
            rock_loss_m4=rock[i],support_loss_m4=load[i]))
    island._mineral=dict(shadow=True,root_hash=digest(root),before_hash=digest(a,b),
        after_hash=digest(copy_a,copy_b),moved_m3=demand,peak_local_error_m3=peak,
        rock_loss_m4=rock.sum(),supported_loss_m4=load.sum(),
        work_error_m4=float(rock.sum()+load.sum()-rock_changes-load_changes),
        fraction_receivers_gain=float(np.count_nonzero(debt)/max(1,np.count_nonzero(n))),
        receivers_gain=int(np.count_nonzero(debt)),unfunded_m4=debt.sum(),
        changed_covered_km2=float(A[(H>5.)&(delta!=0.)].sum()*.000001),
        max_under_ice_gain_m=float((delta*(H>5.)).max()),
        under_ice_arrivals_m3=float(arrivals[H>5.].sum()),nodes=sample)


def module(base,phase,audit):
    """Use a throwaway class. The source and libraries on disk are untouched."""
    s=Path(base.__file__).read_text()
    pre="        if ice and s.ice(dt,cold,sea):"
    post="        if H is None:H=np.zeros(N)"
    late="        if both: mv=lib.repose(N,v(M.p),v(M.nb),v(M.L),v(A),d(sea),d(.68),d(.12),60,v(f['bed']),v(f['sed']),v(q['root']*veg*(~iced)))"
    settle='        stores.finish(s,lib,H,iced)'
    veg=[line for line in s.splitlines() if 'dT=-' in line and '; veg=' in line]
    low=[line.split('; hold=')[0] for line in s.splitlines() if line.startswith('        low=') and 'veg=np.maximum' in line]
    assert len(veg)==len(low)==1
    prepare='\n'.join(veg+low)+"""
        fixed_H=f['iceprev'].copy()
        fixed_root=q['root']*veg*(fixed_H<=5.)
        s._start_hash=digest(f['bed'],f['sed'],fixed_H,fixed_root)
"""
    at_ice='        mineral(s,lib,audit,fixed_H,fixed_root,sea)'
    at_end="        mineral(s,lib,audit,H,q['root']*veg*(~iced),sea)"
    if phase=='first':
        prepare+=at_ice+'\n'
    s=once(s,pre,prepare+pre)
    after=post+"""
        s._ice_hash=digest(H)
        s._ice_bed_hash=digest(f['bed'],f['sed'])"""
    if phase=='immediate':
        # The identical mineral update is paired with the new physical
        # overburden only in its work receipt. The root array remains frozen.
        after+='\n'+at_ice.replace('fixed_H','H')
    s=once(s,post,after)
    s=once(s,late,at_end if phase=='late' else '        assert both and hasattr(s,"_mineral")')
    if phase=='swap':
        s=once(s,settle,at_end+'\n'+settle)
    clone=types.ModuleType('operator_test')
    clone.__file__=base.__file__
    clone.audit=audit
    clone.digest=digest
    clone.mineral=mineral
    exec(compile(s,clone.__file__,'exec'),clone.__dict__)
    return clone,hashlib.sha256(s.encode()).hexdigest()


def compare(a,b,A):
    common=(a['wet']==0)&(b['wet']==0)
    out={}
    for k in ('bed','surface','H','onice','Q'):
        delta=abs(a[k]-b[k])
        sel=delta[common]
        out[k]=dict(area_mean=float(A[common]@sel/A[common].sum()),p95=float(np.percentile(sel,95.)),
                p99=float(np.percentile(sel,99.)),peak=float(sel.max()),peak_node=int(np.argmax(delta*common)))
    return out


def execute(base,seed,variant,phase,temp,audit,ref,raw,active):
    lib=plain if variant=='stock' else form
    test,code=module(lib,phase,audit)
    start=time.process_time()
    I=test.Island.load(active,temp)
    I.par=dict(I.par,**raw['config'])
    A=I.mesh.area
    I._selection=[int(x['node']) for x in ref['selected']]
    old={k:I.f[k].copy() for k in replay.TRACK if k in I.f}
    I.advance(500.)
    ledger=replay.check_step(world,I,old,A,500.,int(ref['worst_load']))
    del old
    I.hydro()
    state=replay.checksum(R.signature(I))
    if phase=='late':
        assert ref['state_sha256']==state
    I.log.close()
    H=I.last['H']
    f=I.f
    mantle=f['onice']
    load=np.divide(mantle,.34*H,out=np.zeros_like(A),where=H>5.)
    support=f['bed']+mantle+H+f.get('inside',0.)
    keys=sorted(set(I._selection+[int(load.argmax()),int(mantle.argmax())]))
    selected=[dict(node=i,bed_m=f['bed'][i],H_m=H[i],onice_m=mantle[i],
                stress_ratio=load[i],drop=overstep(support,i,I.mesh)) for i in keys]
    metrics=('solid_m3','relative','water_m3','water_relative','unaided_water_relative','orphaned_m3',
             'new_slides','largest_slide_m3','released_m3','glacial_cut_m3')
    result=dict(phase=phase,state_sha256=state,method_sha256=code,
          initial=I._start_hash,ice_hash=I._ice_hash,bed_at_ice=I._ice_bed_hash,
          mineral=I._mineral,volume_m3=float(A@mantle),peak_m=float(mantle.max()),
          pressure_ratio=float(load.max()),nodes=selected,cpu_s=time.process_time()-start,
          max_rss_MiB=replay.rss(),budget={k:ledger[k] for k in metrics})
    print(seed,variant,phase,'peak',round(float(mantle.max()),3),'load',round(float(load.max()),3),
          'bed debt m4',round(I._mineral['unfunded_m4'],1),'CPU',round(result['cpu_s'],2),flush=True)
    fields=dict(bed=f['bed'],surface=support,H=H,onice=mantle,Q=I.last['Q']/R.YEAR,wet=I.last['ocean'])
    return result,fields,A


def paired(rows):
    v=rows['first']['mineral']
    w=rows['immediate']['mineral']
    for k in ('before_hash','after_hash','root_hash','moved_m3','rock_loss_m4'):
        assert v[k]==w[k]
    assert len({r['initial'] for r in rows.values()})==1
    assert rows['first']['bed_at_ice']==v['after_hash']
    assert rows['immediate']['bed_at_ice']==v['before_hash']
    assert rows['immediate']['ice_hash']==rows['late']['ice_hash']
    if 'swap' in rows:
        assert rows['swap']['ice_hash']==rows['late']['ice_hash']


def run(base,seed,variant,release,audit,signature,label):
    fname=f'phase-{seed}-{variant}-{label}.json'
    path=base/fname
    if path.exists():
        raise FileExistsError(path)
    raw=json.loads((base/f'{seed}-5-500-{variant}-f50-d1-native-primary.json').read_text())
    ref=json.loads((base/f'ledger-{seed}-{variant}.json').read_text())
    active=release/str(seed)/'stage5.npz'
    original=R.hashfile(active)
    assert original==ref['original_sha256']==raw['source_sha256']
    results={}
    report=dict(seed=seed,variant=variant,reference=ref['state_sha256'],
                  audit_cpp_sha256=signature,rows=results)
    phases=['late','first','immediate']+(['swap'] if variant=='moving' else [])
    for phase in phases:
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            result,fields,A=execute(base,seed,variant,phase,Path(tmp),audit,ref,raw,active)
        if phase=='late':
            original_fields=fields
        else:
            result['vs_late']=compare(original_fields,fields,A)
        if phase=='first':
            first=fields
        if phase=='immediate':
            result['vs_first']=compare(first,fields,A)
        results[phase]=result
        path.write_text(json.dumps(report,allow_nan=False)+'\n')
        del fields
        gc.collect()
    paired(results)
    assert original==R.hashfile(active)
    report['complete']=True
    path.write_text(json.dumps(report,allow_nan=False)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('release',type=Path)
    p.add_argument('--seed',type=int,default=321492)
    p.add_argument('--variants',nargs='+',choices=('stock','moving'),default=['moving','stock'])
    p.add_argument('--label',default='primary')
    opt=p.parse_args()
    assert opt.build.replace('-','').isalnum() and opt.label.isalnum()
    base=LAB/opt.build
    eng=base/'engine'
    assert eng.absolute()==eng.resolve() and eng.is_dir()
    os.environ['ICE_RECURRENCE_ENGINE']=str(eng)
    sys.path.insert(0,str(ROOT/'validation'))
    import recurrence as R
    import form,plain,world
    assert R.ENGINE==eng and R.form==form
    audit,sig=compile_mineral(eng)
    world.Geology=lru_cache(maxsize=1)(world.Geology)
    for v in opt.variants:
        run(base,opt.seed,v,opt.release,audit,sig,opt.label)
        gc.collect()
