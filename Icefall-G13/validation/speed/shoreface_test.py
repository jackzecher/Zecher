"""Isolated nearest-shore parity and candidate timing test."""
from pathlib import Path
from types import SimpleNamespace
import ctypes as ct,sys,tempfile,subprocess,json,time,argparse
import numpy as np
from bench import ptr
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'engine'))
from from_b import load_b
form=load_b()
def run(path,lib,reps):
    with np.load(path) as f:a={k:f[k] for k in ('xy','p','nb','zone','bed','sea','pot')}
    n=len(a['bed']);zone=a['zone'];bed=a['bed'];sea=float(a['sea'])
    p=a['p'];nb=a['nb'];xy=a['xy']
    M=SimpleNamespace(p=p,nb=nb,xy=xy,N=n);src=np.repeat(np.arange(n),np.diff(p))
    ts=[[],[]];pot=np.empty(n)
    for _ in range(reps):
        t=time.process_time()
        original=form.shoreface(M,src,bed,sea,zone,60.)
        ts[0].append(time.process_time()-t)
        t=time.process_time()
        count=lib.shoreface_fast(n,ptr(p),ptr(nb),ptr(xy),ptr(bed),ct.c_double(sea),ptr(zone),ptr(pot))
        ts[1].append(time.process_time()-t)
    diff=abs(original-pot)
    assert float(np.max(diff))<1.e-10
    assert np.array_equal(a['pot'],original)
    return dict(nodes=n,coast_points=count,query_count=int(zone.sum()),original_cpu=ts[0],
        candidate_cpu=ts[1],median_speedup=float(np.median(ts[0])/np.median(ts[1])),
        max_abs_difference_m=float(diff.max()),different_values=int((diff!=0).sum()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--out',type=Path,default=root/'evidence/solver/shoreface-test.json')
    p.add_argument('--repeat',type=int,default=3)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=args.folder) as temp:
        dest=Path(temp)/'sf.so'
        subprocess.run(['g++','-x','c++','-std=c++17','-O3','-ffast-math','-fno-finite-math-only','-march=native','-shared','-fPIC',str(root/'validation/speed/shoreface.hpp'),'-o',str(dest)],check=True)
        lib=ct.CDLL(str(dest.resolve()))
        data={f.name:run(f,lib,args.repeat) for f in sorted(args.folder.glob('*.npz'))}
    print(data)
    args.out.write_text(json.dumps(data,indent=2)+'\n')
