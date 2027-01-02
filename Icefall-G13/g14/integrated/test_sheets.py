"""I6 checks. Run before formation. No terrain observations needed."""
from pathlib import Path
import argparse,ctypes as ct,sys,importlib.util
import numpy as np
from scipy.optimize import brentq
from sheetbuild import identify,invoke,ptr
from audit import SEEDS,write,digest
import sheetrock as rock

D=ct.c_double
def world(path,key):
    spec=importlib.util.spec_from_file_location(key,path/'build/engine/world.py')
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def geology(a,b,s):
    # Same material points at two uplift levels and two cover amounts.
    m=a.Geology(s)
    n=b.Geology(s)
    for name in m.keys:
        np.testing.assert_array_equal(getattr(m,name),getattr(n,name))
    for x,y in zip(m.faults,n.faults,strict=True):
        for name in x:np.testing.assert_array_equal(x[name],y[name])
    r=np.random.default_rng(s+1)
    xy=r.uniform(3600.,32000.,size=(640,2))
    u=r.uniform(0.,1000.,size=len(xy))
    z=r.uniform(-1800.,0.,size=len(xy))
    g=n.at(xy)
    h=m.at(xy)
    z[:320]=g['zu'][:320]+g['warp'][:320]+5.
    z[320:]=g['zu'][320:]+g['warp'][320:]-450.
    orig=m.rock(h,z+u,u)
    modern=n.rock(g,z+u,u)
    edges,scale=n.strata
    phase,ids,base,offset=g['_sheet']
    assert np.all((ids<0)==orig[2]) and orig[2].sum()==320
    for x,y in zip(orig,modern):
        np.testing.assert_array_equal(x[orig[2]],y[orig[2]])
    k=ids>=0
    np.testing.assert_allclose(modern[0][k],base[k]*scale[ids[k]],rtol=2.e-14)
    np.testing.assert_allclose(modern[1][k]/orig[1][k],np.sqrt(orig[0][k]/modern[0][k]),rtol=2.e-14)
    perm=r.permutation(len(xy))
    for sediment,up in [(0.,800.),(290.,-25.)]:
        h=n.at(xy[perm])
        elevated=u[perm]+up
        test=n.rock(h,z[perm]+elevated+sediment-sediment,elevated)
        np.testing.assert_array_equal(h['_sheet'][1],ids[perm])
        for x,y in zip(test,modern):np.testing.assert_allclose(x,y[perm],rtol=1.e-11)
    angle=m.strike
    along=np.array([np.cos(angle),np.sin(angle)])
    normal=np.array([-along[1],along[0]])
    assert np.allclose(rock.across(xy+100*along,angle),rock.across(xy,angle),atol=1.e-11)
    moved=rock.across(xy+100.*normal,angle)
    for dip in (rock.TAN,-rock.TAN):
        np.testing.assert_allclose(rock.phase(z+100*dip,g['warp'],moved,dip),
             rock.phase(z,g['warp'],rock.across(xy,angle),dip),atol=1.e-10)
    widths=np.diff(edges)/rock.SCALE
    assert widths.min()>=20. and widths.max()<=200.
    np.testing.assert_array_equal(rock.assign(edges[1:],edges),np.arange(len(scale)))
    return dict(seed=s,cover=320,crystal=320,changed=int((orig[0]!=modern[0]).sum()),
                min_m=widths.min(),max_m=widths.max(),lower=edges[0],upper=edges[-1])

def integral(h,d,edges,factor,primary,base,frac,rotten):
    # Intersect a single interval with every stratum. No iterative stepping.
    thick=np.maximum(0.,np.minimum(h,edges[1:])-np.maximum(h-d,edges[:-1]))
    if abs(thick.sum()-d)>1.e-9:raise ValueError('outside')
    v=factor*base
    coeff=v+frac*np.maximum(0.,rotten-v)
    at=np.searchsorted(edges,h)-1
    return (thick/coeff).sum()*coeff[at]/primary

def curves(so):
    r=np.random.default_rng(170102)
    worst=0.
    longest=0
    for i in range(800):
        base=r.uniform(.3,5.)
        frac=r.random()
        edges=np.r_[0.,np.cumsum(r.uniform(.5,66.,40))]
        factor=np.exp(r.normal(0.,.4,40))
        k=int(r.integers(1,40))
        h=r.uniform(edges[k],edges[k+1])
        d=r.uniform(0.,h) if i%3 else h-edges[int(r.integers(0,k+1))]
        v=np.zeros(3)
        code=so.work_curve(40,ptr(edges),ptr(factor),D(4.),k,D(h),D(d),D(.3),D(base),D(frac),ptr(v))
        if code<0:raise ValueError(code)
        if not (edges[code]-1.e-10<=h-d<=edges[code+1]+1.e-10):raise ValueError('wrong unit')
        exact=integral(h,d,edges,factor,.3,base,frac,4.)
        error=max(abs((d-v[1])/v[0]-exact),abs(v[2]-exact))
        worst=max(worst,error)
        longest=max(longest,k-code)
        if error>1.e-8:raise ArithmeticError(error)
    assert so.work_curve(40,ptr(edges),ptr(factor),D(4.),k,D(h),D(h+1.),D(.3),D(base),D(frac),ptr(v))==-1
    return dict(cases=800,most_boundaries=longest,max_abs_error=worst)

def column(so,old):
    def call(edges,factors,h,dt,source=0.,Q=10.,legacy=False):
        v=lambda x:np.array([x,x],dtype='f8')
        kr=.45
        rec=np.array([1,1],dtype='i4')
        order=np.array([1,0],dtype='i4')
        bed=np.array([30.,0.])
        loose=np.array([2.,0.])
        ocean=np.array([0,1],dtype='u1')
        book=np.zeros(8)
        hist=np.zeros(6)
        output=np.zeros(2)
        args=[2,rec,v(5.),order,v(10.),ocean,ocean*0,v(0.),v(Q),v(kr),v(1.8),D(5.),v(2.),
          D(.5),D(dt),v(0.),np.array([source,0.]),D(1200.),bed,loose,output,book,None,None,None,v(0.),
          v(0.),v(0.),v(0.),hist]
        pointers=[x.ctypes.data_as(ct.c_void_p) if isinstance(x,np.ndarray) else x for x in args]
        if legacy:
            code=old.fluvial13(*pointers)
            return np.r_[bed,loose,output,book],{}
        j=np.searchsorted(edges,h)-1
        code,result=invoke(so.sheet_fluvial,pointers,v(h),np.array([j,j],dtype='i4'),v(1.),v(-5.),v(0.),
                edges,factors,4.)
        if code>=12:raise ValueError(('pass ceiling',code))
        def residual(c):
            work=min(c,2.)/1.8+integral(h,max(0.,c-2.),edges,factors,kr,1.,0.,4.)
            P=0. if Q<=.001 else np.sqrt(Q)*(1.-np.exp(-Q/2.))/5.
            return work/dt+(source+10.*c/dt)/(5.*Q)-P*(30.-c)
        expected=brentq(residual,0.,30.)
        np.testing.assert_allclose(bed[0],30.-expected,rtol=1.e-10,atol=1.e-11)
        assert abs(loose[0]-max(2.-expected,0.))<1.e-9
        assert abs(10.*expected+source*dt-output.sum())<1.e-8 and book[4]==0.
        assert abs(book[0]+book[1]-book[2])<1.e-8
        assert result['peak_defect_m']<1.e-9
        result.update(cut_m=30.-bed[0],iterations=code,expected_m=expected,export_m3=output.sum())
        return np.r_[bed,loose,output,book],result
    e=np.arange(0.,64.,2.)
    one=np.ones(len(e)-1)
    f=np.resize([.7,1.15,.85,1.25],len(one))
    report={}
    for name,dt,inflow,q in [('water_off',2.,0.,.001),('stock',.1,0.,10.),('two',.8,0.,10.),
                    ('loose_only',.04,0.,10.),('single',.35,0.,10.),
                    ('many',25.,0.,10.),('loaded',25.,1.5,10.)]:
        params=(45.,dt,inflow,q)
        a=call(e,one,*params)[0]
        np.testing.assert_array_equal(a,call(e,one,*params,legacy=True)[0])
        _,report[name]=call(e,f,*params)
    # Retain exact-zero results. Evaluate the inherited cancellation error in
    # units of the spacing at the opening absolute bed elevation.
    dry=report['water_off']
    dry['exact_no_export']=dry['export_m3']==0.
    dry['exact_no_cut']=dry['cut_m']==0.
    dry['spacing_m']=np.spacing(30.)
    dry['cut_in_ulp']=dry['cut_m']/np.spacing(30.)
    dry['same_as_C7']=True
    dry['runoff_check']=[]
    for dt in (.125,.25,.5,1.,2.,4.,8.,16.,32.,64.,128.):
        args=(e,one,45.,dt,0.,.001)
        state,info=call(*args)
        np.testing.assert_array_equal(state,call(*args,legacy=True)[0])
        dry['runoff_check'].append([dt,info['cut_m'],info['export_m3']])
    if report['many']['max_transitions']<3:raise ValueError('weak controls')
    assert 0.<report['loose_only']['cut_m']<2.
    assert report['stock']['cut_m']>2. and report['stock']['max_transitions']==0.
    assert report['single']['max_transitions']==1.
    assert report['two']['max_transitions']==2.
    assert report['loaded']['cut_m']<report['many']['cut_m']
    return report

def run(w,out):
    receipt=identify(w)
    so=ct.CDLL(str(w.resolve()/'c7/sheets.so'))
    old=ct.CDLL(str(w.resolve()/'c7/column0.so'))
    test=curves(so)
    print(test,flush=True)
    result=column(so,old)
    print([(k,v['cut_m'],v['max_transitions']) for k,v in result.items()],flush=True)
    a=world(w.parent/'contact','world5')
    b=world(w,'world6')
    rocks=[geology(a,b,s) for s in SEEDS]
    print(rocks,flush=True)
    write(out,dict(code=digest(Path(__file__)),receipt=receipt,curves=test,flow=result,rocks=rocks))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
