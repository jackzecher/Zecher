"""Regional weather sequences. SI except for station inputs in mm and deg C.
The whole sequence is drawn once before using any island or stream outcome.
"""
import numpy as np
from scipy.optimize import brentq
from scipy.special import ndtri
from scipy.ndimage import map_coordinates
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'engine'))
from world import Climate

DAYS=np.array([31,28,31,30,31,30,31,31,30,31,30,31])
# Milford Sound, NIWA 1981-2010; monthly values were individually rounded.
WET=np.array([16,13,15,15,15,14,14,15,17,18,16,16])
MM=np.array([722,455,595,533,597,487,424,464,551,640,548,700])
# Longer station record, NIC series Southland Table 9
P90=np.array([1116,859,1017,900,906,724,624,723,913,996,995,910])
AVG=np.array([633,507,607,547,554,423,380,429,542,612,573,598])
P10=np.array([261,198,242,261,244,156,121,156,266,263,241,308])
# WMO 2118 seasonal temperature anomaly
LO=np.array([10.6,10.4,8.7,6.5,4.2,1.9,1.1,2.2,4.,5.6,7.6,9.4])
HI=np.array([19.7,20.1,18.3,15.7,12.2,9.2,8.9,11.2,13.3,15.1,16.8,18.2])
MONTH=np.roll(np.repeat(np.arange(12),DAYS),-90)
WEIGHTS=np.array([w for _,w in Climate.ROSE])
def parameters():
    # Correlate successive occurrences while retaining prescribed marginal means
    # on both sides of a monthly transition.
    rain=(WET/DAYS)[MONTH]
    def prob(phi):
        p01=rain-phi*np.roll(rain,1)
        p11=p01+phi
        if min(p01)<0 or max(p11)>1:raise ValueError('invalid transition probability')
        starts=np.roll(rain,1)*(1.-p11)
        for delta in range(1,15):starts*=1.-np.roll(p01,-delta)
        return p01,starts.sum()
    phi=brentq(lambda r:prob(r)[1]-12./31.,0.,.65)
    # Method of moments. Approximate the relative monthly SD with the
    # observed central 80% span. Remove wet-count variance including lag.
    p=WET/DAYS
    k=np.arange(1,31)
    vc=p*(1.-p)*(DAYS+2*(np.maximum(0,DAYS[:,None]-k)*phi**k).sum(axis=1))
    totalvar=(((P90-P10)/(2*ndtri(.9)*AVG))*MM)**2
    excess=MM/WET-1.
    shape=(WET*excess**2).sum()/(totalvar-vc*(excess+1.)**2).sum()
    if shape<=0:raise ArithmeticError('no positive scale')
    return phi,prob(phi)[0],shape,excess/shape

def seasonal():
    center=(LO+HI)/2
    t=np.arange(365)+.5
    anomaly=np.roll(np.interp(t,DAYS.cumsum()-DAYS*.5,center,period=365.),-90)
    anomaly-=anomaly.mean()
    # Preserve the original marginal SD of 4.6 degrees in the rain/snow transition
    # as a first hypothesis. The within-day positive temperature integral is separate.
    return anomaly,np.sqrt(4.6**2-anomaly.var())

def weather(years,seed=20270101,*,annual=False):
    phi,p0,k,b=parameters()
    m=np.tile(MONTH,years)
    t,s=seasonal()
    rng=np.random.default_rng(seed)
    wet=rng.random() < WET[MONTH[-1]]/DAYS[MONTH[-1]]
    a=rng.standard_normal()
    rows=np.empty((len(m),4))
    # Site uniform event. Storm direction changes the field over the island.
    auto=.6
    dirs=rng.choice(len(WEIGHTS),size=len(m),p=WEIGHTS)
    for i,j in enumerate(m):
        d=i%365
        wet=rng.random() < p0[d]+phi*wet
        a=auto*a+np.sqrt(1.-auto*auto)*rng.standard_normal()
        rain=(1.+rng.gamma(k)*b[j]) if wet else 0.
        rows[i]=[j+1,dirs[i],rain/MM.sum(),10.3+t[d]+s*a]
    return rows

def topo(xy,tri,z):
    # Sample at the weather grid's cell centers. No new triangulation.
    from numba import njit
    @njit
    def raster(xy,tri,z):
        grid=np.full((160,160),np.nan)
        for a,b,c in tri:
            x0,y0=xy[a]
            x1,y1=xy[b]
            x2,y2=xy[c]
            d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
            for i in range(max(0,int(np.ceil(min(x0,x1,x2)))),min(160,int(np.floor(max(x0,x1,x2)))+1)):
                for j in range(max(0,int(np.ceil(min(y0,y1,y2)))),min(160,int(np.floor(max(y0,y1,y2)))+1)):
                    u=((i-x0)*(y2-y0)-(x2-x0)*(j-y0))/d
                    v=((x1-x0)*(j-y0)-(i-x0)*(y1-y0))/d
                    if min(u,v,1.-u-v)>=-1.e-10:
                        grid[j,i]=(1-u-v)*z[a]+u*z[b]+v*z[c]
        return grid
    h=raster(xy/240.-.5,tri,z)
    if not np.isfinite(h).all():raise ValueError('uncovered grid')
    return h

def directions(xy,tri,z,annual):
    h=topo(xy,tri,z)
    climate=Climate()
    fields=[]
    for az,_ in Climate.ROSE:
        climate.ROSE=((az,1.),)
        fields.append(climate.rain(h))
    fields=np.array(fields)
    # Annual weights on full fields include the same direction-independent term.
    gain=annual/np.average(fields,weights=WEIGHTS,axis=0)
    pos=xy[:,::-1].T/240.-.5
    event=np.array([map_coordinates(f*gain,pos,order=1,mode='nearest') for f in fields])
    old=map_coordinates(annual,pos,order=1,mode='nearest')
    np.testing.assert_allclose(WEIGHTS@event,old,atol=1e-11,rtol=0.)
    return event,dict(gain_percentiles=np.percentile(gain,[0,1,50,99,100]).tolist(),
                      local_annual_max_error=float(abs(WEIGHTS@event-old).max()))

def audit(array):
    n=len(array)//365
    p=array[:,2]*MM.sum()
    a=p<1.-1e-10
    cuts=np.flatnonzero(np.diff(np.r_[False,a,False]))
    dry=np.diff(cuts.reshape(-1,2),axis=1).ravel()
    bymonth=np.stack([p.reshape(n,365)[:,MONTH==j].sum(1) for j in range(12)],axis=1)
    return dict(years=n,wet_days=float((~a).sum()/n),
                long_dry_spells_per_yr=float((dry>=15).sum()/n),
                max_dry=int(max(dry,default=0)),mean_long=float(dry[dry>=15].mean()) if np.any(dry>=15) else None,
                monthly_deciles=np.percentile(bymonth,[10,90],axis=0).round(1).tolist(),
                monthly_mean=bymonth.mean(axis=0).round(1).tolist(),
                daily_peak_percentiles=np.percentile(p.reshape(n,365).max(1),[5,50,95,100]).round(1).tolist(),
                annual=np.percentile(bymonth.sum(1),[5,50,95,100]).round(1).tolist(),
                temp_mean=float(array[:,3].mean()),temp_sd=float(array[:,3].std()))
if __name__=='__main__':
    phi,_,k,_=parameters()
    print(json.dumps(dict(phi=phi,shape=k,climate=audit(weather(2000,20270102)),
                          trial=audit(weather(5)),analysis=audit(weather(5)[730:])),indent=1,allow_nan=False))
