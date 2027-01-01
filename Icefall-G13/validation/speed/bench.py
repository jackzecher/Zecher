"""Compare identical archived inputs. Median CPU times use the current process only."""
import os,time,numpy as np,ctypes as ct,argparse,json
from pathlib import Path
def ptr(a):return a.ctypes.data_as(ct.c_void_p)
def compare(a,fun,omega,nrepeat):
    c=ct.c_double
    N=len(a['bed'])
    fields=[ptr(a[k]) for k in ('p','nb','L','fw','A','mob','pot')]
    times=[]
    for _ in range(nrepeat):
        b=a['bed'].copy()
        s=a['sed'].copy()
        report=np.zeros(8)
        ts=time.process_time()
        n=fun(N,*fields,c(a['dt']),int(a['it']),ptr(b),ptr(s),c(omega),ptr(report))
        times.append(time.process_time()-ts)
    d=abs(b-a['bed_out'])
    sdiff=abs(s-a['sed_out'])
    dm=float((a['A']*(s-a['sed'])).sum())
    ds=float((a['A']*abs(s-a['sed'])).sum())
    return dict(omega=omega,niter=n,active=int(report[0]),edges=int(report[1]),ties=int(report[2]),error=report[3],tol=report[4],
                cpu=float(np.median(times)),delta_vs_old_max_m=float(d.max()),sed_vs_old_max_m=float(sdiff.max()),
                volume_m3=dm,relative_conservation=abs(dm)/max(1.,ds),
                rel_transfer_change=float((a['A']*sdiff).sum()/max(1.,ds)),negative_cover=int((s<0).sum()))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--new',type=Path)
    parser.add_argument('--old',type=Path)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--repeat',type=int,default=1)
    parser.add_argument('--omega',type=float,nargs='+',default=[1.,.95,0.])
    args=parser.parse_args()
    lib=ct.CDLL(str((args.new or args.folder/'pc.so').resolve()))
    data={}
    for path in sorted(args.folder.glob('*.npz')):
        with np.load(path) as f:a={k:f[k] for k in f.files}
        old=dict(cpu=float(a['cpu_s']),niter=int(a['iterations']))
        if args.old:old=compare(a,ct.CDLL(str(args.old.resolve())).spread,0,args.repeat)
        print(path.name,'baseline',old,flush=True)
        rows=[]
        for w in args.omega:
            row=compare(a,lib.spread_pc,w,args.repeat)
            row['speedup']=old['cpu']/row['cpu']
            print(row,flush=True)
            rows.append(row)
        data[path.stem]={'baseline':old,'challengers':rows}
    if args.out:args.out.write_text(json.dumps(data,indent=2)+'\n')
