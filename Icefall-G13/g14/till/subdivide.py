"""Subdivide the tracer intervals with no changes to accepted glacier faces."""
import argparse
import ctypes as ct
import hashlib
import json
import math
import os
import resource
import subprocess
import time

import numpy as np

from stage_till import HERE,LAB,once
from carrier import check,v
import passive


PIECES=(1,4,16,64)


def compile_split(folder,reference):
    _,plain=passive.build(folder)
    src=(folder/'passive.cpp').read_text()
    assert hashlib.sha256(src.encode()).hexdigest()==plain==reference
    marker='static __attribute__((noinline)) int trace_step('
    src=once(src,marker,(HERE/'subdivide.inc').read_text()+'\n'+marker)
    src=once(src,'int step,double dt,int mode,const double* source,',
             'int step,double dt,const double* prior,int mode,const double* source,')
    src=once(src,'nst+1,dt,mode,source,window,stock,trend);',
             'nst+1,dt,old.data(),mode,source,window,stock,trend);')
    src=once(src,'return mode?transport(N,dx*dx,indices,graph,add,ledger,*stats,mode==2):0;',
             'return mode?split_step(N,dx*dx,indices,graph,add,ledger,*stats,'
             'mode%10==2,prior,base,mode/10):0;')
    (folder/'subdivide.cpp').write_text(src)
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-march=native','-fno-math-errno',
                    '-fopenmp','-shared','-fPIC','subdivide.cpp','-o','subdivide.so'],
                   cwd=folder,check=True)
    lib=ct.CDLL(str(folder/'subdivide.so'))
    return lib,hashlib.sha256(src.encode()).hexdigest()


def controls(lib):
    vals=[]
    prev=float('inf')
    for n in PIECES:
        a=np.full((2,4),np.nan)
        assert lib.test_split(n,v(a))==0
        exact=(1.+5./n)**(-n)
        check(a,np.array([1.,5.,exact,1.-exact]),'constant reservoir')
        err=abs(a[0,2]-math.exp(-5.))
        assert err<prev
        prev=err
        vals.append(dict(pieces=n,pulse=a[0,2],uniform=a[0,0],exit=a[0,3],error=err))
    return vals


def compare(f,x,y):
    area=float(f['dx'])**2
    result={}
    for label,row in zip(passive.LABELS,abs(x-y)):
        result[label]=dict(peak_m=row.max(),integral_m3=row.sum()*area)
    return result


def compact(record):
    out={k:record[k] for k in ('totals','local_error_m3')}
    if 'mapped' in record:
        out.update({k:record[k] for k in ('thin_m3','unresolved_source_m3','peak_supported_m',
                                           'peak_concentration','supported_solid_m3')})
        out['mapped']={k:record['mapped'][k] for k in (
           'total_m3','unsupported_m3','peak_m','peak_fraction','at_old_peak_m')}
    else:
        out.update({k:record[k] for k in ('initial_m3','peak_wet_m','expected_m3','absolute_error_m3')})
    return out


def same_measurements(row,ref):
    for k,value in row.items():
        if isinstance(value,dict):
            same_measurements(value,ref[k])
        else:
            check(value,ref[k],k)


def study(folder,seed):
    tic=time.process_time()
    stem=f'{seed}-native'
    dest=folder/f'subdivide-{stem}.json'
    if dest.exists():
        raise FileExistsError(dest)
    ref=json.loads((folder/f'passive-{stem}.json').read_text())
    lib,code=compile_split(folder/'engine',ref['code_sha256'])
    with np.load(folder/f'carrier-{stem}.npz') as z:
        f=dict(z)
    assert ref['source_sha256']==str(f['state'])
    records=[]
    tests=controls(lib)
    source=passive.weights(f)
    timing=np.zeros((*f['start'].shape,4))
    blank,book,_=passive.run(lib,f,source[0],timing,0)
    del blank
    last=None
    for n in PIECES:
        start=time.process_time()
        forward,a,stats=passive.run(lib,f,source[0],timing,10*n+1)
        assert np.array_equal(book,a)
        accepted=passive.report(f,source,forward,a,timing)
        rows={k:compact(row) for k,row in accepted.items()}
        item=dict(pieces=n,fields=rows,totals=stats)
        if last is None:
            same_measurements(rows,ref['measurements'])
        else:
            item['change']=compare(f,forward[:,:,0],last)
        last=forward[:,:,0].copy()
        if n==PIECES[-1]:
            rev,b,back=passive.run(lib,f,source[0],timing,10*n+2)
            assert np.array_equal(book,b)
            passive.report(f,source,rev,b,timing)
            item['reverse_all']=check(forward,rev,'last cumulative fields')
            item['reverse']=compare(f,forward[:,:,0],rev[:,:,0])
            item['reverse_totals']=back
            del rev
        del forward
        item['cpu_s']=time.process_time()-start
        records.append(item)
        print(seed,n,'uniform error m',rows['uniform']['peak_wet_m'],'retained m3',
              rows['duration']['totals']['kept'],'time',item['cpu_s'],flush=True)
    summary=dict(seed=seed,source_sha256=ref['source_sha256'],reference=ref['code_sha256'],
          code_sha256=code,controls=tests,accepted=int(book[7]),verified_ice_fields=2+len(PIECES),
          runs=records,cpu_s=time.process_time()-tic,
          max_rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.)
    dest.write_text(json.dumps(summary,allow_nan=False,indent=1)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('--seed',type=int,required=True)
    a=p.parse_args()
    assert a.build.replace('-','').isalnum()
    folder=LAB/a.build
    assert folder.absolute()==folder.resolve() and (folder/'engine').is_dir()
    study(folder,a.seed)
