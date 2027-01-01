"""Executable unit and negative controls for B1. Synthetic inputs are never scored."""
import numpy as np
import evaluate as ev
def check_d8():
    z=np.broadcast_to(np.arange(13,0,-1),(11,13)).astype(float)
    r,a,g=ev.d8(z,60)
    np.testing.assert_allclose(g[:,:-1],1/60)
    np.testing.assert_allclose(a,np.broadcast_to(np.arange(1,14)*.0036,z.shape))
    assert (r[:,-1]==-1).all()
    flat=np.ones((5,5))
    assert (ev.d8(flat,60)[0]==-1).all()
    flat[2,2]=0
    r,a,g=ev.d8(flat,60)
    assert r[2,2]==-1 and np.isclose(a[2,2],.0036*9)
    assert np.isclose(g[1,1],1/(60*np.sqrt(2)))
    try: ev.accumulate(np.array([[1,0]]),np.ones((1,2),bool),60)
    except ValueError:pass
    else:raise AssertionError('cycle was accepted')
def check_profiles():
    # A V of 1:2 side slope and minor longitudinal grade has exact 360 m rise.
    y,x=np.mgrid[0:120,0:101]
    z=1000.-y+np.abs(x-50.)*30.
    r,a,g=ev.d8(z,60)
    s,_=ev.profiles(z,r,a,60)
    assert len(s)>0
    np.testing.assert_allclose(s[:,4:6],360.,atol=1e-10)
def check_fine():
    ramp=np.broadcast_to(np.arange(600)*np.tan(np.deg2rad(31)),(600,600)).copy()
    row=ev.fine_metrics(ramp)
    assert row['bands']['20-35']['n']==520**2
    assert row['bands']['20-35']['p75_10m']<1e-10
    ramp[:240,:]=np.nan
    assert not ev.fine_metrics(ramp)['accepted']
    ramp[239,:]=0.
    row=ev.fine_metrics(ramp)
    assert row['accepted'] and row['interior']==(600-40-239-40)*520
    assert ev.fine_compare([],ev.fine_summary([]))['screens']['p75_2m']['screen']=='UNVERIFIED'
def check_masks():
    z=np.ones((7,7))
    z[1:4,5]=-1
    z[np.arange(4),np.arange(4)]=0.
    assert ev.open_ocean(z).sum()==4
    assert ev.patches(z==0,60)['largest_cells']==4
    z=np.full((384,384),100.)
    report,_,_=ev.macro(z)
    assert report['retained']==352**2 and report['D8_n']==0
    assert report['metrics']['median_D8_grade'] is None
    water=np.zeros_like(z)
    water[:,:192]=.05
    inv=ev.inventory(dict(z=z,water=water,sea=z<0,grass=np.ones_like(z)*.5,dx=60))
    assert inv['gentle']['largest_cells']==192*384 and inv['grass']['area_km2']==inv['gentle']['area_km2']
    assert inv['gentle_screen']=='PASS' and inv['steep_screen']=='FAIL'
if __name__=='__main__':
    for f in [check_d8,check_profiles,check_fine,check_masks]:
        f(); print(f.__name__,'ok')
