"""Isolate the transport law on twelve pre-existing shoreline states."""
from pathlib import Path
import argparse
import ctypes as ct
import json
import time
import numpy as np

class Solver:
    def __init__(self,build):
        self.solve=ct.CDLL(str((build/'trial.so').resolve())).spread_c1

    def __call__(self,c,*,lag=False,tol=1.e-8,dt=25000.,limit=900):
        names='p nb L fw area mob pot'.split()
        a=[np.ascontiguousarray(c[k],dtype=np.int32 if k in ('p','nb') else np.float64) for k in names]
        p,j,L,w,A,m,h=a
        z0=c['bed'];s0=c['sed'];n=len(z0)
        assert all(v.shape==(n,) for v in (A,m,h,s0,z0))
        assert p.shape==(n+1,) and p[0]==0 and p[-1]==len(j)==len(L)==len(w)
        assert j.max()<n and j.min()>=0 and np.min(np.diff(p))>=0
        assert (A>0).all() and (w>=0).all() and (L>0).all()
        z=np.array(z0,dtype='d',order='C',copy=True)
        s=np.array(s0,dtype='d',order='C',copy=True)
        y=np.empty(n)
        report=np.full(8,np.nan);detail=np.full(10,np.nan)
        v=lambda q:q.ctypes.data_as(ct.c_void_p)
        f=ct.c_double
        tic=time.perf_counter()
        k=self.solve(n,*map(v,a),f(dt),limit,v(z),v(s),f(1.),v(report),f(tol),int(lag),v(detail),v(y))
        stats=dict(it=k,seconds=time.perf_counter()-tic,active=int(report[0]),ties=int(report[2]),
                   residual_m=float(report[3]),tol_m=tol,outer=int(detail[0]),limited=int(detail[1]),
                   limited_area_m2=float(detail[2]),costs=detail[3:6].tolist(),
                   committed_residual_m=float(detail[6]),net_m3=float(detail[7]),
                   reversed_edges=int(detail[8]),max_limit_m=float(detail[9]))
        if k<0:raise ArithmeticError(stats)
        rock=np.max(abs((z-z0)-(s-s0)))
        balance=abs(np.sum((s-s0)*A));scale=max(1.,np.sum(abs(s-s0)*A))
        stats.update(rock_err_m=float(rock),balance_m3=float(balance),absolute_volume_m3=float(scale),
                     energy_increase=bool(detail[5]>detail[3]+max(1.,detail[3])*1.e-10))
        if not (np.isfinite(z).all() and np.isfinite(s).all() and rock<1.e-8 and s.min()>=0 and
                balance<max(1.e-6,scale*1.e-11) and report[3]<=tol):
            raise AssertionError(stats)
        return z,s,y,stats


def report(build,inputs,output):
    solve=Solver(build)
    out={}
    for step in (9,50,73):
        base={}
        for k in range(4):
            with np.load(inputs/f'a{k}-{step}.npz') as f:c=dict(f)
            if k==0:original=c
            else:c={**original,**c}
            entry={}
            for method in ('history','lag','c1'):
                try:
                    if method=='history':z=c['result'];stats={}
                    else:z,s,y,stats=solve(c,lag=(method=='lag'))
                except ArithmeticError as err:
                    entry[method]=dict(failure=err.args[0]);continue
                if not k:base[method]=z
                if method in base:
                    delta=abs(z-base[method])
                    stats.update(peak_m=float(delta.max()),mean_m=float(delta.mean()),node=int(delta.argmax()))
                stats.update(peak_to_history_m=float(abs(z-c['result']).max()))
                entry[method]=stats
            out[f'{step}-{k}']=entry
            output.write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
            print(step,k,*[round(v.get('peak_m',-1),9) for v in entry.values()],
                  entry['c1'].get('limited'),entry['c1'].get('it'),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('build','inputs','output'):p.add_argument(k,type=Path)
    report(**vars(p.parse_args()))
