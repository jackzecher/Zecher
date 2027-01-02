"""C7: manufactured columns and tributaries. No terrain inputs needed."""
import sys
from pathlib import Path
import numpy as np
from column import load,call,close


def setup(heights,rec,sed=1.,kr=4.e-5,kS=1.e-3,datum=0.):
    n=len(rec)
    a=lambda z:np.broadcast_to(np.array(z,dtype='f8'),(n,)).copy()
    z=a(heights)+datum
    return dict(rec=np.array(rec,'i4'),length=a(100),ord=np.arange(n,dtype='i4'),area=a(10000),
      ocean=np.arange(n,dtype='i4').astype('u1')*0+(np.arange(n)==0).astype('u1'),
      mode=np.zeros(n,'u1'),w=z.copy(),q=a(1.e6),Kr=a(kr),Ks=a(kS),Kt=.001,
      qc=a(1000.),m=.5,dt=100.,gl=a(0),extra=a(0),trap=1200.,bed=z,sed=a(sed),
      out=a(0),book=np.zeros(8),p=np.zeros(n+1,'i4'),nb=np.empty(0,'i4'),L=np.empty(0),
      fast=a(0),hist=a(0),age=a(0),freq=a(0),floodlog=np.zeros(6))


def residual(x,y):
    # Independent, direct downstream summation with no affine elimination.
    cost=[];flux=np.zeros(len(x['rec']))
    for i in range(len(flux)-1,0,-1):
        j=x['rec'][i]
        d=x['bed'][i]-y['bed'][i]
        E=min(d,x['sed'][i])/x['Ks'][i]+max(d-x['sed'][i],0.)/x['Kr'][i]
        np.testing.assert_allclose(y['sed'][i],max(0.,x['sed'][i]-d),atol=1.e-11)
        q=x['q'][i]
        power=q**x['m']*(-np.expm1(-q/x['qc'][i]))*(y['bed'][i]-y['bed'][j])/x['length'][i]
        outgoing=flux[i]+x['extra'][i]+x['area'][i]*d/x['dt']
        assert outgoing>=-1.e-10
        flux[j]+=outgoing
        cost.append(E/x['dt']+outgoing/(q*x['Kt'])-power)
    np.testing.assert_allclose(flux[0]*x['dt'],y['out'][0],rtol=2.e-12,atol=1.e-8)
    ledger=close(x,y)
    assert abs(ledger['residual_m3'])<1.e-7
    np.testing.assert_allclose(cost,0.,atol=5.e-10)
    return max(map(abs,cost))


def test(original,revised):
    n=0; worst=0.;jumps=[]
    for kr in (4.e-5,.001,.002):
        for cover in (0.,1.,2.):
            for offset in (0.,250.,-400.):
                for force in (0.,100.):
                    history=[]
                    for e in (-1.e-7,0.,1.e-7,1.,4.):
                        if cover==0 and e<0:continue
                        # At the transition the power available for erosion exactly pays for the soil.
                        start=(20.1*cover+e+force/1000.)/10.
                        x=setup([0.,start],[0,0],sed=cover,kr=kr,datum=offset)
                        x['extra'][1]=force
                        y=call(revised,x)
                        expected=cover+e/(20.1 if e<=0 else 10.1+.01/kr)
                        d=x['bed'][1]-y['bed'][1]
                        assert abs(expected-d)<1.e-10,(d,expected)
                        worst=max(worst,residual(x,y));n+=1
                        if cover==1. and kr<.001 and force==offset==0. and abs(e)<1.e-6:
                            history.append((e,x['bed'][1]-call(original,x)['bed'][1],d))
                    if history:jumps.append(history)
    # A receiver with two donors. Also test a sediment-rich load that aggrades the outlet.
    for force in (0.,22000.,75000.):
        x=setup([0,2.,6.,10.],[0,0,1,1],sed=[0.,.2,.1,3.])
        x['extra'][1]=force
        x['q'][1]=2e6
        y=call(revised,x);worst=max(worst,residual(x,y));n+=1
        assert (y['bed'][1]>x['bed'][1])==(force==75000.)
    assert len(jumps)==1 and jumps[0][-1][1]-jumps[0][0][1]>.03
    print(n,'cases, peak absolute power residual',worst,flush=True)
    print('excess, legacy cut, proposed cut',jumps[0],flush=True)

if __name__=='__main__':
    a,b,r=map(Path,sys.argv[1:])
    for j,p in enumerate((a/'engine/land.so',b/'full1/portable.so')):
        test(load(p),load(r/f'column{j}.so'))
