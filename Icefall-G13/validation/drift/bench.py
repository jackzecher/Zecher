"""Read-only paired microbenchmark. No generation, no writes to engine or states."""
from pathlib import Path
import os,sys,ctypes as ct,time,json,hashlib,subprocess,tempfile,argparse
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
sys.dont_write_bytecode=True
import numpy as np
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
ENGINE=BASE/'engine'
FLAGS=['-std=c++17','-O3','-march=native','-fno-math-errno','-fopenmp','-shared','-fPIC']
CXX=os.environ.get('CXX','g++')
d=ct.c_double
def ptr(x):
    assert x.flags.c_contiguous
    return x.ctypes.data_as(ct.c_void_p)

def build(tmp):
    # Insert two small fragments in a private copy of drift. Preserve the transport body.
    raw=(ENGINE/'land.cpp').read_text()
    fn=raw[raw.index('X void drift('):raw.index('// Debris that ice carries')]
    a=fn.index('  auto build=')
    b=fn.index('#pragma omp parallel',a)
    c=fn.index('      fr[i]=sl/',b)
    patched=(fn[:a]+(HERE/'cache.inc').read_text()+fn[a:b]+
             (HERE/'reduce.inc').read_text()+fn[c:])
    patched=patched.replace('X void drift(', 'X void trial(',1)
    assert patched.count('    }};\n  // swash')==1
    patched=patched.replace('    }};\n  // swash','    };\n  // swash')
    source=tmp/'pair.cpp'
    source.write_text('#include "land.cpp"\n'+patched)
    library=tmp/'pair.so'
    subprocess.run([CXX,*FLAGS,'-I',str(ENGINE),str(source),'-o',str(library)],
                   cwd=tmp,check=True,env={**os.environ,'TMPDIR':str(tmp)})
    os.environ['LANDSO']=str(library)
    sys.path.insert(0,str(ENGINE))
    import form
    for fn in (form.lib.drift,form.lib.trial):
        fn.restype=None
    return form

def waves(form,M,bed,sea):
    # Final saves contain exposure, not the three wave tensor components.
    # Recompute the exact 20 m branch of form.py's fetch procedure on the saved bed.
    m=640
    dx=form.W/m
    dep=np.ascontiguousarray(sea-M.grid(m,bed))
    wet=(dep>0).astype('u1')
    ld=edt(wet>0)*form.W/m
    wet[(wet>0)&(ld>700)&(dep>30)]=2
    nd=32
    an=np.arange(nd)*2*np.pi/nd
    ww=.12+np.maximum(0,np.cos(an-(np.pi+np.deg2rad(22))))**2
    ww/=ww.sum()
    tensor=[np.zeros((m,m)) for _ in range(4)]
    form.lib.fetch(m,d(dx),ptr(wet),nd,ptr(ww),ptr(an),d(9000.),ptr(dep),*map(ptr,tensor))
    inds=edt(wet!=1,return_indices=True,return_distances=False)
    near=(ld>0)|(edt(wet==0)*form.W/m<2.5*form.W/m)
    return [M.node(gf(np.where(near,q[inds[0],inds[1]],0.),.7)) for q in tensor[1:]]

def digest(arrays):
    h=hashlib.sha256()
    for a in arrays:
        h.update(memoryview(a).cast('B'))
    return h.hexdigest()

def measure(form,seed,repeats):
    M=form.Mesh.__new__(form.Mesh)
    M.maps={}
    with np.load(BASE/'release'/str(seed)/'stage6.npz',allow_pickle=False) as f:
        for key in ('p','nb','xy','tri','L','area'):
            setattr(M,key,f[key])
        M.N=len(M.xy)
        pitch=float(f['pitch'])
        assert int(f['seed'])==seed and pitch==20 and float(f['t'])==0.
        sea=form.world.sealevel(0.)
        bed,sed=f['f_bed'],f['f_sed']
        ocean=((f['l_ocean']==1)&(bed<sea)).astype('u1')
        step=int(f['step'])
    tensor=waves(form,M,bed,sea)
    dt=400.
    rand=seed*31+step
    fields=[M.p,M.nb,M.xy,M.L,M.area,ocean,*tensor,bed,sed]
    assert [a.dtype for a in fields]==[np.int32]*2+[np.float64]*3+[np.uint8]+[np.float64]*5
    metadata=dict(seed=seed,N=M.N,pitch=pitch,sea=sea,Kl=form.PAR['Kl'],rng=rand,
                  years=dt,dts=max(.1,dt/1500.),inputs_sha256=digest(fields))
    args=[M.N,*map(ptr,fields[:5]),d(pitch),ptr(ocean),*map(ptr,tensor),
          d(form.PAR['Kl']),d(sea),d(1.5),d(dt),d(metadata['dts']),ct.c_uint64(rand)]
    outputs=None
    records=[]
    for turn in range(repeats):
        for name in (('drift','trial') if turn%2==0 else ('trial','drift')):
            b,s,book=bed.copy(),sed.copy(),np.zeros(8)
            fn=getattr(form.lib,name)
            call=[*args,ptr(b),ptr(s),ptr(book)]
            t=time.perf_counter()
            c=time.process_time()
            fn(*call)
            cpu=time.process_time()-c
            wall=time.perf_counter()-t
            vals=(b,s,book)
            if outputs is None:
                outputs=vals
                metadata.update(output_sha256=digest(vals),book=book.tolist(),
                                delta_sed_m3=float(np.sum(M.area*(s-sed))),
                                abs_delta_sed_m3=float(np.sum(M.area*np.abs(s-sed))))
            assert all(np.isfinite(a).all() for a in vals)
            diff=[int(np.count_nonzero(a.view('u8')!=z.view('u8'))) for a,z in zip(vals,outputs)]
            record=dict(turn=turn,name=name,cpu_s=cpu,wall_s=wall,unequal_bit_patterns=diff)
            records.append(record)
            print(seed,record,book[:3],file=sys.stderr,flush=True)
            if any(diff):
                raise ArithmeticError([abs(a-z).max() for a,z in zip(vals,outputs)])
    assert digest(fields)==metadata['inputs_sha256']
    medians={k:float(np.median([r['cpu_s'] for r in records if r['name']==k])) for k in ('drift','trial')}
    return dict(**metadata,records=records,median_cpu_s=medians,
                speedup=medians['drift']/medians['trial'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seeds',type=int,nargs='+',default=[281115,321492])
    p.add_argument('--repeat',type=int,default=2)
    a=p.parse_args()
    if a.repeat<1: p.error('--repeat must be positive')
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        form=build(Path(tmp))
        info=dict(compiler=subprocess.check_output([CXX,'--version'],text=True).splitlines()[0],
                  flags=FLAGS,threads=1,source_sha256={x.name:hashlib.sha256(x.read_bytes()).hexdigest()
                      for x in (ENGINE/'land.cpp',ENGINE/'form.py',HERE/'cache.inc',HERE/'reduce.inc')},
                  cases=[measure(form,i,a.repeat) for i in a.seeds])
        print(json.dumps(info,indent=2))
