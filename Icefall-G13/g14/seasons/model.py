"""Reconstruct an annual state, then integrate daily fluxes conservatively."""
from pathlib import Path
from types import SimpleNamespace as NS
import sys,hashlib
import numpy as np
import weather
import daily
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ecology'))
from aquifer import material,recharge

def sha(file):
    with file.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def terrain(raw,saved,seed):
    identity=sha(raw)
    with np.load(saved,allow_pickle=False) as prev:
        if identity!=str(prev['input_sha256']):raise ValueError('stale aquifer')
        annual=prev['Q']; fast=prev['fast'];returns=prev['returns']
        depth=prev['depth'];basin=prev['basin']
    with np.load(raw,allow_pickle=False) as f:
        if int(f['seed'])!=seed or f['t']!=0:raise ValueError('incorrect history')
        xy,tri,bed=f['xy'],f['tri'],f['f_bed']
        rain,cal=weather.directions(xy,tri,bed,f['R'])
        ocean=f['l_ocean'].astype(bool)
        rec,mode,order,stage=f['l_rec'],f['l_mode'],f['l_ord'][::-1].copy(),f['l_w']
        ice=np.where(mode==1,.9*f['l_H'],0.)
        area=f['area']*(~ocean)
        sediment=f['f_sed']
        width,p,adj,ds=f['fw'],f['p'],f['nb'],f['L']
        legacy,quick=f['l_Q'],f['l_Qfast']
        length=f['l_len']
    order_idx=np.empty_like(order)
    order_idx[order]=np.arange(len(order))
    if (order_idx[~ocean]>=order_idx[rec[~ocean]]).any():raise ValueError('surface cycle')
    slow=recharge(legacy,quick,rec,ocean)
    frozen=daily.accumulate(order,rec,ocean,slow+fast)
    np.testing.assert_allclose(frozen[~ocean],legacy[~ocean],rtol=1e-11,atol=1e-5)
    np.testing.assert_allclose(daily.accumulate(order,rec,ocean,fast+returns),annual,rtol=1.e-11,atol=1.e-5)
    group,footprint,volume,sill=daily.lakes(order,rec,mode,area,bed,stage,p,adj,width)
    pond=mode==2
    fixed=ocean|pond
    cap=np.where(ocean,0.,np.where(pond,stage,bed))
    if np.any(depth[fixed]!=0):raise ValueError('subsurface outlet head')
    coeff,decay=material(sediment)
    i=np.repeat(np.arange(len(area),dtype=np.int32),np.diff(p))
    mask=(i<adj)&~(fixed[i]&fixed[adj])
    i=i[mask]
    j=adj[mask]
    g=width[mask]/ds[mask]*(2./(1./coeff[i]+1./coeff[j]))
    if np.min(g)<=0:raise ValueError('nonpositive face')
    # Unknown mobile porosity. Interpolate between weathered rock and
    # thick loose deposits. No water held at fixed one-way outlets.
    cover=sediment/(sediment+.25)
    sy=.02+.18*cover
    scale=sy*area
    inv=np.divide(1.,scale,where=~fixed,out=np.zeros_like(scale))
    soil=~fixed&(mode!=1)
    # Cap bucket at rooting depth, NOT total thickness of a delta.
    fc=np.where(soil,.015+.15*np.minimum(1.,sediment),0.)
    zp=np.maximum(0.,bed+ice/.9)
    pet=np.maximum(.07,.61-.00022*zp)*np.where(pond,1.,.45+.55*cover)
    alpha=(.18+.65*cover)/(1.+.4*(weather.WEIGHTS@rain))
    tracked=(~ocean)&(mode==0)
    area_in=daily.accumulate(order,rec,ocean,area)
    mouths=tracked&ocean[rec]&(area_in>=1.e6)&(legacy>.03*31560000.)
    drawn=(annual>=.008*31560000.)&(~ocean)&(mode!=1)
    first=drawn&(np.bincount(rec[drawn],minlength=len(area))==0)
    top=int(np.argmax(np.where(first,annual,-1.)))
    if not first[top]:raise ValueError('no visible link')
    upstream=np.where((~ocean)&(rec==top))[0]
    # Select full daily archives independently of transient response. Include
    # unexposed links and at least a factor two either side of the old cutoff.
    obs=np.flatnonzero((~ocean)&((annual>=.004*31560000.)|(legacy>=.004*31560000.)|mouths))
    obs=np.union1d(obs,np.r_[upstream,top])
    # Ocean elevations and temperatures are not meaningful. No rain there.
    rain[:,ocean]=0.
    cal.update(input_sha256=identity,mobile=int((~fixed).sum()),edges=len(i),
               land_m2=area.sum(),lake_bodies=int((footprint>0).sum()),initial_lake_m3=volume.sum(),
               annual_error_m3=float(abs(frozen[~ocean]-legacy[~ocean]).max()),nodes=len(area),
               area_above_ice_m2=area[mode==1].sum(),first=top,first_prev_annual=annual[top]/31560000.,
               upstream=upstream.tolist(),mouths=np.flatnonzero(mouths).tolist(),traces=len(obs))
    return NS(seed=seed,order=order,rec=rec,mode=mode,area=area,bed=bed,stage=stage,elev=zp,xy=xy,
              rain=rain,cap=cap,ci=inv,fixed=fixed,sea=ocean,decay=decay,i=i,j=j,g=g,mouth=basin,
              root=group,footprint=footprint,volume=volume,sill=sill,fc=fc,pet=pet,alpha=alpha,
              ice0=ice,water0=-depth*scale,info=cal,tracked=tracked,obs=obs,first=top,upstream=upstream,
              length=length,annual=annual,legacy=legacy,area_in=area_in)

def start(m,*,dry=False):
    n=len(m.area)
    return NS(snow=np.zeros(n),ice=m.ice0.copy(),plant=m.fc*(0. if dry else .7),
              water=m.water0.copy(),pond=m.volume*(0. if dry else 1.))

def scratch(m):
    return NS(**{k:np.empty_like(m.area) for k in ['quick','slow','returns','q']})

KEYS='precip et snow_change ice_change root_change surface_input recharge snowfall snowmelt icemelt snow_area gw_change seepage subsurface_gross cross_basin pond_change pond_et ocean direct'.split()
MONTH_DAILY=weather.seasonal()[0]
# Potential losses follow normalized daylight and temperature. Registered
# annual projected amount is unchanged by the calendar.
doy=(np.arange(365)+90)%365+1
decl=.409*np.sin(2*np.pi*doy/365-1.39)
latitude=np.deg2rad(-46.7)
daylight=np.arccos(-np.tan(latitude)*np.tan(decl))
WEIGHT=(daylight*np.sin(latitude)*np.sin(decl)+np.cos(latitude)*np.cos(decl)*np.sin(daylight))*(MONTH_DAILY+28.1)
WEIGHT/=WEIGHT.sum()

def advance(m,x,y,today,d,*,substeps=1,reverse=False,delay=True,conduct=None):
    month,direction,depth,temp=today
    a=.5*(weather.HI[int(month)-1]-weather.LO[int(month)-1])
    dt=1./substeps
    totals=np.zeros(len(KEYS))
    q=np.zeros_like(m.area)
    pet=WEIGHT[d%365]*m.pet
    g=m.g if conduct is None else conduct
    for s in range(substeps):
        flux=daily.columns(depth*dt,temp,a,dt,m.rain[int(direction)],m.elev,m.area,
                           m.fc,pet,m.alpha,x.snow,x.ice,x.plant,y.quick,y.slow)
        aq=daily.aquifer(dt,bool((d*substeps+s)%2)^reverse,m.i,m.j,g,m.cap,m.ci,m.decay,
                         m.fixed,x.water,y.slow,y.returns,m.mouth)
        flow=daily.route(m.order,m.rec,m.sea,y.quick,y.returns,y.q,m.root,m.footprint,
                         m.volume,m.sill,dt,pet,x.pond,delay)
        flux[10]*=dt
        totals+=np.r_[flux,aq,flow]
        q+=y.q
    return q/86400.,totals

def verify(t):
    p,e,s,i,r,f,h,a,sm,im,_,gw,return_,_,_,lake,ep,out,direct=t
    errors=np.array([p-e-s-i-r-f-h,a-sm-s,i+im,h-gw-return_,f+return_-lake-ep-out,
                     p-e-s-i-r-gw-lake-ep-out])
    if (not np.isfinite(t).all() or np.min(t[[0,1,5,6,7,8,9,10,12,13,14,16,17,18]])<0
        or abs(errors).max()>2.e-5+2.e-10*max(p,out) or direct>out+1.e-7):
        raise ArithmeticError((errors,t))
    return errors
