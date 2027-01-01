"""Opt-in daily reach stress tests. Static G13 drainage tree, no landscape writes.
See HYDROGRAPH.md for assumptions and limits. Run from the project root:
python validation/hydrograph.py runs/281115/stage6.npz --falls out/falls.json --out evidence/hydrograph
"""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):
    os.environ[key]='1'
import sys, csv, argparse, time, json, hashlib
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from numba import njit
from scipy.spatial import cKDTree
from scipy.special import ndtr
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'engine'),str(ROOT/'viewer')]
import form, world, export, sections

SEC=86400.
YEAR=3.156e7  # native rates use this convention, test year is exactly 365 d
TRACERS=['liquid_rain','snowmelt','ice_melt','initial_groundwater']
MONTHS=np.array([31,28,31,30,31,30,31,31,30,31,30,31])
MO=np.repeat(np.arange(12),MONTHS)
# Southland regional climatology. Only the monthly shapes/counts are borrowed.
P_WEIGHTS=np.array([722,455,595,533,597,487,424,464,551,640,548,700.])
WET_DAYS=np.array([16,13,15,15,15,14,14,15,17,18,16,16])
ET_WEIGHTS=np.array([130,97,69,32,13,5,7,19,42,78,104,126.])
WEATHER_SEED=74191

def weather():
    """One synthetic storm sequence per scenario, identical between sites."""
    rng=np.random.default_rng(WEATHER_SEED)
    def noise(rho):
        x=rng.standard_normal(365)
        for j in range(1,365):
            x[j]=rho*x[j-1]+(1-rho*rho)**.5*x[j]
        return x
    wet=noise(.55); raw=noise(.64); rain=np.zeros(365)
    for m,k in enumerate(WET_DAYS):
        days=np.flatnonzero(MO==m)
        storm=days[np.argsort(wet[days])[-k:]]
        w=rng.gamma(1.2,1.,size=k)
        rain[storm]=(w/w.sum())*(P_WEIGHTS[m]/P_WEIGHTS.sum())
    # Seasonal mean plus autocorrelated anomalies. Match the width of the
    # annual positive-degree-day temperature distribution used by world.py.
    season=5.2*np.cos((np.arange(365)-20)*2*np.pi/365)
    raw-=raw.mean(); raw-=season*(raw@season)/(season@season)
    air=season+raw*((5.6**2-season.var())/raw.var())**.5
    pet=(ET_WEIGHTS/ET_WEIGHTS.sum()/MONTHS)[MO]
    if not np.isclose(rain.sum(),1) or not np.isclose(pet.sum(),1):
        raise ArithmeticError('calendar weights')
    return rain,air,pet

def accum(r,o,x):
    out=np.empty(len(r),dtype='f8'); src=np.ascontiguousarray(x,dtype='f8')
    form.lib.accum(len(r),form.v(r),form.v(o),form.v(src),form.v(out))
    return out

def read(path):
    with np.load(path,allow_pickle=False) as z:
        a=NS(**{k:z[k] for k in ('xy','area','f_bed','f_sed','f_gw')})
        a.t=float(z['t']); a.seed=int(z['seed']); a.pitch=float(z['pitch'])
        a.chart=z['R']; a.last={k:z['l_'+k] for k in
                               ('ord','rec','Q','Qfast','ocean','len','w','H','mode','run')}
    a.mesh=form.Mesh.__new__(form.Mesh); a.mesh.N=a.n=len(a.xy); a.mesh.xy=a.xy
    a.f={'bed':a.f_bed,'sed':a.f_sed}; a.land=a.last['ocean']==0
    a.r=a.last['rec']; a.o=a.last['ord']; a.q=a.last['Q']/YEAR
    for x in (a.o,a.r):
        if x.dtype!=np.int32 or x.shape!=(a.n,) or x.min()<0 or x.max()>=a.n or not x.flags.c_contiguous:
            raise ValueError('invalid native index array')
    if a.xy.shape!=(a.n,2) or a.xy.dtype!=np.float64 or not a.xy.flags.c_contiguous:
        raise ValueError('invalid native coordinates')
    seq=np.arange(a.n,dtype='i4'); rank=np.zeros_like(seq); rank[a.o]=seq
    if not np.array_equal(rank[a.o],seq) or np.any(a.land&(rank[a.r]>=rank)) or np.any((~a.land)&(a.r!=seq)):
        raise ValueError('invalid drainage order or ocean root')
    if not all(np.isfinite(x).all() for x in (a.area,a.xy,a.chart,a.f_bed,a.f_sed,a.f_gw,*a.last.values())):
        raise ValueError('nonfinite input')
    if a.area.min()<=0 or a.f_gw.min() < -1e-10 or a.f_sed.min() < -1e-10:
        raise ValueError('invalid stores or areas')
    a.up=accum(a.r,a.o,a.area*a.land)
    a.native_error=float(np.max(np.abs(accum(a.r,a.o,a.last['run']*a.area*a.land)-a.last['Q'])))
    if a.native_error>1e-5:
        raise ValueError('archived local water contributions do not reproduce archived Q')
    a.sea=world.sealevel(a.t); a.cold=world.cold(a.t)
    a.rain=a.mesh.node(a.chart)*(1-.2*a.cold)
    a.dT=-form.PAR['dT']*a.cold**.8+(2.5 if a.t<-2.7e6 else 0.)
    a.lake=a.last['mode']==2
    a.ice=np.where(a.last['mode']==1,a.last['H'],0.)
    a.surf=np.maximum(a.f_bed+a.ice,a.last['w'])
    export.window(a)
    return a

def candidates(a,screen):
    """Same eligibility and ranking as viewer/falls.py, map each knot back
    through its own chain. An interpolated Q is not a new native supply."""
    (X,Y,Z,W,Q),R=export.rivers(a)
    X=X.astype(float)-a.ox; Y=Y.astype(float)-a.oy
    cand=[]
    for i,j,_ in R:
        if j-i<2:continue
        s=np.r_[0,np.cumsum(np.hypot(np.diff(X[i:j]),np.diff(Y[i:j])))]
        drop=Z[i:j]-np.interp(s+40,s,Z[i:j])
        cand.extend((float(drop[k]),i,j,i+int(k)) for k in np.flatnonzero((Q[i:j]>=.03)&(drop>8)))
    selected=[]
    for drop,i,j,k in sorted(cand,reverse=True):
        if not 120<X[k]<25480 or not 120<Y[k]<25480:continue
        if any(np.hypot(X[k]-X[h],Y[k]-Y[h])<=150 for _,_,_,h in selected):continue
        if len(selected)>=12 and drop<30: break
        selected.append((drop,i,j,k))
    if screen is not None:
        if len(screen)!=len(selected): raise ValueError('falls count mismatch')
        for h,(drop,i,j,k) in enumerate(selected):
            row=screen[h]
            if (int(row['rank'])!=h+1 or max(abs(X[k]-row['x']),abs(Y[k]-row['y']),
                                abs(drop-row['drop_over_40m']),abs(float(Q[k])-row['flow_m3s']))>.001):
                raise ValueError('falls.json does not match mesh and viewer origin')
    if not selected:return []
    active=np.flatnonzero((a.q>=.008)&a.land&(a.last['mode']==0))
    tree=cKDTree(a.xy[active]); out=[]
    for h,(drop,i,j,k) in enumerate(selected):
        event=(screen[h].get('event_1.0m') if screen is not None else None)
        x,y=event['release'][:2] if event else (X[k],Y[k])
        # Project only on the chain actually screened, then use the upstream
        # end of the containing native edge. Even vertices are native knots.
        p=np.c_[X[i:j],Y[i:j]]; d=np.diff(p,axis=0)
        t=np.clip(np.sum(d*([x,y]-p[:-1]),axis=1)/np.maximum(np.sum(d*d,axis=1),1.e-18),0,1)
        err=np.linalg.norm(p[:-1]+d*t[:,None]-[x,y],axis=1)
        best=int(err.argmin()); knot=best+t[best]
        idx=min(2*int((knot+1.e-7)//2),len(p)-3)
        dist,loc=tree.query(p[idx]+[a.ox,a.oy]); n=int(active[loc])
        if (err[best]>.01 or dist>.01 or
            np.linalg.norm(p[idx+2]+[a.ox,a.oy]-a.xy[a.r[n]])>.01):
            raise ValueError('release or native reach mismatch')
        out.append(dict(site='screen_%02d'%(h+1),node=n,rank=h+1,knot_viewer_m=[X[k],Y[k]],
                        target_viewer_m=[x,y],target_kind='screened release' if event else 'ranked knot',
                        drop_over_40m=drop,geometry=screen[h]['verdict_30m'] if screen is not None else 'not tested',
                        screened_height_m=event['height'] if event else None,
                        viewer_q_m3s=float(event['mean_q'] if event else Q[k]),
                        native_edge_fraction=float((knot-idx)/2),
                        upstream_endpoint_offset_m=float(np.linalg.norm(a.xy[n]-[a.ox+x,a.oy+y]))))
    return out

@njit
def condense(order,receiver,sea,mark,edge):
    """Nearest marked downstream node including self, and summed travel time."""
    dest=np.empty(len(order),np.int32); lag=np.zeros(len(order))
    for i in order:
        if mark[i]: dest[i]=i
        elif sea[i]: dest[i]=-1
        else:
            j=receiver[i]; dest[i]=dest[j]; lag[i]=edge[i]+lag[j]
    return dest,lag

def build(a,screen,include_screens=True):
    picks=candidates(a,screen) if include_screens else []
    # Keep all screened ranks, including failures, plus the main land-side outlet.
    coast=np.flatnonzero(a.land&~a.land[a.r])
    if len(coast)==0:raise ValueError('no land-side marine outlet')
    picks.append(dict(site='largest_basin',node=int(coast[a.up[coast].argmax()])))
    # One connected equal-stage segment ends when the receiver leaves it.
    # A lake split by the native tree is deliberately not reconnected here.
    end=a.lake&(~a.lake[a.r]|(np.abs(a.last['w']-a.last['w'][a.r])>1.e-6))
    if end.any():
        picks.append(dict(site='highest_flow_lake_outlet',node=int(np.where(end,a.q,-1).argmax())))
    icecoast=accum(a.r,a.o,a.ice*a.area*a.land)[coast]
    if icecoast.max()>0:
        picks.append(dict(site='largest_ice_store_basin',node=int(coast[icecoast.argmax()])))
    mark=np.zeros(a.n,bool)
    for s in picks: mark[s['node']]=True
    dest,_=condense(a.o,a.r,a.last['ocean'],mark,np.zeros(a.n))
    include=dest>=0
    record=mark.copy()
    # Fix every native channel cell as a routing boundary, even if no candidate
    # is recorded there. Adding a display target must never subdivide a reach.
    mark=include&(end|((a.q>=.008)&(a.last['mode']==0))|~a.land[a.r])
    if np.any(record&~mark):raise ValueError('requested site outside native hydrology')
    # Native friction closure for mapped channels. Lumped hillslope & ice
    # transport below the mapping threshold. Lake delay is handled at outlets.
    ch=np.flatnonzero(include&(a.q>=.008)&(a.last['mode']==0))
    edge=a.last['len']/.05/SEC
    edge[a.lake]=0.
    edge[a.ice>0]=a.last['len'][a.ice>0]/.20/SEC
    if len(ch):
        target=a.r[ch]; b=np.maximum(a.f_bed,a.last['w']-a.ice)
        slope=(b[ch]-np.where(a.land[target],b[target],a.sea))/np.maximum(.01,a.last['len'][ch])
        W,H,h=sections.solve(a.q[ch],a.last['Qfast'][ch]/YEAR,slope)
        velocity=a.q[ch]/((2/3)*W*np.sqrt(h/H)*h)
        edge[ch]=a.last['len'][ch]/velocity/SEC
    dest,cost=condense(a.o,a.r,a.last['ocean'],mark,edge)
    nodes=a.o[mark[a.o]][::-1].copy() # upstream stations first
    index=np.full(a.n,-1,np.int32); index[nodes]=np.arange(len(nodes))
    sub=np.flatnonzero(include); group=index[dest[sub]]
    r=a.r[nodes]; nxt=dest[r]; down=np.where(nxt<0,-1,index[nxt])
    if np.any((down>=0)&(down<=np.arange(len(nodes)))):raise ValueError('reduced graph cycle')
    lag=np.where(down<0,0.,edge[nodes]+cost[r])
    # Only equal-head water cells receive stage storage, not total lake catchment area.
    lac=a.area[sub]*a.lake[sub]
    area=np.bincount(group,lac,minlength=len(nodes))
    dead=np.bincount(group,lac*(a.last['w'][sub]-a.f_bed[sub]),minlength=len(nodes))
    if np.any((area>0)!=a.lake[nodes]) or np.min(dead)<-1e-8:
        raise ValueError('unresolved lake branch')
    g=NS(picks=picks,nodes=nodes,index=index,down=down,lag=lag,sub=sub,group=group,cost=cost[sub],
         lakearea=area,dead=dead,n=len(nodes),edge=edge,track=np.flatnonzero(record[nodes]),
         width=3.8*np.sqrt(a.q[nodes]+3.*a.last['Qfast'][nodes]/YEAR))
    if np.any((g.width<=0)&(g.lakearea>0)):raise ValueError('unresolved lake outlet width')
    return g

def collect(g,values):
    """Upstream sum of a station-local quantity, without duplicating nested basins."""
    out=values.copy()
    for j,k in enumerate(g.down):
        if k>=0: out[k]+=out[j]
    return out

def units(a,g,res=1):
    x=g.sub; h=a.surf[x]; s=a.f_sed[x]; A=a.area[x]; cov=s/(s+.25)
    keys=np.column_stack([g.group,np.floor(h*res/75),np.floor(cov*res*5),
                          np.floor(g.cost*24*res/2),a.lake[x],a.ice[x]>0]).astype('i4')
    rows,index=np.unique(keys,axis=0,return_inverse=True); index=index.ravel()
    area=np.bincount(index,A); target=rows[:,0]
    def avg(v): return np.bincount(index,A*v)/area
    def local(v):return np.bincount(target,area*v,minlength=g.n)
    P=a.rain[x]; pet=np.maximum(.07,.61-.00022*np.maximum(0.,a.f_bed[x]-a.sea)-.24*a.cold)
    limit=pet*np.where(a.lake[x],1.,(.45+.55*cov)*np.where(a.ice[x]>0,.12,1.))
    effective=P-limit*P/np.hypot(P,pet)
    u=NS(area=area,n=len(area),target=target,local=local,precip=avg(P),
         t=10.3-.0062*avg(h)+a.dT,pet=avg(limit),lag=avg(g.cost),
         lake=rows[:,4].astype(bool),gw=avg(np.where(a.lake[x],0.,a.f_gw[x])),
         ice=.9*avg(a.ice[x]),tau=avg(.06+np.minimum(2.5,.35*s))*365.,
         cap=avg(.04+.24*s),f=avg(np.where(a.lake[x],0.,(.18+.65*cov)/(1.+.4*effective))))
    if not np.allclose(collect(g,local(np.ones(u.n))),a.up[g.nodes],rtol=1e-11,atol=1.e-5):
        raise ValueError('catchment area lost in graph reduction')
    if np.min(u.precip)<0:raise ValueError('negative precipitation')
    return u

def initial(g,u,empty=False):
    gw=np.zeros((u.n,4)); ice=np.zeros(u.n)
    if not empty:
        gw[:,3]=u.gw; ice[:]=u.ice
    return NS(snow=np.zeros(u.n),ice=ice,gw=gw,soil_lag=np.zeros_like(gw),
              lake=np.zeros((g.n,4)),channel=np.zeros((g.n,4)))

def inventory(g,u,state):
    # A link in transit below gauge i belongs to the reach ABOVE its receiver,
    # not the upstream gauge. The below-sill volume is immobile and cancels.
    stores=np.zeros((g.n,6,4))
    stores[:,0,1]=u.local(state.snow); stores[:,1,2]=u.local(state.ice)
    for j in range(4):
        stores[:,2,j]=u.local(state.gw[:,j]); stores[:,3,j]=u.local(state.soil_lag[:,j])
    stores[:,4]=state.lake
    k=g.down>=0
    np.add.at(stores[:,5],g.down[k],state.channel[k])
    return collect(g,stores)

@njit
def alive(v,area,width,seconds):
    """Implicit constant-area weir. Solve u + beta*u^(3/2) = 1.
    Starting above the root makes Newton monotone for v,area,width>0."""
    if v<=0.:return 0.
    beta=1.65*width*seconds/area*np.sqrt(v/area)
    u=min(1.,beta**(-2./3.))
    for j in range(8):
        c=beta*np.sqrt(u)
        u-=(u*(1+c)-1)/(1+1.5*c)
    return u*v

def coeff(tau,step):
    # Exact end storage of a linear reservoir for uniform inflow over a step:
    # S1 = exp(-dt/K) S0 + (1-exp(-dt/K)) (K/dt) I.
    k=tau/step; rate=-np.expm1(-1./np.maximum(k,1e-15))
    return np.column_stack([1.-rate,rate*k])

@njit
def route(nstep,dt,forcing,anomaly,pet,trial,sm,im,area,pann,temp,elimit,grp,cap,
          f,gwcoef,delaycoef,snow,ice,gw,mobile,down,edgecoef,waterarea,width,pool,link,track):
    """Water equivalent depth in HRUs. Cubic metres once on reduced reaches."""
    n=len(down); m=len(area); seconds=dt*86400.
    series=np.empty((len(track),nstep)); output=np.zeros((n,4))
    inputvol=np.zeros((n,4)); evap=np.zeros((n,4)); audit=np.zeros((n,7))
    outflow=np.zeros((n,4)); lake_demand=np.zeros(n)
    daily_p=np.empty((len(track),nstep)); water=np.zeros(4); here=np.zeros(n)
    for day in range(nstep):
        outflow[:,:]=0.; lake_demand[:]=0.; here[:]=0.
        for i in range(m):
            j=grp[i]; a=area[i]
            if trial:
                p=forcing[day]; t=10.; e=0.
            else:
                p=forcing[day]*pann[i]; t=temp[i]+anomaly[day]; e=pet[day]*elimit[i]
            solid=p*min(1.,max(0.,(2.3-t)*.5))
            snow[i]+=solid
            pdd=dt*max(0.,t); melt=min(snow[i],sm*pdd)
            snow[i]-=melt
            glacier=min(ice[i],im*max(0.,pdd-melt/sm))
            ice[i]-=glacier
            water[0]=p-solid; water[1]=melt; water[2]=glacier; water[3]=0.
            inputvol[j,0]+=a*(p-solid); inputvol[j,1]+=a*solid
            here[j]+=a*p
            audit[j,0]+=a*melt; audit[j,1]+=a*glacier
            # A lake branch's catchment includes upland units. Only the
            # lake surface pays ET from the mobile pool at the spill sill.
            if f[i]==0.:
                lake_demand[j]+=a*e; e=0.
            wet=p-solid+melt+glacier
            take=min(wet,e); evapfrac=take/wet if wet>0. else 0.
            # Water-limited ET. On a dry day up to 45% of the residual
            # potential demand can access shallow groundwater.
            gwvol=gw[i,0]+gw[i,1]+gw[i,2]+gw[i,3]
            root=min(gwvol,.45*(e-take))/gwvol if gwvol>0. else 0.
            recharge=0. if trial else f[i]
            total=(1.-root)*gwvol*gwcoef[i,0]+(wet-take)*recharge*gwcoef[i,1]
            scale=cap[i]/total if total>cap[i] else 1.
            audit[j,2]+=a*(wet-take)*(1.-recharge)
            for c in range(4):
                evap[j,c]+=a*(water[c]*evapfrac+gw[i,c]*root)
                liquid=water[c]*(1.-evapfrac)
                old=gw[i,c]*(1.-root); add=liquid*recharge
                end=(old*gwcoef[i,0]+add*gwcoef[i,1])*scale
                gw[i,c]=end
                base=max(0.,old+add-end)
                audit[j,3]+=a*base
                entering=base+liquid*(1.-recharge)
                before=mobile[i,c]; after=before*delaycoef[i,0]+entering*delaycoef[i,1]
                mobile[i,c]=after
                outflow[j,c]+=a*max(0.,before+entering-after)
        for j in range(n):
            dest=down[j]
            if waterarea[j]>0.:
                vol=0.
                for c in range(4):
                    vol+=pool[j,c]+outflow[j,c]
                take=min(vol,lake_demand[j])
                held=alive(vol-take,waterarea[j],width[j],seconds)
                audit[j,4]+=vol-pool[j].sum()
                audit[j,5]+=take; audit[j,6]+=lake_demand[j]-take
                for c in range(4):
                    share=(pool[j,c]+outflow[j,c])/vol if vol>0. else 0.
                    pool[j,c]=share*held
                    evap[j,c]+=share*take
                    outflow[j,c]=share*(vol-take-held)
            for c in range(4):
                q=outflow[j,c]; output[j,c]+=q
                if dest>=0:
                    old=link[j,c]; end=old*edgecoef[j,0]+q*edgecoef[j,1]
                    link[j,c]=end
                    outflow[dest,c]+=max(0.,old+q-end)
            if dest>=0: here[dest]+=here[j]
        for k in range(len(track)):
            j=track[k]
            series[k,day]=outflow[j].sum()/seconds
            daily_p[k,day]=here[j]
    return series,output,inputvol,evap,audit,daily_p

STORES=['seasonal_snow','glacier_ice','groundwater','within_reach_transit','lake_above_sill','between_reach_transit']
def simulate(g,u,state,weather,dt=1.,trial=False,delay=1.):
    prior=inventory(g,u,state)
    init_lake=state.lake.sum(axis=1)
    series,out,p,e,book,daily=route(len(weather[0]),dt,*weather,trial,world.DDF_SNOW,world.DDF_ICE,
        u.area,u.precip,u.t,u.pet,u.target,u.cap,u.f,coeff(u.tau,dt),coeff(u.lag*delay,dt),
        state.snow,state.ice,state.gw,state.soil_lag,g.down,coeff(g.lag*delay,dt),
        g.lakearea,g.width,state.lake,state.channel,g.track)
    post=inventory(g,u,state)
    p=collect(g,p); e=collect(g,e)
    changes=(post-prior).sum(axis=1)
    err=p-e-out-changes
    # Ratios never use unrelated ice, bed volume or initial groundwater inventory.
    throughput=np.maximum.reduce([p,e+out,np.abs(changes)])
    scale=np.maximum(throughput.sum(1),1.e-6)
    lake_err=book[:,4]-book[:,5]-out.sum(axis=1)-(state.lake.sum(axis=1)-init_lake)
    lake_err[g.lakearea==0]=0.
    if not np.allclose(series.sum(axis=1)*(SEC*dt),out[g.track].sum(axis=1),rtol=1.e-10,atol=1.e-6):
        raise ArithmeticError('discharge sample integration diverged from volume audit')
    if not np.isfinite(series).all() or series.min()<0. or post.min() < -1.e-8:
        raise ArithmeticError('invalid water state')
    if np.any(np.abs(err)>1.e-6+1.e-9*throughput) or np.any(np.abs(lake_err)>1.e-6+1.e-9*np.abs(book[:,4])):
        raise ArithmeticError('mass balance violation')
    return NS(q=dict(zip(g.track,series)),out=out,p=p,e=e,prior=prior,post=post,book=book,tot=collect(g,book),
              initial_pool=init_lake,final_pool=state.lake.sum(axis=1),
              error=err,daily=dict(zip(g.track,daily)),lake_error=lake_err,
              max_error_m3=float(abs(err).max()),max_lake_error_m3=float(abs(lake_err).max()),
              max_relative=float((np.abs(err).sum(1)/scale).max()))

def summary(a,g,s,j):
    Q=s.q[j]; wet=int(np.bincount(MO,s.daily[j]).argmax()) if s.p[j].sum()>0 else None
    return dict(mean_m3s=float(Q.mean()),ratio_to_native=float(Q.mean()/a.q[g.nodes[j]]) if a.q[g.nodes[j]]>0 else None,
                min_m3s=float(Q.min()),median_m3s=float(np.median(Q)),peak_m3s=float(Q.max()),
                q95_exceedance_m3s=float(np.percentile(Q,5)),days_below_003_m3s=int((Q<.03).sum()),
                first_7d_mean_m3s=float(Q[:7].mean()),last_7d_mean_m3s=float(Q[-7:].mean()),
                months_mean_m3s=(np.bincount(MO,Q)/MONTHS).tolist(),
                wettest_precip_month=wet+1 if wet is not None else None,
                wet_month_m3s=float(Q[MO==wet].mean()) if wet is not None else None,
                wet_month_min_m3s=float(Q[MO==wet].min()) if wet is not None else None,
                wet_month_p_mm=float(1000*s.daily[j][MO==wet].sum()/a.up[g.nodes[j]]) if wet is not None else None,
                input_m3=float(s.p[j].sum()),et_m3=float(s.e[j].sum()),discharge_m3=float(s.out[j].sum()),
                source_outflow_m3=dict(zip(TRACERS,s.out[j].tolist())),
                stores_start_m3=dict(zip(STORES,s.prior[j].sum(1).tolist())),
                stores_end_m3=dict(zip(STORES,s.post[j].sum(1).tolist())),
                snowmelt_m3=float(s.tot[j,0]),ice_melt_m3=float(s.tot[j,1]),
                locally_generated_quick_m3=float(s.tot[j,2]),gw_release_m3=float(s.tot[j,3]),
                unserved_lake_et_m3=float(s.tot[j,6]),residual_m3=float(s.error[j].sum()))

def event_stats(a,g,s,j,hourly):
    q=s.q[j]; t=(np.arange(len(q))+.5)/hourly; v=q*(3600./hourly)
    volume=a.up[g.nodes[j]]*.010
    if not np.isclose(v.sum()+s.post[j].sum(),volume,rtol=1.e-10,atol=1.e-6):
        raise ArithmeticError('event volume discontinuity')
    return dict(peak_m3s=float(q.max()),peak_hour_midpoint=float(t[q.argmax()]),
                centroid_lag_of_received_h=float((t@v)/v.sum()-3.) if v.sum()>0 else None,
                input_m3=float(volume),out_m3=float(v.sum()),retained_m3=float(s.post[j].sum()),
                fraction_received=float(v.sum()/volume),residual_m3=float(s.error[j].sum()))

def path_table(a,g,folder):
    # Explicit source-to-sea route through the largest contributing tributary
    # at each confluence. Other donors enter at the listed native cells.
    donor=np.full(a.n,-1,np.int32); large=np.zeros(a.n)
    n=np.flatnonzero(a.land)
    np.maximum.at(large,a.r[n],a.up[n])
    best=n[large[a.r[n]]==a.up[n]]
    np.maximum.at(donor,a.r[best],best.astype('i4'))
    with (folder/'donors.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['site','node','receiver','is_gauge','mode','ocean','x_view_m','y_view_m',
                    'bed_m','stage_m','ice_m','edge_m','edge_lag_h','upstream_m2',
                    'native_q_m3s','local_q_m3s','other_inflow_m3s','gw_m','p_m_per_y'])
        for s in g.picks:
            node=s['node']; i=node
            while donor[i]>=0:i=donor[i]
            first=i; prev=-1; length=0.; from_top=True
            while True:
                local=a.area[i]*a.last['run'][i]*a.land[i]/YEAR
                others=a.q[i]-local-(a.q[prev] if prev>=0 else 0.)
                if others< -1.e-9:raise ValueError('invalid donor path')
                w.writerow([s['site'],i,a.r[i],int(i==node),a.last['mode'][i],int(not a.land[i]),
                            a.xy[i,0]-a.ox,a.xy[i,1]-a.oy,a.f_bed[i],a.last['w'][i],a.ice[i],
                            a.last['len'][i] if a.land[i] else 0,
                            g.edge[i]*24 if a.land[i] and from_top else '',a.up[i],
                            a.q[i],local,others,a.f_gw[i],a.rain[i]])
                if not a.land[i]:break
                if i==node:
                    s['main_donor_node']=int(first); s['donor_distance_m']=float(length)
                    from_top=False
                length+=a.last['len'][i]; prev,i=i,a.r[i]
            s['terminal_marine_node']=int(i); s['distance_to_sea_m']=float(length-s['donor_distance_m'])

def analytic_controls():
    # Unit input and unit initial store, independent closed-form evaluations.
    t=np.array([.01,.1,1.,10.,100.,1000.]); a,b=coeff(t,1.).T
    stores=np.ones(len(t)); rate=.3
    for j in range(365):stores=stores*a+rate*b
    res1=float(np.max(abs(stores-((1.-t*rate)*np.exp(-365/t)+t*rate))))
    # Implicit broad-crested weir mass constraint over extreme stage ratios.
    err=0.
    for v in (1.e-12,.001,100.,1.e6,1.e9):
        for area in (100.,1.e4,1.e6):
            for width in (.1,10.,100.):
                x=alive(v,area,width,SEC)
                if x<0 or x>v:raise ArithmeticError('lake positivity')
                err=max(err,abs(x+1.65*SEC*width*(x/area)**1.5-v)/v)
    if err>1.e-12 or res1>1.e-10:raise ArithmeticError('analytic controls')
    # Two cold/warm transitions on a unit glacier with zero infiltration.
    # Day 1 adds 9 mm snowfall. A +3 C day first removes this snow, then
    # spends its last degree-day on ice. The third day exhausts only the
    # remaining inventory. No native ice is required to exercise this test.
    z=np.zeros(1); ones=np.ones(1)
    unit=NS(n=1,area=ones,local=lambda v:v.copy(),precip=ones,t=z,pet=z,
            target=np.zeros(1,dtype='i4'),cap=z,f=z,tau=ones,lag=z,gw=z,ice=.010*ones)
    graph=NS(n=1,track=np.array([0]),down=np.array([-1],dtype='i4'),lag=z,lakearea=z,width=z)
    w=(np.array([.009,0.,0.,0.]),np.array([-4.,3.,5.,8.]),np.zeros(4))
    result=simulate(graph,unit,initial(graph,unit),w)
    expected=np.array([0.,.0162,.0028,0.])
    ddf=float(abs(SEC*result.q[0]-expected).max())
    if ddf>1.e-11 or result.post.sum()>1.e-12:raise ArithmeticError('cryosphere control')
    return dict(linear_reservoir_max_abs_m=res1,weir_max_relative=err,snow_then_finite_ice_max_abs_m=ddf)

def digest(file):
    with open(file,'rb') as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main(path,folder,falls=None):
    folder.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    screen=json.loads(falls.read_text()) if falls is not None else None
    a=read(path); g=build(a,screen); u=units(a,g)
    print(f'{a.n} nodes, {len(g.sub)} in selected catchments, {g.n} reduced gauges, {u.n} HRUs',flush=True)
    path_table(a,g,folder)
    audit=dict(description='Static conditional supply sensitivity. Synthetic forcing, no qualification of a waterfall.',
               seed=a.seed,model_time_yr=a.t,pitch_m=a.pitch,origin_m=[a.ox,a.oy],state=path.name,
               state_sha256=digest(path),falls_sha256=digest(falls) if falls else None,
               whole_land_m2=float(a.area[a.land].sum()),diagnostic_m2=float(a.area[g.sub].sum()),
               whole_island_native_q_residual_max_m3_per_year=a.native_error,
               nodes=a.n,contributing_nodes=len(g.sub),stations=g.n,lake_outlet_segments=int((g.lakearea>0).sum()),
               response_units=u.n,weather_seed=WEATHER_SEED,controls=analytic_controls(),stations_checked={},sites=g.picks)
    rains,air,et=weather()
    np.savetxt(folder/'weather.csv',np.column_stack([np.arange(365)+1,MO+1,rains,air,et]),
               fmt=['%d','%d','%.10g','%.10g','%.10g'],delimiter=',',
               header='day,month,annual_rain_fraction,temp_anomaly_C,annual_pet_fraction',comments='')
    reach_max=collect(g,g.lakearea); lake_dead=collect(g,g.dead)
    intercept=collect(g,u.local(u.precip)); store=collect(g,u.local(u.ice))
    for s in g.picks:
        n=s['node']; j=g.index[n]; s.update(native_viewer_m=(a.xy[n]-[a.ox,a.oy]).tolist(),
            bed_m=float(a.f_bed[n]),receiver=int(a.r[n]),upstream_km2=float(a.up[n]*1.e-6),
            native_mean_m3s=float(a.q[n]),native_quick_m3s=float(a.last['Qfast'][n]/YEAR),
            annual_precip_volume_m3=float(intercept[j]),initial_ice_we_m3=float(store[j]),
            upstream_lake_area_m2=float(reach_max[j]),static_below_sill_m3=float(lake_dead[j]),
            scenarios={},pulse={})
        if 'rank' in s:
            r=a.r[n]
            s['other_inflow_at_receiver_m3s']=max(0.,float(a.q[r]-a.q[n]-a.last['run'][r]*a.area[r]*a.land[r]/YEAR))
            s['apparent_excess_m3s']=s['viewer_q_m3s']-s['native_mean_m3s']
            s['upstream_below_search_threshold']=s['native_mean_m3s']<.03
    audit['donor_mismatches']=[s['site'] for s in g.picks if 'rank' in s and abs(s['apparent_excess_m3s'])>max(1.e-8,1.e-6*s['native_mean_m3s'])]
    use=np.array([g.index[s['node']] for s in g.picks])
    def save(name,s):
        audit['stations_checked'][name]=dict(max_tracer_residual_m3=s.max_error_m3,
                                      max_lake_residual_m3=s.max_lake_error_m3,
                                      max_sum_abs_tracer_residual_fraction=s.max_relative)
    def calendar(name,s):
        save(name,s)
        for site,j in zip(g.picks,use): site['scenarios'][name]=summary(a,g,s,j)
        np.savetxt(folder/(name+'.csv'),np.column_stack([np.arange(365)+1,np.array([s.q[j] for j in use]).T]),
                   fmt=['%d']+['%.10g']*len(use),delimiter=',',
                   header='day,'+','.join(x['site']+'_m3s' for x in g.picks),comments='')
    def statecopy(state):
        return NS(**{k:v.copy() for k,v in vars(state).items()})
    warmed=initial(g,u)
    save('conditioning',simulate(g,u,warmed,(rains,air,et)))
    normal=simulate(g,u,statecopy(warmed),(rains,air,et))
    calendar('normal',normal)
    # The native channel discretization stays fixed when reports change.
    # Recheck the basin outlet without any fall-screen query.
    def independent_basin():
        other=build(a,None,include_screens=False)
        uu=units(a,other); ss=initial(other,uu)
        simulate(other,uu,ss,(rains,air,et))
        result=simulate(other,uu,ss,(rains,air,et))
        diffs=[np.max(abs(result.q[other.index[s['node']]]-normal.q[g.index[s['node']]])) for s in other.picks]
        return float(max(diffs))
    err=independent_basin(); audit['controls']['omit_screen_max_delta_m3s']=err
    if err>1.e-10:raise ArithmeticError('observer dependence')
    # Compare the assumed daily series with the archived climatic closures.
    k=u.t/5.6
    pdd=365.*(u.t*ndtr(k)+5.6*np.exp(-.5*k*k)/np.sqrt(2*np.pi))
    realized=sum(np.maximum(0.,u.t+dT) for dT in air)
    snow_proxy=u.precip*ndtr((1.3-u.t)/4.6)
    benchmark=[collect(g,u.local(v)) for v in (pdd,realized,snow_proxy)]
    for site,j in zip(g.picks,use):
        A=a.up[g.nodes[j]]
        site['climate_check']=dict(reference_pdd=benchmark[0][j]/A,scenario_pdd=benchmark[1][j]/A,
             reference_snow_m3=benchmark[2][j],scenario_snow_m3=normal.p[j,1])
    # Every scenario branches from the same conditioned state. No synthetic
    # snow or ice is injected. Recession allows existing stores to release.
    for key,scale in [('half_rain',.5),('wet',1.5),('shutoff',0.)]:
        calendar(key,simulate(g,u,statecopy(warmed),(scale*rains,air,et)))
    empty=simulate(g,u,initial(g,u,True),(0.*rains,air,et))
    audit['controls']['empty_no_precip_peak_m3s']=float(max(x.max() for x in empty.q.values())); save('empty',empty)
    if empty.out.any() or empty.post.any():raise ArithmeticError('unexplained supply')
    del empty
    if store.max()>0:
        noice=statecopy(warmed); noice.ice[:]=0.
        calendar('no_new_ice_melt',simulate(g,u,noice,(rains,air,et)))
    # Persist the station graph for independent route and spill-volume audits.
    with (folder/'reaches.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['node','next_gauge_or_minus_one','travel_hours','basin_m2',
          'native_q_m3s','out_m3','lake_area_m2','static_below_sill_m3','outlet_width_m',
          'mobile_lake_start_m3','lake_input_m3','lake_et_m3','mobile_lake_end_m3','lake_residual_m3'])
        for i,n in enumerate(g.nodes):
            w.writerow([n,g.nodes[g.down[i]] if g.down[i]>=0 else -1,g.lag[i]*24.,a.up[n],a.q[n],
               normal.out[i].sum(),g.lakearea[i],g.dead[i],g.width[i] if g.lakearea[i]>0 else '',
               normal.initial_pool[i],normal.book[i,4],normal.book[i,5],normal.final_pool[i],normal.lake_error[i]])
    # Test the nonlinear HRU approximation by halving 3 bin widths at once.
    fine=units(a,g,2); ini=initial(g,fine)
    save('refined_conditioning',simulate(g,fine,ini,(rains,air,et)))
    refined=simulate(g,fine,ini,(rains,air,et)); save('refined',refined)
    audit['refined_response_units']=fine.n
    for site,j in zip(g.picks,use):
        dq=refined.q[j]-normal.q[j]
        site['halved_bins']=dict(mean_difference_m3s=float(dq.mean()),max_abs_m3s=float(np.abs(dq).max()),
              rmse_over_normal_mean=float(np.sqrt(np.mean(dq**2))/normal.q[j].mean()) if normal.q[j].mean()>0 else None)
    del refined,ini,fine
    for hourly in (1,2):
        dt=1./(24*hourly); pulse=np.zeros(240*hourly); pulse[:6*hourly]=.010/(6*hourly)
        name=('hourly' if hourly==1 else 'half_hourly')
        s=simulate(g,u,initial(g,u,True),(pulse,pulse,pulse),dt,trial=True); save('pulse_'+name,s)
        for site,j in zip(g.picks,use):site['pulse'][name]=event_stats(a,g,s,j,hourly)
        if hourly==1:
            np.savetxt(folder/'pulse.csv',np.column_stack([np.arange(len(pulse))+.5,np.array([s.q[j] for j in use]).T]),
                       fmt='%.10g',delimiter=',',header='hour_midpoint,'+','.join(x['site']+'_m3s' for x in g.picks),comments='')
        del s
    audit['elapsed_s']=time.monotonic()-start
    (folder/'audit.json').write_text(json.dumps(audit,indent=2,allow_nan=False)+'\n')
    print('site | native | synthetic | wet month | Q95 | stored-only tail 7 d | hourly centroid lag (h)')
    for s in g.picks:
        n=s['scenarios']['normal']; z=s['scenarios']['shutoff']
        print(s['site'],*(round(v,5) if v is not None else None for v in [s['native_mean_m3s'],n['mean_m3s'],
              n['wet_month_m3s'],n['q95_exceedance_m3s'],z['last_7d_mean_m3s'],s['pulse']['hourly']['centroid_lag_of_received_h']]))
    print('elapsed',round(audit['elapsed_s'],2),'s')
    return audit

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('state',type=Path)
    cli.add_argument('--falls',type=Path,help='optional viewer/falls.py JSON generated for this exact NPZ')
    cli.add_argument('--out',type=Path,required=True)
    args=cli.parse_args(); main(args.state,args.out,args.falls)
