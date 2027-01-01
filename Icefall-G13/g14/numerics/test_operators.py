"""Manufactured controls for the two novel operators and inherited gravity solve."""
from trial import BRANCH, LAB
import ctypes as ct
import json
import numpy as np
import form

lib=form.lib
v,d=form.v,form.d
lib.clock_test.restype=None


def first(n, lo, hi, bound, rate):
    a=np.empty(n)
    lib.clock_test(n,ct.c_uint64(0x7ba8c4fa),d(lo),d(hi),d(bound),d(rate),v(a))
    return a


def clock():
    n=100000
    result=[]
    for a,b,maximum,hazard in ((-22000.,-21500.,1./2500.,1./2500.),
                                (-22000.,-21500.,1./2500.,.0001),
                                (-69.,75.,.06,.003),(-100.,100.,.06,0.)):
        base=first(n,a,b,maximum,hazard)
        times=np.linspace(a,b,9)
        one=np.full(n,np.inf)
        for s,e in zip(times,times[1:]):
            one=np.minimum(one, first(n,s,e,maximum,hazard))
        assert np.array_equal(base,one)
        where=np.isfinite(base)
        assert np.all((base[where]>=a)&(base[where]<b))
        p=-np.expm1(-hazard*(b-a))
        error=abs(where.sum()-n*p)
        # A consistency sentinel only. Sample agreement is not a model calibration.
        assert error<=5.*np.sqrt(n*p*(1.-p))
        result.append(dict(years=b-a,rate=hazard,n=n,expected_probability=p,
                           measured_probability=float(where.mean()),mismatch_count=int((one!=base).sum())))
    return result


def segment(source=3.,sink=7.,gradient=1.,speed=1.,theta=0.):
    """Two 1 m centres, face width 1 m. Deliberately unequal areas."""
    p=np.array([0,1,2],np.int32)
    nb=np.array([1,0],np.int32)
    u=np.ones(2)
    x,y=np.cos(theta),np.sin(theta)
    xy=np.array([[0.,0.],[x,y]])
    A=np.array([source,sink])
    bed=np.array([gradient-8.,0.])
    H=np.array([8.,0.])
    active=np.array([True,False])
    return p,nb,u,u,xy,A,bed,H,active,u*x*speed,u*y*speed


def ride(data,dt,stock):
    book=np.zeros(4)
    code=lib.ride(2,*map(v,data),d(dt),v(stock),v(book))
    assert code==0 and np.all(book>=0) and np.all(stock>=0)
    return book


def advection():
    for c in [dict(speed=0.),dict(speed=-1.),dict(gradient=-1.),dict(gradient=0.)]:
        stock=np.array([2.,1.])
        assert not ride(segment(**c),500.,stock).any()
        assert np.array_equal(stock,[2.,1.])
    data=segment()
    assert not ride(data,500.,np.zeros(2)).any()
    exact=2.*np.exp(-1.)
    errors=[]
    for n in [1,2,4,8,16,32,64]:
        stock=np.array([2.,0.])
        for _ in range(n):
            ride(data,3./n,stock)
        assert abs(stock@data[5]-6.) < 1.e-12
        assert abs(stock[0]-2./(1.+1./n)**n) < 1.e-12
        errors.append(float(abs(stock[0]-exact)))
    assert all(x>y for x,y in zip(errors,errors[1:]))
    for angle in np.linspace(-np.pi,np.pi,37):
        stock=np.array([2.,0.])
        ride(segment(theta=angle),3.,stock)
        assert np.max(abs(stock-[1.,3./7.])) < 1.e-12
    stock=np.array([2.,0.])
    extreme=ride(data,3.e8,stock)
    assert abs(stock@data[5]-6.)<1.e-12
    assert extreme[2]==1.e8
    return dict(levels=[1,2,4,8,16,32,64],absolute_error_m=errors,
                max_Courant=extreme[2],rotation_cases=37,no_flux_cases=5)


def relax():
    data=segment(gradient=1.)
    p,nb,L,_,_,A,bed,H,*_=data
    book=np.zeros(2)
    stock=np.array([1.,0.])
    def energy():
        return float((stock*A)@(bed+H+.5*stock))
    before=energy()
    n=lib.equilibrate(2,*map(v,(p,nb,L,A,bed,H,stock)),d(.68),d(.001),v(book))
    expected=(2.-.68)/(1./A[0]+1./A[1])
    assert n>=0 and abs(expected-book[0])<1.e-12 and np.all(stock>=0.)
    assert abs(book[1]-before+energy())<1.e-12 and book[1]>0
    assert abs(stock@A-3.)<1.e-12
    final=bed+H+stock
    assert abs(final[0]-final[1]-.68)<1.e-12
    return dict(moved_m3=book[0],loss_m4=book[1],residual_m3=stock@A-3.)



def lake():
    from material import shore_masks, shore_width
    # Unit strip, 4 unequal bed levels, two central nodes covered by grounded ice.
    # The low central bed is accessible from an uphill exposed donor, so just
    # suppressing mobility at the covered node would still change it.
    p=np.array([0,1,3,5,6],np.int32)
    nb=np.array([1,0,2,1,3,2],np.int32)
    src=np.repeat(np.arange(4),np.diff(p))
    oc=np.zeros(4,np.uint8)
    edge=np.ones(6)
    sea=np.array([0.,10.,2.,0.])
    bed0=np.array([4.,1.,0.,2.])
    stage=np.full(4,12.)
    mode=np.array([2,1,2,2],np.uint8)
    covered,lakes=shore_masks(oc,mode,sea,stage,bed0)
    assert np.array_equal(covered,[False,True,True,False])
    assert np.array_equal(lakes,[True,False,False,True])
    A=np.ones(4)
    zero=np.zeros(4)
    def solve(mob,width):
        sed=np.full(4,12.)
        bed=bed0.copy()
        rec=np.zeros(8)
        code=lib.spread_pc(4,*map(v,(p,nb,edge,width,A,mob,zero)),d(1.),900,
                           v(bed),v(sed),d(1.),v(rec))
        assert code>=0 and abs((bed-bed0)@A)<1.e-10
        return bed
    native=solve(6.+zero,edge)
    donor=solve(lakes*6.,edge)
    shield=solve(lakes*6.,shore_width(covered,src,nb,edge))
    assert np.max(abs(native[covered]-bed0[covered]))>.01
    assert np.max(abs(donor[covered]-bed0[covered]))>.01
    assert np.array_equal(shield,bed0)
    open_ground,open_lakes=shore_masks(oc,mode,zero,stage,bed0)
    open_bed=solve(open_lakes*6.,shore_width(open_ground,src,nb,edge))
    assert np.array_equal(open_bed,native)
    dry=shore_masks(oc,np.zeros(4,np.uint8),zero,bed0,bed0)[1]
    assert not dry.any()
    from material import pond_head
    from types import SimpleNamespace
    M=SimpleNamespace(N=4,p=p,nb=nb,L=edge,rim=np.array([1,0,0,0],np.uint8))
    profile=np.array([-2.,.3,1.1,2.8])
    dry,old=pond_head(lib,v,d,M,profile,zero,-1.)
    assert not dry.any()
    profile[2]-=.3
    dry,new=pond_head(lib,v,d,M,profile,zero,-1.)
    assert not dry.any() and old[2]-profile[2]>.08 and new[2]==profile[2]
    profile[2]=0.
    wet,head=pond_head(lib,v,d,M,profile,zero,-1.)
    assert wet[2] and head[2]==.3 and wet.sum()==1
    return dict(legacy_m=native.tolist(),covered_donor_only_m=donor.tolist(),
                two_sided_m=shield.tolist(),all_exposed_m=open_bed.tolist())

if __name__=='__main__':
    report=dict(clock=clock(),transport=advection(),gravity=relax(),lake=lake())
    print(json.dumps(report, indent=2))
    (LAB/'unit.json').write_text(json.dumps(report,indent=2,allow_nan=False))
