"""Disaggregate expected canopy mortality by direction on the native mesh."""
import sys,argparse
from pathlib import Path
import numpy as np
from audit import HOME,SEEDS,digest,write
sys.path.insert(0,str(HOME/'g14/ecology'))
import observer,storms

def sectors(a,case):
    weather=storms.Weather(a)
    dx=case.exposure_dx
    z,sea=weather.grid(dx)
    shape=storms.fit(*storms.DAYS[case.station])[0]
    result=[]
    angles=[]
    for angle,weight in storms.winds(case):
        marine,horizon=storms.exposure(z,sea,angle,dx,case.adjust)
        scale=storms.local_scale(marine,horizon,case.station)
        loss=np.interp(scale,*storms.injury_table(shape,case.onset))
        result.append(weather.project(weight*case.efficiency*loss,dx))
        angles.append(angle)
    damage=np.array(result)
    total=damage.sum(axis=0)
    if np.any((total>=1.)|(total<0.)) or not np.isfinite(total).all():
        raise ArithmeticError('conditional hazard')
    scale=np.divide(-365.*np.log1p(-total),total,out=np.full_like(total,365.),where=total>0.)
    return np.asarray(angles),damage*scale

def assemble(w,s,out):
    if s not in SEEDS:raise ValueError('development seed')
    raw=w/'primary'/str(s)/'stage6.npz'
    cover=w/'audits'/str(s)/'cover.npz'
    key=digest(raw)
    with np.load(cover) as f:
        if str(f['input_sha256'])!=key:raise ValueError('terrain mismatch')
        forest=f['forest'].astype(float)
    a=observer.snapshot(w/'primary',s)
    case=storms.Scenario()
    bearings,parts=sectors(a,case)
    h=parts.sum(axis=0)
    t=next(storms.Weather(a).hazards({'central':case}))[1][0]
    np.testing.assert_allclose(h,t,atol=1.e-13,rtol=1.e-12)
    tri,xy=a.mesh.tri,a.mesh.xy
    v=xy[tri[:,1]]-xy[tri[:,0]]
    u=xy[tri[:,2]]-xy[tri[:,0]]
    area=.5*(v[:,0]*u[:,1]-v[:,1]*u[:,0])
    if (area<=0.).any():raise ValueError('orientation')
    weights=np.bincount(tri.ravel(),np.repeat(area/3.,3),minlength=len(xy))
    water=(a.last['ocean']!=0)|(a.last['mode']!=0)
    available=forest*weights
    annual=available*h
    result=dict(seed=s,input=key,cover=digest(cover),code=digest(Path(__file__)),
        weather=digest(Path(storms.__file__)),sectors_deg=bearings,
        highest_departure=float(np.max(abs(h-t))),total_forest_m2=available.sum(),
        annual_exposed_forest_m2=annual.sum(),annual_wet_ice_sea_m2=annual[water].sum(),
        by_sector_m2=parts@available,annual_risk_quantiles=np.percentile(h[forest>.01],[0,10,50,90,99,100]),
        control_area_m2=float(weights.sum()),projected_minus_voronoi_m2=(weights-a.mesh.area)@forest)
    out.mkdir(exist_ok=False,parents=True)
    with (out/'wind.npz').open('xb') as f:
        np.savez_compressed(f,input=key,cover=digest(cover),theta=bearings,risk=parts,weights=weights)
    result['wind']=digest(out/'wind.npz')
    write(out/'wind.json',result)
    print(s,result['total_forest_m2'],annual.sum(),annual[water].sum(),result['annual_risk_quantiles'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    assemble(**vars(p.parse_args()))
