"""Route a tracer on the actual accepted face volumes of one G13 glacier."""
import argparse
import ctypes as ct
import hashlib
import json
import os
import resource
import subprocess
import time

from stage_till import ROOT, LAB, HERE, once, HASHES
from carrier import v, check
import numpy as np


LABELS=('uniform','duration','area','first','last','speed')
COLUMNS=('kept','input','received','exported','melt','calve','dry','uphill','uphill_work')
STATS=('iterations','cycle_steps','cycle_max','peak_m3','rows','exchanges','unused')
d=ct.c_double


def build(engine):
    path=ROOT/'engine/land.cpp'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HASHES[path.name]
    code=path.read_text()
    prefix=code[:code.index('#include "watershed.hpp"')]
    glacier=code[code.index('#ifndef TOL1'):code.index('// ---- raster helpers')]
    glacier=once(glacier,'X int glacier(','X int passive_glacier(')
    glacier=once(glacier,'D*book,int maxit){','''D*book,int maxit,int mode,const D*source,
            passive::Timing*window,passive::Mass*stock,passive::Trend*trend){''')
    a='     left-=dt;nst++;'
    glacier=once(glacier,a,'''     int status=passive::trace_step(n,dx,cell.data(),m,b,
            E_.data(),W_.data(),N_.data(),S_.data(),x.data(),sr.data(),sk.data(),cv_.data(),
            px.data(),py.data(),qx.data(),qy.data(),nst+1,dt,mode,source,window,stock,trend);
     if(status<0)return status;
'''+a)
    src=prefix+(HERE/'passive.inc').read_text()+'\n'+glacier
    (engine/'passive.cpp').write_text(src)
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-march=native','-fno-math-errno',
                    '-fopenmp','-shared','-fPIC','passive.cpp','-o','passive.so'],
                   cwd=engine,check=True)
    return ct.CDLL(str(engine/'passive.so')),hashlib.sha256(src.encode()).hexdigest()


def manufactured(lib):
    cases=np.empty((4,3,6))
    stats=np.zeros((4,len(STATS)))
    assert lib.test_passive(v(cases),v(stats))==0
    expected=np.array([[10.,0.,0.,0.,0.,10.],
                       [2.,2.,1.,0.,10.,5.],
                       [5.,0.,0.,0.,5.,0.]])
    check(cases[0],expected,'chain')
    emerged=expected.copy()
    emerged[2,[0,3]]=[0.,5.]
    check(cases[1],emerged,'dry')
    cycle=expected.copy()
    cycle[0,4]=2.5
    cycle[2,0]=cycle[2,5]=2.5
    cycle*=8./7.
    check(cases[2],cycle,'cycle')
    check(cases[2],cases[3],'reverse cycle')
    check(cases[:,:,:4].sum(axis=(1,2)),20.,'all manufactured cases')
    return dict(data=cases.tolist(),stats=stats.tolist())


def weights(f):
    n=f['start'].shape[0]
    dx=float(f['dx'])
    x,y=np.clip(f['xy']/dx-.5,0.,n-1.).T
    i,j=np.minimum(n-2,x.astype(int)),np.minimum(n-2,y.astype(int))
    u,w=x-i,y-j
    index=np.array([j*n+i,j*n+i+1,(j+1)*n+i,(j+1)*n+i+1])
    b=np.array([(1-u)*(1-w),u*(1-w),(1-u)*w,u*w])
    # Same end-support restriction as the land experiment. Check both
    # ice-volume weights and footprint weights in the four-point stencil.
    H=f['final'].ravel()[index]
    sampled=(H*b).sum(axis=0)
    check(np.where(sampled>=1.,sampled,0.),f['H'],'bilinear endpoint height')
    raw=f['source_m3']
    sources=[]
    for a in (b*H,b):
        valid=a*(H>5.)
        norm=valid.sum(axis=0)
        assert not np.any((raw>0.)&(norm<=0.))
        amount=np.divide(raw,norm,out=np.zeros_like(raw),where=norm>0.)
        w=np.bincount(index.ravel(),weights=(amount*valid).ravel(),minlength=n*n)
        check(w.sum(),raw.sum(),'entire source volume')
        assert np.all(w>=0.)
        sources.append(w/(dx*dx))
    # Diagnostic adjoint interpolation. Receivers are limited to the
    # existing support. Unresolved cells are reported without redistribution.
    a=b*np.where(sampled>5.,sampled*f['area'],0.)
    norm=np.bincount(index.ravel(),weights=a.ravel(),minlength=n*n)
    return np.stack(sources),index,a,norm


def nodes(f,remap,q):
    _,index,a,norm=remap
    out=f['area']
    lost=q[norm==0.].sum()
    x=np.divide(q,norm,out=np.zeros_like(q),where=norm>0.)
    represented=(x[index]*a).sum(axis=0)
    check(represented.sum()+lost,q.sum(),'downscatter')
    assert represented.min()>=0.
    assert (represented[f['H']<=5.]==0.).all()
    C=represented/out
    h=f['H']
    fraction=np.divide(C,h+C,out=np.zeros_like(h),where=C>0.)
    old=f['inside']
    where=int(np.argmax(old*out))
    return dict(unsupported_m3=lost,total_m3=represented.sum(),peak_m=C.max(),
               peak_fraction=fraction.max(),peak_node=int(np.argmax(C)),
               peak_cell_m3=represented.max(),area_2m_m2=out[C>2.].sum(),
               area_10m_m2=out[C>10.].sum(),
               embedded_above_2m_m3=represented[C>2.].sum(),
               L1_m3=abs(C-old)@out,old_peak_node=where,old_peak_height_m=old[where],
               at_old_peak_m=C[where],at_old_peak_m3=represented[where])


def run(lib,f,src,timing,mode):
    h=f['start'].copy()
    n=len(h)
    assert h.shape==timing.shape[:2]==(n,n)
    stats=np.zeros(len(STATS))
    ledger=np.zeros((len(LABELS),n*n,len(COLUMNS)))
    ledger[0,:,0]=h.ravel()
    us=np.zeros_like(h)
    book=np.zeros(8)
    code=lib.passive_glacier(n,d(float(f['dx'])),*map(v,[f[k] for k in ('base','M0','dM','cap')]),
         *map(lambda x:d(float(f[x])),('years','step','sea','Gd','Gs','kc')),
         v(h),v(us),v(book),int(f['maxit']),mode,v(src),v(timing),v(ledger),v(stats))
    if code<0:
        raise ArithmeticError(('passive tracer',code,mode))
    if not np.array_equal(h,f['final']):
        raise ArithmeticError(('end-state glacier mismatch',mode,float(abs(h-f['final']).max())))
    assert np.isfinite(ledger).all() and ledger.min()>=0. and np.isfinite(stats).all()
    return ledger,book,dict(zip(STATS,stats.tolist()))


def report(f,remap,ledger,book,timing):
    dx=float(f['dx'])
    area=dx*dx
    H=f['final'].ravel()
    start=f['start'].ravel()
    active=H>5.
    records={}
    for pos,label in enumerate(LABELS):
        fields=dict(zip(COLUMNS,ledger[pos].T))
        amount=fields['kept']
        old=start if label=='uniform' else np.zeros_like(H)
        prior=old+fields['input']+fields['received']
        spent=amount+fields['exported']+fields['melt']+fields['calve']+fields['dry']
        residual=check(prior*area,spent*area,'column balance')
        q={k:float(a.sum()*area) for k,a in fields.items()}
        check(q['received'],q['exported'],'face cancellation')
        check(q['kept']+q['melt']+q['calve']+q['dry'],old.sum()*area+q['input'],'global volume')
        target=f['source_m3'].sum()
        if label=='uniform':
            check(q['input'],book[6]*float(f['years']),'clean source')
            diff=amount-H
            records[label]=dict(totals=q,initial_m3=old.sum()*area,local_error_m3=residual,
                     expected_m3=H.sum()*area,absolute_error_m3=abs(diff).sum()*area,
                     peak_m=abs(diff).max(),peak_wet_m=abs(diff[active]).max(),
                     p99_wet_m=np.percentile(abs(diff[active]),99),
                     peak_relative_wet=abs(diff[active]/H[active]).max())
            continue
        unresolved=0.
        if label=='speed':
            unresolved=remap[0][0][timing[:,:,1].ravel()==0.].sum()*area
        check(q['input']+unresolved,target,'solid source timing')
        supported=amount*active
        released=amount[~active].sum()*area
        frac=np.divide(supported,H+supported,out=np.zeros_like(H),where=supported>0.)
        mapped=nodes(f,remap,supported*area)
        check(mapped['unsupported_m3']+mapped['total_m3']+released,q['kept'],'end disposition')
        records[label]=dict(totals=q,local_error_m3=residual,unresolved_source_m3=unresolved,
                       thin_m3=released,peak_any_m=amount.max(),peak_supported_m=supported.max(),
                       peak_concentration=frac.max(),supported_solid_m3=supported.sum()*area,
                       over_2m_m3=amount[supported>2.].sum()*area,mapped=mapped)
    return records


def evaluate(base,seed,clock,lib,signature,controls):
    src=base/f'carrier-{seed}-{clock}'
    ref=json.loads(src.with_suffix('.json').read_text())
    with np.load(src.with_suffix('.npz')) as obj:
        f=dict(obj)
    assert ref['state_sha256']==str(f['state']) and ref['clock']==clock
    check(ref['coarse_m3'],f['source_m3'].sum(),'source receipt')
    dest=base/f'passive-{seed}-{clock}.json'
    if dest.exists():
        raise FileExistsError(dest)
    tic=time.process_time()
    remap=weights(f)
    timing=np.zeros((*f['start'].shape,4))
    _,book,_=run(lib,f,remap[0],timing,0)
    del _
    assert np.count_nonzero((remap[0].sum(axis=0)>0.)&(timing[:,:,0].ravel()<=0.))==0
    forward,a,stats=run(lib,f,remap[0],timing,1)
    assert np.array_equal(book,a)
    accepted=report(f,remap,forward,a,timing)
    reverse,b,back=run(lib,f,remap[0],timing,2)
    assert np.array_equal(a,b)
    report(f,remap,reverse,b,timing)
    # Compare every cumulative quantity, including the independently
    # summed face ledger and gravitational expenditure diagnostic.
    absolute=check(forward,reverse,'reversed traversal')
    differences=np.max(abs(forward[:,:,0]-reverse[:,:,0]),axis=1)
    data=dict(seed=seed,clock=clock,source_sha256=ref['state_sha256'],
                code_sha256=signature,controls=controls,
                accepted_steps=int(a[7]),rejections=int(round(10000*(a[7]-int(a[7])))),
                pitch_m=float(f['dx']),elapsed_years=float(f['years']),verified_ice_fields=3,
                totals=stats,reverse=back,reversal_max=absolute,reversal_depth_m=differences.tolist(),
                measurements=accepted,cpu_s=time.process_time()-tic,
                max_rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.)
    dest.write_text(json.dumps(data,allow_nan=False,indent=1)+'\n')
    print(seed,clock,stats,'s',data['cpu_s'],'MiB',data['max_rss_MiB'])
    print('uniform error',accepted['uniform']['peak_wet_m'],'m')
    for k in LABELS[1:]:
        q=accepted[k]['mapped']
        print(k,q['total_m3'],q['peak_m'],q['peak_fraction'],q['unsupported_m3'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('--seed',type=int,required=True)
    p.add_argument('--clock',choices=('native','physical'),default='native')
    a=p.parse_args()
    assert a.build.replace('-','').isalnum()
    base=LAB/a.build
    assert base.absolute()==base.resolve() and (base/'engine').is_dir()
    lib,signature=build(base/'engine')
    controls=manufactured(lib)
    evaluate(base,a.seed,a.clock,lib,signature,controls)

