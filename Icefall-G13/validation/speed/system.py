"""Read-only instrumentation and independent residual test.
Retrieve internal pre-flux y vectors from isolated build copies. Ordering and
equations in the tested sources are unchanged. Reassemble their residuals from
the original face list without calling the production matrix implementation.
"""
import argparse,ctypes as ct,subprocess,numpy as np,sys
import time,json,tempfile
from pathlib import Path
from bench import ptr
root=Path(__file__).resolve().parents[2]
def isolated(dst):
    old=(root/'evidence/early/revisionB/land.cpp').read_text()
    old=old[old.index('X int spread('):old.index('// ---- cliffed coast')]
    pc=(root/'engine/spread_pc.hpp').read_text()
    # Copy hidden pre-transfer heights without editing tracked sources.
    trace='for(I f=0;f<n;f++)before_flux[on[f]]=y[f];\n    '
    needle='vector<D> o(n,0),dv(n,0);'
    old=old.replace('int it,D*bed,D*sed){','int it,D*bed,D*sed,D*before_flux){').replace(needle,trace+needle)
    pc=pc.replace('D relax,D*report){','D relax,D*report,D*before_flux){').replace(needle,trace+needle)
    assert old.count('before_flux')==2 and pc.count('before_flux')==2
    prefix=(root/'validation/speed/perf.cpp').read_text().split('#include "../../engine/spread_pc.hpp"')[0]
    (dst/'instrument.cpp').write_text(prefix+old+pc)
    subprocess.run(['g++','-std=c++17','-O3','-march=native','-ffast-math','-fno-finite-math-only','-fopenmp','-fPIC','-shared',str(dst/'instrument.cpp'),'-o',str(dst/'instrument.so')],check=True)
    return ct.CDLL(str(dst/'instrument.so'))

def system(a,state,legacy=False):
    N=len(state)
    p,nb,m,A,bed,sed,pot,fw,L=(a[k] for k in ('p','nb','mob','A','bed','sed','pot','fw','L'))
    lev=bed+pot;dt=float(a['dt'])
    mask=(m>.03)&(m*dt>.05*A)&(sed>1e-4)
    i=np.repeat(np.arange(len(A)),np.diff(p));j=nb
    mask[j[mask[i]]]=True
    k=np.flatnonzero(mask[i]&mask[j]);i=i[k];j=j[k]
    eff=m*np.minimum(1.,sed/.5)*(sed>1e-4)
    mob=np.where(lev[i]>lev[j],eff[i],eff[j])
    if not legacy:mob=np.where(lev[i]==lev[j],.5*(eff[i]+eff[j]),mob)
    coeff=mob*dt*fw[k]/L[k]
    flux=coeff*(state[i]-state[j])
    residual=(state-lev)+np.bincount(i,flux,minlength=N)/A
    return float(np.abs(residual).max())

def run(lib,a,reps):
    f=[ptr(a[k]) for k in ('p','nb','L','fw','A','mob','pot')]
    c=ct.c_double
    N=len(a['A'])
    dt=c(a['dt']);it=int(a['it'])
    results={}
    old=None
    for mode in ['legacy','symmetric']:
        ts=[]
        for _ in range(reps):
            b=a['bed'].copy();s=a['sed'].copy()
            y=b+a['pot']
            m=np.zeros(8);t=time.process_time()
            if mode=='symmetric':k=lib.spread_pc(N,*f,dt,it,ptr(b),ptr(s),c(1.),ptr(m),ptr(y))
            else:k=lib.spread(N,*f,dt,it,ptr(b),ptr(s),ptr(y))
            ts.append(time.process_time()-t)
        residual=system(a,y,mode=='legacy')
        row=dict(cpu_s=ts,median_cpu_s=float(np.median(ts)),iterations=k,capped=k>=it,
                 true_residual_m=residual,limit_m=min(.015,max(.004,.004*dt.value/200.)),
                 abs_sediment_volume_error_m3=abs(float(((s-a['sed'])*a['A']).sum())),
                 transport_m3=float((np.abs(s-a['sed'])*a['A']).sum()*.5))
        if mode=='legacy':
            old=b
            row['difference_with_uninstrumented_legacy_m']=float(np.max(abs(b-a['bed_out'])))
            row['old_residual_if_face_symmetry_enforced_m']=system(a,y)
        else:
            row.update(report=m.tolist(),max_change_compared_with_old_m=float(np.max(abs(b-old))),
                       speedup=results['legacy']['median_cpu_s']/row['median_cpu_s'])
            assert 0<=k<it and residual<m[4] and abs(residual-m[3])<1e-6
        results[mode]=row
    return results
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('folder',type=Path)
    arg.add_argument('--output',type=Path,default=root/'evidence/solver/solver-parity.json')
    arg.add_argument('--repeat',type=int,default=3)
    args=arg.parse_args()
    records={}
    with tempfile.TemporaryDirectory(dir=args.folder) as tmp:
        lib=isolated(Path(tmp))
        for path in sorted(args.folder.glob('*.npz')):
            with np.load(path) as f:a={k:f[k] for k in f.files}
            report=run(lib,a,args.repeat)
            records[path.stem]=report
            print(path.stem,json.dumps(report),flush=True)
    args.output.write_text(json.dumps(records,indent=2)+'\n')
