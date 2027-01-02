"""Single-thread first divergence test. Run in fresh processes and directories."""
from pathlib import Path
import argparse,hashlib,json,os,platform,subprocess,sys
def sha(data):return hashlib.sha256(data).hexdigest()[:16]
def main(build,out,seed,steps,portable,dispatch,keep):
    if not 1<=steps<=332:raise ValueError('stage one')
    out.mkdir(parents=True,exist_ok=False)
    os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',
                      NUMEXPR_NUM_THREADS='1',MESH='0',ICE_DRIFT_MODE='standard')
    if dispatch:
        # Use the common baseline in the two x86 environments.
        os.environ.update(OPENBLAS_CORETYPE='NEHALEM',NPY_DISABLE_CPU_FEATURES=
           'AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX2,FMA3,F16C,AVX')
    eng=build.resolve()/'engine'
    src=eng/'land.cpp'
    compiler=os.environ.get('CXX','g++')
    cmd=[compiler,'-std=c++17','-O3','-march=x86-64','-ffp-contract=off','-fno-math-errno','-fopenmp','-shared','-fPIC']
    if portable:
        target=(out/'portable.so').resolve()
        subprocess.run([*cmd,'land.cpp','-o',target],cwd=eng,check=True)
    else:target=eng/'land.so'
    os.environ['LANDSO']=str(target)
    sys.path.insert(0,str(eng))
    import numpy as np,scipy,form
    record=dict(seed=seed,steps=steps,compiler=subprocess.check_output([compiler,'-dumpfullversion'],text=True).strip(),
        glibc=platform.libc_ver(),python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
        source={f:sha((eng/f).read_bytes()) for f in ('form.py','land.cpp','project.cpp','world.py')},
        flags=cmd[1:] if portable else 'build defaults',dispatch=dispatch,binary=sha(target.read_bytes()),epochs={})
    def dig(obj):
        vals=obj if isinstance(obj,dict) else vars(obj)
        return {k:sha(v.tobytes()) for k,v in sorted(vals.items()) if isinstance(v,np.ndarray) and not v.dtype.hasobject}
    m=form.Island(seed,out,log=False);m.pitch=120.;m.start(120.,-1.1e7)
    record['mesh']=dig(m.mesh);record['world']=dig(m.geo);record['geology']=dig(m.g)
    if keep:archive=np.lib.format.open_memmap(out/'bed.npy',mode='w+',dtype='f8',shape=(steps+1,m.mesh.N))
    def snapshot():
        d=dig(m.f);d.update({'l_'+k:v for k,v in dig(getattr(m,'last',{})).items()})
        for k in ('R','rainN','H','expo'):
            v=getattr(m,k,None)
            if isinstance(v,np.ndarray):d[k]=sha(v.tobytes())
        if m.led:d['ledger']=sha(np.array(m.led[-1]).tobytes())
        return d
    checkpoints=[0,1,2,3,4,5,8,12,20,32,64,100,200,332]
    for i in range(steps+1):
        if i:m.advance(25000.)
        if keep:archive[i]=m.f['bed']
        if i in checkpoints or i==steps:
            record['epochs'][i]=snapshot()
            print(i,record['epochs'][i]['bed'],flush=True)
    if keep:archive.flush()
    (out/'audit.json').write_text(json.dumps(record,indent=1)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('build',type=Path);a.add_argument('out',type=Path)
    a.add_argument('--seed',type=int,default=281115);a.add_argument('--steps',type=int,default=12)
    for k in ('portable','dispatch','keep'):a.add_argument('--'+k,action='store_true')
    main(**vars(a.parse_args()))
