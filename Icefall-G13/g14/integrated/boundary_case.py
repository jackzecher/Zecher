"""One active cell, one outlet, one contact. Independent piecewise roots and all four policies."""
from pathlib import Path
import argparse,ctypes as ct
import numpy as np
from scipy.optimize import brentq
from sheetbuild import identify,invoke
from work_probe import copyargs,read,details
from audit import digest,write

def run_case(reference,probe,ratio):
    # Elevation 30 m. Sediment from 30 to 28. The first rock ends at 26.
    v=lambda a:np.full(2,a,dtype='f8')
    D=ct.c_double
    rec=np.array([1,1],dtype='i4')
    sea=np.array([0,1],dtype='u1')
    args=[2,rec,v(5.),np.array([1,0],dtype='i4'),v(10.),sea,sea*0,v(0.),v(10.),v(.05),
          v(1.),D(5.),v(2.),D(.5),D(1.),v(0.),v(0.),D(1200.),np.array([30.,0.]),np.array([2.,0.]),
          v(0.),np.zeros(8),None,None,None,v(0.),v(0.),v(0.),v(0.),np.zeros(6)]
    data=[z.ctypes.data_as(ct.c_void_p) if isinstance(z,np.ndarray) else z for z in args]
    profile=(v(28.),np.ones(2,dtype='i4'),v(1.),v(-5.),v(0.),np.array([-20.,26.,50.]),
             np.array([ratio,1.]),4.)
    a,expected=copyargs(data)
    invoke(reference.sheet_fluvial,a,*profile)
    p=np.sqrt(10.)*(1.-np.exp(-5.))/5.
    def work(c):return min(c,2.)+min(max(c-2.,0.),2.)/.05+max(c-4.,0.)/(.05*ratio)
    def exact(c):return work(c)+.2*c-p*(30.-c)
    broad=brentq(exact,0.,30.)
    assert exact(2.)<0. and exact(4.)>0.
    root=brentq(exact,2.,4.)
    assert abs(root-broad)<1.e-11
    rocks=[1.,.05,.05*ratio]
    lengths=[0.,2.,4.]
    extrapolated=[(p*30.+x/k-work(x))/(p+.2+1./k) for x,k in zip(lengths,rocks,strict=True)]
    rows={}
    for key,budget,flip in [('original',12,6),('free12',12,12),('free96',96,96),('pivot',256,-1)]:
        t=details(data,profile,probe.sheet_fluvial,np.array([[0.,5.],[0.,0.]]),budget,flip,expected)
        cut=t['export_m3']/10.
        rows[key]=dict(cut=cut,passes=len(t['changed']),settled=t['converged'],period=t['apparent_period'],
           discrepancy_m=cut-root,work_defect_m=t['worst']['equivalent_m'],residual=exact(cut),
           volume_error=t['mass_error_m3'],material_check=t['material_check'])
    assert rows['pivot']['material_check'] and abs(rows['pivot']['discrepancy_m'])<1.e-11
    assert abs(rows['pivot']['volume_error'])<1.e-10
    return dict(lower_to_upper_erodibility=ratio,root=root,broad_root=broad,extrapolated=extrapolated,tests=rows)

def run(w,build,dest):
    identify(w)
    stamp=read(build/'probe.json')
    assert stamp['binary']==digest(build/'probe.so')
    ref=ct.CDLL(str(w.resolve()/'c7/sheets.so'))
    chk=ct.CDLL(str(build.resolve()/'probe.so'))
    cases=[run_case(ref,chk,r) for r in [.5,1.,1.5,1.75,2.,2.25,3.,4.]]
    assert len({z['root'] for z in cases})==1
    print('Full bracket spread',np.ptp([x['broad_root'] for x in cases]))
    assert cases[1]['tests']['original']['material_check']
    assert not cases[4]['tests']['original']['material_check']
    assert cases[4]['tests']['free96']['period']==2 and not cases[4]['tests']['free96']['settled']
    for r in cases:
        print(r['lower_to_upper_erodibility'],r['root'],r['extrapolated'],r['tests']['original']['cut'],
              r['tests']['free96']['period'],r['tests']['pivot']['cut'])
    write(dest,dict(probe=stamp,code=digest(Path(__file__)),cases=cases))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('w','build','dest'):p.add_argument(name,type=Path)
    run(**vars(p.parse_args()))
