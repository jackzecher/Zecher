"""I1. One deterministic history per seed. Survey each stage and save restart caches."""
from pathlib import Path
import os, sys, argparse, time, hashlib, json, ctypes, subprocess, platform
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
import scipy

HERE=Path(__file__).resolve().parent
SEEDS=(281115,321492)
EDGE=-2700000.
EXTRAS=('rainN','expo','T','esea','diffusion','drifted','till','slipped','blown','gale','wind')
OLD=('ocean','mode','rec','w','Q','run','len','ord')

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def engine(work):
    root=work/'build'
    sys.path[:0]=[str(root/'engine'),str(root)]
    import form, run
    if form.MESH!=0 or 'LANDSO' in os.environ or 'ICE_DRIFT_MODE' in os.environ:
        raise ValueError('use the default mesh, drift and engine')
    if Path(form.__file__).resolve()!=root/'engine/form.py':
        raise RuntimeError('isolated build required')
    col=work/'c7/column0.so'
    form.lib.fluvial13=ctypes.CDLL(str(col)).fluvial13
    class History(form.Island):
        def advance(self,dt,ice=True):
            sea=form.world.sealevel
            boundary=self.t+dt==EDGE
            if boundary:
                # Ice and all marine work share the sea level of the interval.
                # The instantaneous survey and next step use the true end level.
                form.world.sealevel=lambda t:sea(np.nextafter(EDGE,-np.inf) if t==EDGE else t)
            try:
                row=super().advance(dt,ice)
            finally:
                form.world.sealevel=sea
            if not np.isfinite(row).all() or not np.isfinite(self.f['bed']).all():
                raise FloatingPointError(self.t)
            return row

        def checkpoint(self,n):
            stem=f'stage{n}'
            # Preserve the actual transport links. hydro() changes the closing survey.
            np.savez(self.out/(stem+'-restart.npz'),
                     **{k:getattr(self,k) for k in EXTRAS if hasattr(self,k)},
                     **{'old_'+k:self.last[k] for k in OLD})
            self.save(stem)
            # Store the post-survey sea explicitly. self.last['sea'] is inherited
            # from the final physical step which need not have the same boundary.
            return {'step':self.step,'time':self.t,'nodes':self.mesh.N,'pitch':self.pitch,
                    'survey_sea':form.world.sealevel(self.t),'step_sea':self.led[-1][1],
                    'bed_sha256':hashlib.sha256(self.f['bed'].tobytes()).hexdigest(),
                    'files':{p.name:sha(p) for p in sorted(self.out.glob(stem+'*.npz'))}}

        @classmethod
        def restart(cls,folder,n,out):
            stem=f'stage{n}'
            meta=json.loads((folder/(stem+'.json')).read_text())
            for path,digest in meta['files'].items():
                if sha(folder/path)!=digest:raise ValueError('changed input '+path)
            obj=cls.load(folder/(stem+'.npz'),out)
            with np.load(folder/(stem+'-restart.npz'),allow_pickle=False) as z:
                for k in EXTRAS:
                    if k in z:
                        a=z[k]
                        if k in ('T','wind'):a=list(a)
                        elif k=='diffusion':a=a.tolist()
                        elif a.ndim==0:a=a.item()
                        setattr(obj,k,a)
            with np.load(folder/(stem+'-hist.npz'),allow_pickle=False) as z:
                obj.snap={int(t):(b,h,w,sea) for t,b,h,w,sea in
                          zip(*(z[k] for k in ('t','bed','ice','pond','sea')))}
            return obj

    return History,run.PLAN

def grow(work,seed,series,restart=None,through=6,*,model='I1',observer=None):
    work=work.resolve()
    cls,plan=engine(work)
    if seed not in SEEDS or not 1<=through<=len(plan):raise ValueError('development plan only')
    if not series.replace('-','').isalnum():raise ValueError('use a simple run name')
    out=work/series/str(seed)
    out.mkdir(parents=True,exist_ok=False)
    sources=[work/'build/run.py',work/'c7/column0.so',work/'c7/modified.cpp']
    sources+=sorted(work/'build/engine'/k for k in
                    ('form.py','land.so','project.so','world.py','conservative.py'))
    info=dict(seed=seed,series=series,model=model,restart=restart,plan=plan,through=through,
              python=sys.version,platform=platform.platform(),numpy=np.__version__,scipy=scipy.__version__,
              compiler=subprocess.getoutput('g++ --version').splitlines()[0],
              sources={str(x.relative_to(work)):sha(x) for x in sources},driver=sha(Path(__file__)))
    (out/'start.json').write_text(json.dumps(info,indent=2)+'\n')
    start=0
    if restart:
        series0,n=restart.split(':')
        start=int(n)
        if not 0<start<through or not series0.replace('-','').isalnum():raise ValueError(restart)
        source=work/series0/str(seed)
        previous=json.loads((source/'start.json').read_text())
        if previous['sources']!=info['sources']:raise ValueError('different engines')
        island=cls.restart(source,start,out)
    else:
        island=cls(seed,out)
    if observer is not None:observer(island)
    for n in range(start+1,through+1):
        t=time.monotonic()
        island.run(plan[n-1])
        meta=island.checkpoint(n)
        meta.update(stage=n,elapsed_s=time.monotonic()-t)
        (out/f'stage{n}.json').write_text(json.dumps(meta,indent=2,allow_nan=False)+'\n')
        print('SAVED',n,meta['step'],meta['bed_sha256'],round(meta['elapsed_s'],2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('series')
    p.add_argument('--restart',help='completed series:stage from the same build')
    p.add_argument('--through',type=int,default=6)
    grow(**vars(p.parse_args()))
