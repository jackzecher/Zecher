"""Observe solid ice transport without feeding anything back. Verify direction
and magnitude by external mass and first moments, including rejected steps."""
import argparse
import ctypes as ct
import json
import os
import subprocess
import sys
from stage_till import LAB

if not __debug__:
    raise RuntimeError('Checks require asserts')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np

N=64
DX=80.
Y,X=(np.indices((N,N))+.5-N/2)*DX
D=ct.c_double
GSLIDE=2.
GDEFORM=4.5e-6


def ptr(x):
    assert x.dtype==np.float64 and x.flags.c_contiguous
    return x.ctypes.data_as(ct.c_void_p)


def step(lib,bed,H0,years,sea=-500.,balance=0.,count=0):
    H=H0.copy()
    M0=np.full_like(H,balance)
    dM=np.zeros_like(H)
    cap=np.full_like(H,10.)
    speed=np.zeros_like(H)
    ledger=np.zeros(8)
    report=np.zeros((count,7,N,N))
    function=lib.observe_ice if count else lib.glacier
    extras=[count,ptr(report)] if count else []
    rc=function(N,D(DX),ptr(bed),ptr(M0),ptr(dM),ptr(cap),D(years),D(50.),D(sea),
                 D(GDEFORM),D(GSLIDE),D(600.),ptr(H),ptr(speed),ptr(ledger),400,*extras)
    assert rc==0 and np.isfinite(H).all() and H.min()>=0.
    return H,speed,ledger,report


def verify(lib,angle,slope,ablation,years,sea,smooth=False):
    cosine,sine=np.cos(angle),np.sin(angle)
    bed=-slope*(X*cosine+Y*sine)
    if smooth:
        H0=np.zeros_like(bed)
        H0[4:-4,4:-4]=90.
    else:
        H0=120.*np.maximum(0.,1.-((X+130.)/1150.)**2-((Y-80.)/1100.)**2)**1.5
    args=(bed,H0,years,sea,-ablation)
    base=step(lib,*args,count=0)
    result=step(lib,*args,count=1)
    binned=step(lib,*args,count=7)
    for one,two,three in zip(base[:3],result[:3],binned[:3]):
        assert np.array_equal(one,two) and np.array_equal(one,three)
    H,_,ledger,cube=result
    mean=cube[0]
    active=np.argwhere(mean[0])
    assert len(active)>0 and np.all(mean[4:]>=0.)
    total=np.abs(mean).max(axis=(1,2))
    split_error=abs(mean-binned[-1].mean(0)).max(axis=(1,2))/(1.+total)
    assert max(split_error)<1.e-10
    # No ice source. Net change plus sublimation/melt and calving gives
    # the divergence integrated over the episode.
    delta=(H-H0+years*(mean[4]+mean[5]))*DX**2
    vol=H0.sum()*DX**2
    calved=years*mean[5].sum()*DX**2
    change=float(delta.sum())
    assert abs(calved-ledger[0])<1.e-8+1.e-10*calved
    failures=[]
    if abs(change)/vol>=1.e-5:
        failures.append("mass")
    # First moment of volume against distance. Each interior flux appears
    # in two neighbour-centred averages, each with half weight.
    measured=np.array([(delta*X).sum(),(delta*Y).sum()])
    from_faces=years*DX**2*mean[1:3].sum((1,2))
    discrepancies=(measured-from_faces)/vol
    details=dict(degrees=float(np.degrees(angle)),slope=slope,sea_m=sea,
        years=years,ablation=ablation,accepted=int(ledger[7]),
        rejected=round(1.e4*(ledger[7]-int(ledger[7]))),
        initial_storage_m3=vol,ledger_fraction=ledger[5],
        loss_m3=years*mean[4].sum()*DX**2,calving_m3=calved,
        delta_m3=change,storage_error_fraction=abs(change)/vol,
        centre_shift_m=(measured/vol).tolist(),flux_discrepancy_m=discrepancies.tolist(),
        binned_relative_error=float(max(split_error)))
    if smooth:
        middle=(N//2,N//2)
        h=mean[0][middle]
        measured=np.array([mean[j][middle]/h for j in (1,2)])
        expected=(GDEFORM*h**4+GSLIDE*h**2)*(slope/np.hypot(1.,slope))**3
        want=np.array([expected*cosine,expected*sine])
        speed_error=float(np.linalg.norm(want-measured))
        details.update(interior_speed_mpy=measured.tolist(),
            expected_speed_mpy=want.tolist(),speed_error_mpy=speed_error)
        assert speed_error<1.e-4
    if max(abs(discrepancies))>=.001:
        failures.append("first_moment")
    details["failures"]=failures
    return details


def inspect(lib):
    flat=[verify(lib,k*np.pi/8.,.06,0.,.1,-1.e3,True) for k in range(16)]
    trials=[verify(lib,k*np.pi/4.,slope,ablation,years,sea)
            for slope,ablation,years,sea in ((.02,0.,35.,-500.),(.23,1.3,40.,-500.),
                                            (.025,0.,50.,65.))
            for k in range(8)]
    assert sum(item['rejected'] for item in trials)>0
    assert sum(item['calving_m3'] for item in trials)>0.
    assert sum(item['loss_m3'] for item in trials)>0.
    return dict(flat=flat,variable=trials)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('--tight',action='store_true')
    args=p.parse_args()
    assert args.build.replace('-','').isalnum()
    path=LAB/args.build
    so=path/'engine/land.so'
    label='stock'
    if args.tight:
        label='tight'
        so=path/'glacier-tight.so'
        subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-march=native',
                      '-fno-math-errno','-fopenmp','-shared','-fPIC','-DTOL1=1.e-7',
                      '-DTOL2=1.e-10','land.cpp','-o',str(so)],cwd=path/'engine',check=True)
    lib=ct.CDLL(str(so))
    report=inspect(lib)

    rows=report['flat']+report['variable']
    print(len(rows),'controls, accepted',sum(x['accepted'] for x in rows),
          'rejected',sum(x['rejected'] for x in rows),
          'max first moment error (m)',max(max(map(abs,x['flux_discrepancy_m'])) for x in rows))
    report['variant']=label
    report['failed_controls']=sum(bool(x['failures']) for x in rows)
    (path/('flux-'+label+'.json')).write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    assert report['failed_controls']==0, (label,report['failed_controls'])
