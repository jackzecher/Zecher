"""C12. Replay the two failed control columns through simultaneous bank proposals."""
from clock import reorder
from lateral import read,trial,ok,load,call,WRITES,difference
import ctypes as ct
import numpy as np
import json,csv,os,sys,subprocess
from pathlib import Path


def compile_joint(src,model,out,fair=False):
    out.mkdir(exist_ok=True)
    root=Path(__file__).resolve().parent
    code=(src/'c10/coupled.cpp').read_text()
    for a,b in [
        ('#include "watershed.hpp"','''#include "watershed.hpp"
static thread_local double* jointStats=nullptr;
X void audit_pointer(double* r){jointStats=r;}
#include "simultaneous.hpp"'''),
        ('  Spillage event(N,','  JointSpill event(N,'),
        ('  // exact flux from committed heights.', '''  event.plan(N,ord,rec,len,w);
  // exact flux from committed heights.''')]:
        assert code.count(a)==1
        code=code.replace(a,b)
    if fair:
        header=(root/'simultaneous.hpp').read_text()
        assert header.count('#include "quota.hpp"')==1
        (out/'fair.hpp').write_text(header.replace('#include "quota.hpp"', '#include "fill.hpp"'))
        code=code.replace('#include "simultaneous.hpp"','#include "fair.hpp"')
    dest=out/'joint.cpp'
    dest.write_text(code)
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-march=x86-64','-ffp-contract=off',
                    '-fPIC','-fno-math-errno','-shared','-fopenmp','-DC9_LIMIT=128','-I',root,'-I',model/'engine',
                    dest,'-o',out/'joint.so'],check=True)


def module(path):
    so=ct.CDLL(str(path.resolve()))
    so.fluvial13=load(path)
    so.pass_fraction.restype=None
    return so


def solve(so,x,arm,cache,record):
    extra=np.zeros(5)
    so.audit_pointer.restype=None
    so.audit_pointer(ct.c_void_p(extra.ctypes.data))
    mask=(x['mode']==0)&(x['ocean']==0)
    transmission=np.ones(len(mask))
    if arm=='perturbed':transmission[cache]=.7
    try:
        for k in range(64):
            y,p,r=trial(so,x,mask,transmission)
            if k==0 and arm=='full':cache[:]=p<1.
            log=y['floodlog']
            np.testing.assert_allclose(log[1],extra[4],rtol=2.e-12,atol=1.e-7)
            np.testing.assert_allclose(log[5],extra[0],rtol=2.e-12,atol=1.e-7)
            if log[4]>1.e-6 or log[0]>log[3]+1.e-6 or log[0]>.38*log[1]+1.e-6:
                raise ArithmeticError('capacity')
            r.update(n=k+1,ok=bool(ok(r) and r['min_sed_m']>=0),water_m3=log[1],over_m3=log[4],
                     rationed_m3=extra[0],shared_m3=extra[1],bids=int(extra[2]),overlap=int(extra[3]))
            record.append(r)
            if r['ok']:break
            transmission+=(.5 if arm=='half' else 1.)*(p-transmission)
    finally:
        so.audit_pointer(None)
    return r,y


def reverse(x):
    offsets=x['p']
    begin=np.repeat(offsets[:-1]+offsets[1:]-1,np.diff(offsets))
    index=begin-np.arange(len(x['nb']))
    return dict(nb=x['nb'][index],L=x['L'][index])


def control(so,x):
    so.epoch.restype=None
    so.epoch(ct.c_double(0))
    t=np.ones(len(x['q']))
    mask=(x['mode']==0)&(x['ocean']==0)
    for k in range(64):
        y,t,r=trial(so,x,mask,t)
        if ok(r):return dict(ok=True,**r),y
    raise ArithmeticError('control did not converge')


def main(src,model,fair=False):
    out=src/('c14' if fair else 'c12')
    compile_joint(src,model,out,fair)
    so=module(out/'joint.so')
    prior=module(src/('c12/joint.so' if fair else 'c11/clock.so'))
    zero=load(src/'c9/active1.so')
    xs=[read(src/f'c6/capture{j}.npz') for j in range(2)]
    rows=[];pairs=[];it=[]
    for j,x in enumerate(xs):
        depth=reorder(x)
        csr=reverse(x)
        np.testing.assert_array_equal(x['rec'],xs[1-j]['rec'])
        for t in (25000,2500,250,25,1):
            z={**x,'dt':float(t)}
            c={**z,'fast':np.zeros_like(z['fast'])}
            cache=np.zeros(len(x['q']),bool)
            a=call(zero,c)
            b,y=solve(so,c,'full',cache,[])
            assert b['ok'] and b['active']==0 and b['water_m3']==0
            for key in WRITES:assert a[key].tobytes()==y[key].tobytes(),key
            cache[:]=False
            if fair:
                ref,old=solve(prior,z,'full',cache.copy(),[])
                assert ref['ok']
            else:
                ref,old=control(prior,z)
            configs=[('native',{}),('other',dict(ord=xs[1-j]['ord'])),('by_depth',dict(ord=depth)),
                     ('neighbors',csr),('both',{**csr,'ord':depth})]
            for walk,change in configs:
                for arm in (['full','half','perturbed'] if walk=='native' else ['full']):
                    key=dict(capture=j,duration=t,order=walk,arm=arm)
                    trace=[]
                    r,y=solve(so,{**z,**change},arm,cache.copy() if walk!='native' else cache,trace)
                    it.extend({**key,**v} for v in trace)
                    rows.append({**key,**r})
                    if walk=='native' and arm=='full':
                        base,initial=r,y
                        other,compare=ref,old
                        kind='prior'
                    else:
                        other,compare=base,initial
                        kind=arm if walk=='native' else 'traversal'
                    if r['ok'] and other['ok']:
                        d=difference(y['bed'],compare['bed'])
                        pairs.append({**key,'comparison':kind,'max_m':d['maximum'],'node':d['argmax'],
                                      'above_um':d['over_um'],'above_mm':d['over_mm'],
                                      'flood_delta_m3':r['flood_m3']-other['flood_m3'],
                                      'export_delta_m3':r['export_m3']-other['export_m3']})
            for name,table in [('runs',rows),('pairs',pairs),('trace',it)]:
                with (out/f'{name}.csv').open('w') as f:
                    w=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
                    w.writeheader();w.writerows(table)
            print(j,t,len(rows),sum(v['ok'] for v in rows),float(base['flood_m3']),flush=True)


if __name__=='__main__':
    assert len(sys.argv)==3 or (len(sys.argv)==4 and sys.argv[3]=='--fair')
    main(Path(sys.argv[1]),Path(sys.argv[2]),len(sys.argv)==4)

