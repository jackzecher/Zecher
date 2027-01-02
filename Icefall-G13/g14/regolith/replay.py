"""R1. Memory-bounded reproduction of the last standard formation stage."""
import os
import resource

# Strict byte ceiling. Enforce even in C++ kernels. Do not dump a core on
# an unsupported host. Use glibc's single arena for this one-worker analysis.
resource.setrlimit(resource.RLIMIT_AS, (1040000000,1040000000))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
for env in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS',
            'OMP_NUM_THREADS','OMP_THREAD_LIMIT','NUMBA_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[env]='1'
os.environ.pop('LANDSO',None)

import argparse
import ctypes
import gc
import json
from pathlib import Path
import sys
import time

import numpy as np

from audit import Trace, cohort, content, sha, used


def tidy():
    gc.collect()
    libc = ctypes.CDLL(None)
    if hasattr(libc,'malloc_trim'):
        libc.malloc_trim(0)


def mesh(form, z):
    m = form.Mesh.__new__(form.Mesh)
    m.maps = {}
    m.xy, m.tri, m.area = z['xy'], z['tri'], z['area']
    m.N = len(m.xy)
    return m


def project(form, seed, folder, path):
    """Remap from the last saved 30 m state to the released 20 m geometry."""
    from conservative import transfer
    with np.load(folder/'stage5.npz',allow_pickle=False) as z:
        o = mesh(form,z)
        fields = {k:z['f_'+k] for k in (
            'bed','sed','cum','notch','gw','iceprev','rot','pend','onice','bank')}
        assert int(z['seed'])==seed and z['level']==1. and z['t']==-22000.
        t,H,idx = float(z['t']), z['H'], int(z['step'])
    with np.load(folder/'stage6.npz',allow_pickle=False) as z:
        n = mesh(form,z)
        assert int(z['seed'])==seed and z['level']==1. and z['t']==0.
        ledger = z['led'][idx:]
    assert len(ledger)==52 and (ledger[:12,2]==500.).all() and (ledger[12:,2]==400.).all()
    print(seed,'before transfer',used(),flush=True)
    tidy()
    new = transfer(n, o, fields)
    del o, fields
    tidy()
    np.maximum(new['sed'],0.,out=new['sed'])
    out = path/'transfer.npz'
    tmp = path/'transfer.part.npz'
    np.savez_compressed(tmp,stage5=sha(folder/'stage5.npz'),stage6=sha(folder/'stage6.npz'),**new)
    tmp.replace(out)
    print(seed,'transferred',used(),flush=True)


def setup(form, seed, folder, path):
    with np.load(path/'transfer.npz') as z:
        assert str(z['stage5']) == sha(folder/'stage5.npz')
        assert str(z['stage6']) == sha(folder/'stage6.npz')
        new = {k:z[k] for k in z.files if k not in ('stage5','stage6')}
    with np.load(folder/'stage5.npz') as z:
        t,H,idx = float(z['t']), z['H'], int(z['step'])
    with np.load(folder/'stage6.npz') as z:
        n = mesh(form,z)
        ledger = z['led'][idx:]
    print(seed,'before geology',used(),flush=True)
    obj = form.Island(seed,path,log=False)
    geo = obj.geo
    g = geo.at(n.xy)
    # No subsequent remesh or initial construction. Retain only the live
    # projections. Inactive faults never contribute after this checkpoint.
    live = [i for i,f in enumerate(geo.faults) if f['t1']>t and f['t0']<0.]
    geo.faults = [dict(t0=geo.faults[i]['t0'],t1=geo.faults[i]['t1'],
                       wane=geo.faults[i]['wane']) for i in live]
    g['fu'] = [g['fu'][i] for i in live]
    azimuth = g.pop('azimuth')
    g['_cos'] = np.cos(azimuth)/g['dip']
    g['_sin'] = np.sin(azimuth)/g.pop('dip')
    del azimuth
    for key in ('mass','rms'):
        del g[key]  # layers replaces these at the start of each rock() call
    g['z0'] = n.area # rate() reads length only after initialization
    for key in list(vars(geo)):
        if key not in ('faults','strike','sub','mass','rms'):
            delattr(geo,key)
    tidy()
    print(seed,'geology projected',used(),flush=True)
    with np.load(folder/'stage6.npz',allow_pickle=False) as z:
        for key in ('p','nb','L','fw','rim'):
            setattr(n,key,z[key])
    # These passive outputs do not enter any physical decision or ledger.
    # Within individual kernels each pointer still has a distinct backing
    # allocation. Subsequent calls may recycle that storage for other outputs.
    for keys in (('drought','overbank','chute','slip','slid','wear','wtdepth'),
                 ('floodage','scar','peakice'), ('floodfreq',)):
        storage = np.zeros(n.N)
        for key in keys:
            new[key] = storage
    obj.t, obj.step, obj.H, obj.mesh, obj.g = t,idx,H,n,g
    obj.pitch, obj.rainN, obj.f, obj.esea = 20.,None,new,1.e9
    tidy()
    print(seed,'restart ready',used(),flush=True)
    return obj,ledger


def save(path,book):
    file = path/'replay.json'
    tmp = file.with_suffix('.part')
    tmp.write_text(json.dumps(book,allow_nan=False,indent=1)+'\n')
    tmp.replace(file)


def replay(release, succession, work, seed, transfer):
    wall,cpu = time.monotonic(),time.process_time()
    folder = release/str(seed)
    build = work/'build'
    code = json.loads((build/'code.json').read_text())
    for name,digest in code.items():
        if sha(build/'engine'/name)!=digest:
            raise ValueError('stale code '+name)
    path = work/str(seed)
    path.mkdir(parents=True, exist_ok=True)
    if (path/'replay.json').exists():
        raise ValueError('existing record')
    if transfer:
        sys.path.insert(0,str(build.resolve()/'engine'))
        import form
        project(form,seed,folder,path)
        return
    ids,groups,book = cohort(release,succession,seed)
    print(seed,'cohorts',book['counts'],used(),flush=True)
    sys.path.insert(0,str(build.resolve()/'engine'))
    import form
    obj,ledger = setup(form,seed,folder,path)
    obj.audit = Trace(path,ids,groups)
    book.update(seed=seed,code=code,stage5_sha256=sha(folder/'stage5.npz'),advances=[],
                source_sha256={f.name:sha(f) for f in Path(__file__).parent.glob('*.py')
                               if f.stem in ('prepare','replay','audit')})
    print(seed,'loaded',time.monotonic()-wall,flush=True)
    for index,row in enumerate(ledger):
        while int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])<1700000:
            time.sleep(30)
        tidy()  # clear cycles retaining ctypes pointer owners after each advance
        start = time.monotonic()
        result = np.asarray(obj.advance(row[2]))
        if not np.isfinite(result).all() or obj.f['sed'].min()<0.:
            raise ArithmeticError('bad step')
        changed = np.flatnonzero(result!=row)
        delta = float(abs(result-row).max())
        book['advances'].append(dict(time=int(obj.t),unequal=changed.tolist(),
            max_abs_difference=delta,solid_error_m3=float(result[5]),solid_relative=float(result[6]),
            elapsed_s=round(time.monotonic()-start,3)))
        print(seed, index+1, int(obj.t),'ledger',changed.tolist(),delta,
              'elapsed',round(time.monotonic()-wall,2),used(),flush=True)
        if index==1:
            (path/'transfer.npz').unlink()  # private remap consumed
        if index==0 and len(changed):
            print('first differing entries',np.c_[changed,result[changed],row[changed]],flush=True)
    obj.audit.unpack(obj)
    book['trace'] = obj.audit.save()
    obj.f['wtdepth'] = np.zeros(obj.mesh.N)
    obj.hydro()
    fields = {**{'f_'+k:obj.f[k] for k in ('bed','sed','cum','gw','iceprev','onice',
                 'pend','bank','rot','notch','dune','plant','wtdepth','drought')},
              **{'l_'+k:obj.last[k] for k in ('mode','Q','Qfast','rec','ord','w','run','H','ocean')},
              'R':obj.R,'H':obj.H}
    check = {}
    with np.load(folder/'stage6.npz',allow_pickle=False) as ref:
        for key,a in fields.items():
            b = ref[key]
            same = (a.shape==b.shape and a.dtype==b.dtype and content(a)==content(b))
            check[key] = dict(equal=same, unequal=int((a!=b).sum()), sha256=content(a))
            if not same:
                check[key]['max_abs_difference'] = float(np.max(abs(a.astype(float)-b.astype(float))))
    book.update(equal=all(row['equal'] for row in check.values()),comparison=check,peak=used(),
                wall_s=time.monotonic()-wall,cpu_s=time.process_time()-cpu)
    save(path,book)
    print(seed,'final',book['equal'],[k for k,v in check.items() if not v['equal']],
          used(),round(book['wall_s'],1),flush=True)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('release','succession','work'):
        p.add_argument(name,type=Path)
    p.add_argument('--transfer',action='store_true')
    p.add_argument('seed',type=int,choices=(281115,321492))
    replay(**vars(p.parse_args()))
