"""Snow retention and finite ice stock. Independent fixed-bed 80 m experiment."""
import argparse,math,json,hashlib
from pathlib import Path
import numpy as np
from numba import njit
from scipy.ndimage import map_coordinates,zoom
import weather
from daily import thaw
from world import Climate,snowfall,massbalance
from storm_sequence import persist

@njit(cache=True)
def raster(xy,tri,z,m):
    q=np.full((m,m),np.nan)
    for a,b,c in tri:
        x0,y0=xy[a];x1,y1=xy[b];x2,y2=xy[c]
        d=(x1-x0)*(y2-y0)-(y1-y0)*(x2-x0)
        for j in range(max(0,int(math.ceil(min(y0,y1,y2)))),min(m,int(math.floor(max(y0,y1,y2)))+1)):
            for i in range(max(0,int(math.ceil(min(x0,x1,x2)))),min(m,int(math.floor(max(x0,x1,x2)))+1)):
                u=((i-x0)*(y2-y0)-(j-y0)*(x2-x0))/d
                v=((x1-x0)*(j-y0)-(y1-y0)*(i-x0))/d
                if min(u,v,1.-u-v)>=-1.e-10:
                    q[j,i]=(1.-u-v)*z[a]+u*z[b]+v*z[c]
    return q

def inputs(path):
    with np.load(path) as d:
        xy,tri,bed,H,r=d['xy'],d['tri'],d['f_bed'],d['H'],d['R']
        area,h,mode=d['area'],d['l_H'],d['l_mode']
        mask=mode==1
        init=dict(grid_m3=.9*6400*H.sum(),mesh_m3=.9*area@h,masked_m3=.9*area[mask]@h[mask])
    if H.shape!=(480,480) or H.min()<0:raise ValueError('unexpected ice grid')
    b=raster(xy/80.-.5,tri,bed,480)
    low=raster(xy/240.-.5,tri,bed,160)
    if not (np.isfinite(b).all() and np.isfinite(low).all()):raise ValueError('raster gap')
    init['outside_m3']=.9*6400*H[b<=0].sum()
    c=Climate()
    fields=[]
    for az,_ in Climate.ROSE:
        c.ROSE=((az,1.),)
        fields.append(c.rain(low))
    fields=np.asarray(fields)
    gain=r/np.average(fields,weights=weather.WEIGHTS,axis=0)
    pos=(np.indices(b.shape)+.5)/3.-.5
    P=np.stack([map_coordinates(f*gain,pos,order=1,mode='nearest').ravel() for f in fields])
    np.testing.assert_allclose(weather.WEIGHTS@P,map_coordinates(r,pos,order=1,mode='nearest').ravel(),atol=1e-11,rtol=0.)
    return init,b,H,P,zoom(r,3.,order=1)

@njit(cache=True)
def connectivity(z,land,n,dx):
    order=land[np.argsort(-z[land])]
    dest=np.zeros((len(z),8),np.int32)
    w=np.zeros((len(z),8))
    count=np.zeros(len(z),np.int32)
    angle=np.zeros(len(z))
    for i in order:
        if i<n or i>=len(z)-n or i%n==0 or i%n==n-1:continue
        top=0.;total=0.
        for v in range(-1,2):
            for u in range(-1,2):
                j=i+u+n*v
                if z[j]>=z[i]:continue
                g=(z[i]-z[j])/(dx*math.sqrt(u*u+v*v))
                total+=g
                top=max(top,g)
                dest[i,count[i]]=j
                w[i,count[i]]=g
                count[i]+=1
        for k in range(count[i]):w[i,k]/=total
        angle[i]=math.degrees(math.atan(top))
    return order,dest,w,count,angle

def retention(angle,density):
    i=np.clip(np.floor((angle-30)/15).astype(int),0,2)
    log=np.log([3.08,1.11,.45,.15])
    normal=np.exp(log[i]+((angle-30-15*i)/15.)*(log[i+1]-log[i]))
    depth=density*.001*normal/np.cos(np.deg2rad(np.minimum(angle,75.)))
    return np.where(angle<25.,np.inf,np.where(angle>=75.,.05,np.maximum(.05,depth)))

@njit(cache=True)
def shed(order,dest,w,count,z,field,hold,fraction,net):
    work=0.;total=0.
    for i in order:
        move=(field[i]-hold[i])*fraction[i]
        if move<=0. or count[i]==0:continue
        field[i]-=move;net[i]-=move
        total+=move
        for k in range(count[i]):
            j=dest[i,k]
            share=move*w[i,k]
            field[j]+=share
            net[j]+=share
            work+=share*(z[i]-z[j])
    return total,work

@njit(cache=True)
def evolve(order,dest,w,count,z,bed,initial,P,sequence,amp,hold,fraction,kind,recede,ids):
    n=len(z)
    snow=np.zeros(n)
    ice=initial.copy()
    new=np.zeros(n)
    net=np.zeros(n)
    ledger=np.zeros((len(sequence),12))
    details=np.zeros((len(sequence),len(ids),5))
    for d in range(len(sequence)):
        _,direction,depth,temp=sequence[d]
        l=ledger[d]
        for i in order:
            ht=z[i] if not recede else bed[i]+ice[i]/.9
            t=temp-.0062*ht
            a=P[int(direction),i]*depth*min(1.,max(0.,(2.3-t)*.5))
            l[0]+=a
            if initial[i]>=.9:l[7]+=a
            new[i]=a
            net[i]=0.
            if kind!=1:snow[i]+=a
        if kind!=0:
            field=new if kind==1 else snow
            l[1],l[2]=shed(order,dest,w,count,z,field,hold,fraction,net)
        for i in order:
            if kind==1:snow[i]+=new[i]
            l[3]-=net[i]  # transport off the positive-bed support
            ht=z[i] if not recede else bed[i]+ice[i]/.9
            warm=thaw(temp-.0062*ht,amp[d])
            sm=min(snow[i],warm*.0045)
            im=min(ice[i],max(0.,warm-sm/.0045)*.0072)
            snow[i]-=sm
            ice[i]-=im
            l[4]+=sm;l[5]+=im;l[6]+=snow[i]
            l[8]+=ice[i]
            if initial[i]>=.9:
                l[9]+=net[i];l[10]+=sm;l[11]+=snow[i]
        for j in range(len(ids)):
            i=ids[j]
            details[d,j,0]=snow[i];details[d,j,1]=ice[i]
            details[d,j,2]=net[i];details[d,j,3]=new[i]-net[i] if kind==1 else new[i]
            details[d,j,4]=temp-.0062*(bed[i]+ice[i]/.9 if recede else z[i])
    return ledger,details

def report(l,h,initial,order,ids):
    volume=80.**2
    original=initial[order].sum()
    if not np.isfinite(l).all() or not np.isfinite(h).all():raise ArithmeticError('nonfinite')
    if np.min(l[:,[0,1,2,4,5,6,7,8,10,11]])<0 or np.min(l[:,3])< -1.e-7 or h[:,:,:2].min()<0:raise ArithmeticError('negative')
    ds=np.diff(np.r_[0.,l[:,6]])
    di=np.diff(np.r_[original,l[:,8]])
    err=np.c_[l[:,0]-l[:,3]-l[:,4]-ds,l[:,5]+di,l[:,7]+l[:,9]-l[:,10]-np.diff(np.r_[0.,l[:,11]])]
    if abs(err).max()*volume>.002:raise ArithmeticError('mass loss')
    if (np.diff(h[:,:,1],axis=0)>0).any():raise ArithmeticError('ice creation')
    years=[]
    for yr in range(len(l)//365):
        v=l[365*yr:365*(yr+1)]
        end=v[-1]
        years.append(dict(snowfall=v[:,0].sum()*volume,gross_transfer=v[:,1].sum()*volume,
               export=v[:,3].sum()*volume,gravity_TJ=v[:,2].sum()*volume*9.81e-9,
               snowmelt=v[:,4].sum()*volume,ice_melt=v[:,5].sum()*volume,ice_end=end[8]*volume,
               snow_end=end[6]*volume,summer_min=v[275:,6].min()*volume,
               snow_peak=v[:,6].max()*volume,onto_ice=v[:,7].sum()*volume,
               transfer_net_ice=v[:,9].sum()*volume,over_ice_end=end[11]*volume))
    per=[]
    for i,j in enumerate(ids):
        a=h[:,i]
        depleted=np.flatnonzero(a[:,1]<=1.e-10)
        per.append(dict(cell=int(j),depleted_on_day=int(depleted[0]+1) if len(depleted) else None,
                    stock_end=a[364::365,1].round(5).tolist(),snow_end=a[364::365,0].round(5).tolist(),
                    snow_direct=float(a[:,3].sum()),snow_net_transfer=float(a[:,2].sum())))
    return dict(max_budget_error_m3=abs(err).max()*volume,years=years,cells=per)

def experiment(path):
    init,b,H,P,annual=inputs(path)
    n=len(b);z=(b+H).ravel()
    land=np.flatnonzero(b.ravel()>0)
    ids=np.flatnonzero((H.ravel()>=1.)&(b.ravel()>0))
    order,dest,w,count,angle=connectivity(z,land,n,80.)
    m0=.9*H.ravel()
    nominal=weather.weather(5)
    alt=persist(nominal,.25,20270101)
    amp=(weather.HI-weather.LO)[nominal[:,0].astype(int)-1]/2
    g13=np.clip((angle-30.)/25.,0.,1.)
    fresh=snowfall(annual,b+H,0.).ravel()
    down=fresh.copy()
    net=np.zeros_like(z)
    shed(order,dest,w,count,z,down,np.zeros_like(z),g13,net)
    delta=massbalance(annual,b+H,0.,down.reshape(b.shape)).ravel()
    cells=[dict(cell=int(j),ice_m=H.ravel()[j],surface=z[j],angle=angle[j],fresh=fresh[j],
                after=down[j],annual_ice_m=delta[j]) for j in ids]
    out=dict(support=init,land_cells=len(land),initial_cells=cells,cases={})
    for kind,rho,name in [(0,0.,'in_place'),(1,0.,'fresh'),(2,150.,'light'),(2,300.,'central'),(2,450.,'dense')]:
        hold=retention(angle,rho) if kind==2 else np.zeros_like(z)
        frac=g13 if kind==1 else np.ones_like(z)
        for lower in [False,True]:
            for storm in ([False,True] if name=='central' else [False]):
                key=name+('_lower' if lower else '')+('_memory' if storm else '')
                l,h=evolve(order,dest,w,count,z,b.ravel(),m0,P,alt if storm else nominal,amp,hold,frac,kind,lower,ids)
                out['cases'][key]=report(l,h,m0,order,ids)
                print(key,np.round(l[364::365,8]*6400,2),flush=True)
    out['archive_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args()
    a.out.write_text(json.dumps(experiment(a.source),indent=1,allow_nan=False)+'\n')
